"""Bộ máy quy trình duyệt dùng chung cho mọi hồ sơ QLTC (spec 013; sổ tay mục 1.4, 13).

- **Quy trình** (`approval_processes` + các bước) do QT hoặc phòng CCM cấu hình: bộ phận, cấp bậc, vai trò duyệt, số ngày
  xử lý, "được trả hồ sơ", "trả về cấp bậc" (đều tự theo quy trình, người duyệt không chọn).
- **Lần duyệt** (`approval_instances`) tạo khi hồ sơ gửi duyệt: chụp lại các bước nên sửa quy trình sau đó không ảnh hưởng
  hồ sơ đang chạy. Người gửi chọn người duyệt từng bước (Mã nhân viên trong sổ tay); không chọn thì ai có vai trò của bước ở
  dự án đều duyệt được.
- Mỗi hồ sơ chỉ có một lần duyệt đang chạy hoặc đã duyệt (chỉ mục duy nhất). Bị trả về người lập thì được gửi lại: lần mới
  có `cycle` tăng. Hồ sơ đang duyệt hoặc đã duyệt thì **bị khoá** (`is_locked`), tính năng 014–018 phải kiểm.
- Quyền do tầng route/tính năng gọi kiểm cho cấu hình; quyền duyệt kiểm ngay trong `decide`.
"""
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock
from .. import roles as R
from ..errors import AppError
from ..models import (ApprovalAction, ApprovalInstance, ApprovalInstanceStep, ApprovalProcess, ApprovalProcessStep,
                      CatalogItem, Project, RoleAssignment, User)
from ..permissions import Access, load_access, visible_project_ids
from . import audit, inbox, trash
from .common import check_version, not_found, require_reason, rule

DOC_TYPES = {"KHKK": "Kế hoạch ký kết hợp đồng", "BCTC": "Kế hoạch doanh thu chi phí", "HD": "Hợp đồng, phụ lục",
             "TT": "Thanh toán", "QT": "Quyết toán hợp đồng"}
STATUS_NAMES = {"DANG_DUYET": "Đang duyệt", "DA_DUYET": "Đã duyệt", "TRA_VE": "Đã trả về"}
MAX_STEPS = 10
STEP_ROLES = frozenset(R.ROLE_NAMES) - {R.QT}


# ---------- cấu hình quy trình ----------

def step_out(s: Any) -> dict:
    return {"seq": s.seq, "department": s.department, "level": s.level, "role": s.role,
            "role_name": R.ROLE_NAMES.get(s.role, s.role), "days": s.days, "can_return": s.can_return,
            "return_to_seq": s.return_to_seq}


def _steps_of(db: Session, process_id: int) -> list[ApprovalProcessStep]:
    return list(db.scalars(select(ApprovalProcessStep).where(ApprovalProcessStep.process_id == process_id,
                                                             ApprovalProcessStep.active.is_(True)).order_by(ApprovalProcessStep.seq)))


def process_out(p: ApprovalProcess, steps: list[ApprovalProcessStep] | None = None, steps_count: int | None = None) -> dict:
    out = {"id": p.id, "code": p.code, "name": p.name, "doc_type": p.doc_type, "doc_type_name": DOC_TYPES.get(p.doc_type, p.doc_type),
           "package": p.package, "active": p.active, "version": p.version}
    if steps is not None:
        out["steps"] = [step_out(s) for s in steps]
        out["steps_count"] = len(steps)
    else:
        out["steps_count"] = steps_count or 0
    return out


