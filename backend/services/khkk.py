"""Kế hoạch ký kết hợp đồng, KHKK (spec 014; sổ tay mục 1).

- Trạng thái hồ sơ **suy từ lần duyệt của spec 013** (`services/approval`): chưa gửi hoặc bị trả về = nháp; đang duyệt =
  chờ duyệt; duyệt xong = đã duyệt. Hồ sơ đang duyệt hoặc đã duyệt bị khoá.
- Một chuỗi (cùng `root_id`, cùng số kế hoạch) có nhiều bản; bản cập nhật chỉ tạo khi bản mới nhất đã duyệt.
- Quyền do route kiểm (`khkk.*`); các quy tắc "chỉ sửa hồ sơ do mình lập" và khoá nằm ở đây.
"""
import io
from datetime import date, datetime
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED
from ..errors import AppError
from ..models import (ApprovalProcess, Attachment, CatalogItem, Contract, ContractPlan, ContractPlanLine, Partner, Project,
                      User)
from ..permissions import Access
from . import approval, audit, files, trash
from . import formula
from .common import check_version, not_found, rule
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

DOC = "KHKK"
STATUS_NAMES = {"NHAP": "Nháp", "TRA_VE": "Bị trả về", "CHO_DUYET": "Chờ duyệt", "DA_DUYET": "Đã duyệt"}
SIGNED_OWNER = "khkk"
SIGNED_KIND = "DA_KY"
LINE_COLUMNS = [("seq", "STT", True), ("partner", "Mã đối tác", True), ("work", "Nội dung", True),
                ("sign", "Giá trị ký kết dự kiến", True), ("payment", "Giá trị dự trù thanh toán", True), ("note", "Ghi chú", False)]


# ---------- trạng thái và tra cứu ----------

def status_of(db: Session, plan: ContractPlan) -> str:
    s = approval.status_of(db, DOC, plan.id)
    return {None: "NHAP", "TRA_VE": "TRA_VE", "DANG_DUYET": "CHO_DUYET", "DA_DUYET": "DA_DUYET"}[s]


def locked(status: str) -> bool:
    return status in ("CHO_DUYET", "DA_DUYET")


def get_plan(db: Session, project_id: int, plan_id: int) -> ContractPlan:
    p = db.get(ContractPlan, plan_id)
    if p is None or p.deleted_at is not None or p.project_id != project_id:
        raise not_found()
    return p


def _lines(db: Session, plan_id: int) -> list[ContractPlanLine]:
    rows = list(db.scalars(select(ContractPlanLine).where(ContractPlanLine.plan_id == plan_id, ContractPlanLine.deleted_at.is_(None))))
    return sorted(rows, key=lambda r: formula.seq_key(r.seq) if formula.validate_seq(r.seq) else ((9, 0, r.seq),))


def _catalog_name(db: Session, kind: str, code: str | None) -> str | None:
    if not code:
        return None
    return db.scalar(select(CatalogItem.name).where(CatalogItem.kind == kind, CatalogItem.code == code, CatalogItem.deleted_at.is_(None)))


def _catalog_ok(db: Session, kind: str, code: str) -> bool:
    return db.scalar(select(CatalogItem.id).where(CatalogItem.kind == kind, CatalogItem.code == code, CatalogItem.deleted_at.is_(None),
                                                  CatalogItem.active.is_(True))) is not None


def line_out(l: ContractPlanLine, partners: dict[int, Partner]) -> dict:
    p = partners.get(l.partner_id)
    return {"id": l.id, "seq": l.seq, "partner_id": l.partner_id, "partner_code": p.code if p else None,
            "partner_name": p.name if p else None, "work": l.work, "sign_value": l.sign_value,
            "payment_value": l.payment_value, "note": l.note, "version": l.version}


def _partners(db: Session, ids: set[int]) -> dict[int, Partner]:
    return {p.id: p for p in db.scalars(select(Partner).where(Partner.id.in_(ids)))} if ids else {}


def signed_files(db: Session, plan: ContractPlan) -> list[dict]:
    rows = db.scalars(select(Attachment).where(Attachment.owner_type == SIGNED_OWNER, Attachment.owner_id == plan.id,
                                               Attachment.deleted_at.is_(None)).order_by(Attachment.id))
    return [{"id": a.id, "name": a.original_name, "size": a.size, "at": a.created_at} for a in rows]


