"""Kế hoạch doanh thu chi phí, BCTC công trường (spec 015; sổ tay mục 2).

- Trạng thái suy từ lần duyệt của spec 013 (loại hồ sơ `BCTC`): chưa gửi hoặc bị trả về = nháp; đang duyệt = chờ duyệt; duyệt xong = đã duyệt.
  Hồ sơ đang duyệt hoặc đã duyệt bị khoá. Bản cập nhật chỉ tạo khi bản mới nhất đã duyệt (cùng `root_id`, cùng số kế hoạch).
- Doanh thu, chi phí, lợi nhuận, tỉ suất lợi nhuận **không lưu**, tính từ dòng khi đọc.
- Nối với B1: `summary()` đặt BCTC đã duyệt cạnh giá trị hợp đồng và Rev hiệu lực để đối chiếu (chỉ thông tin, không chặn).
- Nối với thanh toán (017): `approved_partner_budget()` là dự trù chi phí theo đối tác khi KHKK không có.
"""
import io
from datetime import date
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED
from ..errors import AppError
from ..models import ApprovalInstance, ApprovalProcess, Attachment, Partner, ProfitPlan, ProfitPlanLine, Project, User
from ..permissions import Access
from . import approval, audit, b1, files, formula, khkk, trash
from .common import check_version, not_found, rule
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

DOC = "BCTC"
OWNER = "profit_plan"
KINDS = {"DT": "Doanh thu", "CP": "Chi phí"}
STATUS_NAMES = khkk.STATUS_NAMES
locked = khkk.locked
LINE_COLUMNS = [("seq", "STT", True), ("kind", "Loại (DT hoặc CP)", True), ("partner", "Mã đối tác", False), ("content", "Nội dung", True),
                ("value", "Giá trị", True), ("note", "Ghi chú", False)]


def status_of(db: Session, p: ProfitPlan) -> str:
    s = approval.status_of(db, DOC, p.id)
    return {None: "NHAP", "TRA_VE": "TRA_VE", "DANG_DUYET": "CHO_DUYET", "DA_DUYET": "DA_DUYET"}[s]


def get_plan(db: Session, project_id: int, plan_id: int) -> ProfitPlan:
    p = db.get(ProfitPlan, plan_id)
    if p is None or p.deleted_at is not None or p.project_id != project_id:
        raise not_found()
    return p


def _lines(db: Session, plan_id: int) -> list[ProfitPlanLine]:
    rows = list(db.scalars(select(ProfitPlanLine).where(ProfitPlanLine.plan_id == plan_id, ProfitPlanLine.deleted_at.is_(None))))
    return sorted(rows, key=lambda r: formula.seq_key(r.seq) if formula.validate_seq(r.seq) else ((9, 0, r.seq),))


def totals(lines: list[ProfitPlanLine]) -> dict:
    """Doanh thu, chi phí, lợi nhuận, tỉ suất lợi nhuận (phần vạn, làm tròn nửa lên; None khi doanh thu bằng 0)."""
    revenue = sum(l.value for l in lines if l.kind == "DT")
    cost = sum(l.value for l in lines if l.kind == "CP")
    profit = revenue - cost
    margin = None
    if revenue:
        num = profit * 10000
        margin = (num * 2 + revenue) // (2 * revenue) if num >= 0 else -((-num * 2 + revenue) // (2 * revenue))
    return {"revenue": revenue, "cost": cost, "profit": profit, "margin_bp": margin}


def _project_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không còn lập hoặc sửa kế hoạch doanh thu chi phí.", "Chỉ xem được.", 409)


def _editable(db: Session, p: ProfitPlan, actor: User, access: Access, project: Project) -> None:
    _project_open(project)
    if locked(status_of(db, p)):
        raise rule("bctc_locked", "Kế hoạch doanh thu chi phí đã gửi duyệt nên đang khoá.", "Chờ duyệt xong. Muốn đổi sau khi duyệt thì tạo bản cập nhật; bị trả về thì sửa được.", 409)
    if p.created_by != actor.id and not access.is_admin:
        raise rule("bctc_not_owner", "Bạn chỉ sửa được hồ sơ do chính mình lập.", "Nhờ người lập hồ sơ sửa, hoặc tạo hồ sơ mới.", 403)


