"""B2 và B6 tối giản: KH chi tiết theo lá × tuần, cung ứng, phiên bản, duyệt (spec 005, spec 008)."""
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_PLAN, STATUS_RUNNING
from ..models import PlanApproval, PlanCell, PlanVersion, Project, SupplyLine, User
from ..permissions import Access, can, get_scope
from . import audit, b1 as b1svc, periods, weeks
from . import projects as projects_svc
from .budget_common import Tree, load_tree
from .common import check_version, not_found, require_reason, rule

SUPPLY_KINDS = {"THAU_PHU": "Thầu phụ", "CO_GIOI": "Cơ giới", "THIET_BI": "Thiết bị", "VAT_TU": "Vật tư"}
SUPPLY_ROOTS = ("20", "30", "50", "60")        # code cần có dòng cung ứng khi có ngân sách (cảnh báo, không chặn)
STATUS_NAMES = {"NHAP": "Nháp", "CHO_PM": "Chờ PM/SM", "DA_DUYET": "Đã duyệt"}


# ---------------------------------------------------------------- truy vấn

def open_version(db: Session, pid: int) -> PlanVersion | None:
    return db.scalar(select(PlanVersion).where(PlanVersion.project_id == pid, PlanVersion.status.in_(("NHAP", "CHO_PM")), PlanVersion.deleted_at.is_(None)))


def effective_version(db: Session, pid: int) -> PlanVersion | None:
    return db.scalar(select(PlanVersion).where(PlanVersion.project_id == pid, PlanVersion.status == "DA_DUYET", PlanVersion.deleted_at.is_(None)).order_by(PlanVersion.number.desc()))


def shown_version(db: Session, pid: int) -> PlanVersion | None:
    return open_version(db, pid) or effective_version(db, pid)


def get_version(db: Session, pid: int, vid: int) -> PlanVersion:
    v = db.get(PlanVersion, vid)
    if v is None or v.project_id != pid or v.deleted_at is not None:
        raise not_found()
    return v


def cells_of(db: Session, vid: int) -> list[PlanCell]:
    return list(db.scalars(select(PlanCell).where(PlanCell.version_id == vid, PlanCell.deleted_at.is_(None))))


def supply_of(db: Session, vid: int) -> list[SupplyLine]:
    return list(db.scalars(select(SupplyLine).where(SupplyLine.version_id == vid, SupplyLine.deleted_at.is_(None)).order_by(SupplyLine.id)))


def leaf_budgets(db: Session, project: Project) -> dict[int, int]:
    """Ngân sách từng lá trong Rev hiệu lực (Rev đã duyệt)."""
    rev = b1svc.effective_rev(db, project.id)
    if rev is None:
        return {}
    return b1svc.line_values(b1svc.lines_of(db, rev.id))


def schedule_for(project: Project, version: PlanVersion) -> list[date]:
    if project.start_date is None or project.end_date is None:
        raise rule("dates_missing", "Dự án chưa có ngày khởi công hoặc ngày hoàn thành dự kiến.",
                   "Nhập hai ngày này ở Thông tin dự án để dựng lịch tuần.", 409)
    return weeks.schedule(project.start_date, project.end_date, version.extra_weeks)


def _audit(db, actor, action, v, project, before, after, summary, ip, reason=None):
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type="plan_version", object_id=v.id, project_id=project.id,
                 before=before, after={**(after or {}), **({"reason": reason} if reason else {})},
                 summary=summary + (f" (lý do: {reason})" if reason else ""), ip=ip)


def _editable(project: Project, access: Access, v: PlanVersion) -> None:
    if not can(access, "b2.edit", project.id):
        raise rule("forbidden", "Chỉ QS, chỉ huy trưởng và PM/SM lập kế hoạch chi tiết.", "", 403)
    if v.status == "DA_DUYET":
        raise rule("plan_locked", f"Phiên bản v{v.number} đã duyệt nên khoá (không sửa, kể cả quản trị viên).", "Muốn đổi, tạo phiên bản mới (chỉnh kế hoạch chi tiết).")
    if v.status != "NHAP":
        raise rule("plan_locked", "Phiên bản đã gửi duyệt nên chưa sửa được.", "Chờ PM/SM duyệt hoặc từ chối.")


# ---------------------------------------------------------------- tạo phiên bản

