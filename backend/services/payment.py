"""Thanh toán (spec 017; sổ tay mục 5–8): có hợp đồng / không hợp đồng (`NTP`), mua hàng tập trung (`MH`), chi phí BCH (`BCH`).

- Trạng thái suy từ lần duyệt của spec 013. Thành tiền và mọi tổng **không lưu**, tính khi đọc **theo chuỗi các đợt** của cùng một
  hợp đồng (hoặc đối tác, gói thầu, người giữ quỹ), nên đợt sau luôn lấy đúng "đến kỳ trước" của đợt trước.
- Bill (bảng khối lượng thanh toán) tái dùng `subcontract.amounts` cho cây STT và công thức. Bill **không có chức năng xoá dòng**.
- Quyền do route kiểm; quy tắc "chỉ sửa hồ sơ do mình lập" và khoá nằm ở đây.
"""
from datetime import date
from types import SimpleNamespace
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED
from ..errors import AppError
from ..models import (ApprovalInstance, ApprovalProcess, Attachment, Partner, Payment, PaymentLine, Project, RoleAssignment,
                      Subcontract, User)
from ..permissions import Access
from . import approval, audit, files, formula, khkk, profit_plan, trash
from . import subcontract as sc
from .common import check_version, not_found, rule
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

DOC = "TT"
OWNER = "payment"
KIND_NAMES = {"NTP": "Thanh toán thầu phụ, nhà cung cấp, đội nhóm", "MH": "Thanh toán mua hàng tập trung", "BCH": "Thanh toán chi phí BCH"}
NO_CONTRACT_TYPE = "04"
STATUS_NAMES = khkk.STATUS_NAMES
status_of_doc = approval.status_of
BILL_COLUMNS = [("seq", "STT", True), ("item", "Hạng mục", True), ("unit", "Đơn vị", False), ("cqty", "Khối lượng hợp đồng", False),
                ("price", "Đơn giá", False), ("wqty", "Khối lượng thi công", False), ("formula", "Công thức", False)]
DETAIL_COLUMNS = [("seq", "STT", True), ("item", "Nội dung", True), ("amount", "Số tiền (gồm VAT)", True), ("note", "Ghi chú", False)]

# Hạn mức vượt giá trị hợp đồng (sổ tay 5.3): (mốc giá trị gồm VAT, % khi dưới mốc, % khi từ mốc trở lên), theo phần vạn.
TOLERANCE_GK = (500_000_000, 1000, 500)
TOLERANCE_OTHER = (1_000_000_000, 1000, 500)


def status_of(db: Session, p: Payment) -> str:
    s = approval.status_of(db, DOC, p.id)
    return {None: "NHAP", "TRA_VE": "TRA_VE", "DANG_DUYET": "CHO_DUYET", "DA_DUYET": "DA_DUYET"}[s]


locked = khkk.locked


def get_pay(db: Session, project_id: int, pay_id: int) -> Payment:
    p = db.get(Payment, pay_id)
    if p is None or p.deleted_at is not None or p.project_id != project_id:
        raise not_found()
    return p


def _project_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không còn lập hoặc sửa thanh toán.", "Chỉ xem được.", 409)


def _editable(db: Session, p: Payment, actor: User, access: Access, project: Project) -> None:
    _project_open(project)
    if locked(status_of(db, p)):
        raise rule("payment_locked", "Thanh toán đã gửi duyệt nên đang khoá.", "Chờ duyệt xong; bị trả về thì sửa được.", 409)
    if p.created_by != actor.id and not access.is_admin:
        raise rule("payment_not_owner", "Bạn chỉ sửa được hồ sơ do chính mình lập.", "Nhờ người lập hồ sơ sửa, hoặc lập hồ sơ mới.", 403)


# ---------- dòng và tính toán ----------

def _lines(db: Session, pay_id: int) -> list[PaymentLine]:
    rows = list(db.scalars(select(PaymentLine).where(PaymentLine.payment_id == pay_id, PaymentLine.deleted_at.is_(None))))
    return sorted(rows, key=lambda r: formula.seq_key(r.seq) if formula.validate_seq(r.seq) else ((9, 0, r.seq),))


def _adapt(lines: list, which: str) -> list:
    return [SimpleNamespace(seq=l.seq, qty_milli=getattr(l, which), unit_price=l.unit_price, formula=l.formula) for l in lines]


def _bill(lines: list) -> dict:
    work, children, top = sc.amounts(_adapt(lines, "work_qty_milli"))
    contract, _, ctop = sc.amounts(_adapt(lines, "contract_qty_milli"))
    return {"amounts": work, "children": children, "done_ex": sum(work[s] for s in top), "contract_total": sum(contract[s] for s in ctop)}


def _check_bill(db: Session, pay_id: int) -> None:
    db.flush()
    try:
        _bill(_lines(db, pay_id))
    except formula.FormulaError as e:
        db.rollback()
        raise rule("formula_bad", str(e), "Sửa công thức hoặc thêm dòng được tham chiếu.", 422, {"formula": str(e)}) from None


