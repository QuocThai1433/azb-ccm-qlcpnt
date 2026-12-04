"""Duyệt, trả lại hàng loạt trên danh sách nhiều dự án (spec 022 việc B).

Nguyên tắc: không có luật mới. Mỗi mục đi qua đúng hàm dịch vụ của bước (`b1.approve_pm`, `b2.approve`...), nên quyền, trạng thái,
tách quyền (người gửi không tự duyệt) và nhật ký y hệt thao tác từng dự án. Khác nhập liệu ở 021: mỗi dự án là MỘT giao dịch riêng
(dịch vụ tự commit khi thành công, lỗi thì `rollback`), dự án nào không đủ điều kiện thì bỏ qua kèm lý do, các dự án khác vẫn chạy.
"""
import logging
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from ..cost_codes import STATUS_RUNNING
from ..errors import AppError
from ..models import AuditLog, BulkOperation, BulkOperationItem, PlanVersion, Project, Rev, User
from ..permissions import Access, can, require_project_visible, visible_project_ids
from .. import clock
from . import b0 as b0svc, b1 as b1svc, b2 as b2svc, b3 as b3svc, b5 as b5svc, b7 as b7svc, periods, weeks
from .budget_common import load_tree
from .common import require_reason, rule

log = logging.getLogger("ccm.bulk")

MAX_BULK = 100
TYPED = {("b7", "approve_final"), ("b3", "close_period")}           # bước không đảo ngược: bắt gõ lại số dự án
NEEDS_REASON = {"reject", "return"}
STALE = "Dữ liệu vừa được người khác thay đổi. Hãy tải lại danh sách rồi làm lại."


# ---------------------------------------------------------------- bảng trạng thái chờ → hành động (để giao diện hiện nút và dòng mờ)

@dataclass(frozen=True)
class Wait:
    who: str                       # ai đang được chờ, dùng trong lý do khi người xem không phải người đó
    perm: str
    actions: tuple[str, ...]


WAITING: dict[str, dict[str, Wait]] = {
    "b0": {"DA_GUI": Wait("PM/SM nhận bàn giao", "b0.accept", ("accept", "return"))},
    "b1": {"LAY_Y_KIEN": Wait("trưởng phòng xác nhận", "b1.confirm", ("confirm",)),
           "CHO_PM": Wait("PM/SM duyệt", "b1.approve_pm", ("approve_pm", "reject")),
           "CHO_TGD": Wait("Tổng Giám đốc duyệt cuối", "b1.approve_final", ("approve_final", "reject"))},
    "b2": {"CHO_PM": Wait("PM/SM duyệt", "b2.approve", ("approve", "reject"))},
    "b5": {"CHO_PM": Wait("PM/SM duyệt", "b5.approve_pm", ("approve_pm", "reject")),
           "CHO_TGD": Wait("Tổng Giám đốc duyệt cuối", "b5.approve_final", ("approve_final", "reject"))},
    "b3": {"MO": Wait("QS chốt kỳ", "period.close", ("close_period",))},
    "b7": {"CHO_PM": Wait("PM/SM duyệt", "b7.approve_pm", ("approve_pm", "reject")),
           "CHO_TGD": Wait("Tổng Giám đốc duyệt cuối", "b7.approve_final", ("approve_final", "reject"))},
}


def _confirm_dept(db: Session, access: Access, p: Project, rev: Rev) -> tuple[int | None, str | None]:
    """Phòng người này cần xác nhận ở Rev; chỉ hỗ trợ hàng loạt khi đúng MỘT phòng còn thiếu (trường hợp khác làm trong dự án)."""
    tree = load_tree(db, p.id)
    need = b1svc.required_departments(tree, b1svc.lines_of(db, rev.id))
    left = [d for d in sorted(need - b1svc.confirmed_departments(db, rev)) if d in access.department_ids]
    if not left:
        return None, "Phần của phòng bạn đã xác nhận hoặc phòng bạn không có code nào có số tiền trong Rev này."
    if len(left) > 1:
        return None, "Bạn thuộc nhiều phòng còn thiếu xác nhận ở Rev này. Hãy xác nhận từng phòng trong dự án."
    return left[0], None