def _latest_revision(db: Session, p: ProfitPlan) -> int:
    return db.scalar(select(func.max(ProfitPlan.revision)).where(ProfitPlan.root_id == p.root_id, ProfitPlan.deleted_at.is_(None))) or p.revision


# ---------- đọc ----------

def _signed(db: Session, p: ProfitPlan) -> list[dict]:
    rows = db.scalars(select(Attachment).where(Attachment.owner_type == OWNER, Attachment.owner_id == p.id, Attachment.deleted_at.is_(None)).order_by(Attachment.id))
    return [{"id": a.id, "name": a.original_name, "size": a.size, "at": a.created_at} for a in rows]


def plan_out(db: Session, p: ProfitPlan, *, detail: bool = False) -> dict:
    lines = _lines(db, p.id)
    status = status_of(db, p)
    process = db.get(ApprovalProcess, p.process_id) if p.process_id else None
    creator = db.get(User, p.created_by) if p.created_by else None
    latest = _latest_revision(db, p)
    out = {"id": p.id, "project_id": p.project_id, "number": p.plan_no, "revision": p.revision, "date": p.plan_date, "package": p.package,
           "package_name": khkk._catalog_name(db, "GOI_THAU", p.package), "item": p.item, "note": p.note,
           "process": {"id": process.id, "code": process.code, "name": process.name} if process else None, **totals(lines), "line_count": len(lines),
           "status": status, "status_name": STATUS_NAMES[status], "submitted": locked(status), "created_by": p.created_by,
           "created_by_name": creator.full_name if creator else None, "version": p.version, "is_latest": p.revision == latest,
           "approval_id": db.scalar(select(ApprovalInstance.id).where(ApprovalInstance.doc_type == DOC, ApprovalInstance.doc_id == p.id).order_by(ApprovalInstance.id.desc()).limit(1))}
    if detail:
        partners = {x.id: x for x in db.scalars(select(Partner).where(Partner.id.in_({l.partner_id for l in lines if l.partner_id})))} if any(l.partner_id for l in lines) else {}
        out["lines"] = [{"id": l.id, "seq": l.seq, "kind": l.kind, "kind_name": KINDS[l.kind], "partner_id": l.partner_id,
                         "partner_code": partners[l.partner_id].code if l.partner_id in partners else None,
                         "partner_name": partners[l.partner_id].name if l.partner_id in partners else None, "content": l.content, "value": l.value,
                         "note": l.note, "version": l.version} for l in lines]
        out["signed_files"] = _signed(db, p)
    return out


def list_plans(db: Session, project_id: int) -> list[dict]:
    rows = db.scalars(select(ProfitPlan).where(ProfitPlan.project_id == project_id, ProfitPlan.deleted_at.is_(None)).order_by(ProfitPlan.root_id.desc(), ProfitPlan.revision.desc()))
    return [plan_out(db, p) for p in rows]


# ---------- hồ sơ ----------

def _process(db: Session, process_id: Any, package: str) -> int | None:
    if process_id in (None, ""):
        ids = list(db.scalars(select(ApprovalProcess.id).where(ApprovalProcess.doc_type == DOC, ApprovalProcess.package == package,
                                                               ApprovalProcess.active.is_(True), ApprovalProcess.deleted_at.is_(None))))
        return ids[0] if len(ids) == 1 else None
    q = db.get(ApprovalProcess, int(process_id))
    if q is None or q.deleted_at is not None or not q.active or q.doc_type != DOC or q.package != package:
        raise rule("process_bad", "Quy trình duyệt không dùng được cho kế hoạch doanh thu chi phí của gói thầu này.", "Chọn quy trình loại BCTC, đang dùng, đúng gói thầu.", 422,
                   {"process_id": "Chọn quy trình khác."})
    return q.id


def _date(raw: Any) -> date:
    if raw in (None, ""):
        return clock.now().astimezone().date()
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        raise rule("date_bad", "Ngày không hợp lệ.", "Chọn ngày trên lịch.", 422, {"plan_date": "Ngày không hợp lệ."}) from None


