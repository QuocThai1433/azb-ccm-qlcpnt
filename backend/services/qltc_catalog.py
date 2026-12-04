"""Đối tác và danh mục dùng chung của mô-đun QLTC (spec 013).

Quyền do route kiểm (`qltc.view`, `qltc.edit`); hàm ở đây không kiểm quyền. Xoá chỉ là xoá mềm (R7, vào Thùng rác);
đối tác hoặc mục danh mục không còn dùng nữa thì **ngừng dùng** (`active = False`) để hồ sơ cũ vẫn hiển thị đúng.
"""
import re
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .. import clock
from ..models import CatalogItem, Partner, PartnerAccount, User
from . import audit, trash
from .common import check_version, not_found, rule

PARTNER_KINDS = {"DTC": "Đội thi công", "NTP": "Nhà thầu phụ", "NCC": "Nhà cung cấp", "KHAC": "Khác"}

# Nhóm đối tượng (Danh mục đối tượng, kiểu Bravo): (mã, tên, mã nhóm cha, loại đối tác mặc định)
PARTNER_GROUPS = [
    ("NCC", "Nhà cung cấp", None, "NCC"),
    ("BET", "Bê tông", "NCC", "NCC"),
    ("TXD", "Thép xây dựng", "NCC", "NCC"),
    ("VXD", "Vật liệu xây dựng", "NCC", "NCC"),
    ("VLK", "Vật tư & dịch vụ khác", "NCC", "NCC"),
    ("DK", "Đội khoán", None, "DTC"),
    ("TP", "Thầu phụ", None, "NTP"),
]
_GROUP_KIND = {g[0]: g[3] for g in PARTNER_GROUPS}

CATALOG_KINDS = {
    "GOI_THAU": "Gói thầu", "LINH_VUC": "Lĩnh vực", "LOAI_HD": "Loại hợp đồng", "CONG_VIEC": "Công việc",
    "LOAI_TT": "Loại thanh toán", "CHUC_VU": "Chức vụ", "PTTT": "Phương thức thanh toán", "THUE": "Thuế",
    "TIEN_TE": "Mã tiền tệ", "GIAI_DOAN": "Giai đoạn",
}

_CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


# ---------- kiểm dữ liệu vào ----------

def _code(raw: str | None, label: str = "Mã") -> str:
    value = (raw or "").strip().upper()
    if not value or len(value) > 30 or not _CODE.match(value):
        raise rule("code_bad", f"{label} không hợp lệ.", "Nhập 1–30 ký tự gồm chữ, số, dấu . _ -, không có khoảng trắng.",
                   422, {"code": f"{label} không hợp lệ."})
    return value


def _text(raw: str | None, field: str, label: str, maximum: int, required: bool = True) -> str | None:
    value = (raw or "").strip()
    if not value:
        if required:
            raise rule(f"{field}_required", f"Cần nhập {label.lower()}.", f"Nhập {label.lower()} rồi lưu lại.", 422,
                       {field: f"Nhập {label.lower()}."})
        return None
    if len(value) > maximum:
        raise rule(f"{field}_long", f"{label} dài quá {maximum} ký tự.", "Rút gọn rồi lưu lại.", 422,
                   {field: f"Tối đa {maximum} ký tự."})
    return value


def _snapshot(obj: Any, *cols: str) -> dict:
    return {c: getattr(obj, c) for c in cols}


# ---------- đối tác ----------

PARTNER_COLS = ("code", "name", "kind", "address", "tax_code", "note", "active", "group_code", "object_type", "legal_form",
                "province", "contact", "phone")
_PARTNER_EXTRA = (("object_type", "Loại đối tượng", 30), ("legal_form", "Loại hình", 60), ("province", "Tỉnh/thành", 100),
                  ("contact", "Người liên hệ", 200), ("phone", "Điện thoại", 60))


def partner_out(p: Partner, accounts: list[PartnerAccount]) -> dict:
    return {"id": p.id, "code": p.code, "name": p.name, "kind": p.kind, "kind_name": PARTNER_KINDS.get(p.kind, p.kind),
            "address": p.address, "tax_code": p.tax_code, "note": p.note, "active": p.active, "version": p.version,
            "group_code": p.group_code, "object_type": p.object_type, "legal_form": p.legal_form, "province": p.province,
            "contact": p.contact, "phone": p.phone,
            "accounts": [account_out(a) for a in accounts]}