def _close_block(db: Session, p: Project, k: int | None) -> str | None:
    """Lý do kỳ k của dự án p chưa chốt được (None = chốt được). Cùng luật với `b3.close_period`, nhưng chỉ để báo trước."""
    if p.status != STATUS_RUNNING:
        return "Chỉ chốt kỳ khi dự án đang Thực hiện."
    if p.period1_start is None or k is None or k < 1:
        return "Dự án chưa có ngày bắt đầu kỳ 1."
    closed = periods.closed_numbers(db, p.id)
    if k in closed:
        return f"Kỳ {k} đã chốt."
    _, end = weeks.period_bounds(p.period1_start, k)
    if clock.today() <= end:
        return f"Kỳ {k} chưa kết thúc (hết ngày {end.strftime('%d/%m/%Y')})."
    if k > 1 and (k - 1) not in closed:
        return f"Phải chốt kỳ {k - 1} trước kỳ {k}."
    return None


def precheck_close(db: Session, access: Access, items: list[dict]) -> list[dict]:
    """Bảng kiểm chốt kỳ riêng từng dự án (spec 022 việc C): chặn thì nêu lý do, không chặn thì kèm cảnh báo để người dùng xem."""
    if len(items) > MAX_BULK:
        raise rule("bulk_too_many", f"Mỗi lần chỉ xử lý tối đa {MAX_BULK} dòng (đang chọn {len(items)}).", "Chia thành nhiều lần.", 422)
    out = []
    for it in items:
        pid, k = it.get("project_id"), it.get("object_id")
        res = {"project_id": pid, "project_code": None, "project_name": None, "number": k, "blocked": None, "check": None}
        out.append(res)
        try:
            p = require_project_visible(db, access, pid) if isinstance(pid, int) else None
            if p is None:
                raise AppError.from_key("not_found", status=404)
            res["project_code"], res["project_name"] = p.code, p.name
            if not can(access, "period.close", p.id):
                res["blocked"] = f"Chỉ QS chốt kỳ ở dự án {p.code}."
            else:
                res["blocked"] = _close_block(db, p, k)
            if res["blocked"] is None:
                res["check"] = b3svc.precheck(db, p, k)
        except AppError as e:
            res["blocked"] = "Không tìm thấy dự án." if e.status == 404 else _skip_message(e)
    return out


def row_actions(db: Session, access: Access, step: str, p: Project, status: str, obj_id: int | None) -> list[dict]:
    """Các hành động hàng loạt của một dòng với người xem hiện tại: [{key, ok, why}]; dòng không chờ duyệt thì rỗng."""
    w = WAITING.get(step, {}).get(status)
    if w is None:
        return []
    why: str | None = None
    if not can(access, w.perm, p.id):
        why = f"Đang chờ {w.who}. Bạn không có quyền bước này ở dự án {p.code}."
    elif step == "b3":
        why = _close_block(db, p, obj_id)
    elif step == "b0" and not p.pm_user_id:
        why = "Dự án chưa có PM/SM phụ trách, hãy đặt PM/SM ở Thông tin dự án."
    elif step in ("b5", "b7") and p.status != STATUS_RUNNING:
        why = "Chỉ duyệt được khi dự án đang Thực hiện."
    elif step == "b2" and obj_id is not None:
        v = db.get(PlanVersion, obj_id)
        if v is not None and v.submitted_by == access.user_id:
            why = "Bạn là người gửi phiên bản này nên không tự duyệt được."
    elif step == "b1" and status == "LAY_Y_KIEN" and obj_id is not None:
        rev = db.get(Rev, obj_id)
        if rev is not None:
            _, why = _confirm_dept(db, access, p, rev)
    return [{"key": a, "ok": why is None, "why": why} for a in w.actions]