def list_processes(db: Session, doc_type: str | None = None, package: str | None = None,
                   include_inactive: bool = True) -> list[dict]:
    stmt = select(ApprovalProcess).where(ApprovalProcess.deleted_at.is_(None)).order_by(
        ApprovalProcess.doc_type, ApprovalProcess.package, ApprovalProcess.code)
    if doc_type:
        stmt = stmt.where(ApprovalProcess.doc_type == doc_type)
    if package:
        stmt = stmt.where(ApprovalProcess.package == package)
    if not include_inactive:
        stmt = stmt.where(ApprovalProcess.active.is_(True))
    procs = list(db.scalars(stmt))
    counts = dict(db.execute(select(ApprovalProcessStep.process_id, func.count()).where(ApprovalProcessStep.active.is_(True)).group_by(ApprovalProcessStep.process_id)).all())
    return [process_out(p, steps_count=counts.get(p.id, 0)) for p in procs]


def get_process(db: Session, process_id: int) -> ApprovalProcess:
    p = db.get(ApprovalProcess, process_id)
    if p is None or p.deleted_at is not None:
        raise not_found()
    return p


def process_detail(db: Session, process_id: int) -> dict:
    p = get_process(db, process_id)
    return process_out(p, _steps_of(db, p.id))


def _check_steps(raw: Any) -> list[dict]:
    if not isinstance(raw, list) or not raw:
        raise rule("steps_required", "Quy trình cần ít nhất một bước duyệt.", "Thêm bước duyệt rồi lưu lại.", 422,
                   {"steps": "Thêm ít nhất một bước."})
    if len(raw) > MAX_STEPS:
        raise rule("steps_many", f"Quy trình tối đa {MAX_STEPS} bước.", "Bớt bước rồi lưu lại.", 422, {"steps": f"Tối đa {MAX_STEPS} bước."})
    out = []
    for i, s in enumerate(raw, 1):
        label = f"Bước {i}"
        department = (s.get("department") or "").strip()
        level = (s.get("level") or "").strip()
        role = (s.get("role") or "").strip().upper()
        if not department or len(department) > 100:
            raise rule("step_department", f"{label}: cần nhập bộ phận duyệt (tối đa 100 ký tự).", "Nhập bộ phận duyệt.", 422, {"steps": label})
        if not level or len(level) > 100:
            raise rule("step_level", f"{label}: cần nhập cấp bậc duyệt (tối đa 100 ký tự).", "Nhập cấp bậc duyệt.", 422, {"steps": label})
        if role not in STEP_ROLES:
            raise rule("step_role", f"{label}: vai trò duyệt không hợp lệ.", "Chọn một vai trò trong danh sách (không gồm quản trị).", 422, {"steps": label})
        try:
            days = int(s.get("days", 1))
        except (TypeError, ValueError):
            days = 0
        if not 1 <= days <= 60:
            raise rule("step_days", f"{label}: số ngày xử lý phải từ 1 đến 60.", "Nhập số ngày từ 1 đến 60.", 422, {"steps": label})
        can_return = bool(s.get("can_return", True))
        try:
            back = int(s.get("return_to_seq", 0) or 0)
        except (TypeError, ValueError):
            back = -1
        if not can_return:
            back = 0
        elif not 0 <= back < i:
            raise rule("step_return", f"{label}: chỉ được trả về người lập (0) hoặc một bước đứng trước.",
                       f"Chọn trả về từ 0 đến {i - 1}.", 422, {"steps": label})
        out.append({"seq": i, "department": department, "level": level, "role": role, "days": days,
                    "can_return": can_return, "return_to_seq": back})
    return out


def _package_ok(db: Session, package: str) -> bool:
    return db.scalar(select(CatalogItem.id).where(CatalogItem.kind == "GOI_THAU", CatalogItem.code == package,
                                                  CatalogItem.deleted_at.is_(None), CatalogItem.active.is_(True))) is not None


def _has_instances(db: Session, process_id: int) -> bool:
    return db.scalar(select(ApprovalInstance.id).where(ApprovalInstance.process_id == process_id).limit(1)) is not None


