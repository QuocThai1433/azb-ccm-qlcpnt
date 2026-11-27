"""B5: phiếu đổi ngân sách (VO hoặc code vượt); Tổng GĐ duyệt thì sinh Rev mới (spec 010)."""
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED, STATUS_RUNNING
from ..models import (ChangeApproval, ChangeLine, ChangeRequest, Project, Rev, RevLine, User, VoFlag)
from ..permissions import Access, can, get_scope
from . import audit, b1 as b1svc, inbox
from .budget_common import load_tree
from .common import check_version, not_found, require_reason, rule

STATUS_NAMES = {"NHAP": "Nháp", "CHO_PM": "Chờ PM/SM", "CHO_TGD": "Chờ Tổng GĐ", "DA_DUYET": "Đã duyệt"}
KIND_NAMES = {"VO": "Phát sinh từ chủ đầu tư (VO)", "VUOT": "Code vượt ngân sách"}


# ---------------------------------------------------------------- truy vấn

def get_change(db: Session, pid: int, change_id: int) -> ChangeRequest:
    ch = db.get(ChangeRequest, change_id)
    if ch is None or ch.project_id != pid or ch.deleted_at is not None:
        raise not_found()
    return ch


def changes_of(db: Session, pid: int) -> list[ChangeRequest]:
    return list(db.scalars(select(ChangeRequest).where(ChangeRequest.project_id == pid, ChangeRequest.deleted_at.is_(None)).order_by(ChangeRequest.number)))


def lines_of(db: Session, cid: int) -> list[ChangeLine]:
    return list(db.scalars(select(ChangeLine).where(ChangeLine.change_id == cid, ChangeLine.deleted_at.is_(None)).order_by(ChangeLine.id)))


def approvals_of(db: Session, cid: int) -> list[ChangeApproval]:
    return list(db.scalars(select(ChangeApproval).where(ChangeApproval.change_id == cid).order_by(ChangeApproval.id)))


def open_changes(db: Session, pid: int) -> list[ChangeRequest]:
    """Phiếu chưa duyệt (B7 đòi không còn phiếu nào)."""
    return [c for c in changes_of(db, pid) if c.status != "DA_DUYET"]


def code_of(n: int) -> str:
    return f"PĐ-{n:02d}"


def _running(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng nên không đổi ngân sách nữa.", "Dự án đã quyết toán, không có đường quay lại.")
    if project.status != STATUS_RUNNING:
        raise rule("b5_state", "Chỉ đổi ngân sách khi dự án đã sang bước Thực hiện.",
                   "Hoàn tất B1 và B2 trước; trước đó chỉ sửa Rev đang nháp." )


def _audit(db, actor, action, ch, project, before, after, summary, ip, reason=None):
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type="change_request", object_id=ch.id, project_id=project.id,
                 before=before, after={**(after or {}), **({"reason": reason} if reason else {})},
                 summary=summary + (f" (lý do: {reason})" if reason else ""), ip=ip)


def _record(db: Session, ch: ChangeRequest, step: str, user: User, decision: str, comment: str | None) -> None:
    db.add(ChangeApproval(change_id=ch.id, cycle=ch.cycle, step=step, user_id=user.id, decision=decision, comment=comment, at=clock.now()))


# ---------------------------------------------------------------- tính Rev mới