def row_edit(access: Access, step: str, p: Project, status: str) -> dict | None:
    """Việc sửa/ghi trực tiếp trên dòng (spec 022 việc A): {kind} nếu người xem sửa được ở dự án đó, ngược lại None.

    Chỉ gợi ý nút; việc ghi vẫn đi qua API của màn một dự án (khoá bản đã duyệt, kỳ chốt, quyền... do dịch vụ giữ).
    """
    if step == "b1" and status == "NHAP" and p.status == "LAP_NGAN_SACH" and can(access, "b1.draft", p.id):
        return {"kind": "rev_amount"}
    if step == "b5" and status == "NHAP" and p.status == STATUS_RUNNING and can(access, "b5.draft", p.id):
        return {"kind": "change_amount"}
    if step == "b7" and status in ("NHAP", "NONE") and p.status == STATUS_RUNNING and can(access, "b7.draft", p.id):
        return {"kind": "settlement", "create": status == "NONE"}
    return None


# ---------------------------------------------------------------- thực thi từng mục

@dataclass
class Ctx:
    db: Session
    actor: User
    access: Access
    p: Project
    object_id: int | None
    comment: str | None
    reason: str | None
    loss_reason: str | None
    ip: str | None
    ack: frozenset = frozenset()   # mã dự án đã được người dùng tick "đã xem cảnh báo" (chốt kỳ)


def _view(ctx: Ctx) -> None:
    if not can(ctx.access, "reports.view", ctx.p.id):
        raise AppError.from_key("not_found", status=404)


def _b0_accept(c: Ctx) -> int | None:
    h = b0svc.accept_handover(c.db, c.actor, c.access, c.p, c.ip)
    return h.id


def _b0_return(c: Ctx) -> int | None:
    return b0svc.return_handover(c.db, c.actor, c.access, c.p, c.reason, c.ip).id


def _rev(c: Ctx) -> Rev:
    _view(c)
    if c.object_id is None:
        raise rule("validation", "Thiếu mã Rev.", "Tải lại danh sách rồi chọn lại.", 422)
    return b1svc.get_rev(c.db, c.p.id, c.object_id)


def _b1_confirm(c: Ctx) -> int | None:
    rev = _rev(c)
    dept, why = _confirm_dept(c.db, c.access, c.p, rev)
    if dept is None:
        raise rule("bulk_confirm_dept", why or "Không xác định được phòng cần xác nhận.", "", 409)
    return b1svc.confirm(c.db, c.actor, c.access, c.p, rev, dept, "DONG_Y", c.comment, c.ip).id


def _b2_ver(c: Ctx) -> PlanVersion:
    _view(c)
    if c.object_id is None:
        raise rule("validation", "Thiếu mã phiên bản.", "Tải lại danh sách rồi chọn lại.", 422)
    return b2svc.get_version(c.db, c.p.id, c.object_id)


def _change(c: Ctx):
    _view(c)
    if c.object_id is None:
        raise rule("validation", "Thiếu mã phiếu.", "Tải lại danh sách rồi chọn lại.", 422)
    return b5svc.get_change(c.db, c.p.id, c.object_id)


def _settlement(c: Ctx):
    if not b7svc.can_view(c.access, c.p):
        raise AppError.from_key("not_found", status=404)
    s = b7svc.get_settlement(c.db, c.p.id)
    if s is None:
        raise rule("settlement_state", "Dự án chưa có hồ sơ quyết toán.", "", 409)
    return s


def _close_period(c: Ctx) -> int | None:
    _view(c)
    if c.object_id is None:
        raise rule("validation", "Thiếu số kỳ.", "Tải lại danh sách rồi chọn lại.", 422)
    return b3svc.close_period(c.db, c.actor, c.access, c.p, c.object_id, c.p.id in c.ack, c.ip).id