def save_process(db: Session, actor: User, process_id: int | None, data: dict, version: int | None,
                 ip: str | None = None) -> ApprovalProcess:
    creating = process_id is None
    p = ApprovalProcess(created_by=actor.id, active=True, code="", name="", doc_type="", package="") if creating else get_process(db, process_id)
    if not creating:
        check_version(p, version)
    before = None if creating else process_detail(db, p.id)
    code = (data.get("code") or p.code or "").strip().upper()
    if creating or "code" in data:
        if not code or len(code) > 40 or " " in code:
            raise rule("code_bad", "Mã quy trình không hợp lệ.", "Nhập 1–40 ký tự, không có khoảng trắng.", 422, {"code": "Mã không hợp lệ."})
        if code != p.code and db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == code, ApprovalProcess.deleted_at.is_(None))):
            raise rule("process_code_taken", f"Mã quy trình {code} đã có.", "Dùng mã khác.", 409, {"code": "Mã này đã có."})
    name = (data.get("name", p.name) or "").strip()
    if not name or len(name) > 300:
        raise rule("name_required", "Cần nhập tên quy trình (tối đa 300 ký tự).", "Nhập tên quy trình.", 422, {"name": "Nhập tên quy trình."})
    doc_type = (data.get("doc_type", p.doc_type) or "").strip().upper()
    package = (data.get("package", p.package) or "").strip().upper()
    if doc_type not in DOC_TYPES:
        raise rule("doc_type_bad", "Loại hồ sơ không hợp lệ.", "Chọn một loại hồ sơ trong danh sách.", 422, {"doc_type": "Chọn loại hồ sơ."})
    if not _package_ok(db, package):
        raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
    if not creating and (doc_type != p.doc_type or package != p.package) and _has_instances(db, p.id):
        raise rule("process_in_use", "Quy trình đã có hồ sơ dùng nên không đổi loại hồ sơ hoặc gói thầu.",
                   "Tạo quy trình mới thay vì sửa, hoặc ngừng dùng quy trình này.", 409)
    steps = _check_steps(data["steps"]) if "steps" in data or creating else None
    p.code, p.name, p.doc_type, p.package = code, name, doc_type, package
    if "active" in data:
        p.active = bool(data["active"])
    p.updated_by = actor.id
    if creating:
        db.add(p)
    db.flush()
    if steps is not None:
        # Không xoá cứng: dùng lại dòng cũ theo số bước, bước thừa chỉ tắt (`active = False`).
        old = {o.seq: o for o in db.scalars(select(ApprovalProcessStep).where(ApprovalProcessStep.process_id == p.id))}
        for s in steps:
            row = old.pop(s["seq"], None)
            if row is None:
                db.add(ApprovalProcessStep(process_id=p.id, active=True, **s))
            else:
                for k, v in s.items():
                    setattr(row, k, v)
                row.active = True
        for row in old.values():
            row.active = False
        db.flush()
    audit.record(db, action="approval.process_create" if creating else "approval.process_update", user_id=actor.id,
                 email=actor.email, object_type="approval_process", object_id=p.id, before=before,
                 after=process_out(p, _steps_of(db, p.id)), summary=f"{'Thêm' if creating else 'Sửa'} quy trình duyệt {p.code}", ip=ip)
    db.commit()
    return p


def remove_process(db: Session, actor: User, process_id: int, reason: str | None, ip: str | None = None) -> None:
    get_process(db, process_id)
    trash.soft_delete(db, actor, "approval_process", process_id, reason, ip)


def _process_usage(db: Session, obj: ApprovalProcess) -> list[tuple[str, int]]:
    n = db.scalar(select(func.count()).select_from(ApprovalInstance).where(
        ApprovalInstance.process_id == obj.id, ApprovalInstance.status == "DANG_DUYET")) or 0
    return [("hồ sơ đang duyệt", n)]


def _process_restore_guard(db: Session, obj: ApprovalProcess) -> None:
    if db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == obj.code, ApprovalProcess.deleted_at.is_(None),
                                                  ApprovalProcess.id != obj.id)):
        raise rule("restore_code_taken", f"Mã quy trình {obj.code} đã được quy trình khác dùng.", "Đổi mã quy trình kia rồi khôi phục.", 409)