def create_first(db: Session, actor: User, access: Access, project: Project, ip: str | None = None) -> PlanVersion:
    if not can(access, "b2.edit", project.id):
        raise rule("forbidden", "Chỉ QS, chỉ huy trưởng và PM/SM lập kế hoạch chi tiết.", "", 403)
    rev = b1svc.effective_rev(db, project.id)
    if project.status != STATUS_PLAN or rev is None:
        raise rule("b2_state", "Chỉ lập kế hoạch chi tiết khi dự án ở bước Lập kế hoạch và Rev01 đã được duyệt.",
                   "Hoàn tất B1 (Tổng GĐ duyệt Rev) trước.")
    if db.scalar(select(PlanVersion.id).where(PlanVersion.project_id == project.id, PlanVersion.deleted_at.is_(None))):
        raise rule("plan_exists", "Dự án đã có kế hoạch chi tiết.", "Mở phiên bản hiện có, hoặc tạo phiên bản mới nếu đã duyệt.", 409)
    v = PlanVersion(project_id=project.id, number=1, status="NHAP", based_rev_id=rev.id, created_by=actor.id, updated_by=actor.id)
    db.add(v)
    db.flush()
    _audit(db, actor, "plan.create", v, project, None, {"number": 1, "rev": rev.number}, "Lập KH chi tiết v1", ip)
    db.commit()
    return v


def _next_number(db: Session, project_id: int) -> int:
    """Số phiên bản kế tiếp, chỉ tính bản chưa xoá: bỏ nháp v2 thì bản mới lại là v2.
    Bản đã bỏ vẫn khôi phục được: nếu số của nó bị chiếm thì được đánh số lại lúc khôi phục (xem guard trong _register_trash)."""
    from sqlalchemy import func
    return (db.scalar(select(func.max(PlanVersion.number)).where(PlanVersion.project_id == project_id, PlanVersion.deleted_at.is_(None))) or 0) + 1


def create_next(db: Session, actor: User, access: Access, project: Project, reason: str | None, link_note: str | None,
                ip: str | None = None) -> PlanVersion:
    """B6 tối giản (spec 008): tạo phiên bản mới từ phiên bản hiệu lực, giữ nguyên tổng ngân sách từng lá."""
    if not can(access, "b2.edit", project.id):
        raise rule("forbidden", "Chỉ QS, chỉ huy trưởng và PM/SM tạo phiên bản mới.", "", 403)
    if project.status != STATUS_RUNNING:
        raise rule("b6_state", "Chỉ chỉnh kế hoạch khi dự án đã sang bước Thực hiện.", "Duyệt KH chi tiết v1 trước.")
    cur = open_version(db, project.id)
    if cur is not None:
        raise rule("b6_open", f"Đang có phiên bản v{cur.number} ở trạng thái {STATUS_NAMES[cur.status]}.",
                   "Duyệt, từ chối hoặc bỏ phiên bản đó trước khi tạo phiên bản mới.", 409)
    eff = effective_version(db, project.id)
    if eff is None:
        raise rule("b6_state", "Chưa có phiên bản KH chi tiết nào được duyệt.", "", 409)
    why = require_reason(reason, 20, "reason")
    current_rev = b1svc.effective_rev(db, project.id)     # Rev hiệu lực lúc này (có thể là Rev02 sau B5)
    v = PlanVersion(project_id=project.id, number=_next_number(db, project.id), status="NHAP", based_rev_id=current_rev.id, extra_weeks=eff.extra_weeks,
                    reason=why, link_note=(link_note or None), created_by=actor.id, updated_by=actor.id)
    db.add(v)
    db.flush()
    for c in cells_of(db, eff.id):
        db.add(PlanCell(version_id=v.id, project_code_id=c.project_code_id, week_start=c.week_start, amount=c.amount, created_by=actor.id, updated_by=actor.id))
    for s in supply_of(db, eff.id):
        db.add(SupplyLine(version_id=v.id, kind=s.kind, project_code_id=s.project_code_id, description=s.description, unit=s.unit, qty_milli=s.qty_milli,
                          week_start=s.week_start, supplier=s.supplier, note=s.note, created_by=actor.id, updated_by=actor.id))
    db.flush()
    _audit(db, actor, "plan.create_next", v, project, {"from": eff.number}, {"number": v.number}, f"Tạo KH chi tiết v{v.number} từ v{eff.number}", ip, why)
    db.commit()
    return v