EXECUTORS: dict[tuple[str, str], Any] = {
    ("b0", "accept"): _b0_accept,
    ("b0", "return"): _b0_return,
    ("b1", "confirm"): _b1_confirm,
    ("b1", "approve_pm"): lambda c: b1svc.approve_pm(c.db, c.actor, c.access, c.p, _rev(c), c.comment, c.loss_reason, c.ip).id,
    ("b1", "approve_final"): lambda c: b1svc.approve_final(c.db, c.actor, c.access, c.p, _rev(c), c.comment, c.loss_reason, c.ip).id,
    ("b1", "reject"): lambda c: b1svc.reject(c.db, c.actor, c.access, c.p, _rev(c), c.reason, c.ip).id,
    ("b2", "approve"): lambda c: b2svc.approve(c.db, c.actor, c.access, c.p, _b2_ver(c), c.comment, c.ip).id,
    ("b2", "reject"): lambda c: b2svc.reject(c.db, c.actor, c.access, c.p, _b2_ver(c), c.reason, c.ip).id,
    ("b5", "approve_pm"): lambda c: b5svc.approve_pm(c.db, c.actor, c.access, c.p, _change(c), c.comment, c.loss_reason, c.ip).id,
    ("b5", "approve_final"): lambda c: b5svc.approve_final(c.db, c.actor, c.access, c.p, _change(c), c.comment, c.loss_reason, c.ip).id,
    ("b5", "reject"): lambda c: b5svc.reject(c.db, c.actor, c.access, c.p, _change(c), c.reason, c.ip).id,
    ("b3", "close_period"): _close_period,
    ("b7", "approve_pm"): lambda c: b7svc.approve_pm(c.db, c.actor, c.access, c.p, _settlement(c), c.comment, c.loss_reason, c.ip).id,
    ("b7", "approve_final"): lambda c: b7svc.approve_final(c.db, c.actor, c.access, c.p, _settlement(c), c.comment, c.loss_reason, c.ip).id,
    ("b7", "reject"): lambda c: b7svc.reject(c.db, c.actor, c.access, c.p, _settlement(c), c.reason, c.ip).id,
}


def _skip_message(e: AppError) -> str:
    return e.message + (f" {e.how_to_fix}" if e.how_to_fix else "")


def run_bulk(db: Session, actor: User, access: Access, step: str, action: str, items: list[dict], *, reason: str | None = None,
             comment: str | None = None, loss_reason: str | None = None, confirm_count: int | None = None, acknowledged: list[int] | None = None, ip: str | None = None) -> dict:
    """Chạy một hành động cho nhiều mục `{project_id, object_id}`; trả bảng kết quả từng mục."""
    fn = EXECUTORS.get((step, action))
    if fn is None:
        raise AppError.from_key("not_found", status=404)
    if not items:
        raise rule("bulk_empty", "Chưa chọn dòng nào.", "Tích ít nhất một dòng rồi làm lại.", 422)
    if len(items) > MAX_BULK:
        raise rule("bulk_too_many", f"Mỗi lần chỉ xử lý tối đa {MAX_BULK} dòng (đang chọn {len(items)}).", "Chia thành nhiều lần.", 422)
    why = require_reason(reason, 10) if action in NEEDS_REASON else None
    seen: set[tuple] = set()
    unique: list[dict] = []
    for it in items:
        k = (it.get("project_id"), it.get("object_id"))
        if k not in seen:
            seen.add(k)
            unique.append(it)
    if (step, action) in TYPED and confirm_count != len(unique):
        raise rule("bulk_confirm_count", f"Cần gõ lại đúng số dòng đang xử lý ({len(unique)}) để xác nhận.", "Gõ lại số rồi xác nhận.", 422)

    ack = frozenset(i for i in (acknowledged or []) if isinstance(i, int))
    visible = visible_project_ids(db, access)
    codes = {p.id: p.code_key for p in db.scalars(select(Project).where(Project.id.in_({i["project_id"] for i in unique if isinstance(i.get("project_id"), int)} or {-1})))}
    unique.sort(key=lambda i: (codes.get(i.get("project_id"), ""), i.get("object_id") or 0))
    results: list[dict] = []
    for it in unique:
        pid, oid = it.get("project_id"), it.get("object_id")
        res = {"project_id": pid, "project_code": None, "object_id": oid, "outcome": "skipped", "code": None, "message": None}
        results.append(res)
        try:
            project = require_project_visible(db, access, pid) if isinstance(pid, int) else None
            if project is None:
                raise AppError.from_key("not_found", status=404)
            res["project_code"] = project.code
            ctx = Ctx(db, actor, access, project, oid, comment, why, loss_reason, ip, ack)
            done_id = fn(ctx)
            res["object_id"] = oid if oid is not None else done_id
            res["outcome"] = "ok"
        except AppError as e:
            db.rollback()
            res["code"], res["message"] = e.code, ("Không tìm thấy dự án." if e.status == 404 else _skip_message(e))
        except StaleDataError:
            db.rollback()
            res["code"], res["message"] = "conflict", STALE
        except Exception:                                              # noqa: BLE001 - lỗi một dự án không làm hỏng các dự án khác
            db.rollback()
            log.exception("Thao tác hàng loạt %s/%s: dự án %s lỗi", step, action, pid)
            res["code"], res["message"] = "bulk_error", "Dự án này gặp sự cố khi xử lý. Các dự án khác không bị ảnh hưởng, hãy thử lại sau."
    _ = visible
    ok = sum(1 for r in results if r["outcome"] == "ok")
    out = {"bulk_id": None, "step": step, "action": action, "total": len(results), "ok": ok, "skipped": len(results) - ok, "items": results}
    out["bulk_id"] = _record(db, actor, step, action, why, results)
    return out