def account_out(a: PartnerAccount) -> dict:
    return {"id": a.id, "partner_id": a.partner_id, "account_no": a.account_no, "bank_name": a.bank_name,
            "is_default": a.is_default, "version": a.version}


def _accounts_of(db: Session, ids: list[int]) -> dict[int, list[PartnerAccount]]:
    out: dict[int, list[PartnerAccount]] = {i: [] for i in ids}
    if ids:
        rows = db.scalars(select(PartnerAccount).where(PartnerAccount.partner_id.in_(ids),
                                                       PartnerAccount.deleted_at.is_(None)).order_by(PartnerAccount.id))
        for a in rows:
            out[a.partner_id].append(a)
    return out


def list_partners(db: Session, kind: str | None = None, q: str | None = None, include_inactive: bool = True,
                  group: str | None = None) -> list[dict]:
    stmt = select(Partner).where(Partner.deleted_at.is_(None)).order_by(Partner.name)
    if group:
        codes = [g[0] for g in PARTNER_GROUPS if g[0] == group or g[2] == group]
        stmt = stmt.where(Partner.group_code.in_(codes))
    if kind:
        stmt = stmt.where(Partner.kind == kind)
    if not include_inactive:
        stmt = stmt.where(Partner.active.is_(True))
    if q and q.strip():
        like = f"%{q.strip().lower()}%"
        stmt = stmt.where(func.lower(Partner.name).like(like) | func.lower(Partner.code).like(like)
                          | func.lower(func.coalesce(Partner.tax_code, "")).like(like))
    partners = list(db.scalars(stmt))
    accounts = _accounts_of(db, [p.id for p in partners])
    return [partner_out(p, accounts[p.id]) for p in partners]


def get_partner(db: Session, partner_id: int) -> Partner:
    p = db.get(Partner, partner_id)
    if p is None or p.deleted_at is not None:
        raise not_found()
    return p


def _check_partner_fields(data: dict, *, creating: bool) -> dict:
    out: dict = {}
    if creating or "code" in data:
        out["code"] = _code(data.get("code"), "Mã đối tác")
    if creating or "name" in data:
        out["name"] = _text(data.get("name"), "name", "Tên đối tác", 300)
    if creating or "kind" in data:
        kind = (data.get("kind") or _GROUP_KIND.get((data.get("group_code") or "").strip().upper()) or "NTP").strip().upper()
        if kind not in PARTNER_KINDS:
            raise rule("kind_bad", "Loại đối tác không hợp lệ.", "Chọn Đội thi công, Nhà thầu phụ, Nhà cung cấp hoặc Khác.",
                       422, {"kind": "Chọn loại đối tác."})
        out["kind"] = kind
    if "group_code" in data:
        group = (data.get("group_code") or "").strip().upper() or None
        if group and group not in _GROUP_KIND:
            raise rule("group_bad", "Nhóm đối tượng không hợp lệ.", "Chọn một nhóm có trong danh sách.", 422,
                       {"group_code": "Chọn nhóm đối tượng."})
        out["group_code"] = group
    for field, label, maximum in (("address", "Địa chỉ", 500), ("tax_code", "Mã số thuế", 30), ("note", "Ghi chú", 1000), *_PARTNER_EXTRA):
        if creating or field in data:
            out[field] = _text(data.get(field), field, label, maximum, required=False)
    if "active" in data:
        out["active"] = bool(data["active"])
    return out


def _code_taken(db: Session, model, code: str, exclude_id: int | None = None, **where) -> bool:
    stmt = select(model.id).where(model.code == code, model.deleted_at.is_(None))
    for k, v in where.items():
        stmt = stmt.where(getattr(model, k) == v)
    if exclude_id is not None:
        stmt = stmt.where(model.id != exclude_id)
    return db.scalar(stmt) is not None


