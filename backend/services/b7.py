"""B7: hồ sơ quyết toán, duyệt 2 cấp, đóng dự án (spec 011)."""
import io
import json
from datetime import date
from typing import Any

from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_CLOSED, STATUS_RUNNING
from ..models import Ncr, Project, Settlement, SettlementApproval, User
from ..permissions import Access, can, get_scope
from . import audit, b1 as b1svc, b2 as b2svc, b3 as b3svc, b5 as b5svc, inbox, periods
from . import projects as projects_svc
from .budget_common import load_tree
from .common import check_version, not_found, require_reason, rule

STATUS_NAMES = {"NHAP": "Nháp", "CHO_PM": "Chờ PM/SM", "CHO_TGD": "Chờ Tổng GĐ", "DA_DUYET": "Đã duyệt (đã đóng dự án)"}
LESSONS_MIN = 20


# ---------------------------------------------------------------- truy vấn

def get_settlement(db: Session, pid: int) -> Settlement | None:
    return db.scalar(select(Settlement).where(Settlement.project_id == pid, Settlement.deleted_at.is_(None)))


def approvals_of(db: Session, sid: int) -> list[SettlementApproval]:
    return list(db.scalars(select(SettlementApproval).where(SettlementApproval.settlement_id == sid).order_by(SettlementApproval.id)))


def can_view(access: Access, project: Project) -> bool:
    return can(access, "reports.view", project.id) or can(access, "b7.draft", project.id)


def _audit(db, actor, action, s, project, before, after, summary, ip, reason=None):
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type="settlement", object_id=s.id, project_id=project.id,
                 before=before, after={**(after or {}), **({"reason": reason} if reason else {})},
                 summary=summary + (f" (lý do: {reason})" if reason else ""), ip=ip)


def _need(access: Access, action: str, project: Project, text: str) -> None:
    if not can(access, action, project.id):
        raise rule("forbidden", text, "", 403)


def _running(project: Project) -> None:
    if project.status == STATUS_CLOSED:
        raise rule("project_closed", "Dự án đã đóng.", "Dự án đã quyết toán, không có đường quay lại.")
    if project.status != STATUS_RUNNING:
        raise rule("b7_state", "Chỉ lập hồ sơ quyết toán khi dự án đang ở bước Thực hiện.", "Hoàn tất B0 đến B2 và có ít nhất một kỳ đã chốt trước.")


# ---------------------------------------------------------------- điều kiện đóng và số liệu

def blockers(db: Session, project: Project) -> list[dict]:
    """Điều kiện còn thiếu để đóng dự án (spec 011 mục 2). Rỗng nghĩa là đóng được."""
    out: list[dict] = []
    open_changes = b5svc.open_changes(db, project.id)
    if open_changes:
        out.append({"key": "change", "message": "Còn phiếu đổi ngân sách chưa duyệt: " + ", ".join(b5svc.code_of(c.number) for c in open_changes) + ".",
                    "fix": "Duyệt phiếu, hoặc QS bỏ phiếu nháp ở B5."})
    v = b2svc.open_version(db, project.id)
    if v is not None:
        out.append({"key": "plan", "message": f"Còn phiên bản kế hoạch chi tiết v{v.number} đang {b2svc.STATUS_NAMES[v.status]}.",
                    "fix": "Duyệt, từ chối hoặc bỏ phiên bản đó ở B2."})
    ncrs = [n for n in db.scalars(select(Ncr).where(Ncr.project_id == project.id, Ncr.deleted_at.is_(None))) if n.status != "DONG"]
    if ncrs:
        out.append({"key": "ncr", "message": "Còn NCR chưa đóng: " + ", ".join(n.number for n in ncrs) + ".", "fix": "Phòng giải trình và PM/SM đóng NCR."})
    closed = periods.closed_numbers(db, project.id)
    used = {periods.period_of(project, l.date) for l in b3svc.lines_of(db, project.id)} - {None}
    open_periods = sorted(used - closed)
    if open_periods:
        out.append({"key": "period", "message": "Còn kỳ có dòng chi phí chưa chốt: kỳ " + ", ".join(str(k) for k in open_periods) + ".", "fix": "QS chốt các kỳ đó ở B3."})
    if not closed:
        out.append({"key": "no_period", "message": "Dự án chưa có kỳ nào được chốt.", "fix": "QS chốt kỳ cuối cùng ở B3 trước khi quyết toán."})
    return out