def _record(db: Session, actor: User, step: str, action: str, reason: str | None, results: list[dict]) -> int | None:
    """Ghi lô để truy vết; lỗi ghi lô không làm hỏng kết quả đã commit ở từng dự án."""
    try:
        ok = sum(1 for r in results if r["outcome"] == "ok")
        bulk = BulkOperation(step=step, action=action, user_id=actor.id, reason=reason, total=len(results), ok_count=ok,
                             skipped_count=len(results) - ok, created_by=actor.id, updated_by=actor.id)
        db.add(bulk)
        db.flush()
        for r in results:
            audit_id = None
            if r["outcome"] == "ok" and isinstance(r["project_id"], int):
                audit_id = db.scalar(select(func.max(AuditLog.id)).where(AuditLog.user_id == actor.id, AuditLog.project_id == r["project_id"]))
            db.add(BulkOperationItem(bulk_id=bulk.id, project_id=r["project_id"] if isinstance(r["project_id"], int) else None,
                                     object_id=r["object_id"] if isinstance(r["object_id"], int) else None, outcome=r["outcome"], code=r["code"],
                                     message=r["message"], audit_id=audit_id, created_by=actor.id, updated_by=actor.id))
        db.commit()
        return bulk.id
    except Exception:                                                  # noqa: BLE001
        db.rollback()
        log.exception("Không ghi được lô thao tác hàng loạt %s/%s", step, action)
        return None


def get_bulk(db: Session, actor: User, access: Access, bulk_id: int) -> dict:
    """Xem lại bảng kết quả: người tạo hoặc quản trị viên; chỉ hiện dòng của dự án người xem còn thấy."""
    bulk = db.get(BulkOperation, bulk_id)
    if bulk is None or (bulk.user_id != actor.id and not access.is_admin):
        raise AppError.from_key("not_found", status=404)
    visible = visible_project_ids(db, access)
    rows = list(db.scalars(select(BulkOperationItem).where(BulkOperationItem.bulk_id == bulk.id).order_by(BulkOperationItem.id)))
    names = {p.id: p.code for p in db.scalars(select(Project).where(Project.id.in_({r.project_id for r in rows if r.project_id} or {-1})))}
    items = [{"project_id": r.project_id, "project_code": names.get(r.project_id), "object_id": r.object_id, "outcome": r.outcome, "code": r.code,
              "message": r.message, "audit_id": r.audit_id}
             for r in rows if r.project_id is None or visible is None or r.project_id in visible]
    return {"bulk_id": bulk.id, "step": bulk.step, "action": bulk.action, "total": bulk.total, "ok": bulk.ok_count, "skipped": bulk.skipped_count,
            "reason": bulk.reason, "created_at": bulk.created_at.isoformat(), "items": items}
