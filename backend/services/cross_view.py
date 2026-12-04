"""Xem gộp nhiều dự án theo bước B0 đến B7 (spec 021 việc A).

Mỗi bước có một "nhà cung cấp" (`_b0`, `_b1`...) trả các dòng của MỘT dự án bằng cách **gọi lại hàm của bước đó**
(không tính lại nghiệp vụ), nên tổng tiền và phạm vi code của phòng luôn khớp màn dự án đơn. `list_groups` duyệt dự án
theo mã, giữ nhóm có ít nhất một dòng khớp bộ lọc và phân trang bằng **con trỏ theo dự án** (không `offset`).

Quyền: chỉ xét dự án người này thấy (`visible_project_ids`); nhà cung cấp kiểm quyền xem của bước ở dự án đó và trả
`None` nếu không đủ, khi đó dự án không vào danh sách. Số tiền người xem không có quyền thì để `None` (máy chủ không gửi).
"""
import logging
from dataclasses import dataclass
from datetime import date
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..cost_codes import STATUS_CLOSED, STATUS_NAMES, STATUS_RUNNING
from ..errors import AppError
from ..models import PlanVersion, Project, Rev
from ..permissions import Access, can, get_scope, visible_project_ids
from . import cross_bulk, b0 as b0svc, b1 as b1svc, b2 as b2svc, b3 as b3svc, b4 as b4svc, b5 as b5svc, b7 as b7svc, periods, weeks
from .excel_import import _fold

log = logging.getLogger("ccm.cross")

STEPS = ("b0", "b1", "b2", "b3", "b4", "ncr", "b5", "b6", "b7")
PAGE_MAX, PAGE_DEFAULT = 50, 20
ROWS_PER_GROUP = 50                                                   # dòng con tối đa mỗi nhóm; hơn thì "Xem tiếp trong dự án"

# Cột của từng bước: (khoá, kiểu). Nhãn chữ nằm ở giao diện (`texts.js`, nhóm cross.col.*).
COLUMNS: dict[str, list[tuple[str, str]]] = {
    "b0": [("number", "text"), ("name", "text"), ("signed", "date"), ("value", "money"), ("handover", "badge")],
    "b1": [("number", "text"), ("source", "text"), ("approved", "date"), ("total", "money"), ("status", "badge")],
    "b2": [("number", "text"), ("approved", "date"), ("total", "money"), ("status", "badge")],
    "b3": [("number", "text"), ("start", "date"), ("end", "date"), ("total", "money"), ("status", "badge")],
    "b3_lines": [("date", "date"), ("code", "text"), ("doc", "text"), ("party", "text"), ("amount", "money"), ("status", "badge")],
    "b4": [("period", "text"), ("bac", "money"), ("pv", "money"), ("ac", "money"), ("ac_pct", "percent"), ("status", "badge")],
    "ncr": [("number", "text"), ("code", "text"), ("period", "text"), ("due", "date"), ("overdue", "text"), ("status", "badge")],
    "b5": [("number", "text"), ("title", "text"), ("kind", "text"), ("delta", "money"), ("status", "badge")],
    "b6": [("number", "text"), ("reason", "text"), ("link", "text"), ("approved", "date"), ("status", "badge")],
    "b7": [("status", "badge"), ("settle", "money"), ("real", "money"), ("settled", "date")],
}


@dataclass
class Filters:
    q: str = ""
    project_ids: set[int] | None = None
    status: str = ""
    date_from: date | None = None
    date_to: date | None = None
    include_closed: bool = False
    view: str = ""                                                    # chỉ B3: "lines" xem từng dòng chi phí


@dataclass
class Out:
    """Kết quả của nhà cung cấp cho MỘT dự án (trước khi lọc dòng)."""
    rows: list[dict]
    total: int | None = None
    total_label: str = ""
    resum: bool = False                                               # tổng = cộng cột `sum` của các dòng còn lại sau lọc
    columns: str = ""                                                 # khoá `COLUMNS` nếu khác tên bước (B3 từng dòng)


def _row(key: str, cells: dict, *, status: str = "", day: date | None = None, sum_: int | None = None) -> dict:
    return {"key": key, "cells": cells, "status": status, "date": day.isoformat() if day else None, "sum": sum_}


