"""Dự án: tạo, sửa, đặt PM/SM, sao cây mã chuẩn, khung chuyển trạng thái (spec 002 mục 2, 4; plan 002 mục 7).

Mọi thay đổi chạy trong **một giao dịch** cùng với dòng nhật ký (TC-G8). Trạng thái dự án chỉ đổi qua `transition()`;
không có API nhận trường `status`.
"""
import re
from collections.abc import Callable
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock, roles as R
from ..cost_codes import (NCR_DAYS_MAX, NCR_DAYS_MIN, PROJECT_CODE_MAX, PROJECT_CODE_MIN, PROJECT_STATUSES,
                          STATUS_BUDGET, STATUS_CLOSED, STATUS_HANDOVER, STATUS_NAMES, STATUS_PLAN, STATUS_RUNNING,
                          THRESHOLD_DEFAULT_BP, THRESHOLD_MAX_BP, THRESHOLD_MIN_BP, NCR_DAYS_DEFAULT)
from ..errors import AppError
from ..models import (CostCodeTemplate, Project, ProjectCodeDepartment, ProjectCostCode, RoleAssignment,
                      TemplateCodeDepartment, User)
from ..permissions import Access, can
from . import audit, code_tree, files, inbox

_UNSET: Any = object()

PROJECT_CODE_RE = re.compile(r"^[A-Z0-9._-]+$")

# Bảng chuyển trạng thái hợp lệ (spec 000 mục 8); không có đường quay ngược.
_TRANSITIONS = {
    STATUS_HANDOVER: STATUS_BUDGET,
    STATUS_BUDGET: STATUS_PLAN,
    STATUS_PLAN: STATUS_RUNNING,
    STATUS_RUNNING: STATUS_CLOSED,       # B7: duyệt quyết toán (spec 011)
}

# "Dự án đã có kỳ được chốt chưa?" Spec 006 đăng ký hàm thật; 002 chưa có kỳ nào nên mặc định là chưa.
_PERIOD_GUARDS: list[Callable[[Session, Project], bool]] = []


def register_period_guard(fn: Callable[[Session, Project], bool]) -> None:
    _PERIOD_GUARDS.append(fn)


def clear_period_guards() -> None:
    _PERIOD_GUARDS.clear()


def has_closed_period(db: Session, project: Project) -> bool:
    return any(g(db, project) for g in _PERIOD_GUARDS)


# ---------- kiểm tra dữ liệu ----------

def _bad(field: str, text: str, status: int = 422) -> AppError:
    return AppError.from_key("validation", status=status, fields={field: text})


def normalize_project_code(raw: str | None) -> str:
    code = (raw or "").strip().upper()
    if not (PROJECT_CODE_MIN <= len(code) <= PROJECT_CODE_MAX) or not PROJECT_CODE_RE.match(code):
        raise _bad("code", f"Mã dự án gồm {PROJECT_CODE_MIN} đến {PROJECT_CODE_MAX} ký tự: chữ cái không dấu, chữ số, "
                           "dấu gạch ngang, gạch dưới hoặc dấu chấm.")
    return code


def percent_to_bp(value: Any, field: str) -> int:
    """Phần trăm (ví dụ 5 hoặc "5,25") sang số nguyên phần vạn (500, 525). Tối đa hai chữ số thập phân."""
    try:
        if len(str(value)) > 20:
            raise ValueError("chuỗi quá dài")
        d = Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        raise _bad(field, "Nhập số phần trăm, ví dụ 5 hoặc 5,25.") from None
    if not d.is_finite() or d != d.quantize(Decimal("0.01")):
        raise _bad(field, "Phần trăm chỉ nhận tối đa hai chữ số thập phân.")
    bp = int(d * 100)
    if not (THRESHOLD_MIN_BP <= bp <= THRESHOLD_MAX_BP):
        raise _bad(field, "Phần trăm phải từ 0 đến 100.")
    return bp


def bp_to_percent(bp: int) -> float:
    return bp / 100


def _check_ncr_days(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or not (NCR_DAYS_MIN <= value <= NCR_DAYS_MAX):
        raise _bad("ncr_explain_days", f"Số ngày từ {NCR_DAYS_MIN} đến {NCR_DAYS_MAX}.")
    return value


def _check_text(value: str | None, field: str, label: str, required: bool = False) -> str | None:
    text = (value or "").strip()
    if not text:
        if required:
            raise _bad(field, f"{label} là bắt buộc.")
        return None
    if len(text) > 300:
        raise _bad(field, f"{label} tối đa 300 ký tự.")
    return text


def _check_dates(start: date | None, end: date | None, period1: date | None) -> None:
    if start and end and end < start:
        raise _bad("end_date", "Ngày hoàn thành không được trước ngày khởi công.")
    if period1 and period1.weekday() != 0:
        raise _bad("period1_start", "Ngày bắt đầu kỳ 1 phải là thứ Hai.")


# ---------- hiển thị ----------

def pm_names_of(db: Session, projects: list[Project]) -> dict[int, str]:
    ids = {p.pm_user_id for p in projects if p.pm_user_id}
    if not ids:
        return {}
    return {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(ids)))}