def discard_draft(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, ip: str | None = None) -> None:
    """Bỏ phiên bản Nháp: xoá mềm (thùng rác). Phiên bản đã duyệt không xoá được."""
    if not can(access, "b2.edit", project.id):
        raise rule("forbidden", "Chỉ QS, chỉ huy trưởng và PM/SM bỏ phiên bản nháp.", "", 403)
    if v.status == "DA_DUYET":
        raise rule("plan_locked", "Phiên bản đã duyệt không xoá được.", "", 409)
    if v.status != "NHAP":
        raise rule("plan_locked", "Chỉ bỏ được phiên bản Nháp.", "", 409)
    v.deleted_at, v.deleted_by = clock.now(), actor.id
    _audit(db, actor, "plan.discard", v, project, {"status": "NHAP"}, None, f"Bỏ KH chi tiết v{v.number} (Nháp)", ip)
    db.commit()


# ---------------------------------------------------------------- ô kế hoạch

def _parse_cells(db: Session, project: Project, v: PlanVersion, raw_cells: list[dict], tree: Tree) -> tuple[list[dict], list[dict]]:
    sched = set(schedule_for(project, v))
    locked = periods.locked_weeks(db, project, sorted(sched))
    budgets = leaf_budgets(db, project)
    ok, errors = [], []
    for i, c in enumerate(raw_cells):
        loc = {"index": i, "code": c.get("code") or c.get("project_code_id"), "week": c.get("week_start")}
        try:
            nid = c["project_code_id"]
            if nid not in budgets:
                raise rule("x", "Mã này không phải nút lá của Rev hiệu lực.", "", 422)
            ws = c["week_start"] if isinstance(c["week_start"], date) else date.fromisoformat(str(c["week_start"]))
            if not weeks.is_monday(ws) or ws not in sched:
                raise rule("x", "Tuần ngoài lịch kế hoạch (phải là thứ Hai trong lịch).", "", 422)
            if ws in locked:
                raise rule("week_locked", "Tuần này thuộc kỳ đã chốt nên bị khoá.", "", 409)
            amount = money.parse_vnd(c.get("amount"), "amount")
            ok.append({"node": nid, "week": ws, "amount": amount, "version": c.get("version")})
        except (KeyError, ValueError, TypeError):
            errors.append({**loc, "message": "Ô chưa đúng: cần mã, tuần (ngày thứ Hai) và số tiền."})
        except Exception as e:      # AppError
            msg = getattr(e, "message", None) or str(e)
            fields = getattr(e, "fields", {}) or {}
            errors.append({**loc, "message": next(iter(fields.values()), msg)})
    _ = tree
    return ok, errors


def set_cells(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, raw_cells: list[dict], dry_run: bool = False,
              ip: str | None = None, commit: bool = True) -> dict:
    _editable(project, access, v)
    tree = load_tree(db, project.id)
    ok, errors = _parse_cells(db, project, v, raw_cells, tree)
    if errors:
        raise rule("plan_cells_invalid", f"Có {len(errors)} ô chưa hợp lệ nên chưa ghi ô nào.", "Sửa các ô được báo rồi lưu lại.", 422, extra={"errors": errors})
    if dry_run:
        return {"ok": True, "cells": len(ok)}
    existing = {(c.project_code_id, c.week_start): c for c in cells_of(db, v.id)}
    if v.number >= 2:
        # B6: ngân sách lá giữ nguyên, chỉ chia lại giữa các tuần. Vượt ngân sách của lá thì từ chối (thuộc B5).
        budgets = leaf_budgets(db, project)
        after = {k: c.amount for k, c in existing.items()}
        for c in ok:
            after[(c["node"], c["week"])] = c["amount"]
        totals: dict[int, int] = {}
        for (nid, _w), amt in after.items():
            totals[nid] = totals.get(nid, 0) + amt
        over = sorted({tree.code(nid) for nid in {c["node"] for c in ok} if totals.get(nid, 0) > budgets.get(nid, 0)})
        if over:
            raise rule("budget_change", "Tổng các tuần vượt ngân sách của lá: " + ", ".join(over) + ".",
                       "Đổi ngân sách của lá thuộc B5 (đợt sau). Ở đây chỉ chia lại ngân sách giữa các tuần: giảm tuần khác trước.", 422)
    for c in ok:       # kiểm xung đột trước khi ghi bất kỳ ô nào (ghi tất cả hoặc không ghi gì)
        e = existing.get((c["node"], c["week"]))
        if e is not None and c["version"] is not None and e.version != c["version"]:
            from ..errors import AppError
            raise AppError.from_key("conflict", status=409)
    for c in ok:
        e = existing.get((c["node"], c["week"]))
        if e is None:
            if c["amount"] == 0:
                continue
            db.add(PlanCell(version_id=v.id, project_code_id=c["node"], week_start=c["week"], amount=c["amount"], created_by=actor.id, updated_by=actor.id))
        else:
            e.amount, e.updated_by = c["amount"], actor.id
    db.flush()
    _audit(db, actor, "plan.cells", v, project, None, {"cells": len(ok)}, f"Cập nhật {len(ok)} ô KH chi tiết v{v.number}", ip)
    if commit:                                                       # nhập nhiều dự án (spec 022) tự commit một lần cho cả lô
        db.commit()
    return {"ok": True, "cells": len(ok)}


