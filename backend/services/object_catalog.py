"""Danh mục công việc và nhập danh mục từ file Excel của Bravo (03/12/2026).

- Danh mục công việc: cây nhóm (`WorkGroup`) và công việc/vật tư (`WorkItem`). Không xoá, chỉ ngừng dùng.
- `import_workbook`: nhập đối tượng (nhà cung cấp, thầu phụ) và công việc từ file `AZB_DATA_NGUON_NCC_VATTU`. Chạy lại
  nhiều lần không sinh trùng (khoá theo mã); không xoá gì có sẵn.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Partner, PartnerAccount, User, WorkGroup, WorkItem
from ..pagination import PageParams, like_pattern, paginate
from . import audit
from .common import check_version, not_found, rule
from .qltc_catalog import _GROUP_KIND, _code_taken

COST_TYPES = {"CPC": "Chi phí chung", "BPTC": "Biện pháp thi công", "VL": "Vật liệu", "NC": "Nhân công", "MTC": "Máy thi công",
              "BCH": "Ban chỉ huy", "TP": "Thầu phụ"}
ITEM_KINDS = {"NVL": "Vật tư", "TB": "Thiết bị", "DV": "Dịch vụ"}


# ---------- cây nhóm ----------

def work_tree(db: Session) -> dict:
    """Nhóm kèm tổng số công việc (gồm cả nhóm con) và số công việc chưa vào nhóm nào."""
    groups = list(db.scalars(select(WorkGroup).order_by(WorkGroup.sort_order, WorkGroup.code)))
    direct = dict(db.execute(select(WorkItem.group_code, func.count()).where(WorkItem.deleted_at.is_(None))
                             .group_by(WorkItem.group_code)).all())
    children: dict[str | None, list[WorkGroup]] = {}
    for g in groups:
        children.setdefault(g.parent_code, []).append(g)
    totals: dict[str, int] = {}

    def total(code: str) -> int:
        if code not in totals:
            totals[code] = direct.get(code, 0) + sum(total(c.code) for c in children.get(code, []))
        return totals[code]

    return {"groups": [{"code": g.code, "name": g.name, "level": g.level, "parent": g.parent_code, "cost_type": g.cost_type,
                        "count": total(g.code)} for g in groups],
            "ungrouped": direct.get(None, 0)}


def _subtree(db: Session, code: str) -> list[str]:
    parent_of = {c: p for c, p in db.execute(select(WorkGroup.code, WorkGroup.parent_code)).all()}
    out = {code}
    changed = True
    while changed:
        changed = False
        for c, p in parent_of.items():
            if p in out and c not in out:
                out.add(c)
                changed = True
    return sorted(out)


def item_out(i: WorkItem) -> dict:
    return {"id": i.id, "code": i.code, "name": i.name, "unit": i.unit, "group_code": i.group_code, "cost_type": i.cost_type,
            "cost_type_name": COST_TYPES.get(i.cost_type or "", i.cost_type), "item_kind": i.item_kind,
            "item_kind_name": ITEM_KINDS.get(i.item_kind or "", i.item_kind), "path": i.path, "active": i.active, "version": i.version}


def list_items(db: Session, params: PageParams, group: str | None = None, q: str | None = None,
               include_inactive: bool = True) -> tuple[list[dict], int]:
    stmt = select(WorkItem).where(WorkItem.deleted_at.is_(None)).order_by(WorkItem.code)
    if group == "-":
        stmt = stmt.where(WorkItem.group_code.is_(None))
    elif group:
        stmt = stmt.where(WorkItem.group_code.in_(_subtree(db, group)))
    if not include_inactive:
        stmt = stmt.where(WorkItem.active.is_(True))
    if q and q.strip():
        like = like_pattern(q.strip())
        stmt = stmt.where(WorkItem.code.ilike(like, escape="\\") | WorkItem.name.ilike(like, escape="\\"))
    rows, total = paginate(db, stmt, params)
    return [item_out(i) for i in rows], total


# ---------- thêm, sửa ----------

def _fields(db: Session, data: dict, *, creating: bool) -> dict:
    out: dict = {}
    if creating or "code" in data:
        code = (data.get("code") or "").strip().upper()
        if not code or len(code) > 40 or " " in code:
            raise rule("code_bad", "Mã công việc không hợp lệ.", "Nhập 1–40 ký tự, không có khoảng trắng.", 422,
                       {"code": "Mã không hợp lệ."})
        out["code"] = code
    if creating or "name" in data:
        name = (data.get("name") or "").strip()
        if not name or len(name) > 400:
            raise rule("name_bad", "Cần nhập tên công việc (tối đa 400 ký tự).", "Nhập tên rồi lưu lại.", 422,
                       {"name": "Nhập tên công việc."})
        out["name"] = name
    for field, maximum in (("unit", 30),):
        if creating or field in data:
            value = (data.get(field) or "").strip() or None
            if value and len(value) > maximum:
                raise rule(f"{field}_long", "Đơn vị tính dài quá 30 ký tự.", "Rút gọn rồi lưu lại.", 422, {field: "Tối đa 30 ký tự."})
            out[field] = value
    if "group_code" in data:
        group = (data.get("group_code") or "").strip() or None
        if group and db.scalar(select(WorkGroup.id).where(WorkGroup.code == group)) is None:
            raise rule("group_bad", "Nhóm công việc không tồn tại.", "Chọn nhóm có trong cây bên trái.", 422,
                       {"group_code": "Chọn nhóm có sẵn."})
        out["group_code"] = group
    if "cost_type" in data:
        cost = (data.get("cost_type") or "").strip().upper() or None
        if cost and cost not in COST_TYPES:
            raise rule("cost_type_bad", "Loại chi phí không hợp lệ.", "Chọn một loại trong danh sách.", 422, {"cost_type": "Chọn loại chi phí."})
        out["cost_type"] = cost
    if "active" in data:
        out["active"] = bool(data["active"])
    return out


COLS = ("code", "name", "unit", "group_code", "cost_type", "active")


def create_item(db: Session, actor: User, data: dict, ip: str | None = None) -> WorkItem:
    fields = _fields(db, data, creating=True)
    if _code_taken(db, WorkItem, fields["code"]):
        raise rule("work_code_taken", f"Mã {fields['code']} đã có.", "Dùng mã khác hoặc sửa công việc đã có.", 409, {"code": "Mã này đã có."})
    item = WorkItem(created_by=actor.id, updated_by=actor.id, active=True, **fields)
    db.add(item)
    db.flush()
    audit.record(db, action="work_item.create", user_id=actor.id, email=actor.email, object_type="work_item", object_id=item.id,
                 after={c: getattr(item, c) for c in COLS}, summary=f"Thêm công việc {item.code} – {item.name}", ip=ip)
    db.commit()
    return item


def update_item(db: Session, actor: User, item_id: int, data: dict, version: int | None, ip: str | None = None) -> WorkItem:
    item = db.get(WorkItem, item_id)
    if item is None or item.deleted_at is not None:
        raise not_found()
    check_version(item, version)
    fields = _fields(db, data, creating=False)
    if "code" in fields and fields["code"] != item.code and _code_taken(db, WorkItem, fields["code"], exclude_id=item.id):
        raise rule("work_code_taken", f"Mã {fields['code']} đã có.", "Dùng mã khác.", 409, {"code": "Mã này đã có."})
    before = {c: getattr(item, c) for c in COLS}
    for k, v in fields.items():
        setattr(item, k, v)
    item.updated_by = actor.id
    audit.record(db, action="work_item.update", user_id=actor.id, email=actor.email, object_type="work_item", object_id=item.id,
                 before=before, after={c: getattr(item, c) for c in COLS}, summary=f"Sửa công việc {item.code}", ip=ip)
    db.commit()
    return item


# ---------- nhập từ Excel ----------

def _s(value: Any, maximum: int | None = None) -> str | None:
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    return text[:maximum] if maximum else text


def _rows(ws) -> list[dict]:
    it = ws.iter_rows(values_only=True)
    head = next(it)
    return [dict(zip(head, r)) for r in it if any(v is not None for v in r)]


def import_workbook(db: Session, path: str) -> dict:
    """Nhập đối tượng và danh mục công việc từ file Excel; trả về số lượng thêm mới và cập nhật."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ncc = _rows(wb["NCC_MASTER"])
        groups = _rows(wb["DM_NHOM_VT"])
        items = _rows(wb["VT_MASTER"])
    finally:
        wb.close()
    result = {"partners_new": 0, "partners_updated": 0, "accounts_new": 0, "groups": 0, "items_new": 0, "items_updated": 0}

    # --- đối tượng ---
    have = {p.code: p for p in db.scalars(select(Partner).where(Partner.deleted_at.is_(None)))}
    with_account = {a for (a,) in db.execute(select(PartnerAccount.partner_id).where(PartnerAccount.deleted_at.is_(None))).all()}
    for r in ncc:
        code = _s(r.get("ma_ncc"), 30)
        name = _s(r.get("ten_ncc_chuan"), 300)
        if not code or not name:
            continue
        group = _s(r.get("nhom_ncc"), 10)
        note_parts = []
        if r.get("trung_mst_voi") and r.get("ban_ghi_chinh") == "Không":
            note_parts.append(f"Trùng mã số thuế với {r['trung_mst_voi']}")
        if r.get("ghi_chu_qc"):
            note_parts.append(str(r["ghi_chu_qc"]))
        fields = dict(
            name=name, kind=_GROUP_KIND.get(group or "", "NCC"), group_code=group, address=_s(r.get("dia_chi"), 500),
            tax_code=_s(r.get("mst"), 30), object_type=_s(r.get("loai_doi_tuong"), 30), legal_form=_s(r.get("loai_hinh_dn"), 60),
            province=_s(r.get("tinh_moi_2025"), 100), contact=_s(r.get("nguoi_lien_he"), 200), phone=_s(r.get("dien_thoai"), 60),
            bravo_id=r.get("bravo_id") if isinstance(r.get("bravo_id"), int) else None,
            note=_s("; ".join(note_parts), 1000))
        p = have.get(code)
        if p is None:
            p = Partner(code=code, active=True, **fields)
            db.add(p)
            have[code] = p
            result["partners_new"] += 1
        else:
            for k, v in fields.items():
                setattr(p, k, v)
            result["partners_updated"] += 1
        db.flush()
        account_no = _s(r.get("so_tai_khoan"), 50)
        if account_no and p.id not in with_account:
            bank = _s(r.get("ngan_hang"), 120) or (f"Chưa rõ (mã Bravo {r['ma_nh_bravo']})" if r.get("ma_nh_bravo") else "Chưa rõ")
            branch = _s(r.get("chi_nhanh_nh"), 70)
            db.add(PartnerAccount(partner_id=p.id, account_no=account_no, bank_name=f"{bank} - {branch}" if branch else bank,
                                  is_default=True))
            with_account.add(p.id)
            result["accounts_new"] += 1

    # --- nhóm công việc ---
    known = {g.code: g for g in db.scalars(select(WorkGroup))}
    for n, r in enumerate(groups):
        code = _s(r.get("ma_nhom"), 30)
        if not code:
            continue
        vals = dict(name=_s(r.get("ten_nhom"), 300) or code, level=int(r.get("cap") or 1), parent_code=_s(r.get("ma_nhom_cha"), 30),
                    cost_type=_s(r.get("loai_chi_phi"), 10), sort_order=n)
        g = known.get(code)
        if g is None:
            db.add(WorkGroup(code=code, **vals))
        else:
            for k, v in vals.items():
                setattr(g, k, v)
        result["groups"] += 1
    db.flush()
    group_codes = {_s(r.get("ma_nhom")) for r in groups}

    # --- công việc ---
    existing = {i.code: i for i in db.scalars(select(WorkItem).where(WorkItem.deleted_at.is_(None)))}
    for r in items:
        code = _s(r.get("ma_vt"), 40)
        name = _s(r.get("ten_vt"), 400) or code      # vài dòng Bravo không có tên: tạm dùng mã làm tên
        if not code:
            continue
        parent = _s(r.get("ma_nhom_cha")) if _s(r.get("ma_nhom_cha")) in group_codes else (
            _s(r.get("ma_nhom_cha_theo_ma")) if _s(r.get("ma_nhom_cha_theo_ma")) in group_codes else None)
        fields = dict(name=name, unit=_s(r.get("dvt_chuan"), 30), group_code=parent, cost_type=_s(r.get("loai_chi_phi"), 10),
                      item_kind=_s(r.get("nhom_vt"), 10), path=_s(r.get("duong_dan"), 500),
                      bravo_id=r.get("id_bravo") if isinstance(r.get("id_bravo"), int) else None,
                      active=r.get("dang_su_dung") != "Không")
        i = existing.get(code)
        if i is None:
            db.add(WorkItem(code=code, **fields))
            result["items_new"] += 1
        else:
            for k, v in fields.items():
                setattr(i, k, v)
            result["items_updated"] += 1
    audit.record(db, action="catalog.import_excel", summary=f"Nhập danh mục đối tượng và công việc từ Excel: {result}")
    db.commit()
    return result
