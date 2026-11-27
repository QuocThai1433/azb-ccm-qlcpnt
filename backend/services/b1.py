"""B1: ngân sách Rev, lấy ý kiến phòng, duyệt PM/SM và Tổng GĐ, khoá baseline (spec 004)."""
import io
from typing import Any

from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_BUDGET, STATUS_PLAN
from ..models import (Department, Project, ProjectCostCode, Rev, RevApproval, RevLine, User)
from ..permissions import Access, can, get_scope
from . import audit, b0 as b0svc
from . import projects as projects_svc
from .budget_common import Tree, load_tree
from .common import check_version, not_found, require_reason, rule

STATUS_NAMES = {"NHAP": "Nháp", "LAY_Y_KIEN": "Lấy ý kiến phòng", "CHO_PM": "Chờ PM/SM", "CHO_TGD": "Chờ Tổng GĐ", "DA_DUYET": "Đã duyệt"}


# ---------------------------------------------------------------- truy vấn

def open_rev(db: Session, pid: int) -> Rev | None:
    return db.scalar(select(Rev).where(Rev.project_id == pid, Rev.status != "DA_DUYET", Rev.deleted_at.is_(None)))


def effective_rev(db: Session, pid: int) -> Rev | None:
    """Rev hiệu lực = Rev đã duyệt gần nhất (baseline)."""
    return db.scalar(select(Rev).where(Rev.project_id == pid, Rev.status == "DA_DUYET", Rev.deleted_at.is_(None)).order_by(Rev.number.desc()))


def shown_rev(db: Session, pid: int) -> Rev | None:
    return open_rev(db, pid) or effective_rev(db, pid)


def get_rev(db: Session, pid: int, rev_id: int) -> Rev:
    rev = db.get(Rev, rev_id)
    if rev is None or rev.project_id != pid or rev.deleted_at is not None:
        raise not_found()
    return rev


def lines_of(db: Session, rev_id: int) -> list[RevLine]:
    return list(db.scalars(select(RevLine).where(RevLine.rev_id == rev_id, RevLine.deleted_at.is_(None)).order_by(RevLine.id)))


def line_values(lines: list[RevLine]) -> dict[int, int]:
    return {l.project_code_id: l.amount for l in lines}


def total_of(lines: list[RevLine]) -> int:
    return sum(l.amount for l in lines)


def required_departments(tree: Tree, lines: list[RevLine]) -> set[int]:
    """Phòng có ít nhất một dòng số tiền > 0 trong code của mình (Q5: cần một TP của mỗi phòng đó xác nhận)."""
    need: set[int] = set()
    for l in lines:
        if l.amount > 0:
            need |= set(tree.eff.get(l.project_code_id, ()))
    return need


def approvals_of(db: Session, rev_id: int) -> list[RevApproval]:
    return list(db.scalars(select(RevApproval).where(RevApproval.rev_id == rev_id).order_by(RevApproval.id)))


def confirmed_departments(db: Session, rev: Rev) -> set[int]:
    return {a.department_id for a in approvals_of(db, rev.id) if a.cycle == rev.cycle and a.step == "DEPT" and a.decision == "DONG_Y"}


def _record(db: Session, rev: Rev, step: str, user: User, decision: str, comment: str | None, dept: int | None = None) -> None:
    db.add(RevApproval(rev_id=rev.id, cycle=rev.cycle, step=step, department_id=dept, user_id=user.id, decision=decision,
                       comment=comment, at=clock.now()))


def _audit(db, actor, action, rev, project, before, after, summary, ip, reason=None):
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type="rev", object_id=rev.id, project_id=project.id,
                 before=before, after={**(after or {}), **({"reason": reason} if reason else {})},
                 summary=summary + (f" (lý do: {reason})" if reason else ""), ip=ip)


# ---------------------------------------------------------------- lãi