def apply(db: Session, project: Project, lines: list[ChangeLine]) -> dict:
    """Áp các dòng chênh lệch lên Rev hiệu lực (chưa ghi DB). Trả về số mới theo code lá, danh sách vấn đề và Rev nền."""
    base = b1svc.effective_rev(db, project.id)
    if base is None:
        raise rule("b5_state", "Chưa có Rev hiệu lực để đổi.", "Hoàn tất B1 (Tổng GĐ duyệt Rev) trước.")
    tree = load_tree(db, project.id)
    base_lines = b1svc.lines_of(db, base.id)
    cur = {l.project_code_id: l.amount for l in base_lines}
    notes = {l.project_code_id: l.note for l in base_lines}
    problems: list[str] = []
    for ln in lines:
        nid = ln.project_code_id
        code = tree.code(nid)
        anc, desc = tree.ancestors(nid), tree.descendants(nid)
        up = [a for a in anc if cur.get(a, 0) != 0]
        down = [d for d in desc if d in cur]
        if up or down:
            other = tree.code((up or down)[0])
            problems.append(f"Mã {code} cùng nhánh với mã {other} đã có số tiền (mỗi nhánh chỉ đổi ở nút lá)")
            continue
        for a in anc:
            cur.pop(a, None)                         # dòng 0 giữ chỗ ở nút cha thì bỏ đi
        new = cur.get(nid, 0) + ln.delta
        if new < 0:
            problems.append(f"Mã {code}: {money_text(cur.get(nid, 0))} {ln.delta:+,} = {new:,} (không được âm)".replace(",", "."))
            continue
        cur[nid] = new
    return {"base": base, "tree": tree, "after": cur, "notes": notes, "problems": problems}


def money_text(v: int) -> str:
    return f"{v:,}".replace(",", ".")


def _checked(db: Session, project: Project, ch: ChangeRequest) -> dict:
    res = apply(db, project, lines_of(db, ch.id))
    if res["problems"]:
        raise rule("b5_invalid", "Phiếu làm ngân sách không hợp lệ: " + "; ".join(res["problems"]) + ".",
                   "Sửa hoặc xoá các dòng nêu trên rồi gửi lại.", 422, extra={"problems": res["problems"]})
    return res


def profit_preview(db: Session, project: Project, ch: ChangeRequest, res: dict) -> dict | None:
    """Lãi trước và sau đổi (None nếu dự án chưa có hợp đồng)."""
    base: Rev = res["base"]
    value = b1svc.contract_value_of(db, project, base)
    if value is None:
        return None
    total_before = sum(l.amount for l in b1svc.lines_of(db, base.id))
    total_after = sum(res["after"].values())
    after_value = value + ch.contract_delta
    p0, p1 = value - total_before, after_value - total_after
    return {"contract_before": value, "contract_after": after_value, "total_before": total_before, "total_after": total_after,
            "profit_before": p0, "profit_after": p1, "profit_pct_after": money.percent_str(p1, after_value), "negative": p1 < 0}


def _loss_reason(db: Session, project: Project, ch: ChangeRequest, res: dict, reason: str | None) -> str | None:
    pv = profit_preview(db, project, ch, res)
    if pv and pv["negative"]:
        return require_reason(reason, 10, "loss_reason")
    return None


# ---------------------------------------------------------------- tạo và sửa

def _need(access: Access, action: str, project: Project, text: str) -> None:
    if not can(access, action, project.id):
        raise rule("forbidden", text, "", 403)


def _clean_head(kind: Any, title: Any, reason: Any, delta: Any, link_note: Any) -> dict:
    if kind not in KIND_NAMES:
        raise rule("validation", "Chọn loại phiếu: VO hoặc code vượt.", "", 422, {"kind": "Chọn loại phiếu."})
    t = (title or "").strip() if isinstance(title, str) else ""
    if not t:
        raise rule("validation", "Cần nhập tiêu đề phiếu.", "Ví dụ: VO số 3 – thêm hạng mục chống thấm.", 422, {"title": "Nhập tiêu đề."})
    why = require_reason(reason if isinstance(reason, str) else None, 20, "reason")
    d = money.parse_vnd(delta if delta not in (None, "") else 0, "contract_delta")
    if kind == "VUOT" and d != 0:
        raise rule("validation", "Phiếu code vượt không đổi giá trị hợp đồng.", "Để giá trị hợp đồng tăng bằng 0, hoặc chọn loại VO.", 422,
                   {"contract_delta": "Phải bằng 0 với phiếu code vượt."})
    return {"kind": kind, "title": t[:200], "reason": why, "contract_delta": d, "link_note": ((link_note or "").strip()[:500] or None) if isinstance(link_note, str) or link_note is None else None}


