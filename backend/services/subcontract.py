"""Hợp đồng và phụ lục hợp đồng thầu phụ (spec 016; sổ tay mục 3, 4).

- Hợp đồng (`kind='HD'`) và phụ lục (`'PL'`) dùng chung bảng; trạng thái **suy từ lần duyệt** của spec 013.
- Thành tiền, giá trị hợp đồng, VAT, bảo hành, tổng của phụ lục **không lưu**, tính khi đọc nên không bao giờ lệch (TC-G6).
- Quyền do route kiểm (`contract.*`); quy tắc "chỉ sửa hồ sơ do mình lập và chưa gửi duyệt" và khoá nằm ở đây.
"""
import re
from datetime import date
from types import SimpleNamespace
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED
from ..errors import AppError
from ..models import (ApprovalInstance, ApprovalProcess, Attachment, CatalogItem, Partner, PartnerAccount, PaymentTerm, Project,
                      Subcontract, SubcontractLine, User)
from ..permissions import Access
from . import approval, audit, files, formula, khkk, trash
from .common import check_version, not_found, rule
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

DOC = "HD"
OWNER = "subcontract"
KIND_NAMES = {"HD": "Hợp đồng", "PL": "Phụ lục"}
STATUS_NAMES = khkk.STATUS_NAMES
CCM_FIELDS = ("handling_dept", "received_date", "from_date", "to_date", "hardcopy_note", "distribution", "distribution_date")
LINE_COLUMNS = [("seq", "STT", True), ("item", "Hạng mục", True), ("unit", "Đơn vị", False), ("qty", "Khối lượng", False),
                ("price", "Đơn giá", False), ("formula", "Công thức", False)]


# ---------- trạng thái ----------

def status_of(db: Session, sc: Subcontract) -> str:
    s = approval.status_of(db, DOC, sc.id)
    return {None: "NHAP", "TRA_VE": "TRA_VE", "DANG_DUYET": "CHO_DUYET", "DA_DUYET": "DA_DUYET"}[s]


locked = khkk.locked


def get_sc(db: Session, project_id: int, sc_id: int, kind: str | None = None) -> Subcontract:
    sc = db.get(Subcontract, sc_id)
    if sc is None or sc.deleted_at is not None or sc.project_id != project_id or (kind and sc.kind != kind):
        raise not_found()
    return sc


def _project_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không còn lập hoặc sửa hợp đồng.", "Chỉ xem được.", 409)


def _editable(db: Session, sc: Subcontract, actor: User, access: Access, project: Project) -> None:
    _project_open(project)
    if locked(status_of(db, sc)):
        raise rule("contract_locked", f"{KIND_NAMES[sc.kind]} đã gửi duyệt nên đang khoá.",
                   "Chờ duyệt xong. Bị trả về thì sửa được; đã duyệt thì lập phụ lục để điều chỉnh.", 409)
    if sc.created_by != actor.id and not access.is_admin:
        raise rule("contract_not_owner", "Bạn chỉ sửa được hồ sơ do chính mình lập.", "Nhờ người lập hồ sơ sửa, hoặc lập hồ sơ mới.", 403)


# ---------- bảng đơn giá: thành tiền theo cây STT và công thức ----------

def _parent_of(seq: str, known: set[str]) -> str | None:
    parts = seq.split(".")
    while len(parts) > 1:
        parts.pop()
        if ".".join(parts) in known:
            return ".".join(parts)
    return None


def amounts(lines: list) -> tuple[dict[str, int], dict[str, list[str]], list[str]]:
    """Thành tiền từng dòng. Dòng có dòng con = tổng các con; dòng có công thức = kết quả công thức; còn lại = khối lượng × đơn giá.
    Trả về (thành tiền, dòng con của từng dòng nhóm, các dòng cấp cao nhất). Ném `FormulaError` khi công thức sai."""
    by = {l.seq: l for l in lines}
    known = set(by)
    children: dict[str, list[str]] = {}
    top: list[str] = []
    for seq in by:
        parent = _parent_of(seq, known)
        (children.setdefault(parent, []) if parent else top).append(seq)
    memo: dict[str, int] = {}
    visiting: list[str] = []

    def amt(seq: str) -> int:
        if seq in memo:
            return memo[seq]
        line = by.get(seq)
        if line is None:
            raise formula.FormulaError(f"Không có chỉ tiêu [{seq}] trong bảng. Kiểm tra lại số thứ tự.")
        if seq in visiting:
            raise formula.FormulaError(f"Công thức tham chiếu vòng: {' → '.join([*visiting[visiting.index(seq):], seq])}.")
        visiting.append(seq)
        try:
            if line.formula:
                vals = {r: amt(r) for r in formula.refs_of(line.formula)}
                memo[seq] = formula.round_vnd(formula.evaluate(line.formula, vals))
            elif seq in children:
                memo[seq] = sum(amt(c) for c in children[seq])
            else:
                memo[seq] = money.amount_of(line.qty_milli, line.unit_price)
        finally:
            visiting.pop()
        return memo[seq]

    for seq in by:
        amt(seq)
    return memo, children, top


def _lines(db: Session, owner_id: int) -> list[SubcontractLine]:
    rows = list(db.scalars(select(SubcontractLine).where(SubcontractLine.owner_id == owner_id, SubcontractLine.deleted_at.is_(None))))
    return sorted(rows, key=lambda r: formula.seq_key(r.seq) if formula.validate_seq(r.seq) else ((9, 0, r.seq),))


def table_total(db: Session, owner_id: int) -> int:
    lines = _lines(db, owner_id)
    amts, _, top = amounts(lines)
    return sum(amts[s] for s in top)


def _check_table(db: Session, owner_id: int) -> None:
    """Sau mỗi lần ghi dòng: bảng phải tính được (không vòng, không thiếu chỉ tiêu). Sai thì huỷ thay đổi."""
    db.flush()
    try:
        amounts(_lines(db, owner_id))
    except formula.FormulaError as e:
        db.rollback()
        raise rule("formula_bad", str(e), "Sửa công thức hoặc thêm dòng được tham chiếu.", 422, {"formula": str(e)}) from None


