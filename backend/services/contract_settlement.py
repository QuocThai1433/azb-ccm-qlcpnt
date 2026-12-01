"""Quyết toán hợp đồng thầu phụ (spec 018; sổ tay mục 9, 36 trường).

- Mỗi hợp đồng đã duyệt có tối đa một hồ sơ quyết toán, lập khi **mọi đợt thanh toán đã duyệt xong** (và có ít nhất một đợt).
- Bill quyết toán tải từ **đợt thanh toán cuối**; dòng tải bị khoá, chỉ sửa khối lượng quyết toán; không có chức năng xoá dòng.
- Mọi tổng không lưu, tính khi đọc (TC-G6). Trạng thái suy từ lần duyệt của spec 013 (loại hồ sơ `QT`).
"""
import calendar
from datetime import date
from types import SimpleNamespace
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED
from ..errors import AppError
from ..models import (ApprovalInstance, ApprovalProcess, Attachment, ContractSettlement, ContractSettlementLine, Partner, Payment, Project,
                      Subcontract, User)
from ..permissions import Access
from . import approval, audit, files, formula, khkk, trash
from . import payment as pay
from . import subcontract as sc
from .common import check_version, not_found, rule

DOC = "QT"
OWNER = "contract_settlement"
STATUS_NAMES = khkk.STATUS_NAMES
locked = khkk.locked


def status_of(db: Session, q: ContractSettlement) -> str:
    s = approval.status_of(db, DOC, q.id)
    return {None: "NHAP", "TRA_VE": "TRA_VE", "DANG_DUYET": "CHO_DUYET", "DA_DUYET": "DA_DUYET"}[s]


def get_qt(db: Session, project_id: int, qt_id: int) -> ContractSettlement:
    q = db.get(ContractSettlement, qt_id)
    if q is None or q.deleted_at is not None or q.project_id != project_id:
        raise not_found()
    return q


def _project_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không còn lập hoặc sửa quyết toán.", "Chỉ xem được.", 409)


def _editable(db: Session, q: ContractSettlement, actor: User, access: Access, project: Project) -> None:
    _project_open(project)
    if locked(status_of(db, q)):
        raise rule("settlement_locked", "Quyết toán đã gửi duyệt nên đang khoá.", "Chờ duyệt xong; bị trả về thì sửa được.", 409)
    if q.created_by != actor.id and not access.is_admin:
        raise rule("settlement_not_owner", "Bạn chỉ sửa được hồ sơ do chính mình lập.", "Nhờ người lập hồ sơ sửa, hoặc lập hồ sơ mới.", 403)


# ---------- dòng và tính toán ----------

def _lines(db: Session, qt_id: int) -> list[ContractSettlementLine]:
    rows = list(db.scalars(select(ContractSettlementLine).where(ContractSettlementLine.settlement_id == qt_id, ContractSettlementLine.deleted_at.is_(None))))
    return sorted(rows, key=lambda r: formula.seq_key(r.seq) if formula.validate_seq(r.seq) else ((9, 0, r.seq),))


def _check_bill(db: Session, qt_id: int) -> None:
    db.flush()
    try:
        pay._bill(_lines(db, qt_id))
    except formula.FormulaError as e:
        db.rollback()
        raise rule("formula_bad", str(e), "Sửa công thức hoặc thêm dòng được tham chiếu.", 422, {"formula": str(e)}) from None


def add_months(d: date, months: int) -> date:
    """Cộng tháng, về ngày cuối tháng nếu tháng đích ngắn hơn."""
    idx = d.month - 1 + months
    y, m = d.year + idx // 12, idx % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _guarantee_bp(db: Session, contract: Subcontract) -> int:
    """% bảo lãnh của hợp đồng: phương thức thanh toán có đánh dấu bảo lãnh; không có thì dùng % bảo hành."""
    for t in sc._terms(db, contract.id):
        if t.guarantee and t.percent_bp:
            return t.percent_bp
    return contract.warranty_bp or 0


