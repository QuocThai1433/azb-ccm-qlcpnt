"""Định mức nội bộ AZB (spec 024): nạp từ file Excel master và tra cứu (chỉ xem).

`import_workbook` đọc 7 trang: 02 bộ môn, 03 WBS, 04 loại công tác, 05 mã định mức, 06 tài nguyên, 09 công thức, 10 đơn vị.
Bỏ qua dự án, nhà cung cấp, giá (dữ liệu mẫu). Chạy lại nhiều lần không sinh trùng (khoá theo mã gốc); không xoá gì có sẵn.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (Norm, NormDiscipline, NormRecipe, NormResource, NormUnit, NormWbs, NormWorkType)
from ..pagination import PageParams, paginate
from . import audit
from .common import not_found, rule

STATUS_NAMES = {"OK": "Tính giá được", "LUMP_SUM": "Thầu phụ trọn gói"}
RES_TYPES = {"VT": "Vật tư", "NC": "Nhân công", "MTC": "Máy thi công"}

SHEETS = {"units": "10_UNIT_MASTER", "disciplines": "02_DISCIPLINE_MASTER", "work_types": "04_WORK_TYPE_MASTER",
          "wbs": "03_WBS_MASTER", "norms": "05_NORM_MASTER", "resources": "06_RESOURCE_MASTER", "recipes": "09_RECIPE_MASTER"}


# ---------- nhập từ Excel ----------

def _s(value: Any, maximum: int | None = None) -> str | None:
    text = str(value).strip() if value is not None else ""
    if not text:
        return None
    return text[:maximum] if maximum else text


def _num(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip().replace(",", "."))
    except ValueError:
        return None


def _int(value: Any) -> int | None:
    n = _num(value)
    return int(n) if n is not None else None


def _rows(ws, key: str) -> list[dict]:
    """Dòng tiêu đề là dòng đầu tiên có ô `key` (file có vài dòng giới thiệu phía trên). Bỏ dòng trống và dòng TỔNG."""
    it = ws.iter_rows(values_only=True)
    head = None
    for row in it:
        if key in row:
            head = row
            break
    if head is None:
        raise rule("norm_sheet_bad", f"Trang \"{ws.title}\" không có cột {key}.",
                   "Dùng đúng file AZB_DINHMUC_MASTER_STRUCTURE (bản v4 trở lên).", 422)
    out = []
    for r in it:
        d = dict(zip(head, r))
        k = d.get(key)
        if k is None or str(k).strip().upper() == "TỔNG":
            continue
        out.append(d)
    return out


def _upsert(db: Session, model, existing: dict, code: str, fields: dict, counts: dict, name: str) -> None:
    obj = existing.get(code)
    if obj is None:
        obj = model(code=code, **fields)
        db.add(obj)
        existing[code] = obj
        counts[f"{name}_new"] += 1
    else:
        for k, v in fields.items():
            setattr(obj, k, v)
        counts[f"{name}_updated"] += 1


def import_workbook(db: Session, path: str) -> dict:
    """Nạp bộ lõi định mức; trả về số mới/cập nhật từng loại và số dòng công thức bị bỏ (mã lạ)."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        missing = [name for name in SHEETS.values() if name not in wb.sheetnames]
        if missing:
            raise rule("norm_sheet_missing", f"File thiếu trang: {', '.join(missing)}.",
                       "Dùng đúng file AZB_DINHMUC_MASTER_STRUCTURE (bản v4 trở lên).", 422)
        data = {k: _rows(wb[name], key) for (k, name), key in zip(SHEETS.items(), (
            "UNIT_ID", "DISC_ID", "WT_ID", "WBS_ID", "NORM_CODE", "RES_CODE", "RECIPE_ID"))}
    finally:
        wb.close()
    kinds = ("units", "disciplines", "work_types", "wbs", "norms", "resources", "recipes")
    counts = {f"{k}_{s}": 0 for k in kinds for s in ("new", "updated")}
    counts["recipes_skipped"] = 0

    def load(model):
        return {o.code: o for o in db.scalars(select(model))}

    have = load(NormUnit)
    for r in data["units"]:
        code = _s(r["UNIT_ID"], 10)
        if code:
            _upsert(db, NormUnit, have, code, dict(
                unit_code=_s(r.get("UNIT_CODE"), 30) or code, name=_s(r.get("Tên tiếng Việt"), 100) or code,
                name_en=_s(r.get("Tên tiếng Anh"), 100), kind=_s(r.get("Loại"), 30), base_unit=_s(r.get("Base Unit"), 30),
                factor=_num(r.get("Hệ số quy đổi")), note=_s(r.get("Ghi chú"), 300)), counts, "units")

    have = load(NormDiscipline)
    for r in data["disciplines"]:
        code = _s(r["DISC_ID"], 10)
        if code:
            _upsert(db, NormDiscipline, have, code, dict(
                pt_qs_code=_s(r.get("PT_QS Code"), 20), disc_code=_s(r.get("DISC_CODE"), 40),
                name=_s(r.get("Tên tiếng Việt"), 200) or code, name_en=_s(r.get("Tên tiếng Anh"), 200),
                phase=_s(r.get("Nhóm giai đoạn"), 100), note=_s(r.get("Ghi chú"), 300)), counts, "disciplines")

    have = load(NormWorkType)
    for r in data["work_types"]:
        code = _s(r["WT_ID"], 10)
        if code:
            _upsert(db, NormWorkType, have, code, dict(
                wt_code=_s(r.get("WT_CODE"), 20), name=_s(r.get("Tên tiếng Việt"), 200) or code,
                name_en=_s(r.get("Tên tiếng Anh"), 200), form=_s(r.get("Hình thức"), 30)), counts, "work_types")

    have = load(NormWbs)
    for r in data["wbs"]:
        code = _s(r["WBS_ID"], 10)
        if code:
            _upsert(db, NormWbs, have, code, dict(
                wbs_code=_s(r.get("WBS_CODE (MSVT Group)"), 80), name=_s(r.get("Tên WBS tiếng Việt"), 300) or code,
                discipline_code=_s(r.get("DISC_ID"), 10), work_type_code=_s(r.get("WT_ID"), 10),
                note=_s(r.get("Ghi chú"), 300)), counts, "wbs")

    have = load(Norm)
    for r in data["norms"]:
        code = _s(r["NORM_CODE"], 40)
        if code:
            _upsert(db, Norm, have, code, dict(
                status=_s(r.get("STATUS"), 20) or "OK", discipline_code=_s(r.get("DISC_ID"), 10),
                work_type_code=_s(r.get("WT_ID"), 10), wbs_code=_s(r.get("WBS_ID"), 10), unit_code=_s(r.get("UNIT_ID"), 10),
                description=_s(r.get("Mô tả công tác"), 500) or code, unit_text=_s(r.get("Đơn vị"), 30)), counts, "norms")

    have = load(NormResource)
    for r in data["resources"]:
        code = _s(r["RES_CODE"], 40)
        if code:
            _upsert(db, NormResource, have, code, dict(
                name=_s(r.get("Tên tài nguyên"), 500) or code, unit_code=_s(r.get("UNIT_ID"), 10),
                unit_text=_s(r.get("Đơn vị"), 30), res_type=(_s(r.get("Type (VT/NC/MTC)"), 5) or "VT").upper(),
                material_group=_s(r.get("Nhóm vật tư"), 100), supply_package=_s(r.get("Gói cung ứng"), 100),
                lead_time_days=_int(r.get("Lead Time (ngày)"))), counts, "resources")
    db.flush()

    norm_codes, res_codes = set(db.scalars(select(Norm.code))), set(db.scalars(select(NormResource.code)))
    by_source = {o.source_id: o for o in db.scalars(select(NormRecipe))}
    for r in data["recipes"]:
        sid = _int(r["RECIPE_ID"])
        norm, res, qty = _s(r.get("NORM_CODE"), 40), _s(r.get("RES_CODE"), 40), _num(r.get("Định mức (NORM_QTY)"))
        if sid is None or norm not in norm_codes or res not in res_codes or qty is None or qty < 0:
            counts["recipes_skipped"] += 1          # mã lạ hoặc số lượng sai: bỏ, không chặn cả đợt nạp
            continue
        fields = dict(norm_code=norm, res_code=res, res_type=(_s(r.get("TYPE"), 5) or "VT").upper(), qty=qty,
                      waste=max(_num(r.get("Hao hụt (WASTE)")) or 0.0, 0.0), unit_text=_s(r.get("Đơn vị"), 30))
        obj = by_source.get(sid)
        if obj is None:
            db.add(NormRecipe(source_id=sid, **fields))
            counts["recipes_new"] += 1
        else:
            for k, v in fields.items():
                setattr(obj, k, v)
            counts["recipes_updated"] += 1
    audit.record(db, action="norms.import_excel", summary=f"Nạp định mức từ Excel: {counts}")
    db.commit()
    return counts