# Hành động "làm được" ở từng bước B0–B4 (27/11/2026, thanh bước theo vai trò). Có ít nhất một hành động
# trong danh sách thì bước đó là "edit" (sáng, có việc để làm); không thì "view" (mờ, chỉ xem, vẫn bấm vào được).
# B6 dùng chung quyền với B2 (cùng trang kế hoạch chi tiết ở chế độ điều chỉnh). Thêm bước mới thì thêm một dòng.
STEP_ACTIONS: dict[str, tuple[str, ...]] = {
    "B0": ("b0.edit", "b0.accept"),
    "B1": ("b1.draft", "b1.confirm", "b1.approve_pm", "b1.approve_final"),
    "B2": ("b2.edit", "b2.approve"),
    "B3": ("b3.enter", "b3.import", "b3.verify"),
    "B4": ("period.close", "ncr.explain", "ncr.close"),
    "B5": ("b5.draft", "b5.approve_pm", "b5.approve_final"),
    "B6": ("b2.edit", "b2.approve"),
    "B7": ("b7.draft", "b7.approve_pm", "b7.approve_final"),
}


def step_access_of(access: Access, project_id: int) -> dict[str, str]:
    """Quyền của người này ở từng bước: "edit" nếu có việc làm, "view" nếu chỉ xem."""
    return {code: ("edit" if any(can(access, a, project_id) for a in actions) else "view")
            for code, actions in STEP_ACTIONS.items()}


def cover_url(project: Project) -> str | None:
    """Đường dẫn ảnh đại diện (có `?v=` theo thời điểm đổi để trình duyệt lấy bản mới); None nếu chưa có ảnh."""
    if not project.cover_stored:
        return None
    stamp = int(project.cover_at.timestamp()) if project.cover_at else 0
    return f"/api/projects/{project.id}/cover?v={stamp}"


def project_out(project: Project, db: Session | None = None, access: Access | None = None,
                pm_names: dict[int, str] | None = None) -> dict:
    out = {
        "cover_url": cover_url(project),
        "id": project.id, "code": project.code, "name": project.name, "status": project.status,
        "status_name": STATUS_NAMES.get(project.status, project.status),
        "location": project.location, "investor": project.investor,
        "start_date": project.start_date.isoformat() if project.start_date else None,
        "end_date": project.end_date.isoformat() if project.end_date else None,
        "pm_user_id": project.pm_user_id, "pm_name": None,
        "period1_start": project.period1_start.isoformat() if project.period1_start else None,
        "threshold5": bp_to_percent(project.threshold5_bp), "threshold6": bp_to_percent(project.threshold6_bp),
        "ncr_explain_days": project.ncr_explain_days, "version": project.version,
        "end_moved_at": project.end_moved_at.isoformat() if project.end_moved_at else None,
        "end_moved_from": project.end_moved_from.isoformat() if project.end_moved_from else None,
        "end_moved_reason": project.end_moved_reason,
        "end_baseline": project.end_baseline.isoformat() if project.end_baseline else None,
    }
    if pm_names is not None:
        out["pm_name"] = pm_names.get(project.pm_user_id)
    elif db is not None and project.pm_user_id:
        pm = db.get(User, project.pm_user_id)
        out["pm_name"] = pm.full_name if pm else None
    if access is not None:
        out["permissions"] = {
            "edit": can(access, "projects.edit", project.id),
            "set_pm": access.is_admin,
            "edit_codes": can(access, "codes.edit", project.id),
        }
        out["step_access"] = step_access_of(access, project.id)
    return out


def _snapshot(p: Project) -> dict:
    return {"code": p.code, "name": p.name, "status": p.status, "location": p.location, "investor": p.investor,
            "start_date": p.start_date, "end_date": p.end_date, "end_moved_reason": p.end_moved_reason, "pm_user_id": p.pm_user_id,
            "period1_start": p.period1_start, "threshold5_bp": p.threshold5_bp, "threshold6_bp": p.threshold6_bp,
            "ncr_explain_days": p.ncr_explain_days}