def numbers(db: Session, project: Project) -> dict:
    """Số liệu tự lấy lúc này: hợp đồng hiệu lực, Rev hiệu lực, chi phí thực tế, theo từng code cấp 1."""
    rev = b1svc.effective_rev(db, project.id)
    if rev is None:
        raise rule("b7_state", "Chưa có Rev hiệu lực.", "", 409)
    contract = b1svc.contract_value_of(db, project, rev)
    if contract is None:
        raise rule("b7_state", "Dự án chưa có hợp đồng nên chưa tính được lãi.", "Nhập hợp đồng ở B0.", 409)
    tree = load_tree(db, project.id)
    leaves = b2svc.leaf_budgets(db, project)
    budget_by, actual_by = {}, {}
    for nid, b in leaves.items():
        r = tree.root_of(nid).id
        budget_by[r] = budget_by.get(r, 0) + b
    actual = 0
    for (nid, _pk), (amount, _unchecked) in b3svc.counted_sums(db, project).items():
        r = tree.root_of(nid).id
        actual_by[r] = actual_by.get(r, 0) + amount
        actual += amount
    rows = [{"id": r, "code": tree.code(r), "name": tree.name(r), "budget": budget_by.get(r, 0), "actual": actual_by.get(r, 0)}
            for r in sorted(set(budget_by) | set(actual_by), key=lambda x: tree.code(x))]
    ncr_closed = sum(1 for n in db.scalars(select(Ncr).where(Ncr.project_id == project.id, Ncr.deleted_at.is_(None))) if n.status == "DONG")
    return {"contract": contract, "budget": sum(leaves.values()), "rev_number": rev.number, "actual": actual, "periods": len(periods.closed_numbers(db, project.id)),
            "ncr_closed": ncr_closed, "rows": rows}


def profits(settle_value: int, n: dict) -> dict:
    plan = n["contract"] - n["budget"]
    real = settle_value - n["actual"]
    return {"plan": plan, "plan_pct": money.percent_str(plan, n["contract"]), "real": real, "real_pct": money.percent_str(real, settle_value),
            "diff": real - plan, "negative": real < 0}


def _ready(db: Session, project: Project, s: Settlement) -> list[dict]:
    """Điều kiện đóng cộng điều kiện hồ sơ (giá trị quyết toán, bài học)."""
    out = blockers(db, project)
    if s.settle_value <= 0:
        out.append({"key": "value", "message": "Chưa nhập giá trị quyết toán với chủ đầu tư.", "fix": "Nhập số tiền lớn hơn 0 ở hồ sơ quyết toán."})
    if len((s.lessons or "").strip()) < LESSONS_MIN:
        out.append({"key": "lessons", "message": f"Chưa nhập bài học kinh nghiệm (ít nhất {LESSONS_MIN} ký tự).", "fix": "Ghi những điều rút ra cho dự án sau."})
    return out


def _raise_if(items: list[dict]) -> None:
    if items:
        raise rule("b7_blocked", "Chưa đóng được dự án: " + " ".join(f"({i + 1}) {b['message']}" for i, b in enumerate(items)),
                   "Xử lý từng điều kiện trong danh sách rồi gửi lại.", 409, extra={"blockers": items})


# ---------------------------------------------------------------- tạo và sửa

def _clean(data: dict, partial: bool) -> dict:
    out: dict[str, Any] = {}
    if "settle_value" in data and data["settle_value"] not in (None, ""):
        out["settle_value"] = money.parse_vnd(data["settle_value"], "settle_value")
    if "lessons" in data and data["lessons"] is not None:
        text = str(data["lessons"]).strip()
        if text and len(text) < LESSONS_MIN:
            raise rule("reason_required", f"Bài học cần ít nhất {LESSONS_MIN} ký tự.", "Viết rõ điều rút ra, hoặc để trống và nhập sau.", 422,
                       {"lessons": f"Nhập ít nhất {LESSONS_MIN} ký tự."})
        out["lessons"] = text or None
    if "note" in data:
        out["note"] = (str(data["note"]).strip()[:1000] or None) if data["note"] is not None else None
    if "settle_date" in data:
        v = data["settle_date"]
        if v in (None, ""):
            out["settle_date"] = None
        else:
            try:
                out["settle_date"] = v if isinstance(v, date) else date.fromisoformat(str(v))
            except ValueError:
                raise rule("validation", "Ngày quyết toán chưa đúng.", "Chọn ngày trong lịch.", 422, {"settle_date": "Chọn ngày hợp lệ."}) from None
    return out