def contract_value_of(db: Session, project: Project, rev: Rev | None) -> int | None:
    """Giá trị hợp đồng áp cho một Rev: Rev sinh từ B5 (VO) lưu giá trị riêng, các Rev khác lấy ở hợp đồng (spec 010 mục 5)."""
    if rev is not None and rev.contract_value is not None:
        return rev.contract_value
    c = b0svc.get_contract(db, project.id)
    return c.value if c else None


def effective_contract_value(db: Session, project: Project) -> int | None:
    return contract_value_of(db, project, effective_rev(db, project.id))


def profit_info(db: Session, project: Project, lines: list[RevLine], rev: Rev | None = None) -> dict | None:
    value = contract_value_of(db, project, rev)
    if value is None:
        return None
    total = total_of(lines)
    p = value - total
    return {"contract_value": value, "total": total, "profit": p, "profit_pct": money.percent_str(p, value), "negative": p < 0}


def _approval_reason(db: Session, project: Project, rev: Rev, lines: list[RevLine], reason: str | None) -> str | None:
    """Lãi âm: không chặn nhưng nút duyệt đổi thành 'Duyệt dù lãi âm' kèm lý do bắt buộc (spec 004 mục 3)."""
    info = profit_info(db, project, lines, rev)
    if info and info["negative"]:
        return require_reason(reason, 10, "loss_reason")
    return None


# ---------------------------------------------------------------- tạo Rev và dòng

def _ensure_level1(db: Session, rev: Rev, tree: Tree, actor: User) -> None:
    """Mức tối thiểu: mọi code cấp 1 đang dùng có một nút lá nằm dưới (thêm dòng 0 nếu chưa có)."""
    have = {l.project_code_id for l in lines_of(db, rev.id)}
    for n in tree.level1():
        if not tree.active(n.id):
            continue
        branch = {n.id} | tree.descendants(n.id)
        if not (branch & have):
            db.add(RevLine(rev_id=rev.id, project_code_id=n.id, amount=0, created_by=actor.id, updated_by=actor.id))
    db.flush()


def create_rev(db: Session, actor: User, access: Access, project: Project, source: str, ip: str | None = None) -> Rev:
    if not can(access, "b1.draft", project.id):
        raise rule("forbidden", "Chỉ QS lập Rev.", "", 403)
    if project.status != STATUS_BUDGET:
        raise rule("b1_state", "Chỉ lập Rev khi dự án ở bước Lập ngân sách.",
                   "Dự án cần được PM/SM nhận bàn giao ở B0 trước." if project.status == "BAN_GIAO" else "Rev đã duyệt không lập lại; thay đổi qua B5 (đợt sau).")
    if open_rev(db, project.id) is not None:
        raise rule("rev_open_exists", "Dự án đang có một Rev chưa duyệt.", "Xử lý Rev đang mở trước, mỗi dự án chỉ có một Rev chưa duyệt.", 409)
    if source not in ("bid", "excel", "blank"):
        raise rule("validation", "Cách tạo Rev không hợp lệ.", "Chọn lấy từ dự toán, nhập Excel hoặc tạo trống.", 422, {"source": "Chọn cách tạo."})
    number = (db.scalar(select(func.max(Rev.number)).where(Rev.project_id == project.id)) or 0) + 1
    tree = load_tree(db, project.id)
    rev = Rev(project_id=project.id, number=number, status="NHAP", cycle=1, source=source,
              bid_total_at_create=b0svc.bid_total(db, project.id), created_by=actor.id, updated_by=actor.id)
    db.add(rev)
    db.flush()
    if source == "bid":
        for b in b0svc.bid_rows(db, project.id):
            db.add(RevLine(rev_id=rev.id, project_code_id=b.project_code_id, amount=b.amount, note=b.note, created_by=actor.id, updated_by=actor.id))
        db.flush()
    _ensure_level1(db, rev, tree, actor)
    _audit(db, actor, "rev.create", rev, project, None, {"number": number, "source": source}, f"Lập Rev{number:02d} ({source})", ip)
    db.commit()
    return rev