def _text(raw: Any, field: str, label: str, maximum: int, required: bool = False) -> str | None:
    v = (raw or "").strip() or None
    if required and not v:
        raise rule(f"{field}_bad", f"Cần nhập {label.lower()}.", f"Nhập {label.lower()}.", 422, {field: f"Nhập {label.lower()}."})
    if v and len(v) > maximum:
        raise rule(f"{field}_long", f"{label} dài quá {maximum} ký tự.", "Rút gọn nội dung.", 422, {field: f"Tối đa {maximum} ký tự."})
    return v


SNAP = ("plan_no", "revision", "plan_date", "package", "item", "process_id", "note")


def _snap(p: ProfitPlan) -> dict:
    return {c: getattr(p, c) for c in SNAP}


def create_plan(db: Session, actor: User, project: Project, data: dict, ip: str | None = None) -> ProfitPlan:
    _project_open(project)
    package = (data.get("package") or "").strip().upper()
    if not khkk._catalog_ok(db, "GOI_THAU", package):
        raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
    n = (db.scalar(select(func.count()).select_from(ProfitPlan).where(ProfitPlan.project_id == project.id, ProfitPlan.revision == 1)) or 0) + 1
    p = ProfitPlan(project_id=project.id, revision=1, plan_no=f"BCTC-{project.code}-{n:03d}", plan_date=_date(data.get("plan_date")), package=package,
                   item=_text(data.get("item"), "item", "Hạng mục", 200, required=True), process_id=_process(db, data.get("process_id"), package),
                   note=_text(data.get("note"), "note", "Ghi chú", 1000), created_by=actor.id, updated_by=actor.id)
    db.add(p)
    db.flush()
    p.root_id = p.id
    audit.record(db, action="bctc.create", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 after=_snap(p), summary=f"Tạo kế hoạch doanh thu chi phí {p.plan_no}", ip=ip)
    db.commit()
    return p


def update_plan(db: Session, actor: User, access: Access, project: Project, plan_id: int, data: dict, version: int | None, ip: str | None = None) -> ProfitPlan:
    p = get_plan(db, project.id, plan_id)
    _editable(db, p, actor, access, project)
    check_version(p, version)
    before = _snap(p)
    if "plan_date" in data:
        p.plan_date = _date(data["plan_date"])
    if "item" in data:
        p.item = _text(data["item"], "item", "Hạng mục", 200, required=True)
    if "note" in data:
        p.note = _text(data["note"], "note", "Ghi chú", 1000)
    if "package" in data and (data["package"] or "").strip().upper() != p.package:
        package = (data["package"] or "").strip().upper()
        if not khkk._catalog_ok(db, "GOI_THAU", package):
            raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
        p.package = package
        p.process_id = _process(db, data.get("process_id"), package)
    elif "process_id" in data:
        p.process_id = _process(db, data["process_id"], p.package)
    p.updated_by = actor.id
    audit.record(db, action="bctc.update", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 before=before, after=_snap(p), summary=f"Sửa kế hoạch doanh thu chi phí {p.plan_no}", ip=ip)
    db.commit()
    return p


def remove_plan(db: Session, actor: User, access: Access, project: Project, plan_id: int, reason: str | None, ip: str | None = None) -> None:
    p = get_plan(db, project.id, plan_id)
    if status_of(db, p) == "DA_DUYET":
        raise rule("bctc_approved", "Kế hoạch đã duyệt nên không xoá được.", "Muốn đổi thì tạo bản cập nhật.", 409)
    _editable(db, p, actor, access, project)
    trash.soft_delete(db, actor, "profit_plan", p.id, reason, ip)


def _restore_guard(db: Session, obj: ProfitPlan) -> None:
    if db.scalar(select(ProfitPlan.id).where(ProfitPlan.root_id == obj.root_id, ProfitPlan.revision == obj.revision, ProfitPlan.deleted_at.is_(None), ProfitPlan.id != obj.id)):
        raise rule("restore_revision_taken", "Số bản này đã được bản khác dùng.", "Không khôi phục được; tạo bản cập nhật mới.", 409)


# ---------- dòng ----------