# ---------- tra cứu ----------

def tree(db: Session) -> dict:
    """Bộ môn kèm số mã định mức, nhóm theo giai đoạn; kèm danh sách loại công tác để lọc."""
    counts = dict(db.execute(select(Norm.discipline_code, func.count()).group_by(Norm.discipline_code)).all())
    disciplines = list(db.scalars(select(NormDiscipline).order_by(NormDiscipline.code)))
    types = list(db.scalars(select(NormWorkType).order_by(NormWorkType.code)))
    return {
        "disciplines": [{"code": d.code, "name": d.name, "phase": d.phase, "count": counts.get(d.code, 0)} for d in disciplines],
        "work_types": [{"code": w.code, "name": f"{w.wt_code} · {w.name}" if w.wt_code else w.name, "form": w.form} for w in types],
        "statuses": [{"code": k, "name": v} for k, v in STATUS_NAMES.items()],
        "totals": {"norms": sum(counts.values()), "resources": db.scalar(select(func.count()).select_from(NormResource)) or 0,
                   "recipes": db.scalar(select(func.count()).select_from(NormRecipe)) or 0},
    }


def _unit_name(units: dict, unit_id: str | None, text: str | None) -> str | None:
    u = units.get(unit_id or "")
    return (u.unit_code if u else None) or text