# ---------- chạy một lần duyệt ----------

def _next_cycle(db: Session, doc_type: str, doc_id: int) -> int:
    return (db.scalar(select(func.max(ApprovalInstance.cycle)).where(
        ApprovalInstance.doc_type == doc_type, ApprovalInstance.doc_id == doc_id)) or 0) + 1


def live_instance(db: Session, doc_type: str, doc_id: int) -> ApprovalInstance | None:
    return db.scalar(select(ApprovalInstance).where(
        ApprovalInstance.doc_type == doc_type, ApprovalInstance.doc_id == doc_id,
        ApprovalInstance.status.in_(("DANG_DUYET", "DA_DUYET"))))


def is_locked(db: Session, doc_type: str, doc_id: int) -> bool:
    """Hồ sơ đang duyệt hoặc đã duyệt xong thì không ai sửa được (sổ tay mục 12.1)."""
    return live_instance(db, doc_type, doc_id) is not None


def status_of(db: Session, doc_type: str, doc_id: int) -> str | None:
    """Trạng thái lần duyệt mới nhất của hồ sơ; None nếu chưa gửi duyệt lần nào."""
    return db.scalar(select(ApprovalInstance.status).where(
        ApprovalInstance.doc_type == doc_type, ApprovalInstance.doc_id == doc_id).order_by(ApprovalInstance.id.desc()).limit(1))


def _has_role(access: Access, project_id: int | None, role: str) -> bool:
    if project_id is None:
        roles = set(access.system_roles).union(*access.project_roles.values()) if access.project_roles else set(access.system_roles)
    else:
        roles = access.roles_in(project_id)
    return role in roles


def start(db: Session, actor: User, *, doc_type: str, doc_id: int, doc_label: str | None, project_id: int | None,
          process_id: int, assignees: dict[int, int] | None = None, ip: str | None = None,
          commit: bool = True) -> ApprovalInstance:
    """Gửi hồ sơ duyệt. `assignees`: {số bước: id người duyệt} (có thể bỏ trống)."""
    if doc_type not in DOC_TYPES:
        raise rule("doc_type_bad", "Loại hồ sơ không hợp lệ.", "Liên hệ quản trị hệ thống.", 422)
    process = db.get(ApprovalProcess, process_id)
    if process is None or process.deleted_at is not None or not process.active:
        raise rule("process_inactive", "Quy trình duyệt này đã ngừng dùng hoặc không còn.", "Chọn quy trình duyệt khác.", 409,
                   {"process_id": "Chọn quy trình khác."})
    if process.doc_type != doc_type:
        raise rule("process_mismatch", "Quy trình duyệt không dùng cho loại hồ sơ này.", "Chọn quy trình đúng loại hồ sơ.", 422,
                   {"process_id": "Quy trình không đúng loại hồ sơ."})
    existing = live_instance(db, doc_type, doc_id)
    if existing is not None:
        done = existing.status == "DA_DUYET"
        raise rule("approval_exists", "Hồ sơ này đã duyệt xong." if done else "Hồ sơ này đang trong quá trình duyệt.",
                   "Hồ sơ đã khoá, không gửi duyệt lại." if done else "Chờ các cấp duyệt hoặc trả hồ sơ về trước khi gửi lại.", 409)
    steps = _steps_of(db, process.id)
    if not steps:
        raise rule("process_empty", "Quy trình duyệt này chưa có bước nào.", "Nhờ quản trị bổ sung các bước duyệt.", 409)
    if project_id is not None and db.get(Project, project_id) is None:
        raise not_found()
    assignees = assignees or {}
    valid_seqs = {s.seq for s in steps}
    for seq, uid in assignees.items():
        if seq not in valid_seqs:
            raise rule("assignee_step", f"Không có bước {seq} trong quy trình.", "Chọn người duyệt đúng bước.", 422, {"assignees": f"Bước {seq}"})
        user = db.get(User, uid)
        if user is None or user.deleted_at is not None or not user.is_active:
            raise rule("assignee_bad", f"Người duyệt bước {seq} không còn dùng được.", "Chọn người khác.", 422, {"assignees": f"Bước {seq}"})
        step = next(s for s in steps if s.seq == seq)
        acc = load_access(db, user)
        if not acc.is_admin and not _has_role(acc, project_id, step.role):
            raise rule("assignee_role", f"{user.full_name} không có vai trò {R.ROLE_NAMES.get(step.role, step.role)} nên không duyệt được bước {seq}.",
                       "Chọn người đúng vai trò của bước.", 422, {"assignees": f"Bước {seq}"})
    now = clock.now()
    inst = ApprovalInstance(doc_type=doc_type, doc_id=doc_id, doc_label=(doc_label or "")[:300] or None, project_id=project_id,
                            process_id=process.id, submitted_by=actor.id, status="DANG_DUYET", current_seq=1,
                            cycle=_next_cycle(db, doc_type, doc_id), started_at=now, step_started_at=now)
    db.add(inst)
    db.flush()
    for s in steps:
        db.add(ApprovalInstanceStep(instance_id=inst.id, seq=s.seq, department=s.department, level=s.level, role=s.role,
                                    days=s.days, can_return=s.can_return, return_to_seq=s.return_to_seq,
                                    user_id=assignees.get(s.seq)))
    db.add(ApprovalAction(instance_id=inst.id, cycle=inst.cycle, seq=0, user_id=actor.id, decision="GUI", at=now))
    audit.record(db, action="approval.start", user_id=actor.id, email=actor.email, object_type="approval", object_id=inst.id,
                 project_id=project_id, after={"doc_type": doc_type, "doc_id": doc_id, "process": process.code, "cycle": inst.cycle},
                 summary=f"Gửi duyệt {DOC_TYPES[doc_type]}: {doc_label or doc_id}", ip=ip)
    if commit:
        db.commit()
    return inst