def create_partner(db: Session, actor: User, data: dict, ip: str | None = None) -> Partner:
    fields = _check_partner_fields(data, creating=True)
    if _code_taken(db, Partner, fields["code"]):
        raise rule("partner_code_taken", f"Mã đối tác {fields['code']} đã có.", "Dùng mã khác hoặc sửa đối tác đã có.", 409,
                   {"code": "Mã này đã có."})
    p = Partner(created_by=actor.id, updated_by=actor.id, active=True, **fields)
    db.add(p)
    db.flush()
    audit.record(db, action="partner.create", user_id=actor.id, email=actor.email, object_type="partner",
                 object_id=p.id, after=_snapshot(p, *PARTNER_COLS), summary=f"Thêm đối tác {p.code} – {p.name}", ip=ip)
    db.commit()
    return p


def update_partner(db: Session, actor: User, partner_id: int, data: dict, version: int | None,
                   ip: str | None = None) -> Partner:
    p = get_partner(db, partner_id)
    check_version(p, version)
    fields = _check_partner_fields(data, creating=False)
    if "code" in fields and fields["code"] != p.code and _code_taken(db, Partner, fields["code"], exclude_id=p.id):
        raise rule("partner_code_taken", f"Mã đối tác {fields['code']} đã có.", "Dùng mã khác.", 409, {"code": "Mã này đã có."})
    before = _snapshot(p, *PARTNER_COLS)
    for k, v in fields.items():
        setattr(p, k, v)
    p.updated_by = actor.id
    audit.record(db, action="partner.update", user_id=actor.id, email=actor.email, object_type="partner",
                 object_id=p.id, before=before, after=_snapshot(p, *PARTNER_COLS),
                 summary=f"Sửa đối tác {p.code} – {p.name}", ip=ip)
    db.commit()
    return p


def remove_partner(db: Session, actor: User, partner_id: int, reason: str | None, ip: str | None = None) -> None:
    get_partner(db, partner_id)
    trash.soft_delete(db, actor, "partner", partner_id, reason, ip)


# ----- tài khoản ngân hàng của đối tác -----

def _fix_default(db: Session, partner_id: int, prefer_id: int | None = None) -> None:
    """Mỗi đối tác có đúng một tài khoản mặc định nếu có tài khoản nào."""
    accounts = list(db.scalars(select(PartnerAccount).where(PartnerAccount.partner_id == partner_id,
                                                           PartnerAccount.deleted_at.is_(None)).order_by(PartnerAccount.id)))
    if not accounts:
        return
    keep = next((a for a in accounts if a.id == prefer_id), None) or next((a for a in accounts if a.is_default), accounts[0])
    for a in accounts:
        want = a.id == keep.id
        if a.is_default != want:
            a.is_default = want


def _check_account(data: dict, *, creating: bool) -> dict:
    out: dict = {}
    if creating or "account_no" in data:
        no = _text(data.get("account_no"), "account_no", "Số tài khoản", 50)
        if not re.fullmatch(r"[0-9A-Za-z .\-]+", no or ""):
            raise rule("account_bad", "Số tài khoản không hợp lệ.", "Chỉ nhập chữ, số, khoảng trắng, dấu chấm hoặc gạch ngang.",
                       422, {"account_no": "Số tài khoản không hợp lệ."})
        out["account_no"] = no
    if creating or "bank_name" in data:
        out["bank_name"] = _text(data.get("bank_name"), "bank_name", "Ngân hàng", 200)
    if "is_default" in data:
        out["is_default"] = bool(data["is_default"])
    return out


def add_account(db: Session, actor: User, partner_id: int, data: dict, ip: str | None = None) -> PartnerAccount:
    p = get_partner(db, partner_id)
    fields = _check_account(data, creating=True)
    dup = db.scalar(select(PartnerAccount.id).where(PartnerAccount.partner_id == p.id, PartnerAccount.deleted_at.is_(None),
                                                    PartnerAccount.account_no == fields["account_no"],
                                                    PartnerAccount.bank_name == fields["bank_name"]))
    if dup:
        raise rule("account_taken", "Đối tác này đã có tài khoản đó ở ngân hàng đó.", "Sửa tài khoản đã có.", 409,
                   {"account_no": "Tài khoản đã có."})
    a = PartnerAccount(partner_id=p.id, created_by=actor.id, updated_by=actor.id, is_default=False,
                       **{k: v for k, v in fields.items() if k != "is_default"})
    db.add(a)
    db.flush()
    _fix_default(db, p.id, a.id if fields.get("is_default") else None)
    audit.record(db, action="partner.account_add", user_id=actor.id, email=actor.email, object_type="partner",
                 object_id=p.id, after=account_out(a), summary=f"Thêm tài khoản cho đối tác {p.code}", ip=ip)
    db.commit()
    return a