def values(db: Session, q: ContractSettlement) -> dict:
    """Các giá trị tự tính, đánh số theo sổ tay mục 9 (spec 018 mục 3)."""
    contract = db.get(Subcontract, q.contract_id)
    b = pay._bill(_lines(db, q.id))
    cvals = sc.values(db, contract)
    eff = sc.effective_value(db, contract.id)
    rate = cvals["tax_rate_bp"]
    done_ex = b["done_ex"]                                                          # 24
    vat = sc._round_div(done_ex * rate, 10000)
    settled_incl = done_ex + vat                                                    # 28 (và 22)
    paid_before = pay.last_approved_total(db, contract.id)                          # 23
    retention = 0 if q.guarantee else sc._round_div(settled_incl * (contract.warranty_bp or 0), 10000)   # 25
    guarantee_value = sc._round_div(settled_incl * _guarantee_bp(db, contract), 10000) if q.guarantee else 0   # 29
    months = contract.warranty_months
    return {"contract_ex": cvals["value_ex"], "appendix_ex": eff["adjustments"], "change_ex": done_ex - (cvals["value_ex"] + eff["adjustments"]),
            "settled_ex": done_ex, "tax_rate_bp": rate, "vat": vat, "settled_incl": settled_incl, "paid_before": paid_before,
            "retention_bp": 0 if q.guarantee else (contract.warranty_bp or 0), "retention": retention, "guarantee_value": guarantee_value,
            "warranty_months": months, "warranty_end": add_months(q.warranty_start, months) if q.warranty_start and months else None,
            "pay_now": settled_incl - paid_before - retention, "contract_total": b["contract_total"]}