def _chain_stmt(project_id: int, kind: str, contract_id, partner_id, package, custodian):
    stmt = select(Payment).where(Payment.project_id == project_id, Payment.kind == kind, Payment.deleted_at.is_(None))
    if kind == "NTP":
        stmt = stmt.where(Payment.contract_id == contract_id) if contract_id else stmt.where(Payment.contract_id.is_(None), Payment.partner_id == partner_id)
    elif kind == "MH":
        stmt = stmt.where(Payment.package == package)
    else:
        stmt = stmt.where(Payment.custodian_user_id == custodian)
    return stmt


def chain(db: Session, p: Payment, upto: bool = True) -> list[Payment]:
    stmt = _chain_stmt(p.project_id, p.kind, p.contract_id, p.partner_id, p.package, p.custodian_user_id)
    if upto:
        stmt = stmt.where(Payment.request_no <= p.request_no)
    return list(db.scalars(stmt.order_by(Payment.request_no, Payment.id)))


def _tolerance_bp(contract_type: str | None, value: int) -> int:
    limit, below, above = TOLERANCE_GK if contract_type == "GK" else TOLERANCE_OTHER
    return below if value < limit else above


def _contract_terms(db: Session, contract: Subcontract) -> dict[str, int]:
    return {t.method: t.percent_bp for t in sc._terms(db, contract.id)}


def chain_values(db: Session, p: Payment) -> list[dict]:
    """Giá trị từng đợt trong chuỗi, từ đợt đầu đến đợt `p` (phần tử cuối là của `p`). Công thức ở spec 017 mục 3."""
    items = chain(db, p)
    out: list[dict] = []
    if p.kind == "NTP":
        contract = db.get(Subcontract, p.contract_id) if p.contract_id else None
        rate = sc._rate_bp(db, contract.tax_code) if contract else 0
        init_incl = sc.values(db, contract)["value_incl"] if contract else 0
        adj_pct = _contract_terms(db, contract).get("TAM_UNG", 0) if contract else 0
        prev_done = prev_total = cum_adv = cum_rec = 0
        for i, q in enumerate(items):
            b = _bill(_lines(db, q.id))
            vat = sc._round_div(b["done_ex"] * rate, 10000)
            done_incl = b["done_ex"] + vat
            delta = done_incl - prev_done
            adv = q.advance_value if q.advance_value is not None else (sc._round_div(adj_pct * init_incl, 10000) if i == 0 else 0)
            rec_default = max(0, min(cum_adv - cum_rec, sc._round_div(adj_pct * max(delta, 0), 10000)))
            rec = q.recoup_value if q.recoup_value is not None else rec_default
            cum_adv += adv
            cum_rec += rec
            total = done_incl + cum_adv - cum_rec
            out.append({"id": q.id, "request_no": q.request_no, "contract_total": b["contract_total"], "done_ex": b["done_ex"], "vat": vat, "done_incl": done_incl,
                        "advance": adv, "advance_auto": q.advance_value is None, "recoup": rec, "recoup_auto": q.recoup_value is None,
                        "total_to_date": total, "prev_total": prev_total, "request": total - prev_total, "bill": b})
            prev_done, prev_total = done_incl, total
    else:
        prev_total = 0
        for i, q in enumerate(items):
            this = sum(l.amount or 0 for l in _lines(db, q.id))
            if i == 0:
                prev_total = q.prev_total_manual or 0
            out.append({"id": q.id, "request_no": q.request_no, "this": this, "prev_total": prev_total, "total_to_date": prev_total + this, "request": this})
            prev_total += this
    return out


def values(db: Session, p: Payment) -> dict:
    cv = chain_values(db, p)
    v = dict(cv[-1])
    v.pop("bill", None)
    if p.kind == "NTP" and p.contract_id:
        contract = db.get(Subcontract, p.contract_id)
        cvals = sc.values(db, contract)
        eff = sc.effective_value(db, contract.id)
        v.update({"contract_incl": cvals["value_incl"], "adjust_incl": eff["value_incl"] - cvals["value_incl"], "adjusted_incl": eff["value_incl"],
                  "tax_rate_bp": cvals["tax_rate_bp"]})
    return v


def violations(db: Session, p: Payment, v: dict) -> list[str]:
    """Điều kiện chặn gửi duyệt về giá trị: dự trù KHKK, hạn mức hợp đồng, đề nghị âm."""
    out = []
    if p.kind == "NTP" and p.contract_id:
        contract = db.get(Subcontract, p.contract_id)
        budget = sum(l["payment_value"] for l in khkk.approved_lines(db, p.project_id) if l["partner_id"] == contract.partner_id)
        where = "kế hoạch ký kết"
        if budget == 0:     # không có trong kế hoạch ký kết thì lấy dự trù chi phí của kế hoạch doanh thu chi phí (BCTC, spec 015)
            budget, where = profit_plan.approved_partner_budget(db, p.project_id).get(contract.partner_id, 0), "kế hoạch doanh thu chi phí"
        if budget > 0 and v["done_incl"] > budget:
            out.append(f"Giá trị thực hiện {money_text(v['done_incl'])} vượt dự trù thanh toán trong {where} ({money_text(budget)}).")
        if not contract.by_actual:
            adjusted = v["adjusted_incl"]
            tol = _tolerance_bp(contract.contract_type, adjusted)
            limit = adjusted + sc._round_div(adjusted * tol, 10000)
            if v["done_incl"] > limit:
                out.append(f"Giá trị thực hiện {money_text(v['done_incl'])} vượt giá trị hợp đồng {money_text(adjusted)} quá hạn mức {tol / 100:g}% (tối đa {money_text(limit)}).")
    if v["request"] < 0:
        out.append("Giá trị đề nghị thanh toán đang âm.")
    return out