def _full(access: Access, p: Project) -> bool:
    """Người xem thấy mọi code (không bị giới hạn theo phòng): chỉ khi đó mới cho số tổng của toàn dự án."""
    return get_scope(access, p.id).all_codes


# ---------------------------------------------------------------- nhà cung cấp từng bước

HANDOVER_NAMES = {"NHAP": "Nháp", "DA_GUI": "Đã gửi, chờ PM/SM nhận", "DA_NHAN": "Đã nhận bàn giao", "NONE": "Chưa có phiếu"}


def _b0(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "contract_value.view", p.id):
        return None
    c = b0svc.get_contract(db, p.id)
    h = b0svc.latest_handover(db, p.id)
    hs = h.status if h else "NONE"
    cells = {"number": c.number if c else None, "name": c.name if c else None, "signed": c.signed_date.isoformat() if c else None,
             "value": c.value if c else None, "handover": HANDOVER_NAMES.get(hs, hs)}
    return Out([_row(f"contract-{p.id}", cells, status=hs, day=c.signed_date if c else None)], total=c.value if c else None, total_label="contract")


def _rev_total(db: Session, access: Access, p: Project, rev: Rev | None) -> int | None:
    if rev is None or not _full(access, p):
        return None
    return b1svc.total_of(b1svc.lines_of(db, rev.id))