def _editable_draft(db: Session, access: Access, project: Project, rev: Rev) -> None:
    if not can(access, "b1.draft", project.id):
        raise rule("forbidden", "Chỉ QS sửa Rev.", "", 403)
    if rev.status == "DA_DUYET":
        raise rule("rev_locked", f"Rev{rev.number:02d} đã duyệt nên khoá vĩnh viễn.", "Thay đổi phải qua bước đổi ngân sách (B5, đợt sau).")
    if rev.status != "NHAP":
        raise rule("rev_locked", "Rev đã gửi nên QS chưa sửa được.", "Chờ Rev bị trả về Nháp, hoặc xử lý ý kiến đang chờ.")


def set_line(db: Session, actor: User, access: Access, project: Project, rev: Rev, node_id: int, amount: Any, note: str | None,
             version: int | None, ip: str | None = None) -> RevLine:
    _editable_draft(db, access, project, rev)
    tree = load_tree(db, project.id)
    if node_id not in tree.by_id:
        raise rule("validation", "Mã chi phí không có trong dự án.", "Chọn mã trong cây mã.", 422, {"project_code_id": "Chọn mã chi phí."})
    if not tree.active(node_id):
        raise rule("validation", f"Mã {tree.code(node_id)} đã ngừng dùng nên không nhận số tiền mới.", "Chọn mã đang dùng.", 422, {"project_code_id": "Mã đã ngừng dùng."})
    value = money.parse_vnd(amount, "amount")
    lines = lines_of(db, rev.id)
    by_node = {l.project_code_id: l for l in lines}
    anc, desc = tree.ancestors(node_id), tree.descendants(node_id)
    for a in anc:
        if a in by_node:
            if by_node[a].amount != 0:
                raise rule("rev_leaf_conflict", f"Mã {tree.code(a)} (cấp trên của {tree.code(node_id)}) đã có số tiền.",
                           "Mỗi nhánh chỉ nhập số ở nút lá. Xoá số ở nút cha trước, hoặc nhập ở chính nút cha.", 409, {"project_code_id": "Trùng nhánh."})
            by_node[a].deleted_at, by_node[a].deleted_by = clock.now(), actor.id      # dòng 0 giữ chỗ ở nút cha: bỏ đi khi nhập ở nút con
    for d in desc:
        if d in by_node:
            raise rule("rev_leaf_conflict", f"Mã {tree.code(d)} (cấp dưới của {tree.code(node_id)}) đã có dòng.",
                       "Nút cha chỉ là tổng của các nút con, không nhập số ở cả hai cấp.", 409, {"project_code_id": "Trùng nhánh."})
    existing = by_node.get(node_id)
    if existing is not None and existing.deleted_at is None:
        check_version(existing, version)
        before = {"amount": existing.amount, "note": existing.note}
        existing.amount, existing.note, existing.updated_by = value, (note or None), actor.id
        line = existing
        action = "rev.line_update"
    else:
        line = RevLine(rev_id=rev.id, project_code_id=node_id, amount=value, note=(note or None), created_by=actor.id, updated_by=actor.id)
        db.add(line)
        before = None
        action = "rev.line_create"
    db.flush()
    _audit(db, actor, action, rev, project, before, {"code": tree.code(node_id), "amount": value, "note": note}, f"Rev{rev.number:02d}: mã {tree.code(node_id)} = {value}", ip)
    db.commit()
    return line