def allocation(db: Session, project: Project, v: PlanVersion) -> dict[int, dict]:
    budgets = leaf_budgets(db, project)
    got: dict[int, int] = {}
    for c in cells_of(db, v.id):
        got[c.project_code_id] = got.get(c.project_code_id, 0) + c.amount
    return {nid: {"budget": b, "allocated": got.get(nid, 0), "unallocated": b - got.get(nid, 0)} for nid, b in budgets.items()}


# ---------------------------------------------------------------- công cụ phân bổ

def _tool_total(db: Session, v: PlanVersion, node: int, budget: int, week_set: set[date], explicit: Any) -> int:
    if explicit is not None:
        return money.parse_vnd(explicit, "amount")
    outside = sum(c.amount for c in cells_of(db, v.id) if c.project_code_id == node and c.week_start not in week_set)
    total = budget - outside
    if total < 0:
        raise rule("plan_overalloc", "Các tuần ngoài khoảng chọn đã vượt ngân sách của lá.", "Giảm số ở các tuần khác trước.", 422)
    return total


def tool_even(db, actor, access, project, v, node: int, from_week: date, to_week: date, amount: Any, ip=None) -> dict:
    sched = schedule_for(project, v)
    chosen = [w for w in sched if from_week <= w <= to_week]
    if not chosen:
        raise rule("validation", "Khoảng tuần không hợp lệ.", "Chọn tuần bắt đầu và tuần kết thúc trong lịch.", 422, {"from_week": "Chọn khoảng tuần."})
    budgets = leaf_budgets(db, project)
    if node not in budgets:
        raise rule("validation", "Mã này không phải nút lá của Rev hiệu lực.", "", 422, {"project_code_id": "Chọn nút lá."})
    total = _tool_total(db, v, node, budgets[node], set(chosen), amount)
    parts = money.split_even(total, len(chosen))
    return set_cells(db, actor, access, project, v, [{"project_code_id": node, "week_start": w, "amount": a} for w, a in zip(chosen, parts)], False, ip)


def tool_percent(db, actor, access, project, v, node: int, percents: list[dict], amount: Any, ip=None) -> dict:
    from decimal import Decimal, InvalidOperation
    sched = set(schedule_for(project, v))
    bps, wks = [], []
    for p in percents:
        try:
            d = Decimal(str(p["percent"]).replace(",", "."))
            if d < 0 or d != d.quantize(Decimal("0.01")):
                raise InvalidOperation
            bps.append(int(d * 100))
            wks.append(date.fromisoformat(str(p["week_start"])))
        except (InvalidOperation, KeyError, ValueError):
            raise rule("validation", "Phần trăm hoặc tuần chưa đúng.", "Nhập phần trăm tối đa hai chữ số thập phân và tuần là ngày thứ Hai.", 422, {"percents": "Chưa đúng."}) from None
    if sum(bps) != 10000:
        raise rule("plan_percent", f"Tổng phần trăm là {sum(bps) / 100:g} chứ chưa đủ 100.", "Chỉnh lại để tổng đúng 100%.", 422, {"percents": "Tổng phải bằng 100%."})
    if any(w not in sched for w in wks):
        raise rule("validation", "Có tuần ngoài lịch kế hoạch.", "", 422, {"percents": "Tuần ngoài lịch."})
    budgets = leaf_budgets(db, project)
    if node not in budgets:
        raise rule("validation", "Mã này không phải nút lá của Rev hiệu lực.", "", 422, {"project_code_id": "Chọn nút lá."})
    total = _tool_total(db, v, node, budgets[node], set(wks), amount)
    parts = money.split_percent(total, bps)
    return set_cells(db, actor, access, project, v, [{"project_code_id": node, "week_start": w, "amount": a} for w, a in zip(wks, parts)], False, ip)