def money_text(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ---------- kiểm dữ liệu vào ----------

def _process(db: Session, process_id: Any, package: str) -> int | None:
    if process_id in (None, ""):
        ids = list(db.scalars(select(ApprovalProcess.id).where(ApprovalProcess.doc_type == DOC, ApprovalProcess.package == package,
                                                               ApprovalProcess.active.is_(True), ApprovalProcess.deleted_at.is_(None))))
        return ids[0] if len(ids) == 1 else None
    r = db.get(ApprovalProcess, int(process_id))
    if r is None or r.deleted_at is not None or not r.active or r.doc_type != DOC or r.package != package:
        raise rule("process_bad", "Quy trình duyệt không dùng được cho quyết toán của gói thầu này.", "Chọn quy trình loại quyết toán, đang dùng, đúng gói thầu.", 422,
                   {"process_id": "Chọn quy trình khác."})
    return r.id


def _next_number(db: Session, project: Project) -> str:
    n = (db.scalar(select(func.count()).select_from(ContractSettlement).where(ContractSettlement.project_id == project.id)) or 0) + 1
    return f"QT-{project.code}-{n:03d}"


SNAP = ("number", "doc_date", "package", "contract_id", "signer_name", "signer_title", "auth_no", "auth_date", "guarantee", "warranty_start", "process_id", "note")


def _snap(q: ContractSettlement) -> dict:
    return {c: getattr(q, c) for c in SNAP}


def options(db: Session, project: Project) -> dict:
    """Hợp đồng đã duyệt, kèm lý do chưa lập được (nếu có)."""
    out = []
    for c in db.scalars(select(Subcontract).where(Subcontract.project_id == project.id, Subcontract.kind == "HD", Subcontract.deleted_at.is_(None)).order_by(Subcontract.id)):
        if sc.status_of(db, c) != "DA_DUYET":
            continue
        partner = db.get(Partner, c.partner_id)
        out.append({"id": c.id, "number": c.number, "content": c.content, "package": c.package, "partner": {"id": partner.id, "code": partner.code, "name": partner.name},
                    "blocked": _create_blocker(db, c)})
    return {"contracts": out}


def _create_blocker(db: Session, contract: Subcontract) -> str | None:
    if db.scalar(select(ContractSettlement.id).where(ContractSettlement.contract_id == contract.id, ContractSettlement.deleted_at.is_(None))):
        return "Hợp đồng đã có hồ sơ quyết toán."
    pays = list(db.scalars(select(Payment).where(Payment.contract_id == contract.id, Payment.deleted_at.is_(None)).order_by(Payment.request_no, Payment.id)))
    if not pays:
        return "Hợp đồng chưa có đợt thanh toán nào."
    pend = [p for p in pays if pay.status_of(db, p) != "DA_DUYET"]
    if pend:
        return f"Thanh toán {pend[0].number} chưa duyệt xong."
    return None


# ---------- hồ sơ ----------

def create(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> ContractSettlement:
    _project_open(project)
    contract = sc.get_sc(db, project.id, int(data.get("contract_id") or 0), "HD") if data.get("contract_id") else None
    if contract is None:
        raise rule("contract_bad", "Cần chọn hợp đồng để quyết toán.", "Chọn một hợp đồng đã duyệt.", 422, {"contract_id": "Chọn hợp đồng."})
    if sc.status_of(db, contract) != "DA_DUYET":
        raise rule("contract_not_approved", "Chỉ lập quyết toán khi hợp đồng đã duyệt xong.", "Chờ hợp đồng duyệt xong.", 409, {"contract_id": "Hợp đồng chưa duyệt."})
    why = _create_blocker(db, contract)
    if why:
        raise rule("settlement_blocked", f"Chưa lập quyết toán được: {why}", "Duyệt xong mọi đợt thanh toán của hợp đồng trước.", 409, {"contract_id": why})
    q = ContractSettlement(project_id=project.id, contract_id=contract.id, number=_next_number(db, project), doc_date=sc._date(data.get("doc_date"), "doc_date", required=True),
                           package=contract.package, signer_name=sc._text(data.get("signer_name"), "signer_name", "Đại diện ký", 200) or contract.signer_name,
                           signer_title=contract.signer_title, auth_no=contract.auth_no, auth_date=contract.auth_date,
                           guarantee=bool(data.get("guarantee")), warranty_start=sc._date(data.get("warranty_start"), "warranty_start"),
                           process_id=_process(db, data.get("process_id"), contract.package), note=sc._text(data.get("note"), "note", "Ghi chú", 1000),
                           created_by=actor.id, updated_by=actor.id)
    if data.get("signer_title"):
        q.signer_title = sc._one_code(db, data["signer_title"], "CHUC_VU", "Chức vụ", "signer_title") or q.signer_title
    if data.get("auth_no"):
        q.auth_no = sc._text(data["auth_no"], "auth_no", "Ủy quyền số", 100)
    if data.get("auth_date"):
        q.auth_date = sc._date(data["auth_date"], "auth_date")
    db.add(q)
    db.flush()
    audit.record(db, action="settlement.create", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 after=_snap(q), summary=f"Tạo quyết toán hợp đồng {q.number}", ip=ip)
    db.commit()
    return q


def update(db: Session, actor: User, access: Access, project: Project, qt_id: int, data: dict, version: int | None, ip: str | None = None) -> ContractSettlement:
    q = get_qt(db, project.id, qt_id)
    _editable(db, q, actor, access, project)
    check_version(q, version)
    before = _snap(q)
    if "doc_date" in data:
        q.doc_date = sc._date(data["doc_date"], "doc_date", required=True)
    for k, label, n in (("signer_name", "Đại diện ký", 200), ("auth_no", "Ủy quyền số", 100), ("note", "Ghi chú", 1000)):
        if k in data:
            setattr(q, k, sc._text(data[k], k, label, n))
    if "signer_title" in data:
        q.signer_title = sc._one_code(db, data["signer_title"], "CHUC_VU", "Chức vụ", "signer_title")
    if "auth_date" in data:
        q.auth_date = sc._date(data["auth_date"], "auth_date")
    if "warranty_start" in data:
        q.warranty_start = sc._date(data["warranty_start"], "warranty_start")
    if "guarantee" in data:
        q.guarantee = bool(data["guarantee"])
    if "process_id" in data:
        q.process_id = _process(db, data["process_id"], q.package)
    q.updated_by = actor.id
    audit.record(db, action="settlement.update", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 before=before, after=_snap(q), summary=f"Sửa quyết toán {q.number}", ip=ip)
    db.commit()
    return q


def remove(db: Session, actor: User, access: Access, project: Project, qt_id: int, reason: str | None, ip: str | None = None) -> None:
    q = get_qt(db, project.id, qt_id)
    if status_of(db, q) == "DA_DUYET":
        raise rule("settlement_approved", "Quyết toán đã duyệt nên không xoá được.", "Chỉ xem được.", 409)
    _editable(db, q, actor, access, project)
    trash.soft_delete(db, actor, "contract_settlement", q.id, reason, ip)


def _restore_guard(db: Session, obj: ContractSettlement) -> None:
    if db.scalar(select(ContractSettlement.id).where(ContractSettlement.contract_id == obj.contract_id, ContractSettlement.deleted_at.is_(None), ContractSettlement.id != obj.id)):
        raise rule("restore_contract_taken", "Hợp đồng này đã có hồ sơ quyết toán khác.", "Không khôi phục được.", 409)


# ---------- dòng ----------

def _get_line(db: Session, q: ContractSettlement, line_id: int) -> ContractSettlementLine:
    l = db.get(ContractSettlementLine, line_id)
    if l is None or l.deleted_at is not None or l.settlement_id != q.id:
        raise not_found()
    return l


def _line_fields(db: Session, data: dict, line: ContractSettlementLine | None, q: ContractSettlement) -> dict:
    out: dict = {}
    if line is not None and line.locked:
        if [k for k in data if k not in ("wqty", "note")]:
            raise rule("line_locked", "Dòng này lấy từ đợt thanh toán cuối nên chỉ sửa được khối lượng quyết toán.",
                       "Muốn thêm hạng mục mới thì thêm dòng mới; muốn giảm thì thêm dòng giá trị âm.", 409)
    if line is None or "seq" in data:
        seq = (data.get("seq") or "").strip()
        if not formula.validate_seq(seq):
            raise rule("seq_bad", "STT không đúng định dạng.", "Chỉ dùng chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A).", 422, {"seq": "STT không đúng định dạng."})
        if db.scalar(select(ContractSettlementLine.id).where(ContractSettlementLine.settlement_id == q.id, ContractSettlementLine.seq == seq,
                                                              ContractSettlementLine.deleted_at.is_(None), ContractSettlementLine.id != (line.id if line else 0))):
            raise rule("seq_taken", f"STT {seq} đã có trong hồ sơ.", "Dùng STT khác.", 409, {"seq": "STT này đã có."})
        out["seq"] = seq
    if line is None or "item" in data:
        out["item"] = sc._text(data.get("item"), "item", "Hạng mục", 500, required=True)
    if "note" in data or line is None:
        out["note"] = sc._text(data.get("note"), "note", "Ghi chú", 500)
    if line is None or "unit" in data:
        out["unit"] = sc._text(data.get("unit"), "unit", "Đơn vị", 30)
    if line is None or "cqty" in data:
        out["contract_qty_milli"] = money.parse_milli(data.get("cqty") if data.get("cqty") not in (None, "") else 0, "cqty")
    if line is None or "price" in data:
        out["unit_price"] = money.parse_vnd(data.get("price") if data.get("price") not in (None, "") else 0, "price")
    if line is None or "wqty" in data:
        out["work_qty_milli"] = money.parse_milli(data.get("wqty") if data.get("wqty") not in (None, "") else 0, "wqty", allow_negative=True)
    if line is None or "formula" in data:
        f = (data.get("formula") or "").strip() or None
        if f:
            try:
                formula.parse(f)
            except formula.FormulaError as e:
                raise rule("formula_bad", str(e), "Công thức bắt đầu bằng =, chỉ tiêu trong ngoặc vuông, ví dụ =[1]*0.07.", 422, {"formula": str(e)}) from None
        out["formula"] = f
    return out


def add_line(db: Session, actor: User, access: Access, project: Project, qt_id: int, data: dict, ip: str | None = None) -> ContractSettlementLine:
    q = get_qt(db, project.id, qt_id)
    _editable(db, q, actor, access, project)
    fields = _line_fields(db, data, None, q)
    l = ContractSettlementLine(settlement_id=q.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(l)
    _check_bill(db, q.id)
    audit.record(db, action="settlement.line_create", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 after=fields, summary=f"Thêm dòng {fields['seq']} vào {q.number}", ip=ip)
    db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, qt_id: int, line_id: int, data: dict, version: int | None,
                ip: str | None = None) -> ContractSettlementLine:
    q = get_qt(db, project.id, qt_id)
    _editable(db, q, actor, access, project)
    l = _get_line(db, q, line_id)
    check_version(l, version)
    fields = _line_fields(db, data, l, q)
    before = {k: getattr(l, k) for k in fields}
    for k, v in fields.items():
        setattr(l, k, v)
    l.updated_by = actor.id
    _check_bill(db, q.id)
    audit.record(db, action="settlement.line_update", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 before=before, after=fields, summary=f"Sửa dòng {l.seq} của {q.number}", ip=ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, qt_id: int, line_id: int, ip: str | None = None) -> None:
    q = get_qt(db, project.id, qt_id)
    _editable(db, q, actor, access, project)
    raise rule("bill_no_delete", "Các dòng trong bảng khối lượng quyết toán không được xoá.", "Muốn giảm thì thêm một dòng có khối lượng quyết toán âm tương ứng.", 409)


def load_bill(db: Session, actor: User, access: Access, project: Project, qt_id: int, ip: str | None = None) -> ContractSettlement:
    """Sổ tay mục 9: bảng khối lượng quyết toán tải từ **đợt thanh toán cuối** của hợp đồng."""
    q = get_qt(db, project.id, qt_id)
    _editable(db, q, actor, access, project)
    if _lines(db, q.id):
        raise rule("bill_not_empty", "Bảng khối lượng đã có dòng nên không tải lại được.", "Sửa các dòng hiện có, hoặc thêm dòng mới.", 409)
    last = list(db.scalars(select(Payment).where(Payment.contract_id == q.contract_id, Payment.deleted_at.is_(None)).order_by(Payment.request_no.desc(), Payment.id.desc()).limit(1)))
    src = pay._lines(db, last[0].id) if last else []
    if not src:
        raise rule("load_empty", "Đợt thanh toán cuối chưa có dòng nào để tải.", "Thêm dòng bằng tay.", 409)
    for l in src:
        db.add(ContractSettlementLine(settlement_id=q.id, seq=l.seq, item=l.item, unit=l.unit, contract_qty_milli=l.contract_qty_milli, unit_price=l.unit_price,
                                      work_qty_milli=l.work_qty_milli, formula=l.formula, locked=True, created_by=actor.id, updated_by=actor.id))
    _check_bill(db, q.id)
    audit.record(db, action="settlement.bill_load", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 after={"rows": len(src), "from": f"đợt {last[0].request_no}"}, summary=f"Tải {len(src)} dòng từ đợt thanh toán {last[0].request_no} cho {q.number}", ip=ip)
    db.commit()
    return q


# ---------- gửi duyệt, tài liệu ----------

def approvers(db: Session, project: Project, q: ContractSettlement) -> dict:
    if q.process_id is None:
        return {"process": None, "steps": []}
    detail = approval.process_detail(db, q.process_id)
    return {"process": {"id": detail["id"], "code": detail["code"], "name": detail["name"]},
            "steps": [{**s, "users": approval.eligible_users(db, project.id, s["role"])} for s in detail["steps"]]}


def submit_blockers(db: Session, q: ContractSettlement, v: dict | None = None) -> list[str]:
    v = v or values(db, q)
    contract = db.get(Subcontract, q.contract_id)
    miss = []
    if q.process_id is None:
        miss.append("Chưa chọn quy trình duyệt.")
    if not _lines(db, q.id):
        miss.append("Chưa lập bảng khối lượng quyết toán (tải từ đợt thanh toán cuối hoặc thêm dòng).")
    if q.warranty_start is None:
        miss.append("Chưa nhập ngày bắt đầu bảo hành (ngày nghiệm thu bàn giao).")
    if sc.status_of(db, contract) != "DA_DUYET":
        miss.append("Hợp đồng không còn ở trạng thái đã duyệt.")
    why = None
    pend = [p for p in db.scalars(select(Payment).where(Payment.contract_id == q.contract_id, Payment.deleted_at.is_(None))) if pay.status_of(db, p) != "DA_DUYET"]
    if pend:
        why = f"Thanh toán {pend[0].number} chưa duyệt xong."
        miss.append(why)
    if v["pay_now"] < 0:
        miss.append(f"Số tiền phải thanh toán đợt này đang âm ({money_text(v['pay_now'])}): đã thanh toán nhiều hơn giá trị quyết toán.")
    return miss


def submit(db: Session, actor: User, project: Project, qt_id: int, assignees: dict[int, int], ip: str | None = None) -> ContractSettlement:
    q = get_qt(db, project.id, qt_id)
    _project_open(project)
    if locked(status_of(db, q)):
        raise rule("settlement_locked", "Quyết toán đã gửi duyệt rồi.", "Chờ các cấp duyệt.", 409)
    miss = submit_blockers(db, q)
    if miss:
        raise rule("settlement_incomplete", "Chưa gửi duyệt được: " + " ".join(miss), "Bổ sung hoặc sửa các mục trên rồi gửi lại.", 422, extra={"missing": miss})
    approval.start(db, actor, doc_type=DOC, doc_id=q.id, doc_label=q.number, project_id=project.id, process_id=q.process_id, assignees=assignees, ip=ip)
    return q


def add_doc(db: Session, actor: User, access: Access, project: Project, qt_id: int, kind: str, filename: str | None, data: bytes, files_dir: str,
            ip: str | None = None) -> Attachment:
    q = get_qt(db, project.id, qt_id)
    if kind == "DA_KY":
        if status_of(db, q) != "DA_DUYET":
            raise rule("settlement_not_approved", "Chỉ đính kèm bản đã ký khi quyết toán đã duyệt xong.", "Chờ duyệt xong.", 409)
        _project_open(project)
    else:
        kind = "TAI_LIEU"
        _editable(db, q, actor, access, project)
    name, ctype = files.validate_upload(filename, data)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type=OWNER, owner_id=q.id, kind=kind, original_name=name, stored_name=stored, size=len(data), sha256=digest,
                   content_type=ctype, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    audit.record(db, action="settlement.doc_add", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 after={"name": name, "kind": kind, "size": len(data), "sha256": digest}, summary=f"Đính kèm {name} cho {q.number}", ip=ip)
    db.commit()
    return a


def _doc(db: Session, project: Project, qt_id: int, att_id: int) -> tuple[ContractSettlement, Attachment]:
    q = get_qt(db, project.id, qt_id)
    a = db.get(Attachment, att_id)
    if a is None or a.deleted_at is not None or a.owner_type != OWNER or a.owner_id != q.id:
        raise not_found()
    return q, a


def doc_for_download(db: Session, project: Project, qt_id: int, att_id: int) -> Attachment:
    return _doc(db, project, qt_id, att_id)[1]


def remove_doc(db: Session, actor: User, access: Access, project: Project, qt_id: int, att_id: int, ip: str | None = None) -> None:
    q, a = _doc(db, project, qt_id, att_id)
    if a.kind == "TAI_LIEU":
        _editable(db, q, actor, access, project)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    audit.record(db, action="settlement.doc_remove", user_id=actor.id, email=actor.email, object_type="contract_settlement", object_id=q.id, project_id=project.id,
                 before={"name": a.original_name, "kind": a.kind}, summary=f"Gỡ tệp {a.original_name} của {q.number}", ip=ip)
    db.commit()


# ---------- đọc ----------

def qt_out(db: Session, q: ContractSettlement, *, detail: bool = False) -> dict:
    status = status_of(db, q)
    v = values(db, q)
    contract = db.get(Subcontract, q.contract_id)
    partner = db.get(Partner, contract.partner_id) if contract.partner_id else None
    creator = db.get(User, q.created_by) if q.created_by else None
    process = db.get(ApprovalProcess, q.process_id) if q.process_id else None
    appr = db.scalar(select(ApprovalInstance.id).where(ApprovalInstance.doc_type == DOC, ApprovalInstance.doc_id == q.id).order_by(ApprovalInstance.id.desc()).limit(1))
    out = {
        "id": q.id, "project_id": q.project_id, "number": q.number, "date": q.doc_date, "package": q.package, "package_name": khkk._catalog_name(db, "GOI_THAU", q.package),
        "contract": {"id": contract.id, "number": contract.number, "content": contract.content, "contract_type": contract.contract_type,
                     "contract_type_name": khkk._catalog_name(db, "LOAI_HD", contract.contract_type), "currency": contract.currency,
                     "fields_names": [khkk._catalog_name(db, "LINH_VUC", c) or c for c in (contract.fields_csv.split(",") if contract.fields_csv else [])],
                     "works_names": [khkk._catalog_name(db, "CONG_VIEC", c) or c for c in (contract.works_csv.split(",") if contract.works_csv else [])]},
        "partner": {"id": partner.id, "code": partner.code, "name": partner.name, "address": partner.address} if partner else None,
        "signer_name": q.signer_name, "signer_title": q.signer_title, "signer_title_name": khkk._catalog_name(db, "CHUC_VU", q.signer_title) if q.signer_title else None,
        "auth_no": q.auth_no, "auth_date": q.auth_date, "guarantee": q.guarantee, "warranty_start": q.warranty_start, "note": q.note,
        "process": {"id": process.id, "code": process.code, "name": process.name} if process else None, "values": v,
        "status": status, "status_name": STATUS_NAMES[status], "submitted": locked(status), "created_by": q.created_by,
        "created_by_name": creator.full_name if creator else None, "version": q.version, "approval_id": appr,
    }
    if detail:
        lines = _lines(db, q.id)
        b = pay._bill(lines)
        out["lines"] = [{"id": l.id, "seq": l.seq, "item": l.item, "unit": l.unit, "contract_qty": money.milli_to_str(l.contract_qty_milli), "unit_price": l.unit_price,
                         "work_qty": money.milli_to_str(l.work_qty_milli), "formula": l.formula, "amount": b["amounts"][l.seq], "is_group": l.seq in b["children"],
                         "locked": l.locked, "note": l.note, "version": l.version} for l in lines]
        out["docs"] = [{"id": a.id, "name": a.original_name, "kind": a.kind, "size": a.size, "at": a.created_at}
                       for a in db.scalars(select(Attachment).where(Attachment.owner_type == OWNER, Attachment.owner_id == q.id, Attachment.deleted_at.is_(None)).order_by(Attachment.id))]
        out["blockers"] = submit_blockers(db, q, v) if not locked(status) else []
        out["can_load"] = not lines
    return out


def list_items(db: Session, project_id: int) -> list[dict]:
    stmt = select(ContractSettlement).where(ContractSettlement.project_id == project_id, ContractSettlement.deleted_at.is_(None)).order_by(ContractSettlement.id.desc())
    return [qt_out(db, q) for q in db.scalars(stmt)]


def register() -> None:
    trash.register(trash.TrashType(
        name="contract_settlement", label="Quyết toán hợp đồng", model=ContractSettlement, describe=lambda o: o.number,
        project_column=ContractSettlement.project_id, restore_action="payment.edit", restore_guard=_restore_guard))


register()