def _latest_revision(db: Session, plan: ContractPlan) -> int:
    return db.scalar(select(func.max(ContractPlan.revision)).where(ContractPlan.root_id == plan.root_id,
                                                                   ContractPlan.deleted_at.is_(None))) or plan.revision


def plan_out(db: Session, plan: ContractPlan, *, detail: bool = False) -> dict:
    lines = _lines(db, plan.id)
    status = status_of(db, plan)
    project = db.get(Project, plan.project_id)
    contract = db.scalar(select(Contract).where(Contract.project_id == plan.project_id, Contract.deleted_at.is_(None)))
    process = db.get(ApprovalProcess, plan.process_id) if plan.process_id else None
    creator = db.get(User, plan.created_by) if plan.created_by else None
    latest = _latest_revision(db, plan)
    out = {
        "id": plan.id, "project_id": plan.project_id, "number": plan.plan_no, "revision": plan.revision, "date": plan.plan_date,
        "package": plan.package, "package_name": _catalog_name(db, "GOI_THAU", plan.package),
        "stage": plan.stage, "stage_name": _catalog_name(db, "GIAI_DOAN", plan.stage),
        "process": {"id": process.id, "code": process.code, "name": process.name} if process else None,
        "investor": (contract.investor if contract else None) or (project.investor if project else None),
        "address": project.location if project else None, "note": plan.note,
        "sign_total": sum(l.sign_value for l in lines), "payment_total": sum(l.payment_value for l in lines),
        "line_count": len(lines), "status": status, "status_name": STATUS_NAMES[status], "submitted": locked(status),
        "created_by": plan.created_by, "created_by_name": creator.full_name if creator else None, "version": plan.version,
        "is_latest": plan.revision == latest,
        "approval_id": db.scalar(select(approval.ApprovalInstance.id).where(
            approval.ApprovalInstance.doc_type == DOC, approval.ApprovalInstance.doc_id == plan.id).order_by(approval.ApprovalInstance.id.desc()).limit(1)),
    }
    if detail:
        partners = _partners(db, {l.partner_id for l in lines})
        out["lines"] = [line_out(l, partners) for l in lines]
        out["signed_files"] = signed_files(db, plan)
    return out


def list_plans(db: Session, project_id: int) -> list[dict]:
    plans = db.scalars(select(ContractPlan).where(ContractPlan.project_id == project_id, ContractPlan.deleted_at.is_(None))
                       .order_by(ContractPlan.root_id.desc(), ContractPlan.revision.desc()))
    return [plan_out(db, p) for p in plans]


# ---------- kiểm tra chung ----------

def _project_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không còn lập hoặc sửa kế hoạch ký kết.", "Chỉ xem được.", 409)


def _editable(db: Session, plan: ContractPlan, actor: User, access: Access, project: Project) -> None:
    """Chỉ sửa hồ sơ do mình lập và chưa gửi duyệt (QT ngoại lệ về người lập, không ngoại lệ về khoá)."""
    _project_open(project)
    if locked(status_of(db, plan)):
        raise rule("khkk_locked", "Kế hoạch ký kết đã gửi duyệt nên đang khoá.",
                   "Chờ duyệt xong. Muốn đổi sau khi duyệt thì tạo bản cập nhật; bị trả về thì sửa được.", 409)
    if plan.created_by != actor.id and not access.is_admin:
        raise rule("khkk_not_owner", "Bạn chỉ sửa được hồ sơ do chính mình lập.", "Nhờ người lập hồ sơ sửa, hoặc tạo hồ sơ mới.", 403)


def _check_process(db: Session, process_id: int | None, package: str) -> ApprovalProcess | None:
    if process_id is None:
        return None
    p = db.get(ApprovalProcess, process_id)
    if p is None or p.deleted_at is not None or not p.active or p.doc_type != DOC or p.package != package:
        raise rule("process_bad", "Quy trình duyệt không dùng được cho kế hoạch ký kết của gói thầu này.",
                   "Chọn quy trình loại kế hoạch ký kết, đang dùng, đúng gói thầu.", 422, {"process_id": "Chọn quy trình khác."})
    return p


