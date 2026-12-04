"""Kế hoạch dòng tiền từ BOQ và tiến độ tổng (spec 023).

Phần đầu file là **hàm thuần** (không đụng CSDL): chia tiền của từng hạng mục theo đường cong chữ S qua các tuần
(thứ Hai–Chủ nhật, dùng `weeks.py`), cộng lại thành dòng tiền thu và chi. Tuần, kỳ, tháng không lưu (TC-G6), luôn tính khi đọc.

Toàn bộ tính bằng **số nguyên**: đường cong `F(x) = 3x² − 2x³` với `x = a/D` cho `T × F = T × (3a²D − 2a³) / D³`,
làm tròn xuống ở mỗi mốc luỹ kế; vì luỹ kế tại `D` đúng bằng `T` nên tuần cuối nhận phần dư và tổng các tuần luôn bằng `T`.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from . import weeks

MODES = ("week", "period", "month")


def cum(total: int, a: int, d: int) -> int:
    """Tiền luỹ kế sau `a` ngày trong tổng `d` ngày (đường cong S đối xứng). `0 ≤ a ≤ d`, `d ≥ 1`."""
    a = max(0, min(a, d))
    return total * (3 * a * a * d - 2 * a * a * a) // (d * d * d)


def spread(total: int, start: date, end: date) -> dict[date, int]:
    """Chia `total` cho các tuần giao với khoảng `[start, end]` (tính cả hai đầu). Khoá = thứ Hai của tuần."""
    if end < start:
        raise ValueError("end < start")
    if total == 0:
        return {}
    days = (end - start).days + 1
    out: dict[date, int] = {}
    monday = weeks.monday_of(start)
    while monday <= end:
        first = max(monday, start)                                  # ngày đầu của phần giao
        last = min(monday + timedelta(days=6), end)                 # ngày cuối của phần giao
        before = (first - start).days                               # số ngày đã qua trước phần giao
        through = (last - start).days + 1                           # số ngày đã qua tính đến hết phần giao
        amount = cum(total, through, days) - cum(total, before, days)
        if amount:
            out[monday] = amount
        monday += timedelta(days=7)
    return out


@dataclass
class ItemFlow:
    """Một hạng mục: khoảng ngày và tổng thu, chi của nó (VND)."""
    code: str
    start: date
    end: date
    revenue: int
    cost: int


def build(items: list[ItemFlow]) -> dict[str, dict[date, int]]:
    """Cộng dòng tiền các hạng mục. Thu và chi cùng lịch của hạng mục (Q23-2)."""
    revenue: dict[date, int] = defaultdict(int)
    cost: dict[date, int] = defaultdict(int)
    for it in items:
        for monday, v in spread(it.revenue, it.start, it.end).items():
            revenue[monday] += v
        for monday, v in spread(it.cost, it.start, it.end).items():
            cost[monday] += v
    return {"revenue": dict(revenue), "cost": dict(cost)}


def _label(mode: str, key: str, p1_start: date | None) -> dict:
    if mode == "week":
        d = date.fromisoformat(key)
        return {"key": key, "start": d.isoformat(), "end": (d + timedelta(days=6)).isoformat()}
    if mode == "month":
        return {"key": key, "start": f"{key}-01", "end": None}
    k = int(key[1:])
    if p1_start is None or k == 0:
        return {"key": key, "start": None, "end": None}
    s, e = weeks.period_bounds(p1_start, k)
    return {"key": key, "start": s.isoformat(), "end": e.isoformat()}


def series(flows: dict[str, dict[date, int]], mode: str, p1_start: date | None = None) -> dict:
    """Dãy theo `week | period | month`: thu, chi, thuần (= thu − chi) và luỹ kế thuần, kèm các chỉ số dẫn xuất.

    Khoảng trống giữa các tuần có tiền vẫn được điền 0 để biểu đồ liên tục (chế độ tuần).
    """
    if mode not in MODES:
        raise ValueError(mode)
    rev, cost = flows["revenue"], flows["cost"]
    all_weeks = sorted(set(rev) | set(cost))
    if all_weeks and mode == "week":                                # lấp tuần trống
        full, cur = [], all_weeks[0]
        while cur <= all_weeks[-1]:
            full.append(cur)
            cur += timedelta(days=7)
        all_weeks = full
    r = weeks.aggregate({w: rev.get(w, 0) for w in all_weeks}, mode, p1_start)
    c = weeks.aggregate({w: cost.get(w, 0) for w in all_weeks}, mode, p1_start)
    keys = list(dict.fromkeys(                                       # giữ thứ tự thời gian
        {"week": w.isoformat(), "month": weeks.month_key(w),
         "period": f"K{weeks.week_period(p1_start, w) or 0}" if p1_start else "K0"}[mode] for w in all_weeks))
    rows, running = [], 0
    for key in keys:
        net = r.get(key, 0) - c.get(key, 0)
        running += net
        rows.append({**_label(mode, key, p1_start), "revenue": r.get(key, 0), "cost": c.get(key, 0), "net": net, "cumulative": running})
    total_rev, total_cost = sum(rev.values()), sum(cost.values())
    return {"mode": mode, "rows": rows, "totals": {"revenue": total_rev, "cost": total_cost, "net": total_rev - total_cost},
            "peaks": peaks(rows)}


def peaks(rows: list[dict]) -> dict:
    """Vốn phải ứng trước cao nhất (thuần luỹ kế thấp nhất, chỉ tính khi âm) và kỳ chi cao nhất."""
    low = min(rows, key=lambda x: x["cumulative"], default=None)
    top_cost = max(rows, key=lambda x: x["cost"], default=None)
    return {
        "funding": {"amount": -low["cumulative"], "at": low["key"]} if low and low["cumulative"] < 0 else None,
        "cost_peak": {"amount": top_cost["cost"], "at": top_cost["key"]} if top_cost and top_cost["cost"] > 0 else None,
    }


# =====================================================================================
# Phần có CSDL: nhập file hai trang tính, đọc, đối chiếu, xuất Excel
# =====================================================================================
import io  # noqa: E402
from typing import Any  # noqa: E402

from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Font  # noqa: E402
from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from .. import money  # noqa: E402
from ..cost_codes import STATUS_CLOSED  # noqa: E402
from ..errors import AppError  # noqa: E402
from ..models import (CashflowBoqLine, CashflowItem, CashflowPlan, ImportBatch, Norm, NormDiscipline, NormRecipe, Project, User)  # noqa: E402
from . import audit, b1, excel_import, files, trash  # noqa: E402
from .common import not_found, rule  # noqa: E402
from .excel_import import Parsed, RowError  # noqa: E402

BOQ_SHEETS = ["BOQ"]
ITEM_SHEETS = ["Tiến độ tổng", "Tien do tong", "Tiến độ"]
# (khoá, tiêu đề, bắt buộc). Cột TẠM như mọi tệp mẫu khác (Q4): đổi cột chỉ cần sửa hai hằng này.
BOQ_COLUMNS = [("code", "Mã hạng mục", True), ("seq", "STT", False), ("name", "Nội dung", True), ("unit", "ĐVT", False),
               ("qty", "Khối lượng", True), ("rev_price", "Đơn giá CĐT", False), ("cost_price", "Đơn giá ngân sách", False),
               ("rev_amount", "Thành tiền CĐT", False), ("cost_amount", "Thành tiền ngân sách", False),
               ("norm_code", "Mã định mức", False)]
ITEM_COLUMNS = [("code", "Mã hạng mục", True), ("name", "Tên hạng mục", False), ("start", "Bắt đầu", True), ("end", "Kết thúc", True)]
MAX_ITEMS = 500
KIND = "cashflow"
OWNER = "cashflow_plan"


def _col(sheet: str, column: str) -> str:
    return f"{sheet} · {column}"


def _parse_date(raw: str) -> date | None:
    text = (raw or "").strip()
    if not text:
        return None
    head = text.split(" ")[0].split("T")[0]
    try:
        if "/" in head:
            d, m, y = head.split("/")
            return date(int(y), int(m), int(d))
        return date.fromisoformat(head)
    except (ValueError, TypeError):
        return None


def validate(project: Project, items_p: Parsed, boq_p: Parsed, norms: dict[str, dict] | None = None) -> tuple[list[dict], list[dict], list[RowError], list[str]]:
    """Kiểm cả hai trang, gom **mọi** lỗi theo dòng và theo trang (TC5). Không đụng CSDL.

    `norms` (khoá là mã định mức viết thường): dòng BOQ có mã khớp mà để trống Nội dung hoặc ĐVT thì kế thừa từ định mức (TC15, TC16);
    ô đã điền thì giữ nguyên."""
    norms = norms or {}
    errors: list[RowError] = list(items_p.errors) + list(boq_p.errors)
    warnings: list[str] = []
    s_item, s_boq = "Tiến độ tổng", "BOQ"
    ih = {k: h for k, h, _ in ITEM_COLUMNS}
    bh = {k: h for k, h, _ in BOQ_COLUMNS}

    if len(items_p.rows) > MAX_ITEMS:
        errors.append(RowError(1, s_item, f"Tối đa {MAX_ITEMS} hạng mục một tệp."))
    items: dict[str, dict] = {}
    for number, raw in items_p.rows:
        code = raw["code"].strip()
        ok = True
        if not code:
            errors.append(RowError(number, _col(s_item, ih["code"]), "Mã hạng mục không được để trống."))
            ok = False
        elif len(code) > 60:
            errors.append(RowError(number, _col(s_item, ih["code"]), "Mã hạng mục dài quá 60 ký tự."))
            ok = False
        elif code.casefold() in {c.casefold() for c in items}:
            first = next(v["row"] for c, v in items.items() if c.casefold() == code.casefold())
            errors.append(RowError(number, _col(s_item, ih["code"]), f"Mã hạng mục '{code}' bị trùng với dòng {first}."))
            ok = False
        start, end = _parse_date(raw["start"]), _parse_date(raw["end"])
        if start is None:
            errors.append(RowError(number, _col(s_item, ih["start"]), "Ngày bắt đầu trống hoặc sai định dạng (dd/mm/yyyy)."))
            ok = False
        if end is None:
            errors.append(RowError(number, _col(s_item, ih["end"]), "Ngày kết thúc trống hoặc sai định dạng (dd/mm/yyyy)."))
            ok = False
        if start and end and end < start:
            errors.append(RowError(number, _col(s_item, ih["end"]), "Ngày kết thúc không được trước ngày bắt đầu."))
            ok = False
        if ok:
            items[code] = {"row": number, "code": code, "name": raw["name"].strip()[:300], "start": start, "end": end}
            for label, d in (("bắt đầu", start), ("kết thúc", end)):
                if project.start_date and d < project.start_date and label == "bắt đầu":
                    warnings.append(f"Hạng mục {code} bắt đầu trước ngày khởi công của dự án.")
                if project.end_date and d > project.end_date and label == "kết thúc":
                    warnings.append(f"Hạng mục {code} kết thúc sau ngày hoàn thành dự kiến của dự án.")
    by_key = {c.casefold(): c for c in items}

    lines: list[dict] = []
    used: set[str] = set()
    for number, raw in boq_p.rows:
        ok = True
        code = raw["code"].strip()
        if not code:
            errors.append(RowError(number, _col(s_boq, bh["code"]), "Mã hạng mục không được để trống."))
            ok = False
        elif code.casefold() not in by_key:
            errors.append(RowError(number, _col(s_boq, bh["code"]), f"Mã hạng mục '{code}' không có trong trang Tiến độ tổng."))
            ok = False
        else:
            code = by_key[code.casefold()]
            used.add(code)
        name = raw["name"].strip()
        nm = norms.get(raw.get("norm_code", "").strip().casefold())
        inherited = False
        if not name and nm:
            name, inherited = nm["name"], True
        if not name:
            errors.append(RowError(number, _col(s_boq, bh["name"]), "Nội dung không được để trống (hoặc điền Mã định mức có trong Định mức để tự lấy)."))
            ok = False

        def num(key: str, parser, label: str):
            text = raw[key].strip()
            if not text:
                return None
            try:
                return parser(text, key)
            except AppError as e:
                errors.append(RowError(number, _col(s_boq, label), next(iter(e.fields.values()), e.message)))
                return False

        qty = num("qty", money.parse_milli, bh["qty"])
        if qty is None:
            errors.append(RowError(number, _col(s_boq, bh["qty"]), "Cần nhập khối lượng."))
            ok = False
        elif qty is False:
            ok = False
        rp, cp = num("rev_price", money.parse_vnd, bh["rev_price"]), num("cost_price", money.parse_vnd, bh["cost_price"])
        if rp is False or cp is False:
            ok = False
        if rp is None and cp is None:
            errors.append(RowError(number, _col(s_boq, bh["rev_price"]), "Cần ít nhất một đơn giá (CĐT hoặc ngân sách)."))
            ok = False
        norm_code = raw.get("norm_code", "").strip()
        if len(norm_code) > 40:
            errors.append(RowError(number, _col(s_boq, bh["norm_code"]), "Mã định mức dài quá 40 ký tự."))
            ok = False
        amounts = {"rev": 0, "cost": 0}
        if ok:
            for key, price, amount_key, label in (("rev", rp, "rev_amount", bh["rev_amount"]), ("cost", cp, "cost_amount", bh["cost_amount"])):
                amounts[key] = money.amount_of(qty, price or 0)
                given = num(amount_key, money.parse_vnd, label)
                if given is False:
                    ok = False
                elif given is not None and abs(given - amounts[key]) > 1:
                    errors.append(RowError(number, _col(s_boq, label),
                                           f"Thành tiền {given} lệch quá 1 đồng so với khối lượng × đơn giá = {amounts[key]}."))
                    ok = False
        if ok:
            lines.append({"row": number, "code": code, "seq": raw["seq"].strip()[:30], "name": name[:500],
                          "unit": (raw["unit"].strip() or (nm["unit"] if nm and nm["unit"] else ""))[:30] or None, "inherited": inherited
                          or (not raw["unit"].strip() and bool(nm and nm["unit"])), "qty": qty, "rev_price": rp or 0, "cost_price": cp or 0,
                          "rev_amount": amounts["rev"], "cost_amount": amounts["cost"], "norm_code": norm_code or None})
    for code, it in items.items():
        if code not in used:
            errors.append(RowError(it["row"], _col(s_item, ih["code"]), f"Hạng mục '{code}' chưa có dòng BOQ nào."))
    if not items_p.rows and not errors:
        errors.append(RowError(1, s_item, "Trang Tiến độ tổng chưa có hạng mục nào."))
    if not boq_p.rows and not errors:
        errors.append(RowError(1, s_boq, "Trang BOQ chưa có dòng nào."))
    return list(items.values()), lines, errors, warnings


def _norm_lookup(db: Session, wanted: set[str]) -> dict[str, dict]:
    """Định mức khớp với các mã (viết thường): { mã viết thường: { code, name, unit } }. Mã không có thì vắng mặt."""
    if not wanted:
        return {}
    return {n.code.casefold(): {"code": n.code, "name": n.description, "unit": n.unit_text}
            for n in db.scalars(select(Norm).where(func.lower(Norm.code).in_(wanted)))}


def _match_norms(db: Session, lines: list[dict], known: dict[str, dict]) -> list[str]:
    """Đối chiếu cột Mã định mức với bảng `norms` (spec 024): khớp thì đổi sang mã gốc (không phân biệt hoa thường);
    không khớp là cảnh báo, không chặn (TC11, TC12). Sửa `lines` tại chỗ."""
    if not any(l.get("norm_code") for l in lines):
        return []
    if not known and db.scalar(select(func.count(Norm.id))) == 0:
        return ["Bảng Định mức chưa có dữ liệu nên chưa kiểm được Mã định mức."]
    out: list[str] = []
    for l in lines:
        c = l.get("norm_code")
        if not c:
            continue
        if c.casefold() in known:
            l["norm_code"] = known[c.casefold()]["code"]
        else:
            out.append(f"Dòng {l['row']}: mã định mức '{c}' không có trong Định mức.")
    if len(out) > 20:
        out = out[:20] + [f"Và {len(out) - 20} mã định mức khác không có trong Định mức."]
    return out


def _guard_open(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không nhập bản dòng tiền mới.", "Chỉ xem được các bản đã có.", 409)


def import_plan(db: Session, actor: User, project: Project, *, filename: str | None, data: bytes, mode: str,
                expected_sha256: str | None, files_dir: str = "", ip: str | None = None) -> dict:
    """Xem trước hoặc nhập tệp hai trang. `commit` gửi lại đúng tệp kèm SHA-256, ghi tất cả hoặc không gì (TC5, TC6)."""
    if mode not in ("preview", "commit"):
        raise AppError.from_key("import_mode", status=422)
    _guard_open(project)
    items_p = excel_import.read_sheet(filename, data, ITEM_COLUMNS, max_rows=MAX_ITEMS + 1, sheet=ITEM_SHEETS)
    boq_p = excel_import.read_sheet(filename, data, BOQ_COLUMNS, sheet=BOQ_SHEETS)
    known = _norm_lookup(db, {r.get("norm_code", "").strip().casefold() for _, r in boq_p.rows} - {""})
    items, lines, errors, warnings = validate(project, items_p, boq_p, known)
    errors = sorted(errors, key=lambda e: (e.column.split(" · ")[0] != "Tiến độ tổng", e.row, e.column))
    warnings = warnings + _match_norms(db, lines, known)
    previous = db.scalars(select(ImportBatch).where(ImportBatch.kind == KIND, ImportBatch.sha256 == items_p.sha256,
                                                    ImportBatch.deleted_at.is_(None), ImportBatch.project_id == project.id)
                          .order_by(ImportBatch.id.desc())).first()
    warn = list(dict.fromkeys(warnings))
    if previous is not None:
        warn.insert(0, f"Tệp này đã nhập ngày {previous.created_at.strftime('%d/%m/%Y')}. Chỉ nhập lại nếu bạn chắc chắn.")
    result = {"rows_read": len(items_p.rows) + len(boq_p.rows), "errors": [e.as_dict() for e in errors], "warnings": warn,
              "sha256": items_p.sha256, "can_commit": bool(items_p.rows and boq_p.rows) and not errors,
              "summary": {"items": len(items), "boq_lines": len(lines), "revenue": sum(l["rev_amount"] for l in lines),
                          "cost": sum(l["cost_amount"] for l in lines),
                          "from_norm": sum(1 for l in lines if l.get("inherited"))}}
    if mode == "preview":
        return result
    if not expected_sha256 or expected_sha256.strip().lower() != items_p.sha256:
        raise AppError.from_key("import_hash_mismatch", status=409)
    if errors or not items_p.rows or not boq_p.rows:
        raise AppError.from_key("import_has_errors", status=422, count=max(len(errors), 1), extra={"errors": result["errors"]})

    number = (db.scalar(select(func.max(CashflowPlan.number)).where(CashflowPlan.project_id == project.id)) or 0) + 1
    plan = CashflowPlan(project_id=project.id, number=number, filename=(filename or "")[:255], sha256=items_p.sha256,
                        created_by=actor.id, updated_by=actor.id)
    db.add(plan)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise rule("cashflow_busy", "Người khác vừa nhập một bản dòng tiền mới cho dự án này.", "Làm tươi trang rồi nhập lại.", 409) from None
    for it in items:
        db.add(CashflowItem(plan_id=plan.id, code=it["code"], name=it["name"], start_date=it["start"], end_date=it["end"],
                            created_by=actor.id, updated_by=actor.id))
    for l in lines:
        db.add(CashflowBoqLine(plan_id=plan.id, item_code=l["code"], seq=l["seq"], name=l["name"], unit=l["unit"], qty_milli=l["qty"],
                               rev_unit_price=l["rev_price"], rev_amount=l["rev_amount"], cost_unit_price=l["cost_price"],
                               cost_amount=l["cost_amount"], norm_code=l.get("norm_code"), created_by=actor.id, updated_by=actor.id))
    stored = None
    if files_dir:
        stored, _ = files.store_bytes(files_dir, data)
    db.add(ImportBatch(project_id=project.id, kind=KIND, filename=(filename or "")[:300], sha256=items_p.sha256,
                       rows=len(items) + len(lines), stored_name=stored, created_by=actor.id, updated_by=actor.id))
    audit.record(db, action=f"import.{KIND}", user_id=actor.id, email=actor.email, object_type=OWNER, object_id=plan.id,
                 project_id=project.id, after={"number": number, "filename": (filename or "")[:200], "sha256": items_p.sha256,
                                               "items": len(items), "boq_lines": len(lines)},
                 summary=f"Nhập kế hoạch dòng tiền bản {number}: {len(items)} hạng mục, {len(lines)} dòng BOQ", ip=ip)
    db.commit()
    return {**result, "imported": len(items) + len(lines), "number": number}


# ---------------- đọc ----------------

def plans_of(db: Session, project_id: int) -> list[CashflowPlan]:
    return list(db.scalars(select(CashflowPlan).where(CashflowPlan.project_id == project_id, CashflowPlan.deleted_at.is_(None))
                           .order_by(CashflowPlan.number.desc())))


def get_plan(db: Session, project_id: int, number: int | None) -> CashflowPlan | None:
    """Bản được chỉ định, hoặc bản mới nhất chưa xoá. Số không có thì 404."""
    if number is None:
        return db.scalar(select(CashflowPlan).where(CashflowPlan.project_id == project_id, CashflowPlan.deleted_at.is_(None))
                         .order_by(CashflowPlan.number.desc()))
    plan = db.scalar(select(CashflowPlan).where(CashflowPlan.project_id == project_id, CashflowPlan.number == number,
                                                CashflowPlan.deleted_at.is_(None)))
    if plan is None:
        raise not_found()
    return plan


def _totals(db: Session, plan_id: int) -> dict[str, dict[str, int]]:
    rows = db.execute(select(CashflowBoqLine.item_code, func.sum(CashflowBoqLine.rev_amount), func.sum(CashflowBoqLine.cost_amount),
                             func.count(CashflowBoqLine.id)).where(CashflowBoqLine.plan_id == plan_id, CashflowBoqLine.deleted_at.is_(None))
                      .group_by(CashflowBoqLine.item_code)).all()
    return {code: {"revenue": int(r or 0), "cost": int(c or 0), "lines": int(n)} for code, r, c, n in rows}


def item_flows(db: Session, plan: CashflowPlan) -> list[ItemFlow]:
    totals = _totals(db, plan.id)
    out = []
    for it in db.scalars(select(CashflowItem).where(CashflowItem.plan_id == plan.id, CashflowItem.deleted_at.is_(None))
                         .order_by(CashflowItem.start_date, CashflowItem.id)):
        t = totals.get(it.code, {"revenue": 0, "cost": 0})
        out.append(ItemFlow(it.code, it.start_date, it.end_date, t["revenue"], t["cost"]))
    return out


def reconcile(db: Session, project: Project, total_revenue: int, total_cost: int) -> dict:
    """Đối chiếu, chỉ cảnh báo (TC7, TC9): tổng thu với giá trị hợp đồng, tổng chi với tổng Rev đang hiệu lực."""
    contract = b1.effective_contract_value(db, project)
    rev = b1.effective_rev(db, project.id)
    rev_total = b1.total_of(b1.lines_of(db, rev.id)) if rev is not None else None
    return {
        "revenue_vs_contract": None if contract is None else {"base": contract, "other": total_revenue, "diff": total_revenue - contract},
        "cost_vs_rev": None if rev_total is None else {"base": rev_total, "other": total_cost, "diff": total_cost - rev_total,
                                                       "rev_number": rev.number},
    }


def view(db: Session, project: Project, number: int | None, mode: str) -> dict:
    if mode not in MODES:
        raise rule("mode_bad", "Chế độ xem không hợp lệ.", "Chọn tuần, kỳ hoặc tháng.", 422)
    if mode == "period" and project.period1_start is None:
        raise rule("period_missing", "Dự án chưa khai ngày bắt đầu kỳ 1 nên chưa xem theo kỳ được.", "Xem theo tuần hoặc tháng, hoặc khai kỳ 1 ở Thông tin dự án.", 422)
    plan = get_plan(db, project.id, number)
    if plan is None:
        return {"plan": None, "versions": [], "series": None, "items": [], "reconcile": None}
    flows_items = item_flows(db, plan)
    s = series(build(flows_items), mode, project.period1_start)
    totals = _totals(db, plan.id)
    order = {f.code: i for i, f in enumerate(flows_items)}
    names = {i.code: i.name for i in db.scalars(select(CashflowItem).where(CashflowItem.plan_id == plan.id, CashflowItem.deleted_at.is_(None)))}
    return {
        "plan": {"number": plan.number, "filename": plan.filename, "created_at": plan.created_at.isoformat(), "id": plan.id},
        "versions": versions(db, project.id),
        "series": s,
        "items": [{"code": f.code, "name": names.get(f.code, ""), "start": f.start.isoformat(), "end": f.end.isoformat(),
                   "revenue": f.revenue, "cost": f.cost, "lines": totals.get(f.code, {}).get("lines", 0)} for f in flows_items],
        "boq_lines": sorted(boq_lines(db, plan), key=lambda l: order.get(l["item_code"], len(order))),   # theo thứ tự hạng mục trong tiến độ, giữ thứ tự nhập trong hạng mục
        "reconcile": reconcile(db, project, s["totals"]["revenue"], s["totals"]["cost"]),
        "can_period": project.period1_start is not None,
    }


def boq_lines(db: Session, plan: CashflowPlan) -> list[dict]:
    """Dòng BOQ của bản, kèm tên công tác, bộ môn, đơn vị của định mức nếu có mã hợp lệ (TC13). Mã lạ hoặc trống thì để trống."""
    rows = db.scalars(select(CashflowBoqLine).where(CashflowBoqLine.plan_id == plan.id, CashflowBoqLine.deleted_at.is_(None))
                      .order_by(CashflowBoqLine.item_code, CashflowBoqLine.id)).all()
    codes = {r.norm_code for r in rows if r.norm_code}
    info: dict[str, dict] = {}
    if codes:
        names = {d.code: d.name for d in db.scalars(select(NormDiscipline))}
        for n in db.scalars(select(Norm).where(Norm.code.in_(codes))):
            info[n.code] = {"name": n.description, "discipline": names.get(n.discipline_code or "", None), "unit": n.unit_text,
                            "recipe": {"VT": 0, "NC": 0, "MTC": 0}}
        for norm_code, res_type, n in db.execute(select(NormRecipe.norm_code, NormRecipe.res_type, func.count())
                                                 .where(NormRecipe.norm_code.in_(codes)).group_by(NormRecipe.norm_code, NormRecipe.res_type)):
            if norm_code in info and res_type in info[norm_code]["recipe"]:
                info[norm_code]["recipe"][res_type] = n
    return [{"item_code": r.item_code, "seq": r.seq, "name": r.name, "unit": r.unit, "revenue": r.rev_amount, "cost": r.cost_amount,
             "norm_code": r.norm_code, "norm": info.get(r.norm_code or "")} for r in rows]


def versions(db: Session, project_id: int) -> list[dict]:
    out = []
    for p in plans_of(db, project_id):
        t = _totals(db, p.id)
        u = db.get(User, p.created_by) if p.created_by else None
        out.append({"number": p.number, "filename": p.filename, "created_at": p.created_at.isoformat(),
                    "created_by": (u.full_name if u and getattr(u, "full_name", None) else (u.email if u else None)),
                    "revenue": sum(x["revenue"] for x in t.values()), "cost": sum(x["cost"] for x in t.values())})
    return out


# ---------------- xoá, khôi phục ----------------

def remove_plan(db: Session, actor: User, project: Project, number: int, reason: str | None, ip: str | None = None) -> None:
    _guard_open(project)
    plan = get_plan(db, project.id, number)
    trash.soft_delete(db, actor, OWNER, plan.id, reason, ip)


def register() -> None:
    trash.register(trash.TrashType(name=OWNER, label="Kế hoạch dòng tiền", model=CashflowPlan,
                                   describe=lambda o: f"Bản {o.number} ({o.filename})", project_column=CashflowPlan.project_id,
                                   restore_action="cashflow.edit"))


register()


# ---------------- tệp Excel: mẫu và kết quả ----------------

def build_template() -> bytes:
    """Tệp mẫu do máy chủ sinh: trang BOQ, trang Tiến độ tổng (3 dòng ví dụ ẩn số liệu thật), trang hướng dẫn."""
    wb = Workbook()
    boq = wb.active
    boq.title = "BOQ"
    boq.append([h for _, h, _ in BOQ_COLUMNS])
    boq.append(["MONG", "1.1", "Cọc khoan nhồi D800", "m", 1200, 4_500_000, 3_900_000, None, None, None])
    boq.append(["THAN", "2.1", "Bê tông cột, vách tầng 1-5", "m3", 850, 3_200_000, 2_700_000, None, None, "BT.CV.M300-B"])
    boq.append(["HT", "3.1", "Hệ thống điện nhẹ", "ht", 1, 950_000_000, 800_000_000, None, None, None])
    prog = wb.create_sheet("Tiến độ tổng")
    prog.append([h for _, h, _ in ITEM_COLUMNS])
    prog.append(["MONG", "Phần móng", date(2027, 1, 4), date(2027, 3, 28)])
    prog.append(["THAN", "Phần thân", date(2027, 3, 1), date(2027, 8, 31)])
    prog.append(["HT", "Hoàn thiện, điện nhẹ", date(2027, 7, 1), date(2027, 11, 30)])
    for ws in (boq, prog):
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 24
        for cell in ws[1]:
            cell.font = Font(bold=True)
    for row in prog.iter_rows(min_row=2, min_col=3, max_col=4):
        for cell in row:
            cell.number_format = "dd/mm/yyyy"
    guide = wb.create_sheet("Huong dan")
    for line in ["Tệp gồm hai trang: BOQ và Tiến độ tổng. Hàng 1 của mỗi trang là tiêu đề, không đổi tên cột.",
                 "Hai trang nối với nhau bằng cột Mã hạng mục: mọi dòng BOQ phải có mã nằm trong trang Tiến độ tổng và ngược lại.",
                 "Đơn giá CĐT cho tiền thu, Đơn giá ngân sách cho tiền chi. Thành tiền hệ thống tự tính (khối lượng × đơn giá); nếu điền thì phải khớp.",
                 "Ngày điền dạng dd/mm/yyyy. Tiền chia theo đường cong chữ S từ ngày bắt đầu đến ngày kết thúc của hạng mục, theo tuần.",
                 "Kế hoạch này chưa gồm điều kiện thanh toán (tạm ứng, giữ lại, hạn thanh toán). Ba dòng ví dụ là số giả, xoá trước khi điền.",
                 "Cột Mã định mức là tuỳ chọn: điền NORM_CODE của Định mức nội bộ AZB (ví dụ BT.CV.M300-B) thì dòng BOQ hiện kèm tên công tác và bộ môn; mã lạ chỉ bị cảnh báo, không chặn. Dòng có mã định mức hợp lệ thì có thể bỏ trống Nội dung và ĐVT: hệ thống tự lấy từ Định mức (ô đã điền thì giữ nguyên)."]:
        guide.append([line])
    guide.column_dimensions["A"].width = 120
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_xlsx(db: Session, project: Project, number: int | None) -> bytes:
    plan = get_plan(db, project.id, number)
    if plan is None:
        raise rule("cashflow_none", "Dự án chưa có kế hoạch dòng tiền.", "Nhập tệp BOQ và tiến độ trước.", 404)
    data = view(db, project, plan.number, "week")
    wb = Workbook()
    ws = wb.active
    ws.title = "Theo tuan"
    ws.append(["Tuần bắt đầu", "Tuần kết thúc", "Thu", "Chi", "Thuần", "Luỹ kế thuần"])
    for r in data["series"]["rows"]:
        ws.append([date.fromisoformat(r["start"]), date.fromisoformat(r["end"]), r["revenue"], r["cost"], r["net"], r["cumulative"]])
    t = data["series"]["totals"]
    ws.append(["Tổng", None, t["revenue"], t["cost"], t["net"], None])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2, max_col=2):
        for cell in row:
            if isinstance(cell.value, date):
                cell.number_format = "dd/mm/yyyy"
    for letter in "ABCDEF":
        ws.column_dimensions[letter].width = 18
    hm = wb.create_sheet("Hang muc")
    hm.append(["Mã hạng mục", "Tên", "Bắt đầu", "Kết thúc", "Thu", "Chi", "Số dòng BOQ"])
    for i in data["items"]:
        hm.append([i["code"], i["name"], date.fromisoformat(i["start"]), date.fromisoformat(i["end"]), i["revenue"], i["cost"], i["lines"]])
    for cell in hm[1]:
        cell.font = Font(bold=True)
    for row in hm.iter_rows(min_row=2, min_col=3, max_col=4):
        for cell in row:
            cell.number_format = "dd/mm/yyyy"
    for letter in "ABCDEFG":
        hm.column_dimensions[letter].width = 20
    bq = wb.create_sheet("Dong BOQ")
    bq.append(["Mã hạng mục", "STT", "Nội dung", "ĐVT", "Thu", "Chi", "Mã định mức", "Công tác (định mức)", "Bộ môn"])
    for l in data["boq_lines"]:
        n = l["norm"] or {}
        bq.append([l["item_code"], l["seq"], l["name"], l["unit"], l["revenue"], l["cost"], l["norm_code"], n.get("name"), n.get("discipline")])
    for cell in bq[1]:
        cell.font = Font(bold=True)
    for letter in "ABCDEFGHI":
        bq.column_dimensions[letter].width = 22
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