def _b1(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    revs = list(db.scalars(select(Rev).where(Rev.project_id == p.id, Rev.deleted_at.is_(None)).order_by(Rev.number.desc())))
    eff = b1svc.effective_rev(db, p.id)
    rows = []
    for r in revs:
        src = "Phiếu đổi ngân sách (B5)" if r.change_id is not None else "Lập ở B1"          # Rev sinh từ B5 không qua bước phòng xác nhận
        day = r.approved_at.astimezone(clock.VN_TZ).date() if r.approved_at else None
        rows.append(_row(f"rev-{r.id}", {"number": f"Rev{r.number:02d}", "source": src, "approved": day.isoformat() if day else None,
                                          "total": _rev_total(db, access, p, r), "status": b1svc.STATUS_NAMES[r.status]},
                         status=r.status, day=day))
    return Out(rows, total=_rev_total(db, access, p, eff), total_label="rev")


def _plan_total(db: Session, access: Access, p: Project, v: PlanVersion | None) -> int | None:
    if v is None or not _full(access, p):
        return None
    return sum(c.amount for c in b2svc.cells_of(db, v.id))


def _versions(db: Session, p: Project) -> list[PlanVersion]:
    return list(db.scalars(select(PlanVersion).where(PlanVersion.project_id == p.id, PlanVersion.deleted_at.is_(None)).order_by(PlanVersion.number.desc())))


def _b2(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    eff = b2svc.effective_version(db, p.id)
    rows = []
    for v in _versions(db, p):
        day = v.approved_at.astimezone(clock.VN_TZ).date() if v.approved_at else None
        rows.append(_row(f"plan-{v.id}", {"number": f"v{v.number}", "approved": day.isoformat() if day else None, "total": _plan_total(db, access, p, v),
                                           "status": b2svc.STATUS_NAMES[v.status]}, status=v.status, day=day))
    return Out(rows, total=_plan_total(db, access, p, eff), total_label="plan")


def _b6(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    rows = []
    for v in _versions(db, p):
        if v.number < 2:                                              # v1 là kế hoạch đầu (B2); từ v2 là điều chỉnh (B6)
            continue
        day = v.approved_at.astimezone(clock.VN_TZ).date() if v.approved_at else None
        rows.append(_row(f"adj-{v.id}", {"number": f"v{v.number}", "reason": v.reason, "link": v.link_note, "approved": day.isoformat() if day else None,
                                          "status": b2svc.STATUS_NAMES[v.status]}, status=v.status, day=day))
    return Out(rows, total=None, total_label="")


def _b3(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not b3svc.can_read(access, p):
        return None
    data = b3svc.list_lines(db, p, access)
    lines = data["lines"]
    if f.view == "lines":
        rows = [_row(f"cost-{x['id']}", {"date": x["date"], "code": f"{x['code']} {x['code_name']}".strip(), "doc": " ".join(filter(None, [x["doc_type_name"], x["doc_no"]])),
                                          "party": x["party"], "amount": x["amount"], "status": x["check_name"]},
                        status=x["check_status"], day=date.fromisoformat(x["date"]), sum_=x["amount"] if x["counted"] else 0)
                for x in sorted(lines, key=lambda x: (x["date"], x["id"]), reverse=True)]
        return Out(rows, total=data["total_counted"], total_label="actual", resum=True, columns="b3_lines")
    if p.period1_start is None:
        return Out([], total=None, total_label="actual")
    per: dict[int, int] = {}
    for x in lines:
        if x["period"] and x["counted"]:
            per[x["period"]] = per.get(x["period"], 0) + x["amount"]
    closed = periods.closed_numbers(db, p.id)
    cur = periods.period_of(p, clock.today()) or 0
    rows = []
    for k in range(cur, 0, -1):
        start, end = weeks.period_bounds(p.period1_start, k)
        st = "DA_CHOT" if k in closed else "MO"
        rows.append(_row(f"period-{k}", {"number": f"Kỳ {k}", "start": start.isoformat(), "end": end.isoformat(), "total": per.get(k, 0),
                                          "status": "Đã chốt" if k in closed else "Đang mở"}, status=st, day=start, sum_=per.get(k, 0)))
    return Out(rows, total=data["total_counted"], total_label="actual", resum=True)


def _b4(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    cost, note = b4svc.cost_summary(db, access, p)
    if cost is None:
        text = "Chưa chốt kỳ" if note == "NO_REPORT" else "Xem chi tiết ở B4"      # NO_RIGHT: có quyền xem báo cáo nhưng bị giới hạn theo phòng
        return Out([_row(f"report-{p.id}", {"period": None, "bac": None, "pv": None, "ac": None, "ac_pct": None, "status": text}, status="NONE")], total=None)
    names = b4svc.LEVEL_NAMES
    return Out([_row(f"report-{p.id}", {"period": f"Kỳ {cost['period']}", "bac": cost["bac"], "pv": cost["pv"], "ac": cost["ac"], "ac_pct": cost["ac_pct"],
                                         "status": names[cost["level"]]}, status=cost["level"])], total=cost["ac"], total_label="ac")


def _ncr(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    items = b4svc.list_ncrs(db, p, access)["items"]
    rows = []
    for n in sorted(items, key=lambda n: n["due_date"], reverse=True):
        over = f"Quá hạn {n['overdue_days']} ngày" if n["overdue_days"] else None
        rows.append(_row(f"ncr-{n['id']}", {"number": n["number"], "code": f"{n['code']} {n['code_name']}".strip(), "period": f"Kỳ {n['period']}",
                                             "due": n["due_date"], "overdue": over, "status": n["status_name"]},
                         status=n["status"], day=date.fromisoformat(n["due_date"])))
    return Out(rows, total=sum(1 for n in items if n["status"] == "MO"), total_label="ncr_open")


def _b5(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not can(access, "reports.view", p.id):
        return None
    show = can(access, "profit.view", p.id)
    items = b5svc.list_view(db, p, access)["items"]
    rows = [_row(f"change-{c['id']}", {"number": c["number"], "title": c["title"], "kind": c["kind_name"], "delta": c.get("contract_delta") if show else None,
                                        "status": c["status_name"]}, status=c["status"]) for c in reversed(items)]
    total = sum(c.get("contract_delta") or 0 for c in items if c["status"] == "DA_DUYET") if show else None
    return Out(rows, total=total, total_label="delta")


def _b7(db: Session, access: Access, p: Project, f: Filters) -> Out | None:
    if not b7svc.can_view(access, p):
        return None
    s = b7svc.get_settlement(db, p.id)
    if s is None and p.status not in (STATUS_RUNNING, STATUS_CLOSED):
        return Out([])                                                # chưa tới lúc quyết toán: không tạo dòng "chưa lập"
    if s is None:
        return Out([_row(f"settle-{p.id}", {"status": "Chưa lập hồ sơ", "settle": None, "real": None, "settled": None}, status="NONE")])
    v = b7svc.view(db, p, access, s)
    real = v.get("numbers", {}).get("real")
    day = date.fromisoformat(v["settle_date"]) if v.get("settle_date") else None
    return Out([_row(f"settle-{s.id}", {"status": v["status_name"], "settle": v.get("settle_value"), "real": real, "settled": v["settle_date"]}, status=s.status, day=day)],
               total=real, total_label="real")


PROVIDERS: dict[str, Callable[[Session, Access, Project, Filters], Out | None]] = {
    "b0": _b0, "b1": _b1, "b2": _b2, "b3": _b3, "b4": _b4, "ncr": _ncr, "b5": _b5, "b6": _b6, "b7": _b7,
}


# ---------------------------------------------------------------- gom nhóm, lọc, phân trang

def _keep(row: dict, f: Filters) -> bool:
    if f.status and row["status"] != f.status:
        return False
    if f.date_from or f.date_to:
        if not row["date"]:
            return False
        d = date.fromisoformat(row["date"])
        if (f.date_from and d < f.date_from) or (f.date_to and d > f.date_to):
            return False
    return True


def _obj_id(key: str) -> int | None:
    tail = key.rsplit("-", 1)[-1]
    return int(tail) if tail.isdigit() else None


def _group(db: Session, access: Access, step: str, p: Project, f: Filters) -> dict | None:
    out = PROVIDERS[step](db, access, p, f)
    if out is None:
        return None
    rows = [r for r in out.rows if _keep(r, f)]
    if not rows:
        return None
    total = out.total
    if out.resum:
        total = sum(r["sum"] or 0 for r in rows) if (f.status or f.date_from or f.date_to) else out.total
    shown = rows[:ROWS_PER_GROUP]
    for r in shown:                                                   # hành động hàng loạt của người xem (spec 022); rỗng nếu dòng không chờ duyệt
        r["obj"] = _obj_id(r["key"])
        r["actions"] = cross_bulk.row_actions(db, access, step, p, r["status"], r["obj"])
        r["edit"] = cross_bulk.row_edit(access, step, p, r["status"])
    return {"project_id": p.id, "code": p.code, "name": p.name, "status": p.status, "status_name": STATUS_NAMES.get(p.status, p.status),
            "total": total, "total_label": out.total_label, "count": len(rows), "more": len(rows) - len(shown),
            "columns": out.columns or step, "rows": [{k: v for k, v in r.items() if k != "sum"} for r in shown]}


def _candidates(db: Session, access: Access, f: Filters, after: str):
    ids = visible_project_ids(db, access)
    stmt = select(Project).where(Project.deleted_at.is_(None)).order_by(Project.code_key)
    if ids is not None:
        stmt = stmt.where(Project.id.in_(ids or {-1}))
    if f.project_ids is not None:
        stmt = stmt.where(Project.id.in_(f.project_ids or {-1}))
    if not f.include_closed:
        stmt = stmt.where(Project.status != STATUS_CLOSED)
    if after:
        stmt = stmt.where(Project.code_key > after)
    q = _fold(f.q) if f.q else ""
    for p in db.scalars(stmt):
        if q and q not in _fold(f"{p.code} {p.name}"):
            continue
        yield p


def list_groups(db: Session, access: Access, step: str, *, after: str = "", limit: int = PAGE_DEFAULT, f: Filters | None = None) -> dict:
    if step not in PROVIDERS:
        raise AppError.from_key("not_found", status=404)
    f = f or Filters()
    limit = max(1, min(limit, PAGE_MAX))
    groups, skipped, more_after = [], 0, None
    for p in _candidates(db, access, f, after):
        try:
            g = _group(db, access, step, p, f)
        except Exception:                                              # noqa: BLE001 - lỗi một dự án không làm sập cả trang
            log.exception("Xem gộp %s: dự án %s lỗi", step, p.code)
            skipped += 1
            continue
        if g is None:
            continue
        if len(groups) == limit:                                       # còn thêm ít nhất một nhóm: có trang kế
            more_after = groups[-1]["_key"]
            break
        g["_key"] = p.code_key
        groups.append(g)
    for g in groups:
        g.pop("_key", None)
    cols_used = {g["columns"] for g in groups} or {step}
    return {"step": step, "columns": {k: [{"key": c, "kind": kind} for c, kind in COLUMNS[k]] for k in cols_used},
            "groups": groups, "next_after": more_after, "skipped": skipped, "today": clock.today().isoformat()}