# ---------- giá trị ----------

def _rate_bp(db: Session, tax_code: str | None) -> int:
    if not tax_code:
        return 0
    v = db.scalar(select(CatalogItem.value).where(CatalogItem.kind == "THUE", CatalogItem.code == tax_code, CatalogItem.deleted_at.is_(None)))
    return int(v or 0)


def _round_div(num: int, den: int) -> int:
    """Chia làm tròn nửa lên (đối xứng với số âm)."""
    if num >= 0:
        return (num * 2 + den) // (2 * den)
    return -((-num * 2 + den) // (2 * den))


def _prev_adjustment(db: Session, sc: Subcontract) -> int:
    """Phụ lục: tổng điều chỉnh của các phụ lục **đã duyệt** lập trước phụ lục này (giá trị PL trước)."""
    total = 0
    for p in db.scalars(select(Subcontract).where(Subcontract.parent_id == sc.parent_id, Subcontract.kind == "PL",
                                                  Subcontract.deleted_at.is_(None), Subcontract.id < sc.id)):
        if status_of(db, p) == "DA_DUYET":
            total += p.adjustment
    return total


def values(db: Session, sc: Subcontract) -> dict:
    table = table_total(db, sc.id)
    if sc.kind == "HD":
        base_hd, prev, rate, ex = None, 0, _rate_bp(db, sc.tax_code), table
    else:
        parent = db.get(Subcontract, sc.parent_id)
        base_hd = values(db, parent)
        prev = _prev_adjustment(db, sc)
        rate = base_hd["tax_rate_bp"]
        ex = base_hd["value_ex"] + prev + sc.adjustment
    vat = _round_div(ex * rate, 10000)
    return {"table_value": table, "contract_value": base_hd["value_ex"] if base_hd else None, "prev_value": prev,
            "value_ex": ex, "tax_rate_bp": rate, "vat": vat, "value_incl": ex + vat,
            "warranty_value": _round_div(ex * (sc.warranty_bp or 0), 10000)}


def effective_value(db: Session, contract_id: int) -> dict:
    """Giá trị hiệu lực của hợp đồng cho thanh toán (017): giá trị hợp đồng + điều chỉnh các phụ lục **đã duyệt**."""
    hd = db.get(Subcontract, contract_id)
    v = values(db, hd)
    adj = sum(p.adjustment for p in db.scalars(select(Subcontract).where(Subcontract.parent_id == hd.id, Subcontract.kind == "PL",
                                                                         Subcontract.deleted_at.is_(None)))
              if status_of(db, p) == "DA_DUYET")
    ex = v["value_ex"] + adj
    incl = ex + _round_div(ex * v["tax_rate_bp"], 10000)
    return {"value_ex": ex, "value_incl": incl, "contract_ex": v["value_ex"], "adjustments": adj}


# ---------- kiểm dữ liệu vào ----------

def _date(raw: Any, field: str, required: bool = False) -> date | None:
    if raw in (None, ""):
        if required:
            return clock.now().astimezone().date()
        return None
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        raise rule("date_bad", "Ngày không hợp lệ.", "Chọn ngày trên lịch.", 422, {field: "Ngày không hợp lệ."}) from None


def _pct_bp(raw: Any, field: str) -> int:
    text = str(raw if raw is not None else "0").strip().replace(",", ".")
    if not re.fullmatch(r"\d{1,3}(\.\d{1,2})?", text) or float(text) > 100:
        raise rule("percent_bad", "Tỉ lệ phần trăm phải từ 0 đến 100, tối đa 2 chữ số thập phân.", "Nhập ví dụ 5 hoặc 7,5.", 422, {field: "Nhập 0 đến 100."})
    return round(float(text) * 100)


def _text(raw: Any, field: str, label: str, maximum: int, required: bool = False) -> str | None:
    value = (raw or "").strip() if isinstance(raw, str) or raw is None else str(raw).strip()
    if not value:
        if required:
            raise rule(f"{field}_required", f"Cần nhập {label.lower()}.", f"Nhập {label.lower()} rồi lưu lại.", 422, {field: f"Nhập {label.lower()}."})
        return None
    if len(value) > maximum:
        raise rule(f"{field}_long", f"{label} dài quá {maximum} ký tự.", "Rút gọn rồi lưu lại.", 422, {field: f"Tối đa {maximum} ký tự."})
    return value


def _codes(db: Session, raw: Any, kind: str, label: str, field: str) -> str | None:
    items = [raw] if isinstance(raw, str) and "," not in raw else (raw.split(",") if isinstance(raw, str) else list(raw or []))
    codes = [c.strip().upper() for c in items if str(c).strip()]
    for c in codes:
        if not khkk._catalog_ok(db, kind, c):
            raise rule(f"{field}_bad", f"{label} “{c}” không hợp lệ.", "Chọn trong danh sách.", 422, {field: f"Chọn {label.lower()} trong danh sách."})
    out = list(dict.fromkeys(codes))
    return ",".join(out) if out else None


def _one_code(db: Session, raw: Any, kind: str, label: str, field: str, required: bool = False) -> str | None:
    code = (raw or "").strip().upper() if isinstance(raw, str) or raw is None else str(raw).upper()
    if not code:
        if required:
            raise rule(f"{field}_required", f"Cần chọn {label.lower()}.", "Chọn trong danh sách.", 422, {field: f"Chọn {label.lower()}."})
        return None
    if not khkk._catalog_ok(db, kind, code):
        raise rule(f"{field}_bad", f"{label} không hợp lệ.", "Chọn trong danh sách đang dùng.", 422, {field: f"Chọn {label.lower()}."})
    return code


def _process(db: Session, process_id: Any, package: str) -> int | None:
    if process_id in (None, ""):
        ids = list(db.scalars(select(ApprovalProcess.id).where(ApprovalProcess.doc_type == DOC, ApprovalProcess.package == package,
                                                               ApprovalProcess.active.is_(True), ApprovalProcess.deleted_at.is_(None))))
        return ids[0] if len(ids) == 1 else None
    p = db.get(ApprovalProcess, int(process_id))
    if p is None or p.deleted_at is not None or not p.active or p.doc_type != DOC or p.package != package:
        raise rule("process_bad", "Quy trình duyệt không dùng được cho hợp đồng của gói thầu này.",
                   "Chọn quy trình loại hợp đồng, phụ lục, đang dùng, đúng gói thầu.", 422, {"process_id": "Chọn quy trình khác."})
    return p.id


def _common_fields(db: Session, data: dict, sc: Subcontract | None, package: str) -> dict:
    out: dict = {}
    creating = sc is None
    if creating or "doc_date" in data:
        out["doc_date"] = _date(data.get("doc_date"), "doc_date", required=True)
    if creating or "content" in data:
        out["content"] = _text(data.get("content"), "content", "Nội dung", 1000, required=True)
    if creating or "fields" in data:
        out["fields_csv"] = _codes(db, data.get("fields"), "LINH_VUC", "Lĩnh vực", "fields")
    if creating or "works" in data:
        out["works_csv"] = _codes(db, data.get("works"), "CONG_VIEC", "Công việc", "works")
    if creating or "signer_name" in data:
        out["signer_name"] = _text(data.get("signer_name"), "signer_name", "Đại diện ký", 200)
    if creating or "signer_title" in data:
        out["signer_title"] = _one_code(db, data.get("signer_title"), "CHUC_VU", "Chức vụ", "signer_title")
    if creating or "auth_no" in data:
        out["auth_no"] = _text(data.get("auth_no"), "auth_no", "Số ủy quyền", 100)
    if creating or "auth_date" in data:
        out["auth_date"] = _date(data.get("auth_date"), "auth_date")
    if "warranty_pct" in data:
        out["warranty_bp"] = _pct_bp(data.get("warranty_pct"), "warranty_pct")
    if "warranty_months" in data or creating:
        raw = data.get("warranty_months")
        if raw in (None, ""):
            out["warranty_months"] = None
        else:
            try:
                months = int(raw)
            except (TypeError, ValueError):
                months = -1
            if not 0 <= months <= 600:
                raise rule("months_bad", "Thời hạn bảo hành phải từ 0 đến 600 tháng.", "Nhập số tháng.", 422, {"warranty_months": "Nhập số tháng."})
            out["warranty_months"] = months
    if creating or "process_id" in data or "package" in data:
        out["process_id"] = _process(db, data.get("process_id"), package)
    return out


def _approved_partners(db: Session, project_id: int) -> dict[int, dict]:
    out: dict[int, dict] = {}
    for l in khkk.approved_lines(db, project_id):
        o = out.setdefault(l["partner_id"], {"partner_id": l["partner_id"], "sign_value": 0, "payment_value": 0, "lines": 0})
        o["sign_value"] += l["sign_value"]
        o["payment_value"] += l["payment_value"]
        o["lines"] += 1
    return out


def partner_options(db: Session, project_id: int) -> list[dict]:
    """Đối tác có thể lập hợp đồng: chỉ đối tác có trong kế hoạch ký kết **đã duyệt** (sổ tay 3.2, STT 08)."""
    approved = _approved_partners(db, project_id)
    if not approved:
        return []
    partners = {p.id: p for p in db.scalars(select(Partner).where(Partner.id.in_(approved), Partner.deleted_at.is_(None)))}
    accounts: dict[int, list[PartnerAccount]] = {}
    for a in db.scalars(select(PartnerAccount).where(PartnerAccount.partner_id.in_(approved), PartnerAccount.deleted_at.is_(None)).order_by(PartnerAccount.id)):
        accounts.setdefault(a.partner_id, []).append(a)
    return [{**approved[pid], "code": p.code, "name": p.name, "address": p.address, "active": p.active,
             "accounts": [{"id": a.id, "account_no": a.account_no, "bank_name": a.bank_name, "is_default": a.is_default} for a in accounts.get(pid, [])]}
            for pid, p in partners.items()]


def _partner_fields(db: Session, project: Project, data: dict, sc: Subcontract | None) -> dict:
    out: dict = {}
    if sc is None or "partner_id" in data:
        pid = data.get("partner_id")
        approved = _approved_partners(db, project.id)
        partner = db.get(Partner, pid) if pid else None
        if partner is None or partner.deleted_at is not None or not partner.active:
            raise rule("partner_bad", "Đối tác không tồn tại hoặc đã ngừng dùng.", "Chọn đối tác trong danh sách.", 422, {"partner_id": "Chọn đối tác."})
        if partner.id not in approved:
            raise rule("partner_not_planned", f"Đối tác {partner.code} chưa có trong kế hoạch ký kết đã duyệt của dự án.",
                       "Đưa đối tác vào kế hoạch ký kết và chờ duyệt xong (hoặc tạo bản cập nhật) rồi lập hợp đồng.", 422, {"partner_id": "Đối tác chưa có trong KHKK đã duyệt."})
        out["partner_id"] = partner.id
    partner_id = out.get("partner_id", sc.partner_id if sc else None)
    if sc is None or "account_id" in data or "partner_id" in data:
        aid = data.get("account_id") if "account_id" in data else None
        if aid in (None, ""):
            acc = db.scalar(select(PartnerAccount).where(PartnerAccount.partner_id == partner_id, PartnerAccount.deleted_at.is_(None))
                            .order_by(PartnerAccount.is_default.desc(), PartnerAccount.id))
            out["account_id"] = acc.id if acc else None
        else:
            acc = db.get(PartnerAccount, int(aid))
            if acc is None or acc.deleted_at is not None or acc.partner_id != partner_id:
                raise rule("account_bad", "Tài khoản không thuộc đối tác này.", "Chọn tài khoản của đúng đối tác.", 422, {"account_id": "Chọn tài khoản của đối tác."})
            out["account_id"] = acc.id
    return out


def _next_number(db: Session, project: Project, kind: str, parent: Subcontract | None) -> str:
    if kind == "HD":
        n = (db.scalar(select(func.count()).select_from(Subcontract).where(Subcontract.project_id == project.id, Subcontract.kind == "HD")) or 0) + 1
        return f"HD-{project.code}-{n:03d}"
    n = (db.scalar(select(func.count()).select_from(Subcontract).where(Subcontract.parent_id == parent.id, Subcontract.kind == "PL")) or 0) + 1
    return f"{parent.number}/PL{n:02d}"


SNAP_COLS = ("number", "doc_date", "package", "content", "fields_csv", "works_csv", "contract_type", "partner_id", "account_id", "signer_name",
             "signer_title", "auth_no", "auth_date", "currency", "by_actual", "tax_code", "warranty_bp", "warranty_months", "adjustment",
             "can_pay", "adjust_terms", "process_id")


def _snap(sc: Subcontract) -> dict:
    return {c: getattr(sc, c) for c in SNAP_COLS}


# ---------- tạo, sửa, xoá hồ sơ ----------

def create(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> Subcontract:
    _project_open(project)
    parent_id = data.get("parent_id")
    if parent_id:                                              # phụ lục
        parent = get_sc(db, project.id, int(parent_id), "HD")
        if status_of(db, parent) != "DA_DUYET":
            raise rule("parent_not_approved", "Chỉ lập phụ lục khi hợp đồng đã duyệt xong.", "Chờ hợp đồng duyệt xong.", 409)
        open_pl = [p for p in db.scalars(select(Subcontract).where(Subcontract.parent_id == parent.id, Subcontract.kind == "PL", Subcontract.deleted_at.is_(None)))
                   if status_of(db, p) != "DA_DUYET"]
        if open_pl:
            raise rule("pl_pending", f"Phụ lục {open_pl[0].number} chưa duyệt xong nên chưa lập được phụ lục mới.",
                       "Chờ phụ lục trước duyệt xong, hoặc xoá nếu là bản nháp không dùng.", 409)
        package = (data.get("package") or parent.package).strip().upper()
        if not khkk._catalog_ok(db, "GOI_THAU", package):
            raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng.", 422, {"package": "Chọn gói thầu."})
        fields = _common_fields(db, data, None, package)
        if "warranty_pct" not in data:
            fields["warranty_bp"] = parent.warranty_bp           # mặc định lấy % bảo hành của hợp đồng
        fields["warranty_months"] = parent.warranty_months
        extra = {"adjustment": money.parse_vnd(data.get("adjustment") if data.get("adjustment") not in (None, "") else 0, "adjustment", allow_negative=True),
                 "can_pay": bool(data.get("can_pay")), "adjust_terms": bool(data.get("adjust_terms"))}
        sc = Subcontract(project_id=project.id, kind="PL", parent_id=parent.id, number=_next_number(db, project, "PL", parent), package=package,
                         currency=parent.currency, created_by=actor.id, updated_by=actor.id, **fields, **extra)
    else:
        package = (data.get("package") or "").strip().upper()
        if not khkk._catalog_ok(db, "GOI_THAU", package):
            raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng trong danh mục.", 422, {"package": "Chọn gói thầu."})
        fields = _common_fields(db, data, None, package)
        fields.update(_partner_fields(db, project, data, None))
        fields["contract_type"] = _one_code(db, data.get("contract_type"), "LOAI_HD", "Loại hợp đồng", "contract_type", required=True)
        fields["currency"] = _one_code(db, data.get("currency") or "VND", "TIEN_TE", "Mã tiền tệ", "currency", required=True)
        fields["tax_code"] = _one_code(db, data.get("tax_code"), "THUE", "Thuế", "tax_code")
        sc = Subcontract(project_id=project.id, kind="HD", number=_next_number(db, project, "HD", None), package=package, by_actual=bool(data.get("by_actual")),
                         created_by=actor.id, updated_by=actor.id, **fields)
    db.add(sc)
    db.flush()
    audit.record(db, action="subcontract.create", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, after=_snap(sc), summary=f"Tạo {KIND_NAMES[sc.kind].lower()} {sc.number}", ip=ip)
    db.commit()
    return sc


def update(db: Session, actor: User, access: Access, project: Project, sc_id: int, data: dict, version: int | None,
           ip: str | None = None) -> Subcontract:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    check_version(sc, version)
    package = sc.package
    if "package" in data:
        package = (data["package"] or "").strip().upper()
        if not khkk._catalog_ok(db, "GOI_THAU", package):
            raise rule("package_bad", "Gói thầu không hợp lệ.", "Chọn một gói thầu đang dùng.", 422, {"package": "Chọn gói thầu."})
    fields = _common_fields(db, data, sc, package)
    if "package" in data:
        fields["package"] = package
    if sc.kind == "HD":
        fields.update(_partner_fields(db, project, data, sc))
        if "contract_type" in data:
            fields["contract_type"] = _one_code(db, data.get("contract_type"), "LOAI_HD", "Loại hợp đồng", "contract_type", required=True)
        if "currency" in data:
            fields["currency"] = _one_code(db, data.get("currency"), "TIEN_TE", "Mã tiền tệ", "currency", required=True)
        if "tax_code" in data:
            fields["tax_code"] = _one_code(db, data.get("tax_code"), "THUE", "Thuế", "tax_code")
        if "by_actual" in data:
            fields["by_actual"] = bool(data["by_actual"])
    else:
        if "adjustment" in data:
            fields["adjustment"] = money.parse_vnd(data["adjustment"] if data["adjustment"] not in (None, "") else 0, "adjustment", allow_negative=True)
        for k in ("can_pay", "adjust_terms"):
            if k in data:
                fields[k] = bool(data[k])
    before = _snap(sc)
    for k, v in fields.items():
        setattr(sc, k, v)
    sc.updated_by = actor.id
    audit.record(db, action="subcontract.update", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before=before, after=_snap(sc), summary=f"Sửa {KIND_NAMES[sc.kind].lower()} {sc.number}", ip=ip)
    db.commit()
    return sc


def remove(db: Session, actor: User, access: Access, project: Project, sc_id: int, reason: str | None, ip: str | None = None) -> None:
    sc = get_sc(db, project.id, sc_id)
    if status_of(db, sc) == "DA_DUYET":
        raise rule("contract_approved", f"{KIND_NAMES[sc.kind]} đã duyệt nên không xoá được.", "Muốn điều chỉnh thì lập phụ lục.", 409)
    _editable(db, sc, actor, access, project)
    if sc.kind == "HD" and db.scalar(select(Subcontract.id).where(Subcontract.parent_id == sc.id, Subcontract.deleted_at.is_(None))):
        raise rule("contract_has_appendix", "Hợp đồng đã có phụ lục nên không xoá được.", "Xoá các phụ lục trước.", 409)
    trash.soft_delete(db, actor, "subcontract", sc.id, reason, ip)


def _restore_guard(db: Session, obj: Subcontract) -> None:
    if obj.parent_id:
        parent = db.get(Subcontract, obj.parent_id)
        if parent is None or parent.deleted_at is not None:
            raise rule("restore_parent_trashed", "Hợp đồng chứa phụ lục này đang nằm trong Thùng rác.", "Khôi phục hợp đồng trước.", 409)


def update_ccm(db: Session, actor: User, project: Project, sc_id: int, data: dict, ip: str | None = None) -> Subcontract:
    """Trường 27–33 do phòng CCM nhập sau khi nhận bản cứng; sửa được cả khi hồ sơ đã khoá."""
    sc = get_sc(db, project.id, sc_id)
    _project_open(project)
    out: dict = {}
    for k in ("received_date", "from_date", "to_date", "distribution_date"):
        if k in data:
            out[k] = _date(data[k], k)
    for k, label, mx in (("handling_dept", "Bộ phận xử lý", 200), ("hardcopy_note", "Trình ký file cứng", 200), ("distribution", "Phân phối", 300)):
        if k in data:
            out[k] = _text(data[k], k, label, mx)
    before = {k: getattr(sc, k) for k in out}
    for k, v in out.items():
        setattr(sc, k, v)
    sc.updated_by = actor.id
    audit.record(db, action="subcontract.ccm_update", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before=before, after=out, summary=f"Phòng CCM cập nhật {sc.number}", ip=ip)
    db.commit()
    return sc


# ---------- bảng đơn giá ----------

def _line_fields(db: Session, data: dict, line: SubcontractLine | None, sc: Subcontract) -> dict:
    out: dict = {}
    neg = sc.kind == "PL"
    if line is None or "seq" in data:
        seq = (data.get("seq") or "").strip()
        if not formula.validate_seq(seq):
            raise rule("seq_bad", "STT không đúng định dạng.", "Chỉ dùng chữ và số, các cấp cách nhau bằng dấu chấm (ví dụ 1, 1.2, A).", 422, {"seq": "STT không đúng định dạng."})
        if db.scalar(select(SubcontractLine.id).where(SubcontractLine.owner_id == sc.id, SubcontractLine.seq == seq, SubcontractLine.deleted_at.is_(None),
                                                      SubcontractLine.id != (line.id if line else 0))):
            raise rule("seq_taken", f"STT {seq} đã có trong bảng.", "Dùng STT khác.", 409, {"seq": "STT này đã có."})
        out["seq"] = seq
    if line is None or "item" in data:
        out["item"] = _text(data.get("item"), "item", "Hạng mục", 500, required=True)
    if line is None or "unit" in data:
        out["unit"] = _text(data.get("unit"), "unit", "Đơn vị", 30)
    if line is None or "qty" in data:
        out["qty_milli"] = money.parse_milli(data.get("qty") if data.get("qty") not in (None, "") else 0, "qty", allow_negative=neg)
    if line is None or "price" in data:
        out["unit_price"] = money.parse_vnd(data.get("price") if data.get("price") not in (None, "") else 0, "price", allow_negative=neg)
    if line is None or "formula" in data:
        f = (data.get("formula") or "").strip() or None
        if f:
            try:
                formula.parse(f)
            except formula.FormulaError as e:
                raise rule("formula_bad", str(e), "Công thức bắt đầu bằng =, chỉ tiêu trong ngoặc vuông, ví dụ =[1]*0.07+[2]*0.07.", 422, {"formula": str(e)}) from None
        out["formula"] = f
    return out


def _get_line(db: Session, sc: Subcontract, line_id: int) -> SubcontractLine:
    l = db.get(SubcontractLine, line_id)
    if l is None or l.deleted_at is not None or l.owner_id != sc.id:
        raise not_found()
    return l


def add_line(db: Session, actor: User, access: Access, project: Project, sc_id: int, data: dict, ip: str | None = None) -> SubcontractLine:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    fields = _line_fields(db, data, None, sc)
    l = SubcontractLine(owner_id=sc.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(l)
    _check_table(db, sc.id)
    audit.record(db, action="subcontract.line_create", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, after=fields, summary=f"Thêm dòng {fields['seq']} vào bảng đơn giá {sc.number}", ip=ip)
    db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, sc_id: int, line_id: int, data: dict, version: int | None,
                ip: str | None = None) -> SubcontractLine:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    l = _get_line(db, sc, line_id)
    check_version(l, version)
    fields = _line_fields(db, data, l, sc)
    before = {k: getattr(l, k) for k in fields}
    for k, v in fields.items():
        setattr(l, k, v)
    l.updated_by = actor.id
    _check_table(db, sc.id)
    audit.record(db, action="subcontract.line_update", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before=before, after=fields, summary=f"Sửa dòng {l.seq} bảng đơn giá {sc.number}", ip=ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, sc_id: int, line_id: int, ip: str | None = None) -> None:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    l = _get_line(db, sc, line_id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    _check_table(db, sc.id)
    audit.record(db, action="subcontract.line_remove", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before={"seq": l.seq, "item": l.item}, summary=f"Xoá dòng {l.seq} bảng đơn giá {sc.number}", ip=ip)
    db.commit()


def lines_spec(sc: Subcontract | None) -> ImportSpec:
    neg = bool(sc and sc.kind == "PL")

    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        existing = _lines(db, sc.id) if sc and sc.id else []
        have = {l.seq for l in existing}
        seen: dict[str, int] = {}
        items: list[dict] = []
        formula_rows: list[tuple[int, str]] = []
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
                errors.append(RowError(number, "STT", f"STT '{seq}' đã có trong bảng."))
                ok = False
            seen.setdefault(seq, number)
            item = raw["item"].strip()
            if not item or len(item) > 500:
                errors.append(RowError(number, "Hạng mục", "Hạng mục không được để trống và tối đa 500 ký tự."))
                ok = False
            unit = raw["unit"].strip() or None
            if unit and len(unit) > 30:
                errors.append(RowError(number, "Đơn vị", "Đơn vị tối đa 30 ký tự."))
                ok = False
            vals = {}
            for key, label, fn in (("qty", "Khối lượng", lambda v: money.parse_milli(v or 0, "qty", allow_negative=neg)),
                                   ("price", "Đơn giá", lambda v: money.parse_vnd(v or 0, "price", allow_negative=neg))):
                try:
                    vals[key] = fn(raw[key])
                except AppError as e:
                    errors.append(RowError(number, label, next(iter(e.fields.values()), e.message)))
                    ok = False
            f = raw["formula"].strip() or None
            if f and not f.startswith("="):
                f = "=" + f          # Excel hiểu ô bắt đầu bằng = là công thức của Excel, nên cho phép viết không có dấu =
            if f:
                try:
                    formula.parse(f)
                    formula_rows.append((number, seq))
                except formula.FormulaError as e:
                    errors.append(RowError(number, "Công thức", str(e)))
                    ok = False
            if ok:
                items.append({"seq": seq, "item": item, "unit": unit, "qty_milli": vals["qty"], "unit_price": vals["price"], "formula": f})
        if not errors and items:                      # kiểm công thức trên cả bảng sau khi nhập (không vòng, không thiếu chỉ tiêu)
            try:
                amounts([*existing, *(SimpleNamespace(**i) for i in items)])
            except formula.FormulaError as e:
                row = formula_rows[0][0] if formula_rows else 2
                errors.append(RowError(row, "Công thức", str(e)))
        return items, errors, []

    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        for it in items:
            db.add(SubcontractLine(owner_id=sc.id, created_by=actor.id, updated_by=actor.id, **it))
        return len(items)

    return ImportSpec(kind="subcontract_lines", columns=LINE_COLUMNS, validate=validate, write=write, label="dòng",
                      guide=["Mẫu nhập bảng đơn giá khối lượng (Phụ lục A).",
                             "Giữ nguyên dòng tiêu đề, không thêm, xoá hay đổi chỗ cột; không để dòng trống.",
                             "STT: chữ và số, các cấp cách nhau bằng dấu chấm (1, 1.1, A). Dòng có dòng con là dòng nhóm, thành tiền bằng tổng các dòng con.",
                             "Khối lượng tối đa 3 chữ số thập phân; đơn giá là số nguyên đồng; thành tiền hệ thống tự tính và làm tròn đồng.",
                             "Công thức (tuỳ chọn): chỉ tiêu trong ngoặc vuông, ví dụ [1]*0.07+[2]*0.07 hoặc [A]*0.05. Có thể bỏ dấu = đầu công thức (hệ thống tự thêm) vì Excel hiểu = là công thức của Excel.",
                             "Dòng nhập thêm vào các dòng đang có."])


def import_guard(db: Session, actor: User, access: Access, project: Project, sc: Subcontract):
    return lambda: _editable(db, sc, actor, access, project)


# ---------- phương thức thanh toán ----------

def _term_fields(db: Session, data: dict, term: PaymentTerm | None, sc: Subcontract) -> dict:
    out: dict = {}
    if term is None or "method" in data:
        out["method"] = _one_code(db, data.get("method"), "PTTT", "Phương thức", "method", required=True)
    if term is None or "percent" in data:
        out["percent_bp"] = _pct_bp(data.get("percent"), "percent")
    if term is None or "days" in data:
        try:
            days = int(data.get("days") if data.get("days") not in (None, "") else 0)
        except (TypeError, ValueError):
            days = -1
        if not 0 <= days <= 365:
            raise rule("days_bad", "Thời hạn thanh toán phải từ 0 đến 365 ngày.", "Nhập số ngày.", 422, {"days": "Nhập số ngày."})
        out["days"] = days
    if term is None or "guarantee" in data:
        out["guarantee"] = bool(data.get("guarantee"))
    return out


def _terms(db: Session, owner_id: int) -> list[PaymentTerm]:
    return list(db.scalars(select(PaymentTerm).where(PaymentTerm.owner_id == owner_id, PaymentTerm.deleted_at.is_(None)).order_by(PaymentTerm.id)))


def _check_percent_total(db: Session, sc: Subcontract) -> None:
    total = sum(t.percent_bp for t in _terms(db, sc.id))
    if total > 10000:
        db.rollback()
        raise rule("percent_over", f"Tổng tỉ lệ các phương thức thanh toán là {total / 100:g}%, vượt 100%.", "Giảm tỉ lệ để tổng không quá 100%.", 422, {"percent": "Tổng không quá 100%."})


def _terms_allowed(sc: Subcontract) -> None:
    if sc.kind == "PL" and not sc.adjust_terms:
        raise rule("terms_not_adjusted", "Phụ lục này không điều chỉnh phương thức thanh toán.", "Tick “Điều chỉnh phương thức thanh toán” ở phụ lục rồi khai bảng.", 409)


def add_term(db: Session, actor: User, access: Access, project: Project, sc_id: int, data: dict, ip: str | None = None) -> PaymentTerm:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    _terms_allowed(sc)
    fields = _term_fields(db, data, None, sc)
    t = PaymentTerm(owner_id=sc.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(t)
    db.flush()
    _check_percent_total(db, sc)
    audit.record(db, action="subcontract.term_create", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, after=fields, summary=f"Thêm phương thức thanh toán cho {sc.number}", ip=ip)
    db.commit()
    return t


def _get_term(db: Session, sc: Subcontract, term_id: int) -> PaymentTerm:
    t = db.get(PaymentTerm, term_id)
    if t is None or t.deleted_at is not None or t.owner_id != sc.id:
        raise not_found()
    return t


def update_term(db: Session, actor: User, access: Access, project: Project, sc_id: int, term_id: int, data: dict, version: int | None,
                ip: str | None = None) -> PaymentTerm:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    t = _get_term(db, sc, term_id)
    check_version(t, version)
    fields = _term_fields(db, data, t, sc)
    before = {k: getattr(t, k) for k in fields}
    for k, v in fields.items():
        setattr(t, k, v)
    t.updated_by = actor.id
    db.flush()
    _check_percent_total(db, sc)
    audit.record(db, action="subcontract.term_update", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before=before, after=fields, summary=f"Sửa phương thức thanh toán của {sc.number}", ip=ip)
    db.commit()
    return t


def remove_term(db: Session, actor: User, access: Access, project: Project, sc_id: int, term_id: int, ip: str | None = None) -> None:
    sc = get_sc(db, project.id, sc_id)
    _editable(db, sc, actor, access, project)
    t = _get_term(db, sc, term_id)
    t.deleted_at, t.deleted_by = clock.now(), actor.id
    audit.record(db, action="subcontract.term_remove", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id,
                 project_id=project.id, before={"method": t.method, "percent_bp": t.percent_bp}, summary=f"Xoá phương thức thanh toán của {sc.number}", ip=ip)
    db.commit()


# ---------- gửi duyệt ----------

def approvers(db: Session, project: Project, sc: Subcontract) -> dict:
    if sc.process_id is None:
        return {"process": None, "steps": []}
    detail = approval.process_detail(db, sc.process_id)
    return {"process": {"id": detail["id"], "code": detail["code"], "name": detail["name"]},
            "steps": [{**s, "users": approval.eligible_users(db, project.id, s["role"])} for s in detail["steps"]]}


def submit_blockers(db: Session, sc: Subcontract) -> list[str]:
    """Điều kiện còn thiếu để gửi duyệt (sổ tay mục 14: không chọn bảng đơn giá hoặc không khai phương thức thanh toán là lỗi thường gặp)."""
    miss = []
    if sc.process_id is None:
        miss.append("Chưa chọn quy trình duyệt.")
    has_lines = bool(_lines(db, sc.id))
    if sc.kind == "HD":
        if not has_lines and not sc.by_actual:
            miss.append("Chưa lập bảng đơn giá khối lượng (hoặc tick “theo thực tế thi công”).")
        if not _terms(db, sc.id):
            miss.append("Chưa khai phương thức thanh toán.")
    else:
        if not has_lines and sc.adjustment == 0 and not sc.by_actual:
            miss.append("Phụ lục chưa có bảng đơn giá và giá trị điều chỉnh bằng 0.")
        if sc.adjust_terms and not _terms(db, sc.id):
            miss.append("Đã tick điều chỉnh phương thức thanh toán nhưng chưa khai bảng.")
    return miss


def submit(db: Session, actor: User, project: Project, sc_id: int, assignees: dict[int, int], ip: str | None = None) -> Subcontract:
    sc = get_sc(db, project.id, sc_id)
    _project_open(project)
    if locked(status_of(db, sc)):
        raise rule("contract_locked", f"{KIND_NAMES[sc.kind]} đã gửi duyệt rồi.", "Chờ các cấp duyệt.", 409)
    miss = submit_blockers(db, sc)
    if miss:
        raise rule("contract_incomplete", "Chưa gửi duyệt được: " + " ".join(miss), "Bổ sung các mục trên rồi gửi lại.", 422, extra={"missing": miss})
    approval.start(db, actor, doc_type=DOC, doc_id=sc.id, doc_label=sc.number, project_id=project.id, process_id=sc.process_id, assignees=assignees, ip=ip)
    return sc


# ---------- tài liệu đính kèm ----------

def _docs(db: Session, sc: Subcontract, kind: str | None = None) -> list[Attachment]:
    stmt = select(Attachment).where(Attachment.owner_type == OWNER, Attachment.owner_id == sc.id, Attachment.deleted_at.is_(None)).order_by(Attachment.id)
    if kind:
        stmt = stmt.where(Attachment.kind == kind)
    return list(db.scalars(stmt))


def add_doc(db: Session, actor: User, access: Access, project: Project, sc_id: int, kind: str, filename: str | None, data: bytes, files_dir: str,
            ip: str | None = None) -> Attachment:
    sc = get_sc(db, project.id, sc_id)
    if kind == "DA_KY":
        if status_of(db, sc) != "DA_DUYET":
            raise rule("contract_not_approved", "Chỉ đính kèm bản đã ký khi hồ sơ đã duyệt xong.", "Chờ duyệt xong.", 409)
        _project_open(project)
    else:
        kind = "TAI_LIEU"
        _editable(db, sc, actor, access, project)
    name, ctype = files.validate_upload(filename, data)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type=OWNER, owner_id=sc.id, kind=kind, original_name=name, stored_name=stored, size=len(data),
                   sha256=digest, content_type=ctype, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    audit.record(db, action="subcontract.doc_add", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id, project_id=project.id,
                 after={"name": name, "kind": kind, "size": len(data), "sha256": digest}, summary=f"Đính kèm {name} cho {sc.number}", ip=ip)
    db.commit()
    return a


def _doc(db: Session, project: Project, sc_id: int, att_id: int) -> tuple[Subcontract, Attachment]:
    sc = get_sc(db, project.id, sc_id)
    a = db.get(Attachment, att_id)
    if a is None or a.deleted_at is not None or a.owner_type != OWNER or a.owner_id != sc.id:
        raise not_found()
    return sc, a


def doc_for_download(db: Session, project: Project, sc_id: int, att_id: int) -> Attachment:
    return _doc(db, project, sc_id, att_id)[1]


def remove_doc(db: Session, actor: User, access: Access, project: Project, sc_id: int, att_id: int, ip: str | None = None) -> None:
    sc, a = _doc(db, project, sc_id, att_id)
    if a.kind == "TAI_LIEU":
        _editable(db, sc, actor, access, project)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    audit.record(db, action="subcontract.doc_remove", user_id=actor.id, email=actor.email, object_type="subcontract", object_id=sc.id, project_id=project.id,
                 before={"name": a.original_name, "kind": a.kind}, summary=f"Gỡ tệp {a.original_name} của {sc.number}", ip=ip)
    db.commit()


# ---------- đọc ----------

def _term_out(t: PaymentTerm, incl: int, descriptions: dict[str, tuple[str, str | None]]) -> dict:
    name, note = descriptions.get(t.method, (t.method, None))
    return {"id": t.id, "method": t.method, "method_name": name, "description": note, "percent_bp": t.percent_bp,
            "value": _round_div(t.percent_bp * incl, 10000), "days": t.days, "guarantee": t.guarantee,
            "guarantee_bp": t.percent_bp if t.guarantee else 0, "version": t.version}


def sc_out(db: Session, sc: Subcontract, *, detail: bool = False) -> dict:
    status = status_of(db, sc)
    root = db.get(Subcontract, sc.parent_id) if sc.parent_id else sc
    partner = db.get(Partner, root.partner_id) if root.partner_id else None
    acct = db.get(PartnerAccount, root.account_id) if root.account_id else None      # phụ lục dùng tài khoản của hợp đồng
    v = values(db, sc)
    creator = db.get(User, sc.created_by) if sc.created_by else None
    process = db.get(ApprovalProcess, sc.process_id) if sc.process_id else None
    appr = db.scalar(select(ApprovalInstance.id).where(ApprovalInstance.doc_type == DOC, ApprovalInstance.doc_id == sc.id).order_by(ApprovalInstance.id.desc()).limit(1))
    out = {
        "id": sc.id, "project_id": sc.project_id, "kind": sc.kind, "kind_name": KIND_NAMES[sc.kind], "number": sc.number, "date": sc.doc_date,
        "package": sc.package, "package_name": khkk._catalog_name(db, "GOI_THAU", sc.package), "content": sc.content,
        "fields": sc.fields_csv.split(",") if sc.fields_csv else [], "works": sc.works_csv.split(",") if sc.works_csv else [],
        "fields_names": [khkk._catalog_name(db, "LINH_VUC", c) or c for c in (sc.fields_csv.split(",") if sc.fields_csv else [])],
        "works_names": [khkk._catalog_name(db, "CONG_VIEC", c) or c for c in (sc.works_csv.split(",") if sc.works_csv else [])],
        "contract_type": root.contract_type, "contract_type_name": khkk._catalog_name(db, "LOAI_HD", root.contract_type),
        "partner": {"id": partner.id, "code": partner.code, "name": partner.name, "address": partner.address} if partner else None,
        "account": {"id": acct.id, "account_no": acct.account_no, "bank_name": acct.bank_name} if acct else None,
        "signer_name": sc.signer_name, "signer_title": sc.signer_title, "signer_title_name": khkk._catalog_name(db, "CHUC_VU", sc.signer_title),
        "auth_no": sc.auth_no, "auth_date": sc.auth_date, "currency": root.currency, "by_actual": sc.by_actual, "tax_code": root.tax_code,
        "warranty_pct": sc.warranty_bp / 100, "warranty_bp": sc.warranty_bp, "warranty_months": sc.warranty_months if sc.kind == "HD" else root.warranty_months,
        "adjustment": sc.adjustment, "can_pay": sc.can_pay, "adjust_terms": sc.adjust_terms,
        "process": {"id": process.id, "code": process.code, "name": process.name} if process else None,
        "ccm": {k: getattr(sc, k) for k in CCM_FIELDS}, "values": v, "status": status, "status_name": STATUS_NAMES[status], "submitted": locked(status),
        "created_by": sc.created_by, "created_by_name": creator.full_name if creator else None, "version": sc.version, "approval_id": appr,
        "parent": {"id": root.id, "number": root.number} if sc.parent_id else None,
    }
    if sc.kind == "HD":
        out["appendix_count"] = db.scalar(select(func.count()).select_from(Subcontract).where(Subcontract.parent_id == sc.id, Subcontract.deleted_at.is_(None))) or 0
        if status == "DA_DUYET":
            out["effective"] = effective_value(db, sc.id)
    if detail:
        lines = _lines(db, sc.id)
        amts, children, _ = amounts(lines)
        out["lines"] = [{"id": l.id, "seq": l.seq, "item": l.item, "unit": l.unit, "qty": money.milli_to_str(l.qty_milli), "qty_milli": l.qty_milli,
                         "unit_price": l.unit_price, "formula": l.formula, "amount": amts[l.seq], "is_group": l.seq in children, "version": l.version} for l in lines]
        descriptions = {c.code: (c.name, c.note) for c in db.scalars(select(CatalogItem).where(CatalogItem.kind == "PTTT", CatalogItem.deleted_at.is_(None)))}
        out["terms"] = [_term_out(t, v["value_incl"], descriptions) for t in _terms(db, sc.id)]
        out["terms_percent"] = sum(t.percent_bp for t in _terms(db, sc.id))
        out["docs"] = [{"id": a.id, "name": a.original_name, "kind": a.kind, "size": a.size, "at": a.created_at} for a in _docs(db, sc)]
        out["blockers"] = submit_blockers(db, sc) if not locked(status) else []
        if sc.kind == "HD":
            out["appendices"] = [{"id": p.id, "number": p.number, "status": status_of(db, p), "status_name": STATUS_NAMES[status_of(db, p)], "adjustment": p.adjustment}
                                 for p in db.scalars(select(Subcontract).where(Subcontract.parent_id == sc.id, Subcontract.deleted_at.is_(None)).order_by(Subcontract.id))]
    return out


def list_items(db: Session, project_id: int, kind: str | None = None, parent_id: int | None = None) -> list[dict]:
    stmt = select(Subcontract).where(Subcontract.project_id == project_id, Subcontract.deleted_at.is_(None)).order_by(Subcontract.id.desc())
    if kind:
        stmt = stmt.where(Subcontract.kind == kind)
    if parent_id:
        stmt = stmt.where(Subcontract.parent_id == parent_id)
    return [sc_out(db, sc) for sc in db.scalars(stmt)]


def register() -> None:
    trash.register(trash.TrashType(
        name="subcontract", label="Hợp đồng, phụ lục", model=Subcontract, describe=lambda o: o.number,
        project_column=Subcontract.project_id, restore_action="contract.edit", restore_guard=_restore_guard))


register()