def get_project(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    return project


# ---------- ảnh đại diện (03/12/2026) ----------

def set_cover(db: Session, actor: User, project_id: int, filename: str | None, data: bytes, files_dir: str,
              ip: str | None = None) -> Project:
    """Đặt hoặc thay ảnh đại diện (QT và PM/SM của dự án). Ảnh cũ **không bị xoá khỏi đĩa** (không xoá cứng dữ liệu người dùng)."""
    project = get_project(db, project_id)
    ext, _ = files.validate_image(filename, data)
    stored, sha = files.store_bytes(files_dir, data)
    before = {"cover": project.cover_stored}
    project.cover_stored, project.cover_ext, project.cover_at = stored, ext, clock.now()
    project.updated_by = actor.id
    audit.record(db, action="project.cover_set", user_id=actor.id, email=actor.email, object_type="project", object_id=project.id,
                 project_id=project.id, before=before, after={"cover": stored, "sha256": sha, "bytes": len(data)},
                 summary=f"Đặt ảnh đại diện dự án {project.code}", ip=ip)
    db.commit()
    return project


def remove_cover(db: Session, actor: User, project_id: int, ip: str | None = None) -> Project:
    """Bỏ ảnh đại diện (chỉ gỡ liên kết; tệp vẫn nằm ở thư mục lưu)."""
    project = get_project(db, project_id)
    if not project.cover_stored:
        raise AppError.from_key("not_found", status=404)
    before = {"cover": project.cover_stored}
    project.cover_stored = project.cover_ext = project.cover_at = None
    project.updated_by = actor.id
    audit.record(db, action="project.cover_remove", user_id=actor.id, email=actor.email, object_type="project", object_id=project.id,
                 project_id=project.id, before=before, after={"cover": None},
                 summary=f"Bỏ ảnh đại diện dự án {project.code}", ip=ip)
    db.commit()
    return project


# ---------- sao cây mã chuẩn ----------

def copy_template_tree(db: Session, actor: User, project: Project, root_ids: list[int] | None) -> int:
    """Sao các nhánh được chọn của danh mục chuẩn thành cây mã của dự án; trả về số nút đã sao.

    Chỉ sao nút đang dùng thật (nút ngừng dùng và nhánh dưới nó bị bỏ). Phòng mặc định của nút chuẩn thành phòng
    khai riêng của nút dự án. Sau đó hai cây độc lập: sửa chuẩn không đổi dự án (TC3).
    """
    rows = list(db.scalars(select(CostCodeTemplate).where(CostCodeTemplate.deleted_at.is_(None))
                           .order_by(CostCodeTemplate.sort_order, CostCodeTemplate.id)))
    roots = [r for r in rows if r.level == 1 and r.is_active]
    if root_ids is not None:
        wanted = set(root_ids)
        found = {r.id for r in roots}
        if not wanted <= found:
            raise _bad("template_root_ids", "Có nhánh mã chuẩn không tồn tại hoặc đã ngừng dùng.")
        roots = [r for r in roots if r.id in wanted]
    children: dict[int | None, list[CostCodeTemplate]] = {}
    for r in rows:
        if r.is_active:
            children.setdefault(r.parent_id, []).append(r)
    links: dict[int, set[int]] = {}
    for tid, did in db.execute(select(TemplateCodeDepartment.template_id, TemplateCodeDepartment.department_id)
                               .where(TemplateCodeDepartment.removed_at.is_(None))):
        links.setdefault(tid, set()).add(did)

    new_ids: dict[int, int] = {}
    level_nodes = roots
    count = 0
    while level_nodes:
        created = []
        for t in level_nodes:
            row = ProjectCostCode(project_id=project.id, code=t.code, code_key=t.code_key, name=t.name, level=t.level,
                                  parent_id=new_ids.get(t.parent_id) if t.parent_id else None, unit=t.unit,
                                  is_active=True, sort_order=t.sort_order, source_template_id=t.id, is_custom=False,
                                  created_by=actor.id, updated_by=actor.id)
            db.add(row)
            created.append((t, row))
        db.flush()
        nxt = []
        for t, row in created:
            new_ids[t.id] = row.id
            for did in links.get(t.id, ()):
                db.add(ProjectCodeDepartment(project_code_id=row.id, department_id=did))
            nxt.extend(children.get(t.id, []))
        count += len(created)
        level_nodes = nxt
    db.flush()
    return count


# ---------- tạo, sửa ----------

def create_project(db: Session, actor: User, *, code: str, name: str, location: str | None = None,
                   investor: str | None = None, start_date: date | None = None, end_date: date | None = None,
                   pm_user_id: int | None = None, period1_start: date | None = None,
                   threshold5: Any = None, threshold6: Any = None, ncr_explain_days: int = NCR_DAYS_DEFAULT,
                   template_root_ids: list[int] | None = None, ip: str | None = None) -> Project:
    code = normalize_project_code(code)
    name = _check_text(name, "name", "Tên dự án", required=True)
    _check_dates(start_date, end_date, period1_start)
    project = Project(
        code=code, code_key=code.casefold(), name=name,
        location=_check_text(location, "location", "Địa điểm"), investor=_check_text(investor, "investor", "Chủ đầu tư"),
        start_date=start_date, end_date=end_date, end_baseline=end_date, period1_start=period1_start, status=STATUS_HANDOVER,
        threshold5_bp=percent_to_bp(threshold5, "threshold5") if threshold5 is not None else THRESHOLD_DEFAULT_BP,
        threshold6_bp=percent_to_bp(threshold6, "threshold6") if threshold6 is not None else THRESHOLD_DEFAULT_BP,
        ncr_explain_days=_check_ncr_days(ncr_explain_days), created_by=actor.id, updated_by=actor.id)
    db.add(project)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise AppError.from_key("project_code_taken", status=409, fields={"code": f"Mã dự án '{code}' đã được dùng."},
                                code=code) from None
    if pm_user_id is not None:
        _assign_pm(db, actor, project, pm_user_id)
    copied = copy_template_tree(db, actor, project, template_root_ids)
    audit.record(db, action="project.create", user_id=actor.id, email=actor.email, object_type="project",
                 object_id=project.id, project_id=project.id, after={**_snapshot(project), "copied_nodes": copied,
                                                                      "template_root_ids": template_root_ids},
                 summary=f"Tạo dự án {project.code} – {project.name}", ip=ip)
    db.commit()
    return project


def update_project(db: Session, actor: User, project_id: int, *, version: int | None, name: Any = _UNSET,
                   location: Any = _UNSET, investor: Any = _UNSET, start_date: Any = _UNSET, end_date: Any = _UNSET,
                   period1_start: Any = _UNSET, threshold5: Any = _UNSET, threshold6: Any = _UNSET,
                   ncr_explain_days: Any = _UNSET, end_delay_reason: Any = _UNSET, ip: str | None = None) -> Project:
    """Sửa thông tin dự án (QT và PM/SM của dự án). Không nhận `code`, `status`, `pm_user_id`."""
    project = get_project(db, project_id)
    code_tree.check_version(project, version)
    before = _snapshot(project)
    if name is not _UNSET:
        project.name = _check_text(name, "name", "Tên dự án", required=True)
    if location is not _UNSET:
        project.location = _check_text(location, "location", "Địa điểm")
    if investor is not _UNSET:
        project.investor = _check_text(investor, "investor", "Chủ đầu tư")
    new_start = project.start_date if start_date is _UNSET else start_date
    new_end = project.end_date if end_date is _UNSET else end_date
    new_p1 = project.period1_start if period1_start is _UNSET else period1_start
    _check_dates(new_start, new_end, new_p1 if period1_start is not _UNSET else None)
    if period1_start is not _UNSET and period1_start != project.period1_start and has_closed_period(db, project):
        raise AppError.from_key("period_locked", status=409, fields={"period1_start": "Đã có kỳ được chốt."})
    if project.end_date and new_end and new_end > project.end_date:
        # Dời ngày hoàn thành sang muộn hơn = dự án trễ: bắt buộc lý do, hệ thống tự ghi ngày giờ dời.
        reason = (end_delay_reason if end_delay_reason is not _UNSET else None) or ""
        reason = reason.strip()
        if len(reason) < 10:
            raise _bad("end_delay_reason", "Nhập lý do dời ngày hoàn thành, ít nhất 10 ký tự.")
        if len(reason) > 500:
            raise _bad("end_delay_reason", "Lý do dời tối đa 500 ký tự.")
        project.end_moved_at, project.end_moved_from, project.end_moved_reason = clock.now(), project.end_date, reason
    if project.end_baseline is None and new_end:
        project.end_baseline = new_end                                           # lần đầu có ngày hoàn thành = mốc hợp đồng
    project.start_date, project.end_date, project.period1_start = new_start, new_end, new_p1
    if threshold5 is not _UNSET:
        project.threshold5_bp = percent_to_bp(threshold5, "threshold5")
    if threshold6 is not _UNSET:
        project.threshold6_bp = percent_to_bp(threshold6, "threshold6")
    if ncr_explain_days is not _UNSET:
        project.ncr_explain_days = _check_ncr_days(ncr_explain_days)
    project.updated_by = actor.id
    audit.record(db, action="project.update", user_id=actor.id, email=actor.email, object_type="project",
                 object_id=project.id, project_id=project.id, before=before, after=_snapshot(project),
                 summary=f"Sửa dự án {project.code}", ip=ip)
    db.commit()
    return project


# ---------- PM/SM ----------

def _assign_pm(db: Session, actor: User, project: Project, user_id: int) -> None:
    """Đặt PM/SM phụ trách: gán vai trò PM ở dự án (nếu chưa có) cùng giao dịch. Không gỡ PM cũ (D1)."""
    user = db.get(User, user_id)
    if user is None or user.deleted_at is not None or not user.is_active:
        raise AppError.from_key("pm_invalid", status=422, fields={"pm_user_id": "Chọn một người đang hoạt động."})
    has_role = db.scalar(select(RoleAssignment.id).where(
        RoleAssignment.user_id == user.id, RoleAssignment.project_id == project.id, RoleAssignment.role == R.PM,
        RoleAssignment.revoked_at.is_(None))) is not None
    if not has_role:
        db.add(RoleAssignment(user_id=user.id, project_id=project.id, role=R.PM, granted_by=actor.id))
        db.flush()
        audit.record(db, action="role.grant", user_id=actor.id, email=actor.email, object_type="role_assignment",
                     project_id=project.id, after={"user_id": user.id, "role": R.PM, "project_id": project.id},
                     summary=f"Gán vai trò PM/SM cho {user.email} ở dự án {project.code}")
    project.pm_user_id = user.id


def set_pm(db: Session, actor: User, project_id: int, user_id: int, *, version: int | None = None,
           ip: str | None = None) -> Project:
    project = get_project(db, project_id)
    code_tree.check_version(project, version)
    before = project.pm_user_id
    _assign_pm(db, actor, project, user_id)
    project.updated_by = actor.id
    audit.record(db, action="project.set_pm", user_id=actor.id, email=actor.email, object_type="project",
                 object_id=project.id, project_id=project.id, before={"pm_user_id": before},
                 after={"pm_user_id": project.pm_user_id}, summary=f"Đặt PM/SM của dự án {project.code}", ip=ip)
    db.commit()
    return project


def lookup_users(db: Session, q: str | None, limit: int = 20) -> list[dict]:
    """Gợi ý người đang hoạt động để chọn PM/SM (chỉ id, tên, email)."""
    stmt = select(User).where(User.is_active.is_(True), User.deleted_at.is_(None))
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where((User.email.ilike(like)) | (User.full_name.ilike(like)))
    return [{"id": u.id, "full_name": u.full_name, "email": u.email}
            for u in db.scalars(stmt.order_by(User.full_name).limit(limit))]


# ---------- chuyển trạng thái (003 trở đi gọi) ----------

def transition(db: Session, actor: User, project: Project, new_status: str, ip: str | None = None) -> Project:
    """Chuyển trạng thái theo spec 000 mục 8. Chỉ đi tới, không lùi. 002 chưa có route nào gọi hàm này."""
    if new_status not in PROJECT_STATUSES or _TRANSITIONS.get(project.status) != new_status:
        raise AppError.from_key("validation", status=409, fields={"status": "Không thể chuyển trạng thái này."})
    before = project.status
    project.status = new_status
    project.updated_by = actor.id
    audit.record(db, action="project.transition", user_id=actor.id, email=actor.email, object_type="project",
                 object_id=project.id, project_id=project.id, before={"status": before}, after={"status": new_status},
                 summary=f"Dự án {project.code}: {STATUS_NAMES[before]} → {STATUS_NAMES[new_status]}", ip=ip)
    db.commit()
    return project


# ---------- việc chờ tôi ----------

def _inbox_projects_without_pm(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    """QT thấy các dự án chưa có PM/SM (cần đặt trước khi bàn giao)."""
    if not access.is_admin:
        return []
    rows = db.scalars(select(Project).where(Project.deleted_at.is_(None), Project.pm_user_id.is_(None))
                      .order_by(Project.created_at))
    return [inbox.InboxItem(kind="project_no_pm", title=f"Dự án {p.code} chưa có PM/SM", since=p.created_at,
                            link=f"/du-an/thong-tin?project={p.id}", project_id=p.id) for p in rows]


inbox.register_provider("project_no_pm", _inbox_projects_without_pm)