def tool_copy_row(db, actor, access, project, v, from_node: int, to_node: int, ip=None) -> dict:
    src = [c for c in cells_of(db, v.id) if c.project_code_id == from_node]
    if not src:
        raise rule("validation", "Lá nguồn chưa có số nào để sao chép.", "", 422)
    return set_cells(db, actor, access, project, v, [{"project_code_id": to_node, "week_start": c.week_start, "amount": c.amount} for c in src], False, ip)


def tool_rebalance(db, actor, access, project, v, node: int, ip=None) -> dict:
    """"Dồn phần chưa chi sang các tuần sau" (spec 008 mục 3): chia đều phần ngân sách còn lại cho các tuần còn sửa được."""
    sched = schedule_for(project, v)
    locked = periods.locked_weeks(db, project, sched)
    editable = [w for w in sched if w not in locked]
    if not editable:
        raise rule("plan_no_editable", "Không còn tuần nào sửa được.", "", 409)
    budgets = leaf_budgets(db, project)
    if node not in budgets:
        raise rule("validation", "Mã này không phải nút lá của Rev hiệu lực.", "", 422, {"project_code_id": "Chọn nút lá."})
    locked_sum = sum(c.amount for c in cells_of(db, v.id) if c.project_code_id == node and c.week_start in locked)
    pool = budgets[node] - locked_sum
    parts = money.split_even(pool, len(editable))
    return set_cells(db, actor, access, project, v, [{"project_code_id": node, "week_start": w, "amount": a} for w, a in zip(editable, parts)], False, ip)


def add_weeks(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, count: int, ip: str | None = None) -> PlanVersion:
    _editable(project, access, v)
    if not (1 <= count <= 10):
        raise rule("validation", "Mỗi lần thêm từ 1 đến 10 tuần.", "", 422, {"count": "Từ 1 đến 10."})
    v.extra_weeks += count
    _audit(db, actor, "plan.add_weeks", v, project, {"extra_weeks": v.extra_weeks - count}, {"extra_weeks": v.extra_weeks}, f"Thêm {count} tuần vào lịch", ip)
    db.commit()
    return v


def remove_week(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, ip: str | None = None) -> PlanVersion:
    """Bớt tuần cuối đã thêm bằng "Thêm 1 tuần". Chỉ bớt được khi tuần đó trống (mọi ô bằng 0, không có dòng cung ứng)."""
    _editable(project, access, v)
    if v.extra_weeks <= 0:
        raise rule("validation", "Chỉ bớt được tuần đã thêm bằng nút \"Thêm 1 tuần\".", "Các tuần theo ngày khởi công và hoàn thành lấy từ Thông tin dự án.", 422)
    last = schedule_for(project, v)[-1]
    cells = [c for c in cells_of(db, v.id) if c.week_start == last]
    if any(c.amount for c in cells) or any(s.week_start == last for s in supply_of(db, v.id)):
        raise rule("week_not_empty", f"Tuần {last:%d/%m/%Y} còn số tiền hoặc dòng cung ứng nên chưa bớt được.",
                   "Đưa các ô của tuần này về 0 (hoặc chuyển số sang tuần khác) rồi bớt lại.", 409)
    # Ô của tuần này đều bằng 0 nên để nguyên (không xoá cứng dữ liệu nghiệp vụ); thêm lại tuần thì dùng lại các ô đó.
    v.extra_weeks -= 1
    _audit(db, actor, "plan.remove_week", v, project, {"extra_weeks": v.extra_weeks + 1}, {"extra_weeks": v.extra_weeks}, f"Bớt tuần {last:%d/%m/%Y} khỏi lịch", ip)
    db.commit()
    return v


# ---------------------------------------------------------------- cung ứng

def _supply_snapshot(s: SupplyLine) -> dict:
    return {"kind": s.kind, "project_code_id": s.project_code_id, "description": s.description, "unit": s.unit, "qty_milli": s.qty_milli,
            "week_start": s.week_start, "supplier": s.supplier}