def create(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> ChangeRequest:
    _need(access, "b5.draft", project, "Chỉ QS lập phiếu đổi ngân sách.")
    _running(project)
    head = _clean_head(data.get("kind"), data.get("title"), data.get("reason"), data.get("contract_delta"), data.get("link_note"))
    number = (db.scalar(select(func.max(ChangeRequest.number)).where(ChangeRequest.project_id == project.id)) or 0) + 1
    ch = ChangeRequest(project_id=project.id, number=number, status="NHAP", cycle=1, created_by=actor.id, updated_by=actor.id, **head)
    db.add(ch)
    db.flush()
    _audit(db, actor, "change.create", ch, project, None, {"number": number, "kind": ch.kind, "title": ch.title}, f"Lập {code_of(number)} ({ch.kind})", ip, ch.reason)
    db.commit()
    return ch


def _editable(access: Access, project: Project, ch: ChangeRequest) -> None:
    _need(access, "b5.draft", project, "Chỉ QS sửa phiếu đổi ngân sách.")
    if ch.status == "DA_DUYET":
        raise rule("change_locked", f"{code_of(ch.number)} đã duyệt nên khoá vĩnh viễn.", "Cần đổi nữa thì lập phiếu mới.")
    if ch.status != "NHAP":
        raise rule("change_locked", "Phiếu đã gửi nên QS chưa sửa được.", "Chờ phiếu bị trả về Nháp.")
    _running(project)


def update(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, data: dict, version: int | None, ip: str | None = None) -> ChangeRequest:
    _editable(access, project, ch)
    check_version(ch, version)
    merged = {"kind": ch.kind, "title": ch.title, "reason": ch.reason, "contract_delta": ch.contract_delta, "link_note": ch.link_note}
    merged.update({k: v for k, v in data.items() if k in merged})
    head = _clean_head(merged["kind"], merged["title"], merged["reason"], merged["contract_delta"], merged["link_note"])
    before = {"kind": ch.kind, "title": ch.title, "contract_delta": ch.contract_delta}
    for k, v in head.items():
        setattr(ch, k, v)
    ch.updated_by = actor.id
    _audit(db, actor, "change.update", ch, project, before, {"kind": ch.kind, "title": ch.title, "contract_delta": ch.contract_delta}, f"Sửa {code_of(ch.number)}", ip)
    db.commit()
    return ch


def set_line(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, node_id: int, delta: Any, note: str | None,
             version: int | None, ip: str | None = None) -> ChangeLine:
    _editable(access, project, ch)
    tree = load_tree(db, project.id)
    if node_id not in tree.by_id:
        raise rule("validation", "Mã chi phí không có trong dự án.", "Chọn mã trong cây mã.", 422, {"project_code_id": "Chọn mã chi phí."})
    d = money.parse_vnd(delta, "delta", allow_negative=True)
    if d == 0:
        raise rule("validation", "Chênh lệch phải khác 0.", "Nhập số dương để tăng, số âm để giảm ngân sách.", 422, {"delta": "Nhập số khác 0."})
    if d > 0 and not tree.active(node_id):
        raise rule("validation", f"Mã {tree.code(node_id)} đã ngừng dùng nên không nhận thêm ngân sách.", "Chọn mã đang dùng.", 422, {"project_code_id": "Mã đã ngừng dùng."})
    lines = lines_of(db, ch.id)
    by_node = {l.project_code_id: l for l in lines}
    anc, desc = tree.ancestors(node_id), tree.descendants(node_id)
    for other in (anc | desc) & set(by_node):
        raise rule("change_leaf_conflict", f"Mã {tree.code(other)} cùng nhánh với {tree.code(node_id)} đã có dòng trong phiếu.",
                   "Mỗi nhánh chỉ đổi ở nút lá. Xoá dòng kia trước.", 409, {"project_code_id": "Trùng nhánh."})
    base = b1svc.effective_rev(db, project.id)
    if base is not None:
        have = {l.project_code_id: l.amount for l in b1svc.lines_of(db, base.id)}
        for a in anc:
            if have.get(a, 0) != 0:
                raise rule("change_leaf_conflict", f"Mã {tree.code(a)} (cấp trên của {tree.code(node_id)}) đang có số tiền trong Rev hiệu lực.",
                           "Mỗi nhánh chỉ đổi ở nút lá mà Rev đang dùng: chọn đúng mã đã có số.", 409, {"project_code_id": "Trùng nhánh."})
        for x in desc:
            if x in have:
                raise rule("change_leaf_conflict", f"Mã {tree.code(x)} (cấp dưới của {tree.code(node_id)}) đang có dòng trong Rev hiệu lực.",
                           "Nút cha chỉ là tổng của nút con: chọn mã lá cấp dưới.", 409, {"project_code_id": "Trùng nhánh."})
    existing = by_node.get(node_id)
    if existing is not None:
        check_version(existing, version)
        before = {"delta": existing.delta, "note": existing.note}
        existing.delta, existing.note, existing.updated_by = d, (note or None), actor.id
        line, action = existing, "change.line_update"
    else:
        line = ChangeLine(change_id=ch.id, project_code_id=node_id, delta=d, note=(note or None), created_by=actor.id, updated_by=actor.id)
        db.add(line)
        before, action = None, "change.line_create"
    db.flush()
    _audit(db, actor, action, ch, project, before, {"code": tree.code(node_id), "delta": d}, f"{code_of(ch.number)}: mã {tree.code(node_id)} {d:+}", ip)
    db.commit()
    return line


def remove_line(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, line_id: int, ip: str | None = None) -> None:
    _editable(access, project, ch)
    l = db.get(ChangeLine, line_id)
    if l is None or l.change_id != ch.id or l.deleted_at is not None:
        raise not_found()
    tree = load_tree(db, project.id)
    l.deleted_at, l.deleted_by = clock.now(), actor.id
    _audit(db, actor, "change.line_remove", ch, project, {"code": tree.code(l.project_code_id), "delta": l.delta}, None,
           f"{code_of(ch.number)}: xoá dòng mã {tree.code(l.project_code_id)}", ip)
    db.commit()


def discard(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, ip: str | None = None) -> None:
    """Bỏ phiếu Nháp: xoá mềm. Phiếu đã gửi hoặc đã duyệt không bỏ được."""
    _need(access, "b5.draft", project, "Chỉ QS bỏ phiếu đổi ngân sách.")
    if ch.status == "DA_DUYET":
        raise rule("change_locked", f"{code_of(ch.number)} đã duyệt nên không bỏ được.", "")
    if ch.status != "NHAP":
        raise rule("change_locked", "Chỉ bỏ được phiếu ở trạng thái Nháp.", "Chờ phiếu bị trả về Nháp.")
    ch.deleted_at, ch.deleted_by = clock.now(), actor.id
    _audit(db, actor, "change.discard", ch, project, {"status": "NHAP"}, None, f"Bỏ {code_of(ch.number)} (Nháp)", ip)
    db.commit()


# ---------------------------------------------------------------- luồng duyệt

def submit(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, ip: str | None = None) -> ChangeRequest:
    _editable(access, project, ch)
    lines = lines_of(db, ch.id)
    if not lines and ch.contract_delta == 0:
        raise rule("change_empty", "Phiếu chưa có dòng nào và giá trị hợp đồng không đổi nên chưa gửi được.",
                   "Thêm dòng chênh lệch ngân sách (hoặc nhập giá trị hợp đồng tăng với phiếu VO).", 422)
    _checked(db, project, ch)
    ch.status, ch.updated_by = "CHO_PM", actor.id
    _audit(db, actor, "change.submit", ch, project, {"status": "NHAP"}, {"status": "CHO_PM"}, f"Gửi {code_of(ch.number)} xin duyệt", ip)
    db.commit()
    return ch


def approve_pm(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, comment: str | None, loss_reason: str | None,
               ip: str | None = None) -> ChangeRequest:
    _need(access, "b5.approve_pm", project, "Chỉ PM/SM duyệt bước này.")
    if ch.status != "CHO_PM":
        raise rule("change_state", "Phiếu không ở bước PM/SM duyệt." if ch.status != "NHAP" else "Phiếu chưa gửi duyệt.", "", 409)
    _running(project)
    res = _checked(db, project, ch)
    why = _loss_reason(db, project, ch, res, loss_reason)
    _record(db, ch, "PM", actor, "DUYET", comment or why)
    ch.status, ch.updated_by = "CHO_TGD", actor.id
    _audit(db, actor, "change.approve_pm", ch, project, {"status": "CHO_PM"}, {"status": "CHO_TGD"}, f"PM/SM duyệt {code_of(ch.number)}", ip, why)
    db.commit()
    return ch


def approve_final(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, comment: str | None, loss_reason: str | None,
                  ip: str | None = None) -> ChangeRequest:
    _need(access, "b5.approve_final", project, "Chỉ Tổng Giám đốc duyệt cuối.")
    if ch.status != "CHO_TGD":
        raise rule("change_state", "Phiếu chưa qua PM/SM duyệt nên Tổng GĐ chưa duyệt được.", "", 409)
    _running(project)
    res = _checked(db, project, ch)                               # áp lại trên Rev hiệu lực lúc này (TC10)
    why = _loss_reason(db, project, ch, res, loss_reason)
    pv = profit_preview(db, project, ch, res)
    base: Rev = res["base"]
    tree = res["tree"]
    number = (db.scalar(select(func.max(Rev.number)).where(Rev.project_id == project.id)) or 0) + 1
    rev = Rev(project_id=project.id, number=number, status="DA_DUYET", cycle=1, source="change", bid_total_at_create=base.bid_total_at_create,
              approved_at=clock.now(), approved_by=actor.id, loss_reason=why, change_id=ch.id,
              contract_value=pv["contract_after"] if pv else None, created_by=actor.id, updated_by=actor.id)
    db.add(rev)
    db.flush()
    line_notes = {l.project_code_id: l.note for l in lines_of(db, ch.id)}
    for nid, amount in res["after"].items():
        db.add(RevLine(rev_id=rev.id, project_code_id=nid, amount=amount, note=line_notes.get(nid) or res["notes"].get(nid), created_by=actor.id, updated_by=actor.id))
    if ch.kind == "VO":                                           # lối vào nhánh ⑤ đã xử lý: tắt cờ "VO chờ xử lý"
        roots = {tree.root_of(l.project_code_id).id for l in lines_of(db, ch.id)}
        for f in db.scalars(select(VoFlag).where(VoFlag.project_id == project.id, VoFlag.active.is_(True), VoFlag.deleted_at.is_(None))):
            if f.project_code_id in roots:
                f.active, f.updated_by = False, actor.id
    _record(db, ch, "TGD", actor, "DUYET", comment or why)
    ch.status, ch.new_rev_id, ch.approved_at, ch.approved_by, ch.loss_reason, ch.updated_by = "DA_DUYET", rev.id, clock.now(), actor.id, why, actor.id
    db.flush()
    audit.record(db, action="rev.create_from_change", user_id=actor.id, email=actor.email, object_type="rev", object_id=rev.id, project_id=project.id,
                 after={"number": number, "change": ch.id, "contract_value": rev.contract_value}, summary=f"Sinh Rev{number:02d} từ {code_of(ch.number)}", ip=ip)
    _audit(db, actor, "change.approve_final", ch, project, {"status": "CHO_TGD"}, {"status": "DA_DUYET", "rev": number}, f"Tổng GĐ duyệt {code_of(ch.number)}, sinh Rev{number:02d}", ip, why)
    db.commit()
    return ch


def reject(db: Session, actor: User, access: Access, project: Project, ch: ChangeRequest, reason: str | None, ip: str | None = None) -> ChangeRequest:
    if ch.status == "CHO_PM":
        _need(access, "b5.approve_pm", project, "Chỉ PM/SM từ chối ở bước này.")
        step = "PM"
    elif ch.status == "CHO_TGD":
        _need(access, "b5.approve_final", project, "Chỉ Tổng Giám đốc từ chối ở bước này.")
        step = "TGD"
    else:
        raise rule("change_state", "Phiếu không ở bước duyệt nên chưa từ chối được.", "", 409)
    why = require_reason(reason, 10)
    _record(db, ch, step, actor, "TU_CHOI", why)
    before = ch.status
    ch.status, ch.updated_by = "NHAP", actor.id
    ch.cycle += 1                                                 # lịch sử giữ, đánh dấu "ở bản trước"
    _audit(db, actor, "change.reject", ch, project, {"status": before}, {"status": "NHAP", "step": step}, f"Từ chối {code_of(ch.number)}", ip, why)
    db.commit()
    return ch


# ---------------------------------------------------------------- hiển thị theo quyền

def _head(ch: ChangeRequest, show_money: bool) -> dict:
    out = {"id": ch.id, "number": ch.number, "code": code_of(ch.number), "kind": ch.kind, "kind_name": KIND_NAMES[ch.kind], "title": ch.title,
           "status": ch.status, "status_name": STATUS_NAMES[ch.status], "cycle": ch.cycle, "version": ch.version,
           "reason": ch.reason, "link_note": ch.link_note, "new_rev_id": ch.new_rev_id}
    if show_money:
        out["contract_delta"] = ch.contract_delta
    return out


def list_view(db: Session, project: Project, access: Access) -> dict:
    show = can(access, "profit.view", project.id)
    base = b1svc.effective_rev(db, project.id)
    revs = list(db.scalars(select(Rev).where(Rev.project_id == project.id, Rev.status == "DA_DUYET", Rev.deleted_at.is_(None)).order_by(Rev.number)))
    return {"items": [_head(c, show) for c in changes_of(db, project.id)],
            "revs": [{"id": r.id, "number": r.number, "source": r.source, "change_id": r.change_id, "approved_at": r.approved_at.isoformat() if r.approved_at else None} for r in revs],
            "effective_rev": base.number if base else None,
            "can_create": can(access, "b5.draft", project.id) and project.status == STATUS_RUNNING and base is not None}


def view(db: Session, project: Project, access: Access, ch: ChangeRequest) -> dict:
    """Phiếu theo quyền: người chỉ có phạm vi phòng thấy dòng của code phòng mình; tiền hợp đồng, lãi, tổng chỉ với `profit.view`."""
    show = can(access, "profit.view", project.id)
    tree = load_tree(db, project.id)
    visible = tree.visible_ids(access, project.id)
    lines = lines_of(db, ch.id)
    rows: list[dict] = []
    preview, problems = None, []
    if ch.status == "DA_DUYET" and ch.new_rev_id:
        after = tree.rollup(b1svc.line_values(b1svc.lines_of(db, ch.new_rev_id)))
        delta_roll = tree.rollup({l.project_code_id: l.delta for l in lines})
        before = {nid: after.get(nid, 0) - delta_roll.get(nid, 0) for nid in after}
        new_rev = db.get(Rev, ch.new_rev_id)
        if new_rev is not None and new_rev.contract_value is not None:
            tot_after = b1svc.total_of(b1svc.lines_of(db, new_rev.id))
            cv = new_rev.contract_value
            preview = {"contract_before": cv - ch.contract_delta, "contract_after": cv, "total_before": tot_after - sum(l.delta for l in lines), "total_after": tot_after,
                       "profit_before": cv - ch.contract_delta - (tot_after - sum(l.delta for l in lines)), "profit_after": cv - tot_after, "profit_pct_after": money.percent_str(cv - tot_after, cv),
                       "negative": cv - tot_after < 0}
    else:
        res = apply(db, project, lines) if b1svc.effective_rev(db, project.id) else None
        if res is None:
            before, after = {}, {}
        else:
            problems = res["problems"]
            before = tree.rollup(b1svc.line_values(b1svc.lines_of(db, res["base"].id)))
            after = tree.rollup(res["after"])
            preview = profit_preview(db, project, ch, res)
    for l in lines:
        if visible is not None and l.project_code_id not in visible:
            continue
        nid = l.project_code_id
        rows.append({"id": l.id, "project_code_id": nid, "code": tree.code(nid), "name": tree.name(nid), "delta": l.delta, "note": l.note, "version": l.version,
                     "before": before.get(nid, 0), "after": after.get(nid, 0)})
    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({a.user_id for a in approvals_of(db, ch.id)} or {-1})))}
    hist = [{"step": a.step, "user": users.get(a.user_id), "decision": a.decision, "comment": a.comment, "at": a.at.isoformat(), "previous": a.cycle < ch.cycle}
            for a in approvals_of(db, ch.id)]
    scope = get_scope(access, project.id)
    out = {**_head(ch, show), "lines": rows, "history": hist, "problems": problems if scope.all_codes else [],
           "partial": visible is not None, "contract_known": preview is not None}
    if show and preview is not None:
        out["preview"] = preview
    editable = ch.status == "NHAP" and project.status == STATUS_RUNNING
    out["permissions"] = {
        "edit": can(access, "b5.draft", project.id) and editable,
        "submit": can(access, "b5.draft", project.id) and editable,
        "approve_pm": can(access, "b5.approve_pm", project.id) and ch.status == "CHO_PM",
        "approve_final": can(access, "b5.approve_final", project.id) and ch.status == "CHO_TGD",
        "all_codes": scope.all_codes,
    }
    out["replan_hint"] = ch.status == "DA_DUYET"
    return out