def _account(db: Session, account_id: int) -> PartnerAccount:
    a = db.get(PartnerAccount, account_id)
    if a is None or a.deleted_at is not None:
        raise not_found()
    get_partner(db, a.partner_id)
    return a


def update_account(db: Session, actor: User, account_id: int, data: dict, version: int | None,
                   ip: str | None = None) -> PartnerAccount:
    a = _account(db, account_id)
    check_version(a, version)
    fields = _check_account(data, creating=False)
    before = account_out(a)
    make_default = fields.pop("is_default", None)
    for k, v in fields.items():
        setattr(a, k, v)
    a.updated_by = actor.id
    db.flush()
    if make_default:
        _fix_default(db, a.partner_id, a.id)
    audit.record(db, action="partner.account_update", user_id=actor.id, email=actor.email, object_type="partner",
                 object_id=a.partner_id, before=before, after=account_out(a), summary="Sửa tài khoản đối tác", ip=ip)
    db.commit()
    return a


def remove_account(db: Session, actor: User, account_id: int, ip: str | None = None) -> None:
    a = _account(db, account_id)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    db.flush()
    _fix_default(db, a.partner_id)
    audit.record(db, action="partner.account_remove", user_id=actor.id, email=actor.email, object_type="partner",
                 object_id=a.partner_id, before=account_out(a), summary="Xoá tài khoản đối tác", ip=ip)
    db.commit()


# ---------- danh mục dùng chung ----------

CATALOG_COLS = ("kind", "code", "name", "value", "note", "sort_order", "active")


def item_out(i: CatalogItem) -> dict:
    return {"id": i.id, "kind": i.kind, "kind_name": CATALOG_KINDS.get(i.kind, i.kind), "code": i.code, "name": i.name,
            "value": i.value, "note": i.note, "sort_order": i.sort_order, "active": i.active, "version": i.version}


def list_catalog(db: Session, kind: str | None = None, include_inactive: bool = True) -> list[dict]:
    stmt = select(CatalogItem).where(CatalogItem.deleted_at.is_(None)).order_by(CatalogItem.kind, CatalogItem.sort_order,
                                                                                CatalogItem.id)
    if kind:
        stmt = stmt.where(CatalogItem.kind == kind)
    if not include_inactive:
        stmt = stmt.where(CatalogItem.active.is_(True))
    return [item_out(i) for i in db.scalars(stmt)]


def _item(db: Session, item_id: int) -> CatalogItem:
    i = db.get(CatalogItem, item_id)
    if i is None or i.deleted_at is not None:
        raise not_found()
    return i


def _check_item(kind: str, data: dict, *, creating: bool) -> dict:
    out: dict = {}
    if creating or "code" in data:
        out["code"] = _code(data.get("code"), "Mã")
    if creating or "name" in data:
        out["name"] = _text(data.get("name"), "name", "Tên", 300)
    if "note" in data or creating:
        out["note"] = _text(data.get("note"), "note", "Diễn giải", 500, required=False)
    if "value" in data or (creating and kind == "THUE"):
        raw = data.get("value")
        if raw in (None, ""):
            if kind == "THUE":
                raise rule("value_required", "Thuế cần có mức thuế (%).", "Nhập mức thuế, ví dụ 10.", 422, {"value": "Nhập mức thuế."})
            out["value"] = None
        else:
            try:
                number = int(raw)
            except (TypeError, ValueError):
                raise rule("value_bad", "Giá trị phải là số nguyên.", "Nhập số, ví dụ 1000 là 10%.", 422,
                           {"value": "Nhập số nguyên."}) from None
            if kind == "THUE" and not 0 <= number <= 10000:
                raise rule("value_bad", "Mức thuế phải từ 0 đến 100%.", "Nhập theo phần vạn (1000 = 10%).", 422,
                           {"value": "Từ 0 đến 10000."})
            out["value"] = number
    if "sort_order" in data:
        try:
            out["sort_order"] = int(data["sort_order"])
        except (TypeError, ValueError):
            raise rule("sort_bad", "Thứ tự phải là số.", "Nhập số nguyên.", 422, {"sort_order": "Nhập số."}) from None
    if "active" in data:
        out["active"] = bool(data["active"])
    return out