def money_text(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ---------- kiểm dữ liệu vào ----------

def _process(db: Session, process_id: Any, package: str) -> int | None:
    if process_id in (None, ""):
        ids = list(db.scalars(select(ApprovalProcess.id).where(ApprovalProcess.doc_type == DOC, ApprovalProcess.package == package,
                                                               ApprovalProcess.active.is_(True), ApprovalProcess.deleted_at.is_(None))))
        return ids[0] if len(ids) == 1 else None
    q = db.get(ApprovalProcess, int(process_id))
    if q is None or q.deleted_at is not None or not q.active or q.doc_type != DOC or q.package != package:
        raise rule("process_bad", "Quy trình duyệt không dùng được cho thanh toán của gói thầu này.", "Chọn quy trình loại thanh toán, đang dùng, đúng gói thầu.", 422,
                   {"process_id": "Chọn quy trình khác."})
    return q.id


def _opt_money(raw: Any, field: str) -> int | None:
    if raw in (None, ""):
        return None
    return money.parse_vnd(raw, field)


def _pay_type(db: Session, raw: Any, kind: str, has_contract: bool) -> str:
    if kind == "MH":
        return "01"
    code = sc._one_code(db, raw, "LOAI_TT", "Loại thanh toán", "pay_type") or ("01" if (has_contract or kind == "BCH") else NO_CONTRACT_TYPE)
    if kind == "NTP":
        if not has_contract and code != NO_CONTRACT_TYPE:
            raise rule("pay_type_no_contract", "Thanh toán không có hợp đồng phải chọn loại “04: Thanh toán đơn hàng không có hợp đồng”.", "Chọn loại 04.", 422, {"pay_type": "Chọn loại 04."})
        if has_contract and code == NO_CONTRACT_TYPE:
            raise rule("pay_type_contract", "Loại “04” chỉ dùng khi không có hợp đồng.", "Chọn loại thanh toán khác.", 422, {"pay_type": "Chọn loại khác."})
    return code


def _next_number(db: Session, project: Project) -> str:
    n = (db.scalar(select(func.count()).select_from(Payment).where(Payment.project_id == project.id)) or 0) + 1
    return f"TT-{project.code}-{n:03d}"


SNAP = ("number", "pay_date", "package", "contract_id", "partner_id", "request_no", "works_csv", "pay_type", "advance_value", "recoup_value",
        "prev_total_manual", "custodian_user_id", "process_id", "note")


def _snap(p: Payment) -> dict:
    return {c: getattr(p, c) for c in SNAP}


def project_users(db: Session, project_id: int) -> list[dict]:
    stmt = (select(User.id, User.full_name, User.email).join(RoleAssignment, RoleAssignment.user_id == User.id)
            .where(RoleAssignment.project_id == project_id, RoleAssignment.revoked_at.is_(None), User.is_active.is_(True), User.deleted_at.is_(None))
            .order_by(User.full_name).distinct())
    return [{"id": r[0], "full_name": r[1], "email": r[2]} for r in db.execute(stmt)]


def options(db: Session, project: Project) -> dict:
    contracts = []
    for c in db.scalars(select(Subcontract).where(Subcontract.project_id == project.id, Subcontract.kind == "HD", Subcontract.deleted_at.is_(None)).order_by(Subcontract.id)):
        if sc.status_of(db, c) != "DA_DUYET":
            continue
        pend = [q for q in db.scalars(_chain_stmt(project.id, "NTP", c.id, None, None, None)) if status_of(db, q) != "DA_DUYET"]
        partner = db.get(Partner, c.partner_id)
        contracts.append({"id": c.id, "number": c.number, "content": c.content, "package": c.package, "partner": {"id": partner.id, "code": partner.code, "name": partner.name},
                          "contract_type": c.contract_type, "works": c.works_csv.split(",") if c.works_csv else [], "pending": pend[0].number if pend else None})
    partners = [{"id": p.id, "code": p.code, "name": p.name} for p in db.scalars(select(Partner).where(Partner.deleted_at.is_(None), Partner.active.is_(True)).order_by(Partner.name))]
    return {"contracts": contracts, "partners": partners, "users": project_users(db, project.id)}


# ---------- hồ sơ ----------

def create(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> Payment:
    _project_open(project)
    kind = (data.get("kind") or "NTP").upper()
    if kind not in KIND_NAMES:
        raise rule("kind_bad", "Loại thanh toán không hợp lệ.", "Chọn thanh toán thầu phụ/NCC, mua hàng tập trung hoặc chi phí BCH.", 422, {"kind": "Chọn loại."})
    contract = partner_id = custodian = None
    if kind == "NTP":
        if data.get("contract_id"):
            contract = sc.get_sc(db, project.id, int(data["contract_id"]), "HD")
            if sc.status_of(db, contract) != "DA_DUYET":
                raise rule("contract_not_approved", "Chỉ lập thanh toán khi hợp đồng đã duyệt xong.", "Chờ hợp đồng duyệt xong.", 409, {"contract_id": "Hợp đồng chưa duyệt."})
            partner_id = contract.partner_id
        else:
            partner = db.get(Partner, data.get("partner_id") or 0)
            if partner is None or partner.deleted_at is not None or not partner.active:
                raise rule("partner_bad", "Cần chọn đối tác khi thanh toán không có hợp đồng.", "Chọn đối tác trong danh sách.", 422, {"partner_id": "Chọn đối tác."})
            partner_id = partner.id
    if kind == "BCH":
        cid = data.get("custodian_user_id")
        user = db.get(User, int(cid)) if cid else None
        if user is None or user.deleted_at is not None or not user.is_active:
            raise rule("custodian_bad", "Cần chọn người giữ quỹ.", "Chọn nhân viên giữ quỹ công trường hoặc phòng ban.", 422, {"custodian_user_id": "Chọn người giữ quỹ."})
        custodian = user.id
    package = (data.get("package") or (contract.package if contract else "")).strip().upper()
    if not khkk._catalog_ok(db, "GOI_THAU", package):
        raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
    works = sc._codes(db, data.get("works") if data.get("works") is not None else (contract.works_csv if contract else None), "CONG_VIEC", "Công việc", "works")
    pay_type = _pay_type(db, data.get("pay_type"), kind, contract is not None)
    # đợt sau chỉ lập khi đợt trước đã duyệt xong
    existing = list(db.scalars(_chain_stmt(project.id, kind, contract.id if contract else None, partner_id, package, custodian).order_by(Payment.request_no, Payment.id)))
    pend = [q for q in existing if status_of(db, q) != "DA_DUYET"]
    if pend:
        raise rule("payment_pending", f"Thanh toán {pend[0].number} chưa duyệt xong nên chưa lập được đợt mới.",
                   "Chờ đợt trước duyệt xong, hoặc xoá nếu là bản nháp không dùng.", 409)
    prev_manual = None
    if existing:
        request_no = max(q.request_no for q in existing) + 1
    else:
        try:
            request_no = int(data.get("request_no") or 1) if kind != "NTP" else 1
        except (TypeError, ValueError):
            request_no = 0
        if request_no < 1 or request_no > 999:
            raise rule("request_no_bad", "Yêu cầu thanh toán số phải từ 1 đến 999.", "Nhập số thứ tự đợt thanh toán.", 422, {"request_no": "Nhập số từ 1."})
        if kind != "NTP":
            prev_manual = money.parse_vnd(data.get("prev_total") if data.get("prev_total") not in (None, "") else 0, "prev_total")
    p = Payment(project_id=project.id, kind=kind, number=_next_number(db, project), pay_date=sc._date(data.get("pay_date"), "pay_date", required=True), package=package,
                contract_id=contract.id if contract else None, partner_id=partner_id, request_no=request_no, works_csv=works, pay_type=pay_type,
                prev_total_manual=prev_manual, custodian_user_id=custodian, process_id=_process(db, data.get("process_id"), package),
                note=sc._text(data.get("note"), "note", "Ghi chú", 1000), created_by=actor.id, updated_by=actor.id)
    if kind == "NTP":
        p.advance_value = _opt_money(data.get("advance"), "advance")
        p.recoup_value = _opt_money(data.get("recoup"), "recoup")
    db.add(p)
    db.flush()
    audit.record(db, action="payment.create", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id, after=_snap(p),
                 summary=f"Tạo {KIND_NAMES[kind].lower()} {p.number}", ip=ip)
    db.commit()
    return p


def update(db: Session, actor: User, access: Access, project: Project, pay_id: int, data: dict, version: int | None, ip: str | None = None) -> Payment:
    p = get_pay(db, project.id, pay_id)
    _editable(db, p, actor, access, project)
    check_version(p, version)
    before = _snap(p)
    if "pay_date" in data:
        p.pay_date = sc._date(data["pay_date"], "pay_date", required=True)
    if "works" in data:
        p.works_csv = sc._codes(db, data["works"], "CONG_VIEC", "Công việc", "works")
    if "pay_type" in data:
        p.pay_type = _pay_type(db, data["pay_type"], p.kind, p.contract_id is not None)
    if "note" in data:
        p.note = sc._text(data["note"], "note", "Ghi chú", 1000)
    if "process_id" in data:
        p.process_id = _process(db, data["process_id"], p.package)
    if p.kind == "NTP":
        if "advance" in data:
            p.advance_value = _opt_money(data["advance"], "advance")
        if "recoup" in data:
            p.recoup_value = _opt_money(data["recoup"], "recoup")
    else:
        first = len(chain(db, p)) == 1
        if "prev_total" in data and first:
            p.prev_total_manual = money.parse_vnd(data["prev_total"] if data["prev_total"] not in (None, "") else 0, "prev_total")
    p.updated_by = actor.id
    audit.record(db, action="payment.update", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 before=before, after=_snap(p), summary=f"Sửa thanh toán {p.number}", ip=ip)
    db.commit()
    return p


def remove(db: Session, actor: User, access: Access, project: Project, pay_id: int, reason: str | None, ip: str | None = None) -> None:
    p = get_pay(db, project.id, pay_id)
    if status_of(db, p) == "DA_DUYET":
        raise rule("payment_approved", "Thanh toán đã duyệt nên không xoá được.", "Chỉ xem được.", 409)
    _editable(db, p, actor, access, project)
    trash.soft_delete(db, actor, "payment", p.id, reason, ip)


def _restore_guard(db: Session, obj: Payment) -> None:
    stmt = _chain_stmt(obj.project_id, obj.kind, obj.contract_id, obj.partner_id, obj.package, obj.custodian_user_id)
    if db.scalar(stmt.where(Payment.id != obj.id, Payment.request_no == obj.request_no)):
        raise rule("restore_request_taken", "Đợt thanh toán này đã được hồ sơ khác dùng.", "Không khôi phục được; lập đợt mới.", 409)


# ---------- dòng ----------

def _line_fields(db: Session, data: dict, line: PaymentLine | None, p: Payment) -> dict:
    out: dict = {}
    bill = p.kind == "NTP"
    if line is not None and line.locked:
        bad = [k for k in data if k not in ("wqty", "note")]
        if bad:
            raise rule("line_locked", "Dòng này lấy từ hợp đồng hoặc đợt trước nên chỉ sửa được khối lượng thi công.",
                       "Muốn thêm hạng mục mới thì thêm dòng mới; muốn giảm thì thêm dòng giá trị âm.", 409)
    if line is None or "seq" in data:
        seq = (data.get("seq") or "").strip()
        if not formula.validate_seq(seq):
            raise rule("seq_bad", "STT không đúng định dạng.", "Chỉ dùng chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A).", 422, {"seq": "STT không đúng định dạng."})
        if db.scalar(select(PaymentLine.id).where(PaymentLine.payment_id == p.id, PaymentLine.seq == seq, PaymentLine.deleted_at.is_(None), PaymentLine.id != (line.id if line else 0))):
            raise rule("seq_taken", f"STT {seq} đã có trong hồ sơ.", "Dùng STT khác.", 409, {"seq": "STT này đã có."})
        out["seq"] = seq
    if line is None or "item" in data:
        out["item"] = sc._text(data.get("item"), "item", "Hạng mục" if bill else "Nội dung", 500, required=True)
    if "note" in data or line is None:
        out["note"] = sc._text(data.get("note"), "note", "Ghi chú", 500)
    if bill:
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
    elif line is None or "amount" in data:
        out["amount"] = money.parse_vnd(data.get("amount") if data.get("amount") not in (None, "") else 0, "amount", allow_negative=True)
    return out


def _get_line(db: Session, p: Payment, line_id: int) -> PaymentLine:
    l = db.get(PaymentLine, line_id)
    if l is None or l.deleted_at is not None or l.payment_id != p.id:
        raise not_found()
    return l


def add_line(db: Session, actor: User, access: Access, project: Project, pay_id: int, data: dict, ip: str | None = None) -> PaymentLine:
    p = get_pay(db, project.id, pay_id)
    _editable(db, p, actor, access, project)
    fields = _line_fields(db, data, None, p)
    l = PaymentLine(payment_id=p.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(l)
    if p.kind == "NTP":
        _check_bill(db, p.id)
    audit.record(db, action="payment.line_create", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id, after=fields,
                 summary=f"Thêm dòng {fields['seq']} vào {p.number}", ip=ip)
    db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, pay_id: int, line_id: int, data: dict, version: int | None,
                ip: str | None = None) -> PaymentLine:
    p = get_pay(db, project.id, pay_id)
    _editable(db, p, actor, access, project)
    l = _get_line(db, p, line_id)
    check_version(l, version)
    fields = _line_fields(db, data, l, p)
    before = {k: getattr(l, k) for k in fields}
    for k, v in fields.items():
        setattr(l, k, v)
    l.updated_by = actor.id
    if p.kind == "NTP":
        _check_bill(db, p.id)
    audit.record(db, action="payment.line_update", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 before=before, after=fields, summary=f"Sửa dòng {l.seq} của {p.number}", ip=ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, pay_id: int, line_id: int, ip: str | None = None) -> None:
    """Chỉ mua hàng tập trung và chi phí BCH xoá được dòng. Bill (NTP) **không** xoá dòng: muốn giảm thì thêm dòng giá trị âm."""
    p = get_pay(db, project.id, pay_id)
    _editable(db, p, actor, access, project)
    if p.kind == "NTP":
        raise rule("bill_no_delete", "Các dòng trong bảng khối lượng thanh toán không được xoá.", "Muốn giảm thì thêm một dòng có khối lượng thi công âm tương ứng.", 409)
    l = _get_line(db, p, line_id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    audit.record(db, action="payment.line_remove", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 before={"seq": l.seq, "item": l.item}, summary=f"Xoá dòng {l.seq} của {p.number}", ip=ip)
    db.commit()


def load_bill(db: Session, actor: User, access: Access, project: Project, pay_id: int, ip: str | None = None) -> Payment:
    """Cách 3 (sổ tay 5.2): đợt 1 tải bảng đơn giá của hợp đồng; đợt sau tải bill đợt trước (giữ khối lượng thi công lũy kế)."""
    p = get_pay(db, project.id, pay_id)
    _editable(db, p, actor, access, project)
    if p.kind != "NTP" or not p.contract_id:
        raise rule("load_no_contract", "Chỉ tải được bảng khối lượng cho thanh toán có hợp đồng.", "Nhập dòng bằng tay hoặc từ Excel.", 409)
    if _lines(db, p.id):
        raise rule("bill_not_empty", "Bảng khối lượng đã có dòng nên không tải lại được.", "Sửa các dòng hiện có, hoặc thêm dòng mới.", 409)
    prior = [q for q in chain(db, p) if q.id != p.id]
    if prior:
        src = _lines(db, prior[-1].id)
        rows = [dict(seq=l.seq, item=l.item, unit=l.unit, contract_qty_milli=l.contract_qty_milli, unit_price=l.unit_price, work_qty_milli=l.work_qty_milli,
                     formula=l.formula, locked=l.locked) for l in src]
        origin = f"bill đợt {prior[-1].request_no}"
    else:
        src = sc._lines(db, p.contract_id)
        rows = [dict(seq=l.seq, item=l.item, unit=l.unit, contract_qty_milli=l.qty_milli, unit_price=l.unit_price, work_qty_milli=0, formula=l.formula, locked=True) for l in src]
        origin = "bảng đơn giá của hợp đồng"
    if not rows:
        raise rule("load_empty", "Nguồn cần tải chưa có dòng nào.", "Lập bảng đơn giá cho hợp đồng trước.", 409)
    for r in rows:
        db.add(PaymentLine(payment_id=p.id, created_by=actor.id, updated_by=actor.id, **r))
    _check_bill(db, p.id)
    audit.record(db, action="payment.bill_load", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 after={"rows": len(rows), "from": origin}, summary=f"Tải {len(rows)} dòng từ {origin} cho {p.number}", ip=ip)
    db.commit()
    return p


def lines_spec(p: Payment | None, kind: str) -> ImportSpec:
    bill = kind == "NTP"

    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        existing = _lines(db, p.id) if p and p.id else []
        have = {l.seq for l in existing}
        seen: dict[str, int] = {}
        items: list[dict] = []
        frows: list[int] = []
        for number, raw in parsed.rows:
            ok = True
            seq = raw["seq"].strip()
            if not formula.validate_seq(seq):
                errors.append(RowError(number, "STT", "STT chỉ gồm chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A)."))
                ok = False
            elif seq in seen:
                errors.append(RowError(number, "STT", f"STT '{seq}' bị trùng với dòng {seen[seq]} trong tệp."))
                ok = False
            elif seq in have:
                errors.append(RowError(number, "STT", f"STT '{seq}' đã có trong hồ sơ."))
                ok = False
            seen.setdefault(seq, number)
            item = raw["item"].strip()
            if not item or len(item) > 500:
                errors.append(RowError(number, "Hạng mục" if bill else "Nội dung", "Không được để trống và tối đa 500 ký tự."))
                ok = False
            row: dict = {"seq": seq, "item": item}
            def num(key, label, fn):
                try:
                    return fn(raw[key])
                except AppError as e:
                    errors.append(RowError(number, label, next(iter(e.fields.values()), e.message)))
                    return None
            if bill:
                row["unit"] = raw["unit"].strip() or None
                if row["unit"] and len(row["unit"]) > 30:
                    errors.append(RowError(number, "Đơn vị", "Đơn vị tối đa 30 ký tự."))
                    ok = False
                c, pr, w = (num("cqty", "Khối lượng hợp đồng", lambda v: money.parse_milli(v or 0, "cqty")), num("price", "Đơn giá", lambda v: money.parse_vnd(v or 0, "price")),
                            num("wqty", "Khối lượng thi công", lambda v: money.parse_milli(v or 0, "wqty", allow_negative=True)))
                ok = ok and None not in (c, pr, w)
                row.update(contract_qty_milli=c, unit_price=pr, work_qty_milli=w)
                f = raw["formula"].strip() or None
                if f and not f.startswith("="):
                    f = "=" + f
                if f:
                    try:
                        formula.parse(f)
                        frows.append(number)
                    except formula.FormulaError as e:
                        errors.append(RowError(number, "Công thức", str(e)))
                        ok = False
                row["formula"] = f
            else:
                a = num("amount", "Số tiền", lambda v: money.parse_vnd(v or 0, "amount", allow_negative=True))
                ok = ok and a is not None
                row.update(amount=a, note=raw["note"].strip() or None)
            if ok:
                items.append(row)
        if bill and not errors and items:
            try:
                _bill([*existing, *(SimpleNamespace(**{"contract_qty_milli": 0, "work_qty_milli": 0, "unit_price": 0, "formula": None, **i}) for i in items)])
            except formula.FormulaError as e:
                errors.append(RowError(frows[0] if frows else 2, "Công thức", str(e)))
        return items, errors, []

    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        for it in items:
            db.add(PaymentLine(payment_id=p.id, created_by=actor.id, updated_by=actor.id, **it))
        return len(items)

    guide = (["Mẫu nhập bảng khối lượng thanh toán (bill).", "Giữ nguyên dòng tiêu đề, không thêm, xoá hay đổi chỗ cột; không để dòng trống.",
              "STT: chữ và số, các cấp cách nhau bằng dấu chấm. Khối lượng hợp đồng, đơn giá, khối lượng thi công là số; khối lượng thi công có thể âm để giảm.",
              "Thành tiền = khối lượng thi công × đơn giá, hệ thống tự tính và làm tròn đồng.", "Công thức (tuỳ chọn) có thể bỏ dấu = đầu công thức.",
              "Dòng nhập thêm vào các dòng đang có."] if bill else
             ["Mẫu nhập chi tiết thanh toán.", "Giữ nguyên dòng tiêu đề; STT chữ/số cách nhau dấu chấm; số tiền là số nguyên đồng gồm VAT.", "Dòng nhập thêm vào các dòng đang có."])
    return ImportSpec(kind="payment_bill" if bill else "payment_lines", columns=BILL_COLUMNS if bill else DETAIL_COLUMNS, validate=validate, write=write, label="dòng", guide=guide)


def import_guard(db: Session, actor: User, access: Access, project: Project, p: Payment):
    return lambda: _editable(db, p, actor, access, project)


# ---------- gửi duyệt, tài liệu ----------

def approvers(db: Session, project: Project, p: Payment) -> dict:
    if p.process_id is None:
        return {"process": None, "steps": []}
    detail = approval.process_detail(db, p.process_id)
    return {"process": {"id": detail["id"], "code": detail["code"], "name": detail["name"]},
            "steps": [{**s, "users": approval.eligible_users(db, project.id, s["role"])} for s in detail["steps"]]}


def submit_blockers(db: Session, p: Payment, v: dict | None = None) -> list[str]:
    v = v or values(db, p)
    miss = []
    if p.process_id is None:
        miss.append("Chưa chọn quy trình duyệt.")
    lines = _lines(db, p.id)
    if not lines and not (p.kind == "NTP" and p.pay_type == "02" and v.get("advance", 0) > 0):   # chỉ thanh toán tạm ứng được không có bill
        miss.append("Chưa có dòng chi tiết nào." if p.kind != "NTP" else "Chưa lập bảng khối lượng thanh toán (tải từ hợp đồng, nhập Excel hoặc thêm dòng).")
    if p.kind == "NTP" and not db.scalar(select(Attachment.id).where(Attachment.owner_type == OWNER, Attachment.owner_id == p.id, Attachment.kind == "THONG_BAO", Attachment.deleted_at.is_(None))):
        miss.append("Chưa đính kèm bản scan Thông báo thanh toán có chữ ký của Chỉ huy trưởng và Giám sát.")
    if p.kind == "NTP" and p.contract_id and sc.status_of(db, db.get(Subcontract, p.contract_id)) != "DA_DUYET":
        miss.append("Hợp đồng không còn ở trạng thái đã duyệt.")
    miss.extend(violations(db, p, v))
    return miss


def submit(db: Session, actor: User, project: Project, pay_id: int, assignees: dict[int, int], ip: str | None = None) -> Payment:
    p = get_pay(db, project.id, pay_id)
    _project_open(project)
    if locked(status_of(db, p)):
        raise rule("payment_locked", "Thanh toán đã gửi duyệt rồi.", "Chờ các cấp duyệt.", 409)
    miss = submit_blockers(db, p)
    if miss:
        raise rule("payment_incomplete", "Chưa gửi duyệt được: " + " ".join(miss), "Bổ sung hoặc sửa các mục trên rồi gửi lại.", 422, extra={"missing": miss})
    approval.start(db, actor, doc_type=DOC, doc_id=p.id, doc_label=f"{p.number} (đợt {p.request_no})", project_id=project.id, process_id=p.process_id, assignees=assignees, ip=ip)
    return p


def add_doc(db: Session, actor: User, access: Access, project: Project, pay_id: int, kind: str, filename: str | None, data: bytes, files_dir: str,
            ip: str | None = None) -> Attachment:
    p = get_pay(db, project.id, pay_id)
    if kind == "THONG_BAO":
        _project_open(project)
        if locked(status_of(db, p)):
            raise rule("payment_locked", "Thanh toán đã gửi duyệt nên không đính kèm thêm.", "Chờ duyệt xong; bị trả về thì đính kèm được.", 409)
    else:
        kind = "TAI_LIEU"
        _editable(db, p, actor, access, project)
    name, ctype = files.validate_upload(filename, data)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type=OWNER, owner_id=p.id, kind=kind, original_name=name, stored_name=stored, size=len(data), sha256=digest,
                   content_type=ctype, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    audit.record(db, action="payment.doc_add", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 after={"name": name, "kind": kind, "size": len(data), "sha256": digest}, summary=f"Đính kèm {name} cho {p.number}", ip=ip)
    db.commit()
    return a


def _doc(db: Session, project: Project, pay_id: int, att_id: int) -> tuple[Payment, Attachment]:
    p = get_pay(db, project.id, pay_id)
    a = db.get(Attachment, att_id)
    if a is None or a.deleted_at is not None or a.owner_type != OWNER or a.owner_id != p.id:
        raise not_found()
    return p, a


def doc_for_download(db: Session, project: Project, pay_id: int, att_id: int) -> Attachment:
    return _doc(db, project, pay_id, att_id)[1]


def remove_doc(db: Session, actor: User, access: Access, project: Project, pay_id: int, att_id: int, ip: str | None = None) -> None:
    p, a = _doc(db, project, pay_id, att_id)
    if a.kind == "TAI_LIEU":
        _editable(db, p, actor, access, project)
    else:
        _project_open(project)
        if locked(status_of(db, p)):
            raise rule("payment_locked", "Thanh toán đã gửi duyệt nên không gỡ tệp.", "Chờ duyệt xong.", 409)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    audit.record(db, action="payment.doc_remove", user_id=actor.id, email=actor.email, object_type="payment", object_id=p.id, project_id=project.id,
                 before={"name": a.original_name, "kind": a.kind}, summary=f"Gỡ tệp {a.original_name} của {p.number}", ip=ip)
    db.commit()


# ---------- đọc ----------

def pay_out(db: Session, p: Payment, *, detail: bool = False) -> dict:
    status = status_of(db, p)
    v = values(db, p)
    contract = db.get(Subcontract, p.contract_id) if p.contract_id else None
    partner = db.get(Partner, p.partner_id) if p.partner_id else None
    creator = db.get(User, p.created_by) if p.created_by else None
    custodian = db.get(User, p.custodian_user_id) if p.custodian_user_id else None
    process = db.get(ApprovalProcess, p.process_id) if p.process_id else None
    appr = db.scalar(select(ApprovalInstance.id).where(ApprovalInstance.doc_type == DOC, ApprovalInstance.doc_id == p.id).order_by(ApprovalInstance.id.desc()).limit(1))
    ch = chain(db, p)
    prior = [q for q in ch if q.id != p.id]
    out = {
        "id": p.id, "project_id": p.project_id, "kind": p.kind, "kind_name": KIND_NAMES[p.kind], "number": p.number, "date": p.pay_date, "package": p.package,
        "package_name": khkk._catalog_name(db, "GOI_THAU", p.package), "request_no": p.request_no, "works": p.works_csv.split(",") if p.works_csv else [],
        "works_names": [khkk._catalog_name(db, "CONG_VIEC", c) or c for c in (p.works_csv.split(",") if p.works_csv else [])],
        "pay_type": p.pay_type, "pay_type_name": khkk._catalog_name(db, "LOAI_TT", p.pay_type), "note": p.note,
        "contract": {"id": contract.id, "number": contract.number, "content": contract.content, "contract_type": contract.contract_type,
                     "contract_type_name": khkk._catalog_name(db, "LOAI_HD", contract.contract_type), "by_actual": contract.by_actual} if contract else None,
        "partner": {"id": partner.id, "code": partner.code, "name": partner.name} if partner else None,
        "custodian": {"id": custodian.id, "full_name": custodian.full_name} if custodian else None,
        "process": {"id": process.id, "code": process.code, "name": process.name} if process else None,
        "advance_input": p.advance_value, "recoup_input": p.recoup_value, "prev_total_manual": p.prev_total_manual, "values": v,
        "status": status, "status_name": STATUS_NAMES[status], "submitted": locked(status), "created_by": p.created_by,
        "created_by_name": creator.full_name if creator else None, "version": p.version, "approval_id": appr,
        "prev": {"id": prior[-1].id, "number": prior[-1].number, "request_no": prior[-1].request_no} if prior else None, "is_first": not prior,
    }
    if detail:
        lines = _lines(db, p.id)
        if p.kind == "NTP":
            b = _bill(lines)
            out["lines"] = [{"id": l.id, "seq": l.seq, "item": l.item, "unit": l.unit, "contract_qty": money.milli_to_str(l.contract_qty_milli), "unit_price": l.unit_price,
                             "work_qty": money.milli_to_str(l.work_qty_milli), "formula": l.formula, "amount": b["amounts"][l.seq], "is_group": l.seq in b["children"],
                             "locked": l.locked, "note": l.note, "version": l.version} for l in lines]
        else:
            out["lines"] = [{"id": l.id, "seq": l.seq, "item": l.item, "amount": l.amount or 0, "note": l.note, "version": l.version} for l in lines]
        out["docs"] = [{"id": a.id, "name": a.original_name, "kind": a.kind, "size": a.size, "at": a.created_at}
                       for a in db.scalars(select(Attachment).where(Attachment.owner_type == OWNER, Attachment.owner_id == p.id, Attachment.deleted_at.is_(None)).order_by(Attachment.id))]
        out["blockers"] = submit_blockers(db, p, v) if not locked(status) else []
        out["can_load"] = p.kind == "NTP" and p.contract_id is not None and not lines
    return out


def list_items(db: Session, project_id: int, kind: str | None = None) -> list[dict]:
    stmt = select(Payment).where(Payment.project_id == project_id, Payment.deleted_at.is_(None)).order_by(Payment.id.desc())
    if kind:
        stmt = stmt.where(Payment.kind == kind)
    return [pay_out(db, p) for p in db.scalars(stmt)]


def last_approved_total(db: Session, contract_id: int) -> int:
    """Tổng GTTT đến kỳ này của đợt đã duyệt mới nhất của hợp đồng (cho quyết toán, 018); 0 nếu chưa có đợt nào."""
    items = [q for q in db.scalars(select(Payment).where(Payment.contract_id == contract_id, Payment.deleted_at.is_(None)).order_by(Payment.request_no, Payment.id))
             if status_of(db, q) == "DA_DUYET"]
    return values(db, items[-1])["total_to_date"] if items else 0


def register() -> None:
    trash.register(trash.TrashType(
        name="payment", label="Thanh toán", model=Payment, describe=lambda o: f"{o.number} (đợt {o.request_no})",
        project_column=Payment.project_id, restore_action="payment.edit", restore_guard=_restore_guard))


register()