def _instance(db: Session, instance_id: int) -> ApprovalInstance:
    inst = db.get(ApprovalInstance, instance_id)
    if inst is None:
        raise not_found()
    return inst


def _inst_steps(db: Session, instance_id: int) -> list[ApprovalInstanceStep]:
    return list(db.scalars(select(ApprovalInstanceStep).where(ApprovalInstanceStep.instance_id == instance_id)
                           .order_by(ApprovalInstanceStep.seq)))


def _can_act(access: Access, user: User, inst: ApprovalInstance, step: ApprovalInstanceStep) -> bool:
    if step.user_id is not None:
        return step.user_id == user.id or access.is_admin
    return access.is_admin or _has_role(access, inst.project_id, step.role)


def decide(db: Session, actor: User, access: Access, instance_id: int, decision: str, comment: str | None,
           ip: str | None = None) -> ApprovalInstance:
    """Duyệt (`DUYET`) hoặc trả về (`TRA_VE`) ở bước hiện tại."""
    inst = _instance(db, instance_id)
    if decision not in ("DUYET", "TRA_VE"):
        raise rule("decision_bad", "Quyết định không hợp lệ.", "Chọn Duyệt hoặc Trả về.", 422)
    if inst.status != "DANG_DUYET":
        raise rule("approval_closed", "Hồ sơ này không còn chờ duyệt.", "Làm mới danh sách để xem trạng thái mới.", 409)
    steps = _inst_steps(db, inst.id)
    step = next(s for s in steps if s.seq == inst.current_seq)
    if not _can_act(access, actor, inst, step):
        raise AppError.from_key("forbidden", status=403)
    if inst.submitted_by == actor.id and not access.is_admin:
        raise rule("approval_self", "Bạn không tự duyệt hồ sơ do chính mình gửi.", "Nhờ người có thẩm quyền khác duyệt.", 403)
    now = clock.now()
    note = (comment or "").strip() or None
    if decision == "DUYET":
        if note and len(note) > 2000:
            raise rule("comment_long", "Ý kiến dài quá 2000 ký tự.", "Rút gọn ý kiến.", 422, {"comment": "Tối đa 2000 ký tự."})
        db.add(ApprovalAction(instance_id=inst.id, cycle=inst.cycle, seq=step.seq, user_id=actor.id, decision="DUYET",
                              comment=note, at=now))
        if step.seq == steps[-1].seq:
            inst.status, inst.finished_at = "DA_DUYET", now
        else:
            inst.current_seq, inst.step_started_at = step.seq + 1, now
        action, summary = "approval.approve", f"Duyệt bước {step.seq} ({step.level}): {inst.doc_label or inst.doc_id}"
    else:
        if not step.can_return:
            raise rule("approval_no_return", "Bước này không được trả hồ sơ.", "Chỉ có thể duyệt, hoặc nhờ cấp trước xử lý.", 409)
        note = require_reason(note, 10, "comment")
        db.add(ApprovalAction(instance_id=inst.id, cycle=inst.cycle, seq=step.seq, user_id=actor.id, decision="TRA_VE",
                              comment=note, return_to_seq=step.return_to_seq, at=now))
        if step.return_to_seq == 0:
            inst.status, inst.finished_at = "TRA_VE", now        # về người lập: mở khoá hồ sơ, gửi lại sẽ tạo lần duyệt mới
        else:
            inst.current_seq, inst.step_started_at = step.return_to_seq, now
        action, summary = "approval.return", f"Trả về từ bước {step.seq} ({step.level}): {inst.doc_label or inst.doc_id}"
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type="approval", object_id=inst.id,
                 project_id=inst.project_id, after={"status": inst.status, "current_seq": inst.current_seq, "cycle": inst.cycle},
                 summary=summary, ip=ip)
    db.commit()
    return inst