def remove_line(db: Session, actor: User, access: Access, project: Project, rev: Rev, line_id: int, ip: str | None = None) -> None:
    _editable_draft(db, access, project, rev)
    l = db.get(RevLine, line_id)
    if l is None or l.rev_id != rev.id or l.deleted_at is not None:
        raise not_found()
    tree = load_tree(db, project.id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    _audit(db, actor, "rev.line_remove", rev, project, {"code": tree.code(l.project_code_id), "amount": l.amount}, None,
           f"Rev{rev.number:02d}: xoá dòng mã {tree.code(l.project_code_id)}", ip)
    db.commit()


# ---------------------------------------------------------------- luồng duyệt

def _back_to_draft(rev: Rev) -> None:
    rev.status = "NHAP"
    rev.cycle += 1     # mọi xác nhận và duyệt trước đó mất hiệu lực, lịch sử giữ, đánh dấu "ở bản trước"


def submit(db: Session, actor: User, access: Access, project: Project, rev: Rev, ip: str | None = None) -> Rev:
    _editable_draft(db, access, project, rev)
    tree = load_tree(db, project.id)
    lines = lines_of(db, rev.id)
    if total_of(lines) <= 0:
        raise rule("rev_zero", "Tổng Rev đang bằng 0 nên chưa gửi được.", "Nhập số tiền cho các mã rồi gửi lại.", 422)
    _ensure_level1(db, rev, tree, actor)
    lines = lines_of(db, rev.id)
    need = required_departments(tree, lines)
    rev.status = "LAY_Y_KIEN" if need else "CHO_PM"
    rev.updated_by = actor.id
    _audit(db, actor, "rev.submit", rev, project, {"status": "NHAP"}, {"status": rev.status, "departments": sorted(need)}, f"Gửi Rev{rev.number:02d} lấy ý kiến", ip)
    db.commit()
    return rev


def confirm(db: Session, actor: User, access: Access, project: Project, rev: Rev, department_id: int, decision: str,
            comment: str | None, ip: str | None = None) -> Rev:
    if not can(access, "b1.confirm", project.id):
        raise rule("forbidden", "Chỉ trưởng phòng xác nhận phần của phòng mình.", "", 403)
    if department_id not in access.department_ids:
        raise rule("forbidden", "Bạn không thuộc phòng này nên không xác nhận được.", "", 403)
    if rev.status != "LAY_Y_KIEN":
        raise rule("rev_state", "Rev không ở bước lấy ý kiến phòng.", "", 409)
    tree = load_tree(db, project.id)
    need = required_departments(tree, lines_of(db, rev.id))
    if department_id not in need:
        raise rule("forbidden", "Phòng này không có code nào có số tiền trong Rev nên không cần xác nhận.", "", 403)
    if decision not in ("DONG_Y", "YEU_CAU_SUA"):
        raise rule("validation", "Chọn Đồng ý hoặc Yêu cầu sửa.", "", 422, {"decision": "Chọn một quyết định."})
    dept = db.get(Department, department_id)
    if decision == "YEU_CAU_SUA":
        why = require_reason(comment, 10, "comment")
        _record(db, rev, "DEPT", actor, decision, why, department_id)
        _back_to_draft(rev)
        _audit(db, actor, "rev.dept_reject", rev, project, {"status": "LAY_Y_KIEN"}, {"status": "NHAP", "department": dept.code}, f"{dept.code} yêu cầu sửa Rev{rev.number:02d}", ip, why)
    else:
        _record(db, rev, "DEPT", actor, decision, (comment or None), department_id)
        db.flush()
        if need <= confirmed_departments(db, rev):
            rev.status = "CHO_PM"
        _audit(db, actor, "rev.dept_confirm", rev, project, None, {"department": dept.code, "status": rev.status}, f"{dept.code} đồng ý Rev{rev.number:02d}", ip)
    rev.updated_by = actor.id
    db.commit()
    return rev


def approve_pm(db: Session, actor: User, access: Access, project: Project, rev: Rev, comment: str | None, loss_reason: str | None,
               ip: str | None = None) -> Rev:
    if not can(access, "b1.approve_pm", project.id):
        raise rule("forbidden", "Chỉ PM/SM duyệt bước này.", "", 403)
    if rev.status != "CHO_PM":
        raise rule("rev_state", "Rev chưa đến bước PM/SM duyệt." if rev.status in ("NHAP", "LAY_Y_KIEN") else "Rev không ở bước PM/SM duyệt.",
                   "Còn phòng chưa xác nhận." if rev.status == "LAY_Y_KIEN" else "", 409)
    why = _approval_reason(db, project, rev, lines_of(db, rev.id), loss_reason)
    _record(db, rev, "PM", actor, "DUYET", comment or why)
    rev.status, rev.updated_by = "CHO_TGD", actor.id
    _audit(db, actor, "rev.approve_pm", rev, project, {"status": "CHO_PM"}, {"status": "CHO_TGD"}, f"PM/SM duyệt Rev{rev.number:02d}", ip, why)
    db.commit()
    return rev


def approve_final(db: Session, actor: User, access: Access, project: Project, rev: Rev, comment: str | None, loss_reason: str | None,
                  ip: str | None = None) -> Rev:
    if not can(access, "b1.approve_final", project.id):
        raise rule("forbidden", "Chỉ Tổng Giám đốc duyệt cuối.", "", 403)
    if rev.status != "CHO_TGD":
        raise rule("rev_state", "Rev chưa qua PM/SM duyệt nên Tổng GĐ chưa duyệt được.", "", 409)
    why = _approval_reason(db, project, rev, lines_of(db, rev.id), loss_reason)
    _record(db, rev, "TGD", actor, "DUYET", comment or why)
    rev.status, rev.approved_at, rev.approved_by, rev.loss_reason, rev.updated_by = "DA_DUYET", clock.now(), actor.id, why, actor.id
    projects_svc.transition(db, actor, project, STATUS_PLAN, ip)      # LAP_NGAN_SACH → LAP_KE_HOACH (commit)
    _audit(db, actor, "rev.approve_final", rev, project, {"status": "CHO_TGD"}, {"status": "DA_DUYET", "by": actor.id}, f"Tổng GĐ duyệt Rev{rev.number:02d}", ip, why)
    db.commit()
    return rev


def reject(db: Session, actor: User, access: Access, project: Project, rev: Rev, reason: str | None, ip: str | None = None) -> Rev:
    if rev.status == "CHO_PM":
        if not can(access, "b1.approve_pm", project.id):
            raise rule("forbidden", "Chỉ PM/SM từ chối ở bước này.", "", 403)
        step = "PM"
    elif rev.status == "CHO_TGD":
        if not can(access, "b1.approve_final", project.id):
            raise rule("forbidden", "Chỉ Tổng Giám đốc từ chối ở bước này.", "", 403)
        step = "TGD"
    else:
        raise rule("rev_state", "Rev không ở bước duyệt nên chưa từ chối được.", "", 409)
    why = require_reason(reason, 10)
    _record(db, rev, step, actor, "TU_CHOI", why)
    before = rev.status
    _back_to_draft(rev)
    rev.updated_by = actor.id
    _audit(db, actor, "rev.reject", rev, project, {"status": before}, {"status": "NHAP", "step": step}, f"Từ chối Rev{rev.number:02d}", ip, why)
    db.commit()
    return rev


# ---------------------------------------------------------------- hiển thị theo quyền

def view(db: Session, project: Project, access: Access, rev: Rev) -> dict:
    """Rev theo quyền người xem (spec 004 mục 3, TC8, TC13): phòng chỉ thấy code của mình; không có quyền xem lãi thì
    không có tổng Rev, giá trị hợp đồng, lãi."""
    tree = load_tree(db, project.id)
    lines = lines_of(db, rev.id)
    visible = tree.visible_ids(access, project.id)
    totals = tree.rollup(line_values(lines))
    show = (lambda nid: True) if visible is None else (lambda nid: nid in visible)
    bid = {b.project_code_id: b.amount for b in b0svc.bid_rows(db, project.id)}
    can_bid = can(access, "contract_value.view", project.id)
    bid_totals = tree.rollup(bid) if can_bid else {}
    nodes = []
    for nid, node in tree.by_id.items():
        if not show(nid):
            continue
        row = {"id": nid, "code": node.code, "name": node.name, "level": node.level, "parent_id": node.parent_id,
               "is_leaf": not tree.kids.get(nid), "amount": totals.get(nid, 0), "line_id": None, "note": None, "version": None}
        nodes.append(row)
    by_node = {l.project_code_id: l for l in lines}
    for r in nodes:
        l = by_node.get(r["id"])
        if l:
            r.update(line_id=l.id, note=l.note, version=l.version)
        if can_bid:
            r["bid"] = bid_totals.get(r["id"], 0)
            r["diff"] = r["amount"] - r["bid"]
    need = required_departments(tree, lines)
    dept_rows = {d.id: d for d in db.scalars(select(Department).where(Department.id.in_(need or {-1})))}
    confirmed = confirmed_departments(db, rev)
    hist = []
    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({a.user_id for a in approvals_of(db, rev.id)} or {-1})))}
    for a in approvals_of(db, rev.id):
        if a.step == "DEPT" and visible is not None and a.department_id not in access.department_ids:
            continue
        hist.append({"step": a.step, "department": dept_rows.get(a.department_id).code if a.department_id in dept_rows else None,
                     "user": users.get(a.user_id), "decision": a.decision, "comment": a.comment, "at": a.at.isoformat(),
                     "previous": a.cycle < rev.cycle})
    out: dict = {
        "id": rev.id, "number": rev.number, "status": rev.status, "status_name": STATUS_NAMES[rev.status], "cycle": rev.cycle, "source": rev.source,
        "nodes": nodes, "history": hist, "version": rev.version,
        # Rev sinh từ phiếu đổi ngân sách (B5) không có bước phòng xác nhận: không liệt kê phòng "chờ xác nhận".
        "departments": [] if rev.change_id is not None else
                       [{"id": d, "code": dept_rows[d].code, "name": dept_rows[d].name, "confirmed": d in confirmed} for d in sorted(need) if d in dept_rows
                        if visible is None or d in access.department_ids],
        "approved_at": rev.approved_at.isoformat() if rev.approved_at else None,
    }
    if can(access, "profit.view", project.id):
        info = profit_info(db, project, lines, rev)
        out["total"] = total_of(lines)
        out["profit"] = info
    bid_changed = rev.bid_total_at_create != b0svc.bid_total(db, project.id)
    if can_bid and bid_changed and rev.status != "DA_DUYET":
        out["warnings"] = ["Dự toán dự thầu đã đổi sau khi tạo Rev"]
    scope = get_scope(access, project.id)
    out["permissions"] = {
        "edit": can(access, "b1.draft", project.id) and rev.status == "NHAP",
        "confirm_departments": [d for d in sorted(need) if d in access.department_ids] if (can(access, "b1.confirm", project.id) and rev.status == "LAY_Y_KIEN") else [],
        "approve_pm": can(access, "b1.approve_pm", project.id) and rev.status == "CHO_PM",
        "approve_final": can(access, "b1.approve_final", project.id) and rev.status == "CHO_TGD",
        "submit": can(access, "b1.draft", project.id) and rev.status == "NHAP", "all_codes": scope.all_codes,
    }
    return out


def export_xlsx(db: Session, project: Project, access: Access, rev: Rev, actor: User) -> bytes:
    """Xuất Rev: chỉ dòng người xuất được xem, có dòng 'Xuất bởi, lúc' ở cuối (spec 004 mục 6)."""
    v = view(db, project, access, rev)
    wb = Workbook()
    ws = wb.active
    ws.title = f"Rev{rev.number:02d}"
    ws.append(["Mã chi phí", "Tên", "Số tiền (VND)"])
    for n in sorted(v["nodes"], key=lambda r: r["code"]):
        ws.append([n["code"], n["name"], n["amount"]])
    if "total" in v:
        ws.append(["", "Tổng Rev", v["total"]])
    ws.append([])
    ws.append([f"Xuất bởi {actor.full_name}, lúc {clock.now().astimezone(clock.VN_TZ).strftime('%d/%m/%Y %H:%M')}"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