def _header_fields(db: Session, data: dict, plan: ContractPlan | None) -> dict:
    out: dict = {}
    if plan is None or "plan_date" in data:
        raw = data.get("plan_date") or clock.now().astimezone().date()
        if isinstance(raw, str):
            try:
                raw = date.fromisoformat(raw)
            except ValueError:
                raise rule("date_bad", "Ngày không hợp lệ.", "Chọn ngày trên lịch.", 422, {"plan_date": "Ngày không hợp lệ."}) from None
        out["plan_date"] = raw
    package = (data.get("package") or (plan.package if plan else "") or "").strip().upper()
    if plan is None or "package" in data:
        if not _catalog_ok(db, "GOI_THAU", package):
            raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
        out["package"] = package
    if plan is None or "stage" in data:
        stage = (data.get("stage") or "").strip().upper() or None
        if stage and not _catalog_ok(db, "GIAI_DOAN", stage):
            raise rule("stage_bad", "Giai đoạn không hợp lệ.", "Chọn một giai đoạn đang dùng trong danh mục.", 422, {"stage": "Chọn giai đoạn."})
        out["stage"] = stage
    if "note" in data or plan is None:
        note = (data.get("note") or "").strip() or None
        if note and len(note) > 1000:
            raise rule("note_long", "Ghi chú dài quá 1000 ký tự.", "Rút gọn ghi chú.", 422, {"note": "Tối đa 1000 ký tự."})
        out["note"] = note
    if plan is None or "process_id" in data or "package" in data:
        pid = data.get("process_id", plan.process_id if plan and "package" not in data else None)
        if pid is None:     # tự chọn khi gói chỉ có đúng một quy trình đang dùng
            ids = list(db.scalars(select(ApprovalProcess.id).where(ApprovalProcess.doc_type == DOC, ApprovalProcess.package == package,
                                                                   ApprovalProcess.active.is_(True), ApprovalProcess.deleted_at.is_(None))))
            pid = ids[0] if len(ids) == 1 else None
        _check_process(db, pid, package)
        out["process_id"] = pid
    return out


# ---------- hồ sơ ----------

def create_plan(db: Session, actor: User, project: Project, data: dict, ip: str | None = None) -> ContractPlan:
    _project_open(project)
    fields = _header_fields(db, data, None)
    n = (db.scalar(select(func.count()).select_from(ContractPlan).where(ContractPlan.project_id == project.id,
                                                                        ContractPlan.revision == 1)) or 0) + 1
    plan = ContractPlan(project_id=project.id, revision=1, plan_no=f"KHKK-{project.code}-{n:03d}", created_by=actor.id,
                        updated_by=actor.id, **fields)
    db.add(plan)
    db.flush()
    plan.root_id = plan.id
    audit.record(db, action="khkk.create", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, after=_snap(plan), summary=f"Tạo kế hoạch ký kết {plan.plan_no}", ip=ip)
    db.commit()
    return plan


def _snap(p: ContractPlan) -> dict:
    return {"number": p.plan_no, "revision": p.revision, "date": p.plan_date, "package": p.package, "stage": p.stage,
            "process_id": p.process_id, "note": p.note}


def update_plan(db: Session, actor: User, access: Access, project: Project, plan_id: int, data: dict, version: int | None,
                ip: str | None = None) -> ContractPlan:
    plan = get_plan(db, project.id, plan_id)
    _editable(db, plan, actor, access, project)
    check_version(plan, version)
    fields = _header_fields(db, data, plan)
    before = _snap(plan)
    for k, v in fields.items():
        setattr(plan, k, v)
    plan.updated_by = actor.id
    audit.record(db, action="khkk.update", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, before=before, after=_snap(plan), summary=f"Sửa kế hoạch ký kết {plan.plan_no}", ip=ip)
    db.commit()
    return plan


def remove_plan(db: Session, actor: User, access: Access, project: Project, plan_id: int, reason: str | None,
                ip: str | None = None) -> None:
    plan = get_plan(db, project.id, plan_id)
    if status_of(db, plan) == "DA_DUYET":
        raise rule("khkk_approved", "Kế hoạch đã duyệt nên không xoá được.", "Muốn đổi thì tạo bản cập nhật.", 409)
    _editable(db, plan, actor, access, project)
    trash.soft_delete(db, actor, "khkk", plan.id, reason, ip)