def save_supply(db, actor, access, project, v, data: dict, line_id: int | None = None, ip=None) -> SupplyLine:
    _editable(project, access, v)
    tree = load_tree(db, project.id)
    if data.get("kind") not in SUPPLY_KINDS:
        raise rule("validation", "Loại cung ứng không hợp lệ.", "Chọn Thầu phụ, Cơ giới, Thiết bị hoặc Vật tư.", 422, {"kind": "Chọn loại."})
    nid = data.get("project_code_id")
    if nid not in tree.by_id or not tree.active(nid):
        raise rule("validation", "Mã chi phí không dùng được.", "Chọn mã đang dùng trong cây mã.", 422, {"project_code_id": "Chọn mã."})
    if tree.root_of(nid).code not in SUPPLY_ROOTS:
        raise rule("validation", "Kế hoạch cung ứng chỉ cho code 20, 30, 50, 60.", "", 422, {"project_code_id": "Chọn mã thuộc code 20, 30, 50 hoặc 60."})
    desc = (data.get("description") or "").strip()
    if not desc:
        raise rule("validation", "Thiếu mô tả.", "", 422, {"description": "Mô tả là bắt buộc."})
    ws = data.get("week_start")
    if ws:
        ws = ws if isinstance(ws, date) else date.fromisoformat(str(ws))
        if ws in periods.locked_weeks(db, project, [ws]):
            raise rule("week_locked", "Tuần cần thuộc kỳ đã chốt nên bị khoá.", "", 409)
    qty = money.parse_milli(data.get("qty", 0), "qty")
    s = db.get(SupplyLine, line_id) if line_id else None
    if line_id and (s is None or s.version_id != v.id or s.deleted_at is not None):
        raise not_found()
    if s is None:
        s = SupplyLine(version_id=v.id, created_by=actor.id)
        db.add(s)
    before = _supply_snapshot(s) if s.id else None
    s.kind, s.project_code_id, s.description, s.unit, s.qty_milli = data["kind"], nid, desc[:500], data.get("unit"), qty
    s.week_start, s.supplier, s.note, s.updated_by = ws or None, data.get("supplier"), data.get("note"), actor.id
    db.flush()
    _audit(db, actor, "plan.supply", v, project, before, _supply_snapshot(s), f"Cung ứng: {desc[:60]}", ip)
    db.commit()
    return s


def remove_supply(db, actor, access, project, v, line_id: int, ip=None) -> None:
    _editable(project, access, v)
    s = db.get(SupplyLine, line_id)
    if s is None or s.version_id != v.id or s.deleted_at is not None:
        raise not_found()
    s.deleted_at, s.deleted_by = clock.now(), actor.id
    _audit(db, actor, "plan.supply_remove", v, project, _supply_snapshot(s), None, "Xoá dòng cung ứng", ip)
    db.commit()


# ---------------------------------------------------------------- gửi, duyệt, từ chối

def check_complete(db: Session, project: Project, v: PlanVersion) -> list[dict]:
    tree = load_tree(db, project.id)
    out = []
    for nid, a in allocation(db, project, v).items():
        if a["unallocated"] != 0 and nid in tree.by_id:
            out.append({"code": tree.code(nid), "name": tree.name(nid), "budget": a["budget"], "allocated": a["allocated"], "diff": a["unallocated"]})
    return sorted(out, key=lambda r: r["code"])


def supply_warnings(db: Session, project: Project, v: PlanVersion) -> list[str]:
    """Cảnh báo theo code cấp 1 thuộc 20, 30, 50, 60 có ngân sách > 0 mà chưa có dòng cung ứng nào (không chặn duyệt)."""
    tree = load_tree(db, project.id)
    have_roots = {tree.root_of(s.project_code_id).id for s in supply_of(db, v.id) if s.project_code_id in tree.by_id}
    budget_by_root: dict[int, int] = {}
    for nid, b in leaf_budgets(db, project).items():
        if nid in tree.by_id:
            r = tree.root_of(nid).id
            budget_by_root[r] = budget_by_root.get(r, 0) + b
    return sorted(f"Chưa có dòng cung ứng cho code {tree.code(r)}" for r, b in budget_by_root.items()
                  if b > 0 and tree.code(r) in SUPPLY_ROOTS and r not in have_roots)


def submit(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, ip: str | None = None) -> dict:
    _editable(project, access, v)
    bad = check_complete(db, project, v)
    if bad:
        detail = "; ".join(f"{b['code']} lệch {b['diff']:+d}" for b in bad)
        raise rule("plan_unbalanced", f"Còn {len(bad)} lá chưa phân bổ đúng ngân sách nên chưa gửi duyệt được.", f"Lá lệch: {detail}.", 422, extra={"unbalanced": bad})
    v.status, v.submitted_by, v.updated_by = "CHO_PM", actor.id, actor.id
    db.add(PlanApproval(version_id=v.id, user_id=actor.id, decision="GUI", comment=None, at=clock.now()))
    _audit(db, actor, "plan.submit", v, project, {"status": "NHAP"}, {"status": "CHO_PM"}, f"Gửi duyệt KH chi tiết v{v.number}", ip)
    db.commit()
    return {"status": v.status, "warnings": supply_warnings(db, project, v)}