def compare_revs(db: Session, project: Project, access: Access, a_id: int, b_id: int) -> dict:
    """So hai Rev của dự án theo từng code (chỉ code người xem được thấy)."""
    a, b = b1svc.get_rev(db, project.id, a_id), b1svc.get_rev(db, project.id, b_id)
    tree = load_tree(db, project.id)
    visible = tree.visible_ids(access, project.id)
    ra, rb = tree.rollup(b1svc.line_values(b1svc.lines_of(db, a.id))), tree.rollup(b1svc.line_values(b1svc.lines_of(db, b.id)))
    rows = []
    for nid, n in sorted(tree.by_id.items(), key=lambda kv: kv[1].code):
        if visible is not None and nid not in visible:
            continue
        va, vb = ra.get(nid, 0), rb.get(nid, 0)
        if va == 0 and vb == 0:
            continue
        rows.append({"code": n.code, "name": n.name, "level": n.level, "a": va, "b": vb, "diff": vb - va})
    out: dict = {"a": {"id": a.id, "number": a.number}, "b": {"id": b.id, "number": b.number}, "rows": rows}
    if can(access, "profit.view", project.id):
        ta, tb = b1svc.total_of(b1svc.lines_of(db, a.id)), b1svc.total_of(b1svc.lines_of(db, b.id))
        out["totals"] = {"a": ta, "b": tb, "diff": tb - ta, "contract_a": b1svc.contract_value_of(db, project, a), "contract_b": b1svc.contract_value_of(db, project, b)}
    return out


# ---------------------------------------------------------------- việc chờ tôi

def _inbox_provider(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    """Phiếu bị trả về (QS), chờ PM/SM, chờ Tổng GĐ."""
    out = []
    for pid in access.project_roles:
        p = db.get(Project, pid)
        if p is None or p.status != STATUS_RUNNING:
            continue
        for ch in changes_of(db, pid):
            label, link = f"{code_of(ch.number)} dự án {p.code}", f"/du-an/b5?project={pid}"
            if ch.status == "NHAP" and ch.cycle > 1 and can(access, "b5.draft", pid):
                out.append(inbox.InboxItem("change_returned", f"{label} bị trả về, cần sửa", ch.updated_at, link, project_id=pid))
            if ch.status == "CHO_PM" and can(access, "b5.approve_pm", pid):
                out.append(inbox.InboxItem("change_approve_pm", f"Duyệt {label}", ch.updated_at, link, project_id=pid))
            if ch.status == "CHO_TGD" and can(access, "b5.approve_final", pid):
                out.append(inbox.InboxItem("change_approve_final", f"Duyệt cuối {label}", ch.updated_at, link, project_id=pid))
    return out


inbox.register_provider("b5", _inbox_provider)