# ---------- xem ----------

def _user_names(db: Session, ids: set[int]) -> dict[int, str]:
    if not ids:
        return {}
    return {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(ids)))}


def _due(inst: ApprovalInstance, step: ApprovalInstanceStep | None):
    return inst.step_started_at + timedelta(days=step.days) if step is not None and inst.status == "DANG_DUYET" else None


def can_view(db: Session, access: Access, user: User, inst: ApprovalInstance, steps: list[ApprovalInstanceStep]) -> bool:
    if access.is_admin or inst.submitted_by == user.id or any(s.user_id == user.id for s in steps):
        return True
    if inst.project_id is None:
        return False
    ids = visible_project_ids(db, access)
    return ids is None or inst.project_id in ids


def timeline(db: Session, access: Access, user: User, instance_id: int) -> dict:
    inst = _instance(db, instance_id)
    steps = _inst_steps(db, inst.id)
    if not can_view(db, access, user, inst, steps):
        raise not_found()
    actions = list(db.scalars(select(ApprovalAction).where(ApprovalAction.instance_id == inst.id).order_by(ApprovalAction.id)))
    names = _user_names(db, {inst.submitted_by, *(s.user_id for s in steps if s.user_id), *(a.user_id for a in actions)})
    cur = next((s for s in steps if s.seq == inst.current_seq), None)
    due = _due(inst, cur)
    return {
        "id": inst.id, "doc_type": inst.doc_type, "doc_type_name": DOC_TYPES.get(inst.doc_type, inst.doc_type),
        "doc_id": inst.doc_id, "doc_label": inst.doc_label, "project_id": inst.project_id, "status": inst.status,
        "status_name": STATUS_NAMES[inst.status], "current_seq": inst.current_seq, "cycle": inst.cycle,
        "submitted_by": names.get(inst.submitted_by), "started_at": inst.started_at, "due_at": due,
        "overdue": bool(due and clock.now() > due),
        "can_act": inst.status == "DANG_DUYET" and cur is not None and _can_act(access, user, inst, cur)
                   and not (inst.submitted_by == user.id and not access.is_admin),
        "steps": [{**step_out(s), "user_id": s.user_id, "user_name": names.get(s.user_id)} for s in steps],
        "actions": [{"seq": a.seq, "cycle": a.cycle, "decision": a.decision, "user_name": names.get(a.user_id), "comment": a.comment,
                     "return_to_seq": a.return_to_seq, "at": a.at} for a in actions],
    }