def _line_fields(db: Session, data: dict, line: ProfitPlanLine | None, p: ProfitPlan) -> dict:
    out: dict = {}
    if line is None or "seq" in data:
        seq = (data.get("seq") or "").strip()
        if not formula.validate_seq(seq):
            raise rule("seq_bad", "STT không đúng định dạng.", "Chỉ dùng chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A).", 422, {"seq": "STT không đúng định dạng."})
        if db.scalar(select(ProfitPlanLine.id).where(ProfitPlanLine.plan_id == p.id, ProfitPlanLine.seq == seq, ProfitPlanLine.deleted_at.is_(None), ProfitPlanLine.id != (line.id if line else 0))):
            raise rule("seq_taken", f"STT {seq} đã có trong kế hoạch này.", "Dùng STT khác.", 409, {"seq": "STT này đã có."})
        out["seq"] = seq
    kind = (data.get("kind") or (line.kind if line else "")).strip().upper()
    if line is None or "kind" in data:
        if kind not in KINDS:
            raise rule("kind_bad", "Loại dòng phải là Doanh thu (DT) hoặc Chi phí (CP).", "Chọn loại dòng.", 422, {"kind": "Chọn Doanh thu hoặc Chi phí."})
        out["kind"] = kind
    if line is None or "partner_id" in data or "kind" in data:
        pid = data.get("partner_id", line.partner_id if line else None)
        if kind == "DT" or pid in (None, "", 0):
            out["partner_id"] = None
        else:
            partner = db.get(Partner, int(pid))
            keep = line is not None and line.partner_id == partner.id if partner else False
            if partner is None or partner.deleted_at is not None or (not partner.active and not keep):
                raise rule("partner_bad", "Đối tác không tồn tại hoặc đã ngừng dùng.", "Chọn đối tác trong danh mục đối tác đang dùng, hoặc để trống.", 422, {"partner_id": "Chọn đối tác."})
            out["partner_id"] = partner.id
    if line is None or "content" in data:
        out["content"] = _text(data.get("content"), "content", "Nội dung", 500, required=True)
    if line is None or "value" in data:
        out["value"] = money.parse_vnd(data.get("value") if data.get("value") not in (None, "") else 0, "value")
    if line is None or "note" in data:
        out["note"] = _text(data.get("note"), "note", "Ghi chú", 500)
    return out


def _get_line(db: Session, p: ProfitPlan, line_id: int) -> ProfitPlanLine:
    l = db.get(ProfitPlanLine, line_id)
    if l is None or l.deleted_at is not None or l.plan_id != p.id:
        raise not_found()
    return l