def approve(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, comment: str | None, ip: str | None = None) -> PlanVersion:
    if not can(access, "b2.approve", project.id):
        raise rule("forbidden", "Chỉ PM/SM (hoặc Tổng GĐ thay) duyệt kế hoạch chi tiết.", "", 403)
    if v.status != "CHO_PM":
        raise rule("plan_state", "Phiên bản chưa ở bước chờ duyệt.", "", 409)
    if v.submitted_by == actor.id:
        raise rule("self_approve", "Bạn là người gửi phiên bản này nên không tự duyệt được.", "Nhờ PM/SM khác hoặc Tổng GĐ duyệt thay.", 403)
    v.status, v.approved_by, v.approved_at, v.updated_by = "DA_DUYET", actor.id, clock.now(), actor.id
    db.add(PlanApproval(version_id=v.id, user_id=actor.id, decision="DUYET", comment=comment, at=clock.now()))
    if v.number == 1 and project.status == STATUS_PLAN:
        projects_svc.transition(db, actor, project, STATUS_RUNNING, ip)      # LAP_KE_HOACH → THUC_HIEN, mở B3
    _audit(db, actor, "plan.approve", v, project, {"status": "CHO_PM"}, {"status": "DA_DUYET", "by": actor.id}, f"Duyệt KH chi tiết v{v.number}", ip, v.reason)
    db.commit()
    return v


def reject(db: Session, actor: User, access: Access, project: Project, v: PlanVersion, reason: str | None, ip: str | None = None) -> PlanVersion:
    if not can(access, "b2.approve", project.id):
        raise rule("forbidden", "Chỉ PM/SM (hoặc Tổng GĐ thay) từ chối kế hoạch chi tiết.", "", 403)
    if v.status != "CHO_PM":
        raise rule("plan_state", "Phiên bản chưa ở bước chờ duyệt.", "", 409)
    if v.submitted_by == actor.id:
        raise rule("self_approve", "Bạn là người gửi phiên bản này nên không tự xử lý được.", "Nhờ PM/SM khác hoặc Tổng GĐ.", 403)
    why = require_reason(reason, 10)
    v.status, v.reject_reason, v.updated_by = "NHAP", why, actor.id
    db.add(PlanApproval(version_id=v.id, user_id=actor.id, decision="TU_CHOI", comment=why, at=clock.now()))
    _audit(db, actor, "plan.reject", v, project, {"status": "CHO_PM"}, {"status": "NHAP"}, f"Từ chối KH chi tiết v{v.number}", ip, why)
    db.commit()
    return v


# ---------------------------------------------------------------- hiển thị