def _plan_restore_guard(db: Session, obj: ContractPlan) -> None:
    if db.scalar(select(ContractPlan.id).where(ContractPlan.root_id == obj.root_id, ContractPlan.revision == obj.revision,
                                               ContractPlan.deleted_at.is_(None), ContractPlan.id != obj.id)):
        raise rule("restore_revision_taken", "Số bản này đã được bản khác dùng.", "Không khôi phục được; tạo bản cập nhật mới.", 409)


# ---------- dòng chi tiết ----------

def _line_fields(db: Session, data: dict, line: ContractPlanLine | None, plan: ContractPlan) -> dict:
    out: dict = {}
    if line is None or "seq" in data:
        seq = (data.get("seq") or "").strip()
        if not formula.validate_seq(seq):
            raise rule("seq_bad", "STT không đúng định dạng.", "Chỉ dùng chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A).", 422,
                       {"seq": "STT không đúng định dạng."})
        if db.scalar(select(ContractPlanLine.id).where(ContractPlanLine.plan_id == plan.id, ContractPlanLine.seq == seq,
                                                       ContractPlanLine.deleted_at.is_(None),
                                                       ContractPlanLine.id != (line.id if line else 0))):
            raise rule("seq_taken", f"STT {seq} đã có trong kế hoạch này.", "Dùng STT khác.", 409, {"seq": "STT này đã có."})
        out["seq"] = seq
    if line is None or "partner_id" in data:
        partner = db.get(Partner, data.get("partner_id") or 0)
        keep = line is not None and line.partner_id == (data.get("partner_id") or line.partner_id)
        if partner is None or partner.deleted_at is not None or (not partner.active and not keep):
            raise rule("partner_bad", "Đối tác không tồn tại hoặc đã ngừng dùng.", "Chọn đối tác trong danh mục đối tác đang dùng.", 422,
                       {"partner_id": "Chọn đối tác."})
        out["partner_id"] = partner.id
    if line is None or "work" in data:
        work = (data.get("work") or "").strip()
        if not work or len(work) > 500:
            raise rule("work_bad", "Cần nhập nội dung (tối đa 500 ký tự).", "Nhập nội dung công việc dự kiến ký kết.", 422, {"work": "Nhập nội dung."})
        out["work"] = work
    for key, label in (("sign_value", "Giá trị ký kết dự kiến"), ("payment_value", "Giá trị dự trù thanh toán")):
        if line is None or key in data:
            out[key] = money.parse_vnd(data.get(key, 0) if data.get(key) not in (None, "") else 0, key)
    if line is None or "note" in data:
        note = (data.get("note") or "").strip() or None
        if note and len(note) > 500:
            raise rule("note_long", "Ghi chú dài quá 500 ký tự.", "Rút gọn ghi chú.", 422, {"note": "Tối đa 500 ký tự."})
        out["note"] = note
    return out


def _get_line(db: Session, plan: ContractPlan, line_id: int) -> ContractPlanLine:
    l = db.get(ContractPlanLine, line_id)
    if l is None or l.deleted_at is not None or l.plan_id != plan.id:
        raise not_found()
    return l