def create_item(db: Session, actor: User, kind: str, data: dict, ip: str | None = None) -> CatalogItem:
    if kind not in CATALOG_KINDS:
        raise rule("kind_bad", "Loại danh mục không hợp lệ.", "Chọn một loại có trong danh sách.", 422, {"kind": "Chọn loại danh mục."})
    fields = _check_item(kind, data, creating=True)
    if _code_taken(db, CatalogItem, fields["code"], kind=kind):
        raise rule("catalog_code_taken", f"Mã {fields['code']} đã có trong danh mục {CATALOG_KINDS[kind]}.", "Dùng mã khác.",
                   409, {"code": "Mã này đã có."})
    if "sort_order" not in fields:
        fields["sort_order"] = (db.scalar(select(func.max(CatalogItem.sort_order)).where(
            CatalogItem.kind == kind, CatalogItem.deleted_at.is_(None))) or 0) + 1
    i = CatalogItem(kind=kind, active=True, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(i)
    db.flush()
    audit.record(db, action="catalog.create", user_id=actor.id, email=actor.email, object_type="catalog_item",
                 object_id=i.id, after=_snapshot(i, *CATALOG_COLS), summary=f"Thêm {CATALOG_KINDS[kind]}: {i.name}", ip=ip)
    db.commit()
    return i


def update_item(db: Session, actor: User, item_id: int, data: dict, version: int | None, ip: str | None = None) -> CatalogItem:
    i = _item(db, item_id)
    check_version(i, version)
    data = {k: v for k, v in data.items() if k != "code"}          # mã không đổi sau khi tạo (hồ sơ cũ có thể đã dùng)
    fields = _check_item(i.kind, data, creating=False)
    before = _snapshot(i, *CATALOG_COLS)
    for k, v in fields.items():
        setattr(i, k, v)
    i.updated_by = actor.id
    audit.record(db, action="catalog.update", user_id=actor.id, email=actor.email, object_type="catalog_item",
                 object_id=i.id, before=before, after=_snapshot(i, *CATALOG_COLS),
                 summary=f"Sửa {CATALOG_KINDS.get(i.kind, i.kind)}: {i.name}", ip=ip)
    db.commit()
    return i


def remove_item(db: Session, actor: User, item_id: int, reason: str | None, ip: str | None = None) -> None:
    _item(db, item_id)
    trash.soft_delete(db, actor, "catalog_item", item_id, reason, ip)


# ---------- Thùng rác ----------

def _partner_restore_guard(db: Session, obj: Partner) -> None:
    if _code_taken(db, Partner, obj.code, exclude_id=obj.id):
        raise rule("restore_code_taken", f"Mã đối tác {obj.code} đã được đối tác khác dùng.", "Đổi mã của đối tác kia rồi khôi phục.", 409)


def _item_restore_guard(db: Session, obj: CatalogItem) -> None:
    if _code_taken(db, CatalogItem, obj.code, exclude_id=obj.id, kind=obj.kind):
        raise rule("restore_code_taken", f"Mã {obj.code} đã được mục khác dùng.", "Đổi mã của mục kia rồi khôi phục.", 409)


def register_trash_types() -> None:
    trash.register(trash.TrashType(
        name="partner", label="Đối tác", model=Partner, describe=lambda o: f"{o.code} – {o.name}",
        project_column=None, restore_action="qltc.edit", restore_guard=_partner_restore_guard))
    trash.register(trash.TrashType(
        name="catalog_item", label="Mục danh mục QLTC", model=CatalogItem,
        describe=lambda o: f"{CATALOG_KINDS.get(o.kind, o.kind)}: {o.name}",
        project_column=None, restore_action="qltc.edit", restore_guard=_item_restore_guard))


register_trash_types()