def view(db: Session, project: Project, access: Access, v: PlanVersion, mode: str = "week") -> dict:
    """Lưới lá × tuần theo quyền (phòng chỉ thấy lá của mình, TC10), gộp theo tuần, kỳ hoặc tháng (TC8)."""
    tree = load_tree(db, project.id)
    sched = schedule_for(project, v)
    locked = periods.locked_weeks(db, project, sched)
    budgets = leaf_budgets(db, project)
    visible = tree.visible_ids(access, project.id)
    alloc = allocation(db, project, v)
    by_node: dict[int, dict[date, int]] = {}
    versions: dict[tuple[int, date], int] = {}
    for c in cells_of(db, v.id):
        by_node.setdefault(c.project_code_id, {})[c.week_start] = c.amount
        versions[(c.project_code_id, c.week_start)] = c.version
    p1 = project.period1_start
    rows = []
    for nid in sorted(budgets, key=lambda n: tree.code(n)):
        if visible is not None and nid not in visible:
            continue
        agg = weeks.aggregate(by_node.get(nid, {}), mode, p1) if mode != "week" or True else {}
        rows.append({"id": nid, "code": tree.code(nid), "name": tree.name(nid), "budget": budgets[nid], "allocated": alloc[nid]["allocated"],
                     "unallocated": alloc[nid]["unallocated"], "cells": agg,
                     "versions": {w.isoformat(): versions[(nid, w)] for w in by_node.get(nid, {})} if mode == "week" else {}})
    keys = sorted({k for r in rows for k in r["cells"]}) if mode != "week" else [w.isoformat() for w in sched]
    if mode == "period":
        keys = sorted({f"K{weeks.week_period(p1, w) or 0}" for w in sched}) if p1 else keys
    if mode == "month":
        keys = sorted({weeks.month_key(w) for w in sched})
    col_totals = {k: sum(r["cells"].get(k, 0) for r in rows) for k in keys}
    sup = [s for s in supply_of(db, v.id) if visible is None or s.project_code_id in visible]
    hist = list(db.scalars(select(PlanApproval).where(PlanApproval.version_id == v.id).order_by(PlanApproval.id)))
    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({a.user_id for a in hist} or {-1})))}
    return {
        "id": v.id, "number": v.number, "status": v.status, "status_name": STATUS_NAMES[v.status], "reason": v.reason, "link_note": v.link_note,
        "weeks": [w.isoformat() for w in sched], "locked_weeks": sorted(w.isoformat() for w in locked), "mode": mode, "columns": keys, "rows": rows,
        "column_totals": col_totals, "extra_weeks": v.extra_weeks,
        "supply": [{"id": s.id, "kind": s.kind, "kind_name": SUPPLY_KINDS[s.kind], "project_code_id": s.project_code_id, "code": tree.code(s.project_code_id),
                    "description": s.description, "unit": s.unit, "qty_milli": s.qty_milli, "week_start": s.week_start.isoformat() if s.week_start else None,
                    "supplier": s.supplier, "note": s.note, "version": s.version} for s in sup],
        "history": [{"user": users.get(a.user_id), "decision": a.decision, "comment": a.comment, "at": a.at.isoformat()} for a in hist],
        "reject_reason": v.reject_reason,
        "permissions": {"edit": can(access, "b2.edit", project.id) and v.status == "NHAP",
                        "approve": can(access, "b2.approve", project.id) and v.status == "CHO_PM" and v.submitted_by != access.user_id},
        "all_codes": get_scope(access, project.id).all_codes,
    }


def compare(db: Session, project: Project, access: Access, old: PlanVersion, new: PlanVersion) -> dict:
    """So sánh hai phiên bản (spec 008 mục 4): ô nào đổi, chênh từng tuần và từng lá; tổng mỗi lá bằng nhau."""
    tree = load_tree(db, project.id)
    visible = tree.visible_ids(access, project.id)
    a, b = {}, {}
    for c in cells_of(db, old.id):
        a[(c.project_code_id, c.week_start)] = c.amount
    for c in cells_of(db, new.id):
        b[(c.project_code_id, c.week_start)] = c.amount
    rows = {}
    for key in set(a) | set(b):
        nid, w = key
        if visible is not None and nid not in visible:
            continue
        d = b.get(key, 0) - a.get(key, 0)
        r = rows.setdefault(nid, {"id": nid, "code": tree.code(nid), "name": tree.name(nid), "old_total": 0, "new_total": 0, "changes": []})
        r["old_total"] += a.get(key, 0)
        r["new_total"] += b.get(key, 0)
        if d:
            r["changes"].append({"week": w.isoformat(), "old": a.get(key, 0), "new": b.get(key, 0), "diff": d})
    out = sorted(rows.values(), key=lambda r: r["code"])
    for r in out:
        r["changes"].sort(key=lambda c: c["week"])
        r["same_total"] = r["old_total"] == r["new_total"]
    return {"old": old.number, "new": new.number, "rows": out}


def _register_trash() -> None:
    from . import trash

    def guard(db: Session, v: PlanVersion) -> None:
        if open_version(db, v.project_id) is not None:
            raise rule("plan_open_exists", "Đang có một phiên bản khác đang mở nên chưa khôi phục được.", "Xử lý phiên bản đang mở trước.", 409)
        # Số cũ đã được bản khác dùng (sau khi bỏ nháp, bản mới lấy lại số đó) thì khôi phục với số kế tiếp.
        if db.scalar(select(PlanVersion.id).where(PlanVersion.project_id == v.project_id, PlanVersion.number == v.number,
                                                  PlanVersion.deleted_at.is_(None), PlanVersion.id != v.id)) is not None:
            v.number = _next_number(db, v.project_id)

    trash.register(trash.TrashType(name="plan_version", label="KH chi tiết (nháp)", model=PlanVersion,
                                   describe=lambda o: f"KH chi tiết v{o.number}", project_column=PlanVersion.project_id,
                                   restore_action="b2.edit", restore_guard=guard))


_register_trash()
_ = (datetime, check_version)