def create(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> Settlement:
    _need(access, "b7.draft", project, "Chỉ QS hoặc kế toán lập hồ sơ quyết toán.")
    _running(project)
    if get_settlement(db, project.id) is not None:
        raise rule("settlement_exists", "Dự án đã có hồ sơ quyết toán.", "Mở hồ sơ hiện có.", 409)
    s = Settlement(project_id=project.id, status="NHAP", cycle=1, created_by=actor.id, updated_by=actor.id, **_clean(data, False))
    db.add(s)
    db.flush()
    _audit(db, actor, "settlement.create", s, project, None, {"settle_value": s.settle_value}, "Lập hồ sơ quyết toán", ip)
    db.commit()
    return s


def _editable(access: Access, project: Project, s: Settlement) -> None:
    _need(access, "b7.draft", project, "Chỉ QS hoặc kế toán sửa hồ sơ quyết toán.")
    if s.status == "DA_DUYET":
        raise rule("settlement_locked", "Hồ sơ quyết toán đã duyệt nên khoá vĩnh viễn.", "")
    if s.status != "NHAP":
        raise rule("settlement_locked", "Hồ sơ đã gửi duyệt nên chưa sửa được.", "Chờ hồ sơ bị trả về Nháp.")
    _running(project)


def update(db: Session, actor: User, access: Access, project: Project, s: Settlement, data: dict, version: int | None, ip: str | None = None) -> Settlement:
    _editable(access, project, s)
    check_version(s, version)
    before = {"settle_value": s.settle_value, "settle_date": str(s.settle_date) if s.settle_date else None}
    for k, v in _clean(data, True).items():
        setattr(s, k, v)
    s.updated_by = actor.id
    _audit(db, actor, "settlement.update", s, project, before, {"settle_value": s.settle_value}, "Sửa hồ sơ quyết toán", ip)
    db.commit()
    return s


# ---------------------------------------------------------------- luồng duyệt

def submit(db: Session, actor: User, access: Access, project: Project, s: Settlement, ip: str | None = None) -> Settlement:
    _editable(access, project, s)
    _raise_if(_ready(db, project, s))
    n = numbers(db, project)
    s.snap_at, s.snap_contract, s.snap_budget, s.snap_rev_number = clock.now(), n["contract"], n["budget"], n["rev_number"]
    s.snap_actual, s.snap_periods, s.snap_ncr_closed, s.snap_rows = n["actual"], n["periods"], n["ncr_closed"], json.dumps(n["rows"], ensure_ascii=False)
    s.status, s.updated_by = "CHO_PM", actor.id
    _audit(db, actor, "settlement.submit", s, project, {"status": "NHAP"}, {"status": "CHO_PM", "actual": n["actual"], "settle_value": s.settle_value},
           "Gửi hồ sơ quyết toán xin duyệt", ip)
    db.commit()
    return s


def _loss(s: Settlement, reason: str | None) -> str | None:
    if (s.settle_value - (s.snap_actual or 0)) < 0:
        return require_reason(reason, 10, "loss_reason")
    return None


def _record(db: Session, s: Settlement, step: str, user: User, decision: str, comment: str | None) -> None:
    db.add(SettlementApproval(settlement_id=s.id, cycle=s.cycle, step=step, user_id=user.id, decision=decision, comment=comment, at=clock.now()))


def approve_pm(db: Session, actor: User, access: Access, project: Project, s: Settlement, comment: str | None, loss_reason: str | None,
               ip: str | None = None) -> Settlement:
    _need(access, "b7.approve_pm", project, "Chỉ PM/SM duyệt bước này.")
    if s.status != "CHO_PM":
        raise rule("settlement_state", "Hồ sơ không ở bước PM/SM duyệt." if s.status != "NHAP" else "Hồ sơ chưa gửi duyệt.", "", 409)
    _running(project)
    _raise_if(blockers(db, project))
    why = _loss(s, loss_reason)
    _record(db, s, "PM", actor, "DUYET", comment or why)
    s.status, s.updated_by = "CHO_TGD", actor.id
    _audit(db, actor, "settlement.approve_pm", s, project, {"status": "CHO_PM"}, {"status": "CHO_TGD"}, "PM/SM duyệt hồ sơ quyết toán", ip, why)
    db.commit()
    return s


def approve_final(db: Session, actor: User, access: Access, project: Project, s: Settlement, comment: str | None, loss_reason: str | None,
                  ip: str | None = None) -> Settlement:
    _need(access, "b7.approve_final", project, "Chỉ Tổng Giám đốc duyệt cuối.")
    if s.status != "CHO_TGD":
        raise rule("settlement_state", "Hồ sơ chưa qua PM/SM duyệt nên Tổng GĐ chưa duyệt được.", "", 409)
    _running(project)
    _raise_if(blockers(db, project))                              # TC10: kiểm lại, giữa chừng có thể phát sinh việc mới
    why = _loss(s, loss_reason)
    _record(db, s, "TGD", actor, "DUYET", comment or why)
    s.status, s.approved_at, s.approved_by, s.loss_reason, s.updated_by = "DA_DUYET", clock.now(), actor.id, why, actor.id
    projects_svc.transition(db, actor, project, STATUS_CLOSED, ip)        # THUC_HIEN → DONG (commit)
    _audit(db, actor, "settlement.approve_final", s, project, {"status": "CHO_TGD"}, {"status": "DA_DUYET", "project": STATUS_CLOSED},
           "Tổng GĐ duyệt quyết toán, đóng dự án", ip, why)
    db.commit()
    return s


def reject(db: Session, actor: User, access: Access, project: Project, s: Settlement, reason: str | None, ip: str | None = None) -> Settlement:
    if s.status == "CHO_PM":
        _need(access, "b7.approve_pm", project, "Chỉ PM/SM từ chối ở bước này.")
        step = "PM"
    elif s.status == "CHO_TGD":
        _need(access, "b7.approve_final", project, "Chỉ Tổng Giám đốc từ chối ở bước này.")
        step = "TGD"
    else:
        raise rule("settlement_state", "Hồ sơ không ở bước duyệt nên chưa từ chối được.", "", 409)
    why = require_reason(reason, 10)
    _record(db, s, step, actor, "TU_CHOI", why)
    before = s.status
    s.status, s.updated_by = "NHAP", actor.id
    s.cycle += 1
    _audit(db, actor, "settlement.reject", s, project, {"status": before}, {"status": "NHAP", "step": step}, "Từ chối hồ sơ quyết toán", ip, why)
    db.commit()
    return s


# ---------------------------------------------------------------- hiển thị theo quyền

def view(db: Session, project: Project, access: Access, s: Settlement) -> dict:
    """Hồ sơ theo quyền: số tiền chỉ với `profit.view` (người lập `b7.draft` thấy giá trị quyết toán họ nhập); từng code theo phạm vi phòng."""
    show = can(access, "profit.view", project.id)
    mine = can(access, "b7.draft", project.id)
    snap = s.snap_at is not None
    live = None
    if not snap and project.status == STATUS_RUNNING:
        try:
            live = numbers(db, project)
        except Exception:     # chưa có hợp đồng hoặc Rev: giao diện hiện thiếu số liệu, không làm hỏng trang
            live = None
    n = None
    if snap:
        n = {"contract": s.snap_contract, "budget": s.snap_budget, "rev_number": s.snap_rev_number, "actual": s.snap_actual, "periods": s.snap_periods,
             "ncr_closed": s.snap_ncr_closed, "rows": json.loads(s.snap_rows or "[]")}
    elif live:
        n = live
    tree = load_tree(db, project.id)
    visible = tree.visible_ids(access, project.id)
    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({a.user_id for a in approvals_of(db, s.id)} or {-1})))}
    hist = [{"step": a.step, "user": users.get(a.user_id), "decision": a.decision, "comment": a.comment, "at": a.at.isoformat(), "previous": a.cycle < s.cycle}
            for a in approvals_of(db, s.id)]
    out: dict = {"id": s.id, "status": s.status, "status_name": STATUS_NAMES[s.status], "cycle": s.cycle, "version": s.version, "lessons": s.lessons, "note": s.note,
                 "settle_date": s.settle_date.isoformat() if s.settle_date else None, "snapshot": snap,
                 "snap_at": s.snap_at.isoformat() if s.snap_at else None, "history": hist, "closed": project.status == STATUS_CLOSED,
                 "approved_at": s.approved_at.isoformat() if s.approved_at else None}
    if show or mine:
        out["settle_value"] = s.settle_value
    if n is not None and can(access, "reports.view", project.id):
        out["rows"] = [{k: v for k, v in r.items() if k != "id"} for r in n["rows"] if visible is None or r["id"] in visible]
        out["periods"], out["ncr_closed"], out["rev_number"] = n["periods"], n["ncr_closed"], n["rev_number"]
    if n is not None and show:
        out["numbers"] = {"contract": n["contract"], "budget": n["budget"], "actual": n["actual"], **profits(s.settle_value, n)}
    scope = get_scope(access, project.id)
    editable = s.status == "NHAP" and project.status == STATUS_RUNNING
    ready = _ready(db, project, s) if (editable or s.status in ("CHO_PM", "CHO_TGD")) and project.status == STATUS_RUNNING else []
    out["blockers"] = ready if (mine or scope.all_codes) else []
    out["permissions"] = {"edit": can(access, "b7.draft", project.id) and editable, "submit": can(access, "b7.draft", project.id) and editable,
                          "approve_pm": can(access, "b7.approve_pm", project.id) and s.status == "CHO_PM",
                          "approve_final": can(access, "b7.approve_final", project.id) and s.status == "CHO_TGD"}
    return out