def pending_for(db: Session, access: Access, user: User) -> list[dict]:
    """Hồ sơ đang chờ chính người này xử lý ("Hồ sơ cần xử lý", sổ tay mục 13)."""
    rows = list(db.scalars(select(ApprovalInstance).where(ApprovalInstance.status == "DANG_DUYET")
                           .order_by(ApprovalInstance.step_started_at)))
    visible = visible_project_ids(db, access)
    out = []
    steps_by: dict[int, list[ApprovalInstanceStep]] = {}
    if rows:
        for s in db.scalars(select(ApprovalInstanceStep).where(ApprovalInstanceStep.instance_id.in_([r.id for r in rows]))):
            steps_by.setdefault(s.instance_id, []).append(s)
    projects = {p.id: p for p in db.scalars(select(Project).where(Project.id.in_({r.project_id for r in rows if r.project_id})))} if rows else {}
    names = _user_names(db, {r.submitted_by for r in rows})
    for inst in rows:
        step = next((s for s in steps_by.get(inst.id, []) if s.seq == inst.current_seq), None)
        if step is None or not _can_act(access, user, inst, step):
            continue
        if inst.submitted_by == user.id and not access.is_admin:
            continue
        if inst.project_id is not None and visible is not None and inst.project_id not in visible:
            continue
        due = _due(inst, step)
        proj = projects.get(inst.project_id)
        out.append({"id": inst.id, "doc_type": inst.doc_type, "doc_type_name": DOC_TYPES.get(inst.doc_type, inst.doc_type),
                    "doc_id": inst.doc_id, "doc_label": inst.doc_label, "project_id": inst.project_id,
                    "project_code": proj.code if proj else None, "step": step.seq, "step_level": step.level,
                    "step_department": step.department, "submitted_by": names.get(inst.submitted_by), "cycle": inst.cycle,
                    "since": inst.step_started_at, "due_at": due, "overdue": bool(due and clock.now() > due)})
    return out


def eligible_users(db: Session, project_id: int | None, role: str) -> list[dict]:
    """Người có thể được chọn duyệt một bước đòi vai trò `role` (ở dự án `project_id`, hoặc ở bất kỳ dự án nếu None)."""
    stmt = (select(User.id, User.full_name, User.email).join(RoleAssignment, RoleAssignment.user_id == User.id)
            .where(RoleAssignment.role == role, RoleAssignment.revoked_at.is_(None), User.is_active.is_(True),
                   User.deleted_at.is_(None)).order_by(User.full_name).distinct())
    if project_id is not None:
        stmt = stmt.where(RoleAssignment.project_id == project_id)
    return [{"id": r[0], "full_name": r[1], "email": r[2]} for r in db.execute(stmt)]


def _inbox_provider(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    return [inbox.InboxItem(kind="qltc_approval", title=f"Duyệt {i['doc_type_name'].lower()}: {i['doc_label'] or i['doc_id']}",
                            since=i["since"], link="/hop-dong/ho-so-can-xu-ly", project_id=i["project_id"], from_name=i["submitted_by"])
            for i in pending_for(db, access, user)]


def register() -> None:
    trash.register(trash.TrashType(
        name="approval_process", label="Quy trình duyệt", model=ApprovalProcess, describe=lambda o: f"{o.code} – {o.name}",
        project_column=None, restore_action="approval.config", usage_counters=_process_usage,
        restore_guard=_process_restore_guard))
    inbox.register_provider("qltc_approval", _inbox_provider)


register()