def add_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, data: dict, ip: str | None = None) -> ContractPlanLine:
    plan = get_plan(db, project.id, plan_id)
    _editable(db, plan, actor, access, project)
    fields = _line_fields(db, data, None, plan)
    l = ContractPlanLine(plan_id=plan.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(l)
    db.flush()
    audit.record(db, action="khkk.line_create", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, after=fields, summary=f"Thêm dòng {l.seq} vào {plan.plan_no}", ip=ip)
    db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, line_id: int, data: dict,
                version: int | None, ip: str | None = None) -> ContractPlanLine:
    plan = get_plan(db, project.id, plan_id)
    _editable(db, plan, actor, access, project)
    l = _get_line(db, plan, line_id)
    check_version(l, version)
    fields = _line_fields(db, data, l, plan)
    before = {k: getattr(l, k) for k in fields}
    for k, v in fields.items():
        setattr(l, k, v)
    l.updated_by = actor.id
    audit.record(db, action="khkk.line_update", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, before=before, after=fields, summary=f"Sửa dòng {l.seq} của {plan.plan_no}", ip=ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, line_id: int, ip: str | None = None) -> None:
    plan = get_plan(db, project.id, plan_id)
    _editable(db, plan, actor, access, project)
    l = _get_line(db, plan, line_id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    audit.record(db, action="khkk.line_remove", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, before={"seq": l.seq, "work": l.work}, summary=f"Xoá dòng {l.seq} của {plan.plan_no}", ip=ip)
    db.commit()


# ---------- nhập Excel ----------

def lines_spec(plan: ContractPlan) -> ImportSpec:
    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        existing = {l.seq for l in _lines(db, plan.id)}
        partners = {p.code.casefold(): p for p in db.scalars(select(Partner).where(Partner.deleted_at.is_(None), Partner.active.is_(True)))}
        seen: dict[str, int] = {}
        items: list[dict] = []
        for number, raw in parsed.rows:
            ok = True
            seq = raw["seq"].strip()
            if not formula.validate_seq(seq):
                errors.append(RowError(number, "STT", "STT chỉ gồm chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A)."))
                ok = False
            elif seq in seen:
                errors.append(RowError(number, "STT", f"STT '{seq}' bị trùng với dòng {seen[seq]} trong tệp."))
                ok = False
            elif seq in existing:
                errors.append(RowError(number, "STT", f"STT '{seq}' đã có trong kế hoạch."))
                ok = False
            seen.setdefault(seq, number)
            partner = partners.get(raw["partner"].strip().casefold())
            if partner is None:
                errors.append(RowError(number, "Mã đối tác", f"Mã đối tác '{raw['partner'].strip()}' không có trong danh mục đối tác đang dùng."))
                ok = False
            work = raw["work"].strip()
            if not work or len(work) > 500:
                errors.append(RowError(number, "Nội dung", "Nội dung không được để trống và tối đa 500 ký tự."))
                ok = False
            vals = {}
            for key, label in (("sign", "Giá trị ký kết dự kiến"), ("payment", "Giá trị dự trù thanh toán")):
                try:
                    vals[key] = money.parse_vnd(raw[key] or "0", key)
                except AppError as e:
                    errors.append(RowError(number, label, next(iter(e.fields.values()), e.message)))
                    ok = False
            note = raw["note"].strip() or None
            if note and len(note) > 500:
                errors.append(RowError(number, "Ghi chú", "Ghi chú tối đa 500 ký tự."))
                ok = False
            if ok:
                items.append({"seq": seq, "partner_id": partner.id, "work": work, "sign_value": vals["sign"],
                              "payment_value": vals["payment"], "note": note})
        return items, errors, []

    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        for it in items:
            db.add(ContractPlanLine(plan_id=plan.id, created_by=actor.id, updated_by=actor.id, **it))
        return len(items)

    return ImportSpec(kind="khkk_lines", columns=LINE_COLUMNS, validate=validate, write=write, label="dòng",
                      guide=["Mẫu nhập dòng chi tiết kế hoạch ký kết hợp đồng.",
                             "Giữ nguyên dòng tiêu đề, không thêm, xoá hay đổi chỗ cột; không để dòng trống giữa các dòng dữ liệu.",
                             "STT: chữ và số, các cấp cách nhau bằng dấu chấm (1, 1.1, A). Không trùng nhau và không trùng dòng đã có.",
                             "Mã đối tác: đúng mã trong danh mục đối tác đang dùng.",
                             "Giá trị: số nguyên đồng, không có phần lẻ. Dòng nhập thêm vào các dòng đang có."])


def import_guard(db: Session, actor: User, access: Access, project: Project, plan: ContractPlan):
    return lambda: _editable(db, plan, actor, access, project)


# ---------- gửi duyệt, cập nhật ----------

def approvers(db: Session, project: Project, plan: ContractPlan) -> dict:
    """Các bước của quy trình kèm người có thể chọn duyệt từng bước (sổ tay: Mã nhân viên chọn từ danh sách)."""
    if plan.process_id is None:
        return {"process": None, "steps": []}
    detail = approval.process_detail(db, plan.process_id)
    steps = [{**s, "users": approval.eligible_users(db, project.id, s["role"])} for s in detail["steps"]]
    return {"process": {"id": detail["id"], "code": detail["code"], "name": detail["name"]}, "steps": steps}


def submit(db: Session, actor: User, access: Access, project: Project, plan_id: int, assignees: dict[int, int],
           ip: str | None = None) -> ContractPlan:
    plan = get_plan(db, project.id, plan_id)
    _project_open(project)
    st = status_of(db, plan)
    if locked(st):
        raise rule("khkk_locked", "Kế hoạch ký kết đã gửi duyệt rồi.", "Chờ các cấp duyệt.", 409)
    if plan.process_id is None:
        raise rule("khkk_no_process", "Chưa chọn quy trình duyệt.", "Sửa hồ sơ, chọn quy trình duyệt rồi gửi lại.", 422, {"process_id": "Chọn quy trình duyệt."})
    if not _lines(db, plan.id):
        raise rule("khkk_no_lines", "Kế hoạch chưa có dòng chi tiết nào.", "Nhập dòng chi tiết (tay hoặc từ Excel) rồi gửi duyệt.", 422)
    approval.start(db, actor, doc_type=DOC, doc_id=plan.id, doc_label=f"{plan.plan_no} (bản {plan.revision})", project_id=project.id,
                   process_id=plan.process_id, assignees=assignees, ip=ip)
    return plan


def revise(db: Session, actor: User, project: Project, plan_id: int, ip: str | None = None) -> ContractPlan:
    """Tạo bản cập nhật (sổ tay 1.3): chỉ khi bản mới nhất đã duyệt; sao chép toàn bộ dòng của bản trước."""
    plan = get_plan(db, project.id, plan_id)
    _project_open(project)
    if plan.revision != _latest_revision(db, plan):
        raise rule("khkk_not_latest", "Đây không phải bản mới nhất của kế hoạch.", "Mở bản mới nhất để cập nhật tiếp.", 409)
    if status_of(db, plan) != "DA_DUYET":
        raise rule("khkk_not_approved", "Chỉ cập nhật được khi bản trước đã duyệt xong.", "Chờ duyệt xong bản hiện tại.", 409)
    new = ContractPlan(project_id=project.id, root_id=plan.root_id, revision=plan.revision + 1, plan_no=plan.plan_no,
                       plan_date=clock.now().astimezone().date(), package=plan.package, stage=plan.stage, process_id=plan.process_id,
                       note=None, created_by=actor.id, updated_by=actor.id)
    db.add(new)
    db.flush()
    for l in _lines(db, plan.id):
        db.add(ContractPlanLine(plan_id=new.id, seq=l.seq, partner_id=l.partner_id, work=l.work, sign_value=l.sign_value,
                                payment_value=l.payment_value, note=l.note, created_by=actor.id, updated_by=actor.id))
    audit.record(db, action="khkk.revise", user_id=actor.id, email=actor.email, object_type="khkk", object_id=new.id,
                 project_id=project.id, after={"from_revision": plan.revision, "revision": new.revision},
                 summary=f"Tạo bản cập nhật {new.revision} của {new.plan_no}", ip=ip)
    db.commit()
    return new


# ---------- bản đã ký (phòng CCM) ----------

def add_signed(db: Session, actor: User, project: Project, plan_id: int, filename: str | None, data: bytes, files_dir: str,
               ip: str | None = None) -> Attachment:
    plan = get_plan(db, project.id, plan_id)
    if status_of(db, plan) != "DA_DUYET":
        raise rule("khkk_not_approved", "Chỉ đính kèm bản đã ký khi kế hoạch đã duyệt xong.", "Chờ duyệt xong.", 409)
    name, ctype = files.validate_upload(filename, data)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type=SIGNED_OWNER, owner_id=plan.id, kind=SIGNED_KIND, original_name=name,
                   stored_name=stored, size=len(data), sha256=digest, content_type=ctype, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    audit.record(db, action="khkk.signed_add", user_id=actor.id, email=actor.email, object_type="khkk", object_id=plan.id,
                 project_id=project.id, after={"name": name, "size": len(data), "sha256": digest},
                 summary=f"Đính kèm bản đã ký {name} cho {plan.plan_no}", ip=ip)
    db.commit()
    return a


def _signed(db: Session, project: Project, plan_id: int, attachment_id: int) -> Attachment:
    plan = get_plan(db, project.id, plan_id)
    a = db.get(Attachment, attachment_id)
    if a is None or a.deleted_at is not None or a.owner_type != SIGNED_OWNER or a.owner_id != plan.id:
        raise not_found()
    return a


def signed_for_download(db: Session, project: Project, plan_id: int, attachment_id: int) -> Attachment:
    return _signed(db, project, plan_id, attachment_id)


def remove_signed(db: Session, actor: User, project: Project, plan_id: int, attachment_id: int, ip: str | None = None) -> None:
    a = _signed(db, project, plan_id, attachment_id)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    audit.record(db, action="khkk.signed_remove", user_id=actor.id, email=actor.email, object_type="khkk", object_id=a.owner_id,
                 project_id=project.id, before={"name": a.original_name}, summary=f"Gỡ bản đã ký {a.original_name}", ip=ip)
    db.commit()


# ---------- xuất Excel ----------

def export_xlsx(db: Session, actor: User, plan: ContractPlan) -> bytes:
    info = plan_out(db, plan, detail=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "KHKK"
    yellow = PatternFill("solid", fgColor="FFF2B3")
    bold = Font(bold=True)
    ws.append([f"KẾ HOẠCH KÝ KẾT HỢP ĐỒNG {info['number']} (bản {info['revision']})"])
    ws["A1"].font = Font(bold=True, size=13)
    for label, value in (("Ngày", info["date"].strftime("%d/%m/%Y")), ("Gói thầu", info["package_name"] or info["package"]),
                         ("Giai đoạn", info["stage_name"] or ""), ("Chủ đầu tư", info["investor"] or ""), ("Địa chỉ", info["address"] or ""),
                         ("Quy trình duyệt", info["process"]["name"] if info["process"] else ""), ("Trạng thái", info["status_name"])):
        ws.append([label, value])
    ws.append([])
    head = ["STT", "Mã đối tác", "Đối tác", "Nội dung", "Giá trị ký kết dự kiến", "Giá trị dự trù thanh toán", "Ghi chú"]
    ws.append(head)
    for c in ws[ws.max_row]:
        c.font, c.fill = bold, yellow
    for l in info["lines"]:
        ws.append([l["seq"], l["partner_code"], l["partner_name"], l["work"], l["sign_value"], l["payment_value"], l["note"] or ""])
    ws.append(["", "", "", "Tổng cộng", info["sign_total"], info["payment_total"], ""])
    for c in ws[ws.max_row]:
        c.font = bold
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
        for c in row[4:6]:
            if isinstance(c.value, int):
                c.number_format = "#,##0"
    ws.append([])
    ws.append([f"Xuất bởi {actor.full_name}, lúc {clock.now().astimezone().strftime('%d/%m/%Y %H:%M')}"])
    for letter, width in zip("ABCDEFG", (8, 14, 32, 44, 22, 24, 28)):
        ws.column_dimensions[letter].width = width
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------- dùng cho hợp đồng, thanh toán (016, 017) ----------

def approved_lines(db: Session, project_id: int) -> list[dict]:
    """Dòng của bản đã duyệt **mới nhất** mỗi chuỗi kế hoạch (bản có hiệu lực). Hợp đồng chỉ lập với đối tác ở đây."""
    plans = list(db.scalars(select(ContractPlan).where(ContractPlan.project_id == project_id, ContractPlan.deleted_at.is_(None))
                            .order_by(ContractPlan.root_id, ContractPlan.revision)))
    effective: dict[int, ContractPlan] = {}
    for p in plans:
        if status_of(db, p) == "DA_DUYET":
            effective[p.root_id] = p                       # duyệt theo thứ tự bản tăng dần: bản đã duyệt sau cùng thắng
    out = []
    for p in effective.values():
        for l in _lines(db, p.id):
            out.append({"plan_id": p.id, "plan_no": p.plan_no, "revision": p.revision, "package": p.package, "line_id": l.id,
                        "seq": l.seq, "partner_id": l.partner_id, "work": l.work, "sign_value": l.sign_value,
                        "payment_value": l.payment_value})
    return out


def register() -> None:
    trash.register(trash.TrashType(
        name="khkk", label="Kế hoạch ký kết", model=ContractPlan, describe=lambda o: f"{o.plan_no} (bản {o.revision})",
        project_column=ContractPlan.project_id, restore_action="khkk.edit", restore_guard=_plan_restore_guard))


register()