def add_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, data: dict, ip: str | None = None) -> ProfitPlanLine:
    p = get_plan(db, project.id, plan_id)
    _editable(db, p, actor, access, project)
    fields = _line_fields(db, data, None, p)
    l = ProfitPlanLine(plan_id=p.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(l)
    db.flush()
    audit.record(db, action="bctc.line_create", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 after=fields, summary=f"Thêm dòng {l.seq} vào {p.plan_no}", ip=ip)
    db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, line_id: int, data: dict, version: int | None, ip: str | None = None) -> ProfitPlanLine:
    p = get_plan(db, project.id, plan_id)
    _editable(db, p, actor, access, project)
    l = _get_line(db, p, line_id)
    check_version(l, version)
    fields = _line_fields(db, data, l, p)
    before = {k: getattr(l, k) for k in fields}
    for k, v in fields.items():
        setattr(l, k, v)
    l.updated_by = actor.id
    audit.record(db, action="bctc.line_update", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 before=before, after=fields, summary=f"Sửa dòng {l.seq} của {p.plan_no}", ip=ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, plan_id: int, line_id: int, ip: str | None = None) -> None:
    p = get_plan(db, project.id, plan_id)
    _editable(db, p, actor, access, project)
    l = _get_line(db, p, line_id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    audit.record(db, action="bctc.line_remove", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 before={"seq": l.seq, "content": l.content}, summary=f"Xoá dòng {l.seq} của {p.plan_no}", ip=ip)
    db.commit()


# ---------- nhập Excel ----------

def lines_spec(p: ProfitPlan) -> ImportSpec:
    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        existing = {l.seq for l in _lines(db, p.id)}
        partners = {x.code.casefold(): x for x in db.scalars(select(Partner).where(Partner.deleted_at.is_(None), Partner.active.is_(True)))}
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
            kind = raw["kind"].strip().upper()
            if kind not in KINDS:
                errors.append(RowError(number, "Loại", "Loại phải là DT (doanh thu) hoặc CP (chi phí)."))
                ok = False
            partner = None
            code = raw["partner"].strip()
            if code and kind == "CP":
                partner = partners.get(code.casefold())
                if partner is None:
                    errors.append(RowError(number, "Mã đối tác", f"Mã đối tác '{code}' không có trong danh mục đối tác đang dùng."))
                    ok = False
            content = raw["content"].strip()
            if not content or len(content) > 500:
                errors.append(RowError(number, "Nội dung", "Nội dung không được để trống và tối đa 500 ký tự."))
                ok = False
            value = None
            try:
                value = money.parse_vnd(raw["value"] or "0", "value")
            except AppError as e:
                errors.append(RowError(number, "Giá trị", next(iter(e.fields.values()), e.message)))
                ok = False
            note = raw["note"].strip() or None
            if note and len(note) > 500:
                errors.append(RowError(number, "Ghi chú", "Ghi chú tối đa 500 ký tự."))
                ok = False
            if ok:
                items.append({"seq": seq, "kind": kind, "partner_id": partner.id if partner else None, "content": content, "value": value, "note": note})
        return items, errors, []

    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        for it in items:
            db.add(ProfitPlanLine(plan_id=p.id, created_by=actor.id, updated_by=actor.id, **it))
        return len(items)

    return ImportSpec(kind="bctc_lines", columns=LINE_COLUMNS, validate=validate, write=write, label="dòng",
                      guide=["Mẫu nhập dòng kế hoạch doanh thu chi phí.", "Giữ nguyên dòng tiêu đề, không thêm, xoá hay đổi chỗ cột; không để dòng trống giữa các dòng dữ liệu.",
                             "STT: chữ và số, các cấp cách nhau bằng dấu chấm. Loại: DT (doanh thu) hoặc CP (chi phí).",
                             "Mã đối tác: chỉ cho dòng chi phí, để trống nếu không gắn đối tác; nếu có phải đúng mã đang dùng.",
                             "Giá trị: số nguyên đồng, không có phần lẻ. Dòng nhập thêm vào các dòng đang có."])


def import_guard(db: Session, actor: User, access: Access, project: Project, p: ProfitPlan):
    return lambda: _editable(db, p, actor, access, project)


# ---------- gửi duyệt, cập nhật ----------

def approvers(db: Session, project: Project, p: ProfitPlan) -> dict:
    if p.process_id is None:
        return {"process": None, "steps": []}
    detail = approval.process_detail(db, p.process_id)
    return {"process": {"id": detail["id"], "code": detail["code"], "name": detail["name"]},
            "steps": [{**s, "users": approval.eligible_users(db, project.id, s["role"])} for s in detail["steps"]]}


def submit(db: Session, actor: User, project: Project, plan_id: int, assignees: dict[int, int], ip: str | None = None) -> ProfitPlan:
    p = get_plan(db, project.id, plan_id)
    _project_open(project)
    if locked(status_of(db, p)):
        raise rule("bctc_locked", "Kế hoạch doanh thu chi phí đã gửi duyệt rồi.", "Chờ các cấp duyệt.", 409)
    if p.process_id is None:
        raise rule("bctc_no_process", "Chưa chọn quy trình duyệt.", "Sửa hồ sơ, chọn quy trình duyệt rồi gửi lại.", 422, {"process_id": "Chọn quy trình duyệt."})
    lines = _lines(db, p.id)
    if not lines:
        raise rule("bctc_no_lines", "Kế hoạch chưa có dòng nào.", "Nhập dòng doanh thu và chi phí (tay hoặc từ Excel) rồi gửi duyệt.", 422)
    if not any(l.kind == "DT" for l in lines):
        raise rule("bctc_no_revenue", "Kế hoạch chưa có dòng doanh thu.", "Thêm ít nhất một dòng doanh thu để tính lợi nhuận.", 422)
    approval.start(db, actor, doc_type=DOC, doc_id=p.id, doc_label=f"{p.plan_no} (bản {p.revision})", project_id=project.id, process_id=p.process_id, assignees=assignees, ip=ip)
    return p


def revise(db: Session, actor: User, project: Project, plan_id: int, ip: str | None = None) -> ProfitPlan:
    """Tạo bản cập nhật: chỉ khi bản mới nhất đã duyệt; sao chép toàn bộ dòng của bản trước."""
    p = get_plan(db, project.id, plan_id)
    _project_open(project)
    if p.revision != _latest_revision(db, p):
        raise rule("bctc_not_latest", "Đây không phải bản mới nhất của kế hoạch.", "Mở bản mới nhất để cập nhật tiếp.", 409)
    if status_of(db, p) != "DA_DUYET":
        raise rule("bctc_not_approved", "Chỉ cập nhật được khi bản trước đã duyệt xong.", "Chờ duyệt xong bản hiện tại.", 409)
    new = ProfitPlan(project_id=project.id, root_id=p.root_id, revision=p.revision + 1, plan_no=p.plan_no, plan_date=clock.now().astimezone().date(), package=p.package,
                     item=p.item, process_id=p.process_id, created_by=actor.id, updated_by=actor.id)
    db.add(new)
    db.flush()
    for l in _lines(db, p.id):
        db.add(ProfitPlanLine(plan_id=new.id, seq=l.seq, kind=l.kind, partner_id=l.partner_id, content=l.content, value=l.value, note=l.note, created_by=actor.id, updated_by=actor.id))
    audit.record(db, action="bctc.revise", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=new.id, project_id=project.id,
                 after={"from_revision": p.revision, "revision": new.revision}, summary=f"Tạo bản cập nhật {new.revision} của {new.plan_no}", ip=ip)
    db.commit()
    return new


# ---------- bản đã ký (phòng CCM) ----------

def add_signed(db: Session, actor: User, project: Project, plan_id: int, filename: str | None, data: bytes, files_dir: str, ip: str | None = None) -> Attachment:
    p = get_plan(db, project.id, plan_id)
    if status_of(db, p) != "DA_DUYET":
        raise rule("bctc_not_approved", "Chỉ đính kèm bản đã ký khi kế hoạch đã duyệt xong.", "Chờ duyệt xong.", 409)
    name, ctype = files.validate_upload(filename, data)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type=OWNER, owner_id=p.id, kind="DA_KY", original_name=name, stored_name=stored, size=len(data), sha256=digest,
                   content_type=ctype, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    audit.record(db, action="bctc.signed_add", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=p.id, project_id=project.id,
                 after={"name": name, "size": len(data), "sha256": digest}, summary=f"Đính kèm bản đã ký {name} cho {p.plan_no}", ip=ip)
    db.commit()
    return a


def _signed_att(db: Session, project: Project, plan_id: int, att_id: int) -> Attachment:
    p = get_plan(db, project.id, plan_id)
    a = db.get(Attachment, att_id)
    if a is None or a.deleted_at is not None or a.owner_type != OWNER or a.owner_id != p.id:
        raise not_found()
    return a


def signed_for_download(db: Session, project: Project, plan_id: int, att_id: int) -> Attachment:
    return _signed_att(db, project, plan_id, att_id)


def remove_signed(db: Session, actor: User, project: Project, plan_id: int, att_id: int, ip: str | None = None) -> None:
    a = _signed_att(db, project, plan_id, att_id)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    audit.record(db, action="bctc.signed_remove", user_id=actor.id, email=actor.email, object_type="profit_plan", object_id=a.owner_id, project_id=project.id,
                 before={"name": a.original_name}, summary=f"Gỡ bản đã ký {a.original_name}", ip=ip)
    db.commit()


# ---------- bản có hiệu lực, nối với B1 và thanh toán ----------

def effective_plans(db: Session, project_id: int) -> list[ProfitPlan]:
    """Bản đã duyệt **mới nhất** của mỗi chuỗi kế hoạch."""
    plans = list(db.scalars(select(ProfitPlan).where(ProfitPlan.project_id == project_id, ProfitPlan.deleted_at.is_(None)).order_by(ProfitPlan.root_id, ProfitPlan.revision)))
    eff: dict[int, ProfitPlan] = {}
    for p in plans:
        if status_of(db, p) == "DA_DUYET":
            eff[p.root_id] = p
    return list(eff.values())


def approved_partner_budget(db: Session, project_id: int) -> dict[int, int]:
    """Dự trù chi phí theo đối tác từ BCTC có hiệu lực (dùng khi kế hoạch ký kết không có đối tác đó)."""
    out: dict[int, int] = {}
    for p in effective_plans(db, project_id):
        for l in _lines(db, p.id):
            if l.kind == "CP" and l.partner_id:
                out[l.partner_id] = out.get(l.partner_id, 0) + l.value
    return out


def summary(db: Session, project: Project) -> dict:
    """BCTC có hiệu lực của dự án cạnh giá trị hợp đồng và Rev hiệu lực (B1) để đối chiếu; chỉ thông tin."""
    plans = effective_plans(db, project.id)
    rows = []
    for p in plans:
        t = totals(_lines(db, p.id))
        rows.append({"id": p.id, "number": p.plan_no, "revision": p.revision, "package": p.package, "package_name": khkk._catalog_name(db, "GOI_THAU", p.package), "item": p.item, **t})
    revenue, cost = sum(r["revenue"] for r in rows), sum(r["cost"] for r in rows)
    rev = b1.effective_rev(db, project.id)
    rev_total = b1.total_of(b1.lines_of(db, rev.id)) if rev else None
    contract_value = b1.effective_contract_value(db, project) if rev else None
    totals_all = totals([])
    margin = None
    if revenue:
        profit = revenue - cost
        num = profit * 10000
        margin = (num * 2 + revenue) // (2 * revenue) if num >= 0 else -((-num * 2 + revenue) // (2 * revenue))
    totals_all.update({"revenue": revenue, "cost": cost, "profit": revenue - cost, "margin_bp": margin})
    return {"plans": rows, "total": totals_all,
            "rev": {"number": rev.number, "total": rev_total, "contract_value": contract_value,
                    "profit": (contract_value - rev_total) if contract_value is not None else None,
                    "cost_diff": cost - rev_total, "revenue_diff": (revenue - contract_value) if contract_value is not None else None} if rev else None}


# ---------- xuất Excel ----------

def export_xlsx(db: Session, actor: User, p: ProfitPlan) -> bytes:
    info = plan_out(db, p, detail=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "BCTC"
    ws.append([f"KẾ HOẠCH DOANH THU CHI PHÍ {info['number']} (bản {info['revision']})"])
    ws["A1"].font = Font(bold=True, size=13)
    margin = f"{info['margin_bp'] / 100:.2f}%" if info["margin_bp"] is not None else ""
    for label, value in (("Ngày", info["date"].strftime("%d/%m/%Y")), ("Gói thầu", info["package_name"] or info["package"]), ("Hạng mục", info["item"]),
                         ("Quy trình duyệt", info["process"]["name"] if info["process"] else ""), ("Trạng thái", info["status_name"]),
                         ("Doanh thu", info["revenue"]), ("Chi phí", info["cost"]), ("Lợi nhuận", info["profit"]), ("Tỉ suất lợi nhuận", margin)):
        ws.append([label, value])
    ws.append([])
    ws.append(["STT", "Loại", "Mã đối tác", "Đối tác", "Nội dung", "Giá trị", "Ghi chú"])
    for c in ws[ws.max_row]:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFF2B3")
    for l in info["lines"]:
        ws.append([l["seq"], l["kind_name"], l["partner_code"] or "", l["partner_name"] or "", l["content"], l["value"], l["note"] or ""])
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row):
        for c in row:
            if isinstance(c.value, int):
                c.number_format = "#,##0"
    ws.append([])
    ws.append([f"Xuất bởi {actor.full_name}, lúc {clock.now().astimezone().strftime('%d/%m/%Y %H:%M')}"])
    for letter, width in zip("ABCDEFG", (14, 14, 14, 30, 44, 20, 28)):
        ws.column_dimensions[letter].width = width
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def register() -> None:
    trash.register(trash.TrashType(name="profit_plan", label="Kế hoạch doanh thu chi phí", model=ProfitPlan, describe=lambda o: f"{o.plan_no} (bản {o.revision})",
                                   project_column=ProfitPlan.project_id, restore_action="khkk.edit", restore_guard=_restore_guard))


register()