def overview(db: Session, project: Project, access: Access) -> dict:
    s = get_settlement(db, project.id)
    return {"settlement": view(db, project, access, s) if s else None,
            "can_create": s is None and can(access, "b7.draft", project.id) and project.status == STATUS_RUNNING,
            "project_status": project.status, "blockers": blockers(db, project) if (s is None and project.status == STATUS_RUNNING and can_view(access, project)) else []}


def export_xlsx(db: Session, project: Project, access: Access, s: Settlement, actor: User) -> bytes:
    """Báo cáo quyết toán: chỉ số người xuất được xem, có dòng 'Xuất bởi, lúc' (spec 011 TC11)."""
    v = view(db, project, access, s)
    wb = Workbook()
    ws = wb.active
    ws.title = "Quyet toan"
    ws.append(["Dự án", project.code, project.name])
    ws.append(["Trạng thái hồ sơ", v["status_name"]])
    if "settle_value" in v:
        ws.append(["Giá trị quyết toán (VND)", v["settle_value"]])
    if "numbers" in v:
        n = v["numbers"]
        ws.append(["Giá trị hợp đồng hiệu lực (VND)", n["contract"]])
        ws.append(["Ngân sách Rev hiệu lực (VND)", n["budget"]])
        ws.append(["Chi phí thực tế (VND)", n["actual"]])
        ws.append(["Lãi kế hoạch (VND)", n["plan"], f"{n['plan_pct']}%"])
        ws.append(["Lãi thực tế (VND)", n["real"], f"{n['real_pct']}%"])
        ws.append(["Chênh lãi thực tế so với kế hoạch (VND)", n["diff"]])
    ws.append([])
    if "rows" in v:
        ws.append(["Mã", "Tên", "Ngân sách (VND)", "Thực tế (VND)"])
        for r in v["rows"]:
            ws.append([r["code"], r["name"], r["budget"], r["actual"]])
    ws.append([])
    ws.append(["Bài học kinh nghiệm", v["lessons"] or ""])
    ws.append([f"Xuất bởi {actor.full_name}, lúc {clock.now().astimezone(clock.VN_TZ).strftime('%d/%m/%Y %H:%M')}"])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------- việc chờ tôi

def _inbox_provider(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    out = []
    for pid in access.project_roles:
        p = db.get(Project, pid)
        s = get_settlement(db, pid) if p else None
        if s is None or p.status != STATUS_RUNNING:
            continue
        label, link = f"hồ sơ quyết toán dự án {p.code}", f"/du-an/b7?project={pid}"
        if s.status == "NHAP" and s.cycle > 1 and can(access, "b7.draft", pid):
            out.append(inbox.InboxItem("settlement_returned", f"{label[0].upper()}{label[1:]} bị trả về, cần sửa", s.updated_at, link, project_id=pid))
        if s.status == "CHO_PM" and can(access, "b7.approve_pm", pid):
            out.append(inbox.InboxItem("settlement_approve_pm", f"Duyệt {label}", s.updated_at, link, project_id=pid))
        if s.status == "CHO_TGD" and can(access, "b7.approve_final", pid):
            out.append(inbox.InboxItem("settlement_approve_final", f"Duyệt cuối {label}", s.updated_at, link, project_id=pid))
    return out


inbox.register_provider("b7", _inbox_provider)
_ = not_found