def list_norms(db: Session, params: PageParams, discipline: str | None = None, work_type: str | None = None,
               status: str | None = None, q: str | None = None) -> tuple[list[dict], int]:
    stmt = select(Norm).order_by(Norm.code)
    if discipline:
        stmt = stmt.where(Norm.discipline_code == discipline)
    if work_type:
        stmt = stmt.where(Norm.work_type_code == work_type)
    if status:
        stmt = stmt.where(Norm.status == status)
    if q and q.strip():
        # SQLite chỉ so khớp hoa/thường với chữ không dấu ("Ép" không khớp "ép"), nên lọc từ khoá bằng Python
        # (khoảng vài trăm mã định mức, đủ nhanh).
        needle = q.strip().casefold()
        hits = [c for c, d in db.execute(select(Norm.code, Norm.description)) if needle in c.casefold() or needle in d.casefold()]
        stmt = stmt.where(Norm.code.in_(hits))
    rows, total = paginate(db, stmt, params)
    codes = [n.code for n in rows]
    lines: dict[str, dict[str, int]] = {}
    if codes:
        for norm_code, res_type, n in db.execute(select(NormRecipe.norm_code, NormRecipe.res_type, func.count())
                                                 .where(NormRecipe.norm_code.in_(codes)).group_by(NormRecipe.norm_code, NormRecipe.res_type)):
            lines.setdefault(norm_code, {})[res_type] = n
    return [{"code": n.code, "description": n.description, "unit": n.unit_text, "status": n.status,
             "status_name": STATUS_NAMES.get(n.status, n.status), "discipline_code": n.discipline_code,
             "work_type_code": n.work_type_code, "wbs_code": n.wbs_code,
             "lines": {t: lines.get(n.code, {}).get(t, 0) for t in RES_TYPES}} for n in rows], total


def norm_detail(db: Session, code: str) -> dict:
    """Một mã định mức và các dòng công thức (tài nguyên, định mức, hao hụt, hệ số)."""
    norm = db.scalar(select(Norm).where(Norm.code == code))
    if norm is None:
        raise not_found()
    units = {u.code: u for u in db.scalars(select(NormUnit))}
    disc = db.scalar(select(NormDiscipline).where(NormDiscipline.code == norm.discipline_code))
    wt = db.scalar(select(NormWorkType).where(NormWorkType.code == norm.work_type_code))
    wbs = db.scalar(select(NormWbs).where(NormWbs.code == norm.wbs_code))
    recipes = db.execute(select(NormRecipe, NormResource).join(NormResource, NormResource.code == NormRecipe.res_code)
                         .where(NormRecipe.norm_code == code).order_by(NormRecipe.source_id)).all()
    return {
        "code": norm.code, "description": norm.description, "status": norm.status, "status_name": STATUS_NAMES.get(norm.status, norm.status),
        "unit": _unit_name(units, norm.unit_code, norm.unit_text),
        "discipline": disc.name if disc else None, "work_type": wt.name if wt else None, "wbs": wbs.name if wbs else None,
        "lines": [{"res_code": rc.res_code, "name": res.name, "type": rc.res_type, "type_name": RES_TYPES.get(rc.res_type, rc.res_type),
                   "qty": rc.qty, "waste": rc.waste, "factor": round(rc.factor, 6), "unit": rc.unit_text or res.unit_text}
                  for rc, res in recipes],
    }
