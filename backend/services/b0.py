"""B0: hợp đồng, BOQ, dự toán dự thầu, tệp, lưu ý và phiếu bàn giao (spec 003)."""
import hashlib
import secrets
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import clock, money
from ..cost_codes import STATUS_BUDGET, STATUS_HANDOVER, UNITS
from ..errors import AppError
from ..models import (Attachment, BidEstimate, BoqLine, Contract, Handover, HandoverNote, Project, ProjectCostCode, User)
from ..permissions import Access, can
from . import audit, code_tree as ct, files
from . import projects as projects_svc
from .common import check_version, not_found, require_reason, rule

BOQ_UNITS = tuple(UNITS) + ("m dài", "lít", "tấm", "cây", "hệ thống", "gói")
ATTACH_KINDS = {"HOP_DONG": "Hợp đồng", "BAN_VE": "Bản vẽ", "BOQ": "BOQ hợp đồng", "DU_TOAN": "Dự toán dự thầu", "KHAC": "Khác"}
NOTE_LEVELS = {"THAP": "Thấp", "TB": "Trung bình", "CAO": "Cao"}
MAX_BOQ_LEVEL = 3


# ---------------------------------------------------------------- trạng thái được phép sửa

def open_handover(db: Session, project_id: int) -> Handover | None:
    return db.scalar(select(Handover).where(Handover.project_id == project_id, Handover.deleted_at.is_(None),
                                            Handover.status.in_(("NHAP", "DA_GUI"))))


def latest_handover(db: Session, project_id: int) -> Handover | None:
    return db.scalar(select(Handover).where(Handover.project_id == project_id, Handover.deleted_at.is_(None))
                     .order_by(Handover.id.desc()))


def get_or_create_open(db: Session, project: Project, actor: User) -> Handover:
    h = open_handover(db, project.id)
    if h is None:
        h = Handover(project_id=project.id, status="NHAP", created_by=actor.id, updated_by=actor.id)
        db.add(h)
        db.flush()
    return h


def edit_mode(db: Session, project: Project, access: Access) -> str:
    """"draft" (DT lập hồ sơ), "fix" (PM/SM đính chính, cần lý do) hoặc ném lỗi nêu rõ vì sao đang khoá."""
    if project.status == STATUS_HANDOVER:
        if not can(access, "b0.edit", project.id):
            raise rule("b0_forbidden", "Chỉ Phòng dự thầu lập hồ sơ bàn giao.", "Nhờ người có vai trò dự thầu ở dự án này.", 403)
        h = open_handover(db, project.id)
        if h is not None and h.status == "DA_GUI":
            raise rule("b0_locked", "Phiếu bàn giao đã gửi nên hồ sơ đang khoá.",
                       "Chờ PM/SM nhận, hoặc trả lại để sửa.")
        return "draft"
    if project.status == STATUS_BUDGET:
        if not can(access, "b0.accept", project.id):
            raise rule("b0_locked", "Hồ sơ B0 đã bàn giao nên chỉ PM/SM đính chính được.", "Nhờ PM/SM của dự án.", 403)
        return "fix"
    raise rule("b0_locked", "Rev01 đã được duyệt nên hồ sơ B0 đã khoá hẳn.",
               "Thay đổi sau khi Rev01 được duyệt phải qua bước đổi ngân sách (B5, đợt sau).")


def _audit(db: Session, actor: User, action: str, obj_type: str, obj: Any, project: Project, before, after, summary: str,
           ip: str | None, reason: str | None = None) -> None:
    payload_after = dict(after) if isinstance(after, dict) else after
    if reason and isinstance(payload_after, dict):
        payload_after["reason"] = reason
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type=obj_type,
                 object_id=getattr(obj, "id", None), project_id=project.id, before=before, after=payload_after,
                 summary=summary + (f" (lý do: {reason})" if reason else ""), ip=ip)


def _reason_for(mode: str, reason: str | None) -> str | None:
    return require_reason(reason, 10) if mode == "fix" else None


# ---------------------------------------------------------------- hợp đồng

def _contract_snapshot(c: Contract) -> dict:
    return {"number": c.number, "name": c.name, "signed_date": c.signed_date, "investor": c.investor, "value": c.value,
            "vat_bp": c.vat_bp, "duration_days": c.duration_days, "completion_date": c.completion_date,
            "payment_terms": c.payment_terms, "notes": c.notes, "refund_bp": c.refund_bp, "retention_bp": c.retention_bp,
            "warranty_retention_bp": c.warranty_retention_bp, "payment_bp": c.payment_bp, "advance_value": c.advance_value,
            "contract_end_date": c.contract_end_date, "liquidation_date": c.liquidation_date, "guarantee_end_date": c.guarantee_end_date}


# Tỷ lệ điều khoản tài chính: khoá nhận vào -> (cột lưu, nhãn dùng trong câu báo lỗi)
RATE_FIELDS = {"refund": ("refund_bp", "Tỷ lệ hoàn ứng"), "retention": ("retention_bp", "Tỷ lệ giữ lại"),
               "warranty_retention": ("warranty_retention_bp", "Tỷ lệ giữ lại bảo hành"), "payment": ("payment_bp", "Tỷ lệ thanh toán")}


def _clean_contract(data: dict[str, Any], partial: bool) -> dict[str, Any]:
    out: dict[str, Any] = {}
    required = {"number": "Số hợp đồng", "name": "Tên hợp đồng", "investor": "Chủ đầu tư"}
    for key, label in required.items():
        if key in data or not partial:
            val = (data.get(key) or "").strip()
            if not val:
                raise rule("validation", f"Thiếu {label}.", "Nhập đủ thông tin bắt buộc.", 422, {key: f"{label} là bắt buộc."})
            out[key] = val[:300]
    if "signed_date" in data or not partial:
        if not data.get("signed_date"):
            raise rule("validation", "Thiếu ngày ký.", "Nhập ngày ký hợp đồng.", 422, {"signed_date": "Ngày ký là bắt buộc."})
        out["signed_date"] = data["signed_date"]
    if "value" in data or not partial:
        if data.get("value") is None:
            raise rule("validation", "Thiếu giá trị hợp đồng.", "Nhập giá trị hợp đồng (VND, chưa VAT).", 422,
                       {"value": "Giá trị hợp đồng là bắt buộc."})
        out["value"] = money.parse_vnd(data["value"], "value")
    if "vat" in data:
        out["vat_bp"] = None if data["vat"] in (None, "") else _percent_bp(data["vat"], "vat")
    for key, (column, label) in RATE_FIELDS.items():
        if key in data:
            out[column] = None if data[key] in (None, "") else _percent_bp(data[key], key, label)
    if "advance_value" in data:
        out["advance_value"] = None if data["advance_value"] in (None, "") else money.parse_vnd(data["advance_value"], "advance_value")
        if out["advance_value"] is not None and out["advance_value"] < 0:
            raise rule("validation", "Tạm ứng không được âm.", "Nhập số tiền từ 0 trở lên.", 422, {"advance_value": "Không được âm."})
    for key in ("duration_days", "completion_date", "contract_end_date", "liquidation_date", "guarantee_end_date", "payment_terms", "notes"):
        if key in data:
            out[key] = data[key]
    if out.get("duration_days") is not None and out["duration_days"] < 0:
        raise rule("validation", "Thời hạn thi công không được âm.", "", 422, {"duration_days": "Không được âm."})
    return out


def _percent_bp(value: Any, field: str, label: str = "VAT") -> int:
    from decimal import Decimal, InvalidOperation
    try:
        d = Decimal(str(value).replace(",", "."))
    except InvalidOperation:
        raise rule("validation", f"{label} chưa đúng.", "Nhập phần trăm, ví dụ 10.", 422, {field: "Nhập phần trăm."}) from None
    if d < 0 or d > 100 or d != d.quantize(Decimal("0.01")):
        raise rule("validation", f"{label} chưa đúng.", "Từ 0 đến 100, tối đa hai chữ số thập phân.", 422, {field: "Từ 0 đến 100."})
    return int(d * 100)


def create_contract(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> Contract:
    mode = edit_mode(db, project, access)
    if db.scalar(select(Contract.id).where(Contract.project_id == project.id, Contract.deleted_at.is_(None))):
        raise rule("contract_exists", "Dự án này đã có hợp đồng.", "Mỗi dự án chỉ có một hợp đồng. Hãy sửa hợp đồng hiện có.", 409)
    reason = _reason_for(mode, data.get("reason"))
    fields = _clean_contract(data, partial=False)
    c = Contract(project_id=project.id, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(c)
    db.flush()
    _audit(db, actor, "contract.create", "contract", c, project, None, _contract_snapshot(c), f"Lập hợp đồng {c.number}", ip, reason)
    db.commit()
    return c


def update_contract(db: Session, actor: User, access: Access, project: Project, data: dict, version: int | None,
                    ip: str | None = None) -> Contract:
    mode = edit_mode(db, project, access)
    c = db.scalar(select(Contract).where(Contract.project_id == project.id, Contract.deleted_at.is_(None)))
    if c is None:
        raise not_found()
    check_version(c, version)
    reason = _reason_for(mode, data.get("reason"))
    before = _contract_snapshot(c)
    for k, v in _clean_contract(data, partial=True).items():
        setattr(c, k, v)
    c.updated_by = actor.id
    _audit(db, actor, "contract.update", "contract", c, project, before, _contract_snapshot(c), f"Sửa hợp đồng {c.number}",
           ip, reason)
    db.commit()
    return c


def contract_schedule(c: Contract) -> dict:
    """So ngày cập nhật gần nhất với ngày ký (27/11/2026). Chỉ tính để hiển thị, không ghi đè số liệu hợp đồng.

    - `elapsed_days`: số ngày từ ngày ký đến ngày cập nhật.
    - `planned_end`: ngày hoàn thành trong hợp đồng, hoặc ngày ký + thời hạn thi công nếu chưa nhập ngày hoàn thành.
    - `late_days` > 0: ngày cập nhật đã quá hạn hoàn thành bấy nhiêu ngày; `remaining_days`: còn bấy nhiêu ngày.
    """
    stamp = c.updated_at
    compared = (stamp.astimezone(clock.VN_TZ) if stamp.tzinfo else stamp).date()
    planned_end = c.completion_date
    if planned_end is None and c.duration_days is not None:
        planned_end = c.signed_date + timedelta(days=c.duration_days)
    out = {"signed_date": c.signed_date.isoformat(), "compared_date": compared.isoformat(),
           "elapsed_days": (compared - c.signed_date).days,
           "planned_end": planned_end.isoformat() if planned_end else None, "late_days": None, "remaining_days": None}
    if planned_end is not None:
        left = (planned_end - compared).days
        out["late_days"] = max(0, -left)
        out["remaining_days"] = max(0, left)
    return out


def get_contract(db: Session, project_id: int) -> Contract | None:
    return db.scalar(select(Contract).where(Contract.project_id == project_id, Contract.deleted_at.is_(None)))


# ---------------------------------------------------------------- BOQ

def boq_rows(db: Session, project_id: int) -> list[BoqLine]:
    return list(db.scalars(select(BoqLine).where(BoqLine.project_id == project_id, BoqLine.deleted_at.is_(None))
                           .order_by(BoqLine.sort_order, BoqLine.id)))


def boq_totals(rows: list[BoqLine]) -> dict[int, int]:
    """Thành tiền của mọi dòng; nhóm = tổng các dòng con (tính khi hiển thị, không lưu: TC-G6)."""
    kids: dict[int | None, list[BoqLine]] = {}
    for r in rows:
        kids.setdefault(r.parent_id, []).append(r)
    memo: dict[int, int] = {}

    def total(r: BoqLine) -> int:
        if r.id in memo:
            return memo[r.id]
        memo[r.id] = sum(total(k) for k in kids.get(r.id, [])) if r.is_group else r.amount
        return memo[r.id]

    for r in rows:
        total(r)
    return memo


def boq_total(rows: list[BoqLine]) -> int:
    totals = boq_totals(rows)
    return sum(totals[r.id] for r in rows if r.parent_id is None)


def _boq_snapshot(r: BoqLine) -> dict:
    return {"seq": r.seq, "item": r.item, "unit": r.unit, "qty_milli": r.qty_milli, "unit_price": r.unit_price,
            "amount": r.amount, "is_group": r.is_group, "parent_id": r.parent_id}


def _clean_boq(data: dict, partial_existing: BoqLine | None = None) -> dict:
    item = (data.get("item") if "item" in data else (partial_existing.item if partial_existing else "")) or ""
    item = item.strip()
    if not item:
        raise rule("validation", "Thiếu tên hạng mục.", "Nhập tên hạng mục.", 422, {"item": "Hạng mục là bắt buộc."})
    is_group = bool(data.get("is_group", partial_existing.is_group if partial_existing else False))
    out: dict[str, Any] = {"item": item[:500], "is_group": is_group, "seq": (data.get("seq") or (partial_existing.seq if partial_existing else "") or "")[:30]}
    unit = data.get("unit", partial_existing.unit if partial_existing else None)
    if is_group:
        out.update(unit=None, qty_milli=0, unit_price=0, amount=0)
        return out
    if unit:
        match = [u for u in BOQ_UNITS if u.casefold() == str(unit).strip().casefold()]
        if not match:
            raise rule("unit_invalid", f"Đơn vị '{unit}' chưa có trong danh sách.", "Chọn đơn vị có sẵn.", 422, {"unit": "Đơn vị chưa có trong danh sách."})
        unit = match[0]
    qty = money.parse_milli(data["qty"], "qty") if "qty" in data else (partial_existing.qty_milli if partial_existing else 0)
    price = money.parse_vnd(data["unit_price"], "unit_price") if "unit_price" in data else (partial_existing.unit_price if partial_existing else 0)
    out.update(unit=unit or None, qty_milli=qty, unit_price=price, amount=money.amount_of(qty, price))
    return out


def add_boq_line(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> BoqLine:
    mode = edit_mode(db, project, access)
    reason = _reason_for(mode, data.get("reason"))
    fields = _clean_boq(data)
    parent_id = data.get("parent_id")
    level = 1
    if parent_id is not None:
        parent = db.get(BoqLine, parent_id)
        if parent is None or parent.project_id != project.id or parent.deleted_at is not None or not parent.is_group:
            raise rule("validation", "Nhóm cha không hợp lệ.", "Chọn một nhóm hạng mục làm cha.", 422, {"parent_id": "Chọn nhóm cha."})
        level = parent.level + 1
    if level > MAX_BOQ_LEVEL:
        raise rule("boq_depth", "BOQ chỉ nhóm tối đa 3 cấp.", "Thêm vào nhóm ở cấp cao hơn.", 422, {"parent_id": "Quá 3 cấp."})
    order = (db.scalar(select(func.max(BoqLine.sort_order)).where(BoqLine.project_id == project.id)) or 0) + 1
    r = BoqLine(project_id=project.id, parent_id=parent_id, level=level, sort_order=order, created_by=actor.id, updated_by=actor.id, **fields)
    db.add(r)
    db.flush()
    _audit(db, actor, "boq.create", "boq_line", r, project, None, _boq_snapshot(r), f"Thêm dòng BOQ {r.item}", ip, reason)
    db.commit()
    return r


def update_boq_line(db: Session, actor: User, access: Access, project: Project, line_id: int, data: dict,
                    version: int | None, ip: str | None = None) -> BoqLine:
    mode = edit_mode(db, project, access)
    r = db.get(BoqLine, line_id)
    if r is None or r.project_id != project.id or r.deleted_at is not None:
        raise not_found()
    check_version(r, version)
    reason = _reason_for(mode, data.get("reason"))
    before = _boq_snapshot(r)
    for k, v in _clean_boq(data, r).items():
        setattr(r, k, v)
    r.updated_by = actor.id
    _audit(db, actor, "boq.update", "boq_line", r, project, before, _boq_snapshot(r), f"Sửa dòng BOQ {r.item}", ip, reason)
    db.commit()
    return r


def remove_boq_line(db: Session, actor: User, access: Access, project: Project, line_id: int, reason: str | None,
                    ip: str | None = None) -> None:
    mode = edit_mode(db, project, access)
    r = db.get(BoqLine, line_id)
    if r is None or r.project_id != project.id or r.deleted_at is not None:
        raise not_found()
    why = _reason_for(mode, reason)
    if db.scalar(select(BoqLine.id).where(BoqLine.parent_id == r.id, BoqLine.deleted_at.is_(None))):
        raise rule("boq_has_children", "Nhóm này còn dòng con.", "Xoá hoặc chuyển các dòng con trước.", 409)
    before = _boq_snapshot(r)
    r.deleted_at, r.deleted_by = clock.now(), actor.id
    _audit(db, actor, "boq.remove", "boq_line", r, project, before, None, f"Xoá dòng BOQ {r.item}", ip, why)
    db.commit()


# ---------------------------------------------------------------- dự toán dự thầu theo code

def bid_rows(db: Session, project_id: int) -> list[BidEstimate]:
    return list(db.scalars(select(BidEstimate).where(BidEstimate.project_id == project_id, BidEstimate.deleted_at.is_(None))
                           .order_by(BidEstimate.id)))


def bid_total(db: Session, project_id: int) -> int:
    return sum(b.amount for b in bid_rows(db, project_id))


def _bid_snapshot(b: BidEstimate) -> dict:
    return {"project_code_id": b.project_code_id, "amount": b.amount, "note": b.note}


def _check_bid_node(db: Session, project: Project, node_id: int, exclude_id: int | None = None) -> ProjectCostCode:
    node = db.get(ProjectCostCode, node_id)
    if node is None or node.project_id != project.id or node.deleted_at is not None:
        raise rule("validation", "Mã chi phí không có trong dự án.", "Chọn mã trong cây mã của dự án.", 422, {"project_code_id": "Chọn mã chi phí."})
    by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, project.id))
    if not ct.effective_active(by_id, node.id):
        raise rule("validation", f"Mã {node.code} đã ngừng dùng.", "Chọn mã đang dùng.", 422, {"project_code_id": "Mã đã ngừng dùng."})
    ancestors = {a.id for a in ct.ancestors_of(by_id, node.id)}
    descendants = ct.subtree_ids(by_id, node.id) - {node.id}
    for b in bid_rows(db, project.id):
        if b.id != exclude_id and (b.project_code_id in ancestors or b.project_code_id in descendants):
            other = by_id[b.project_code_id].code
            raise rule("bid_overlap", f"Đã có dự toán ở mã {other}, cùng nhánh với mã {node.code}.",
                       "Mỗi nhánh chỉ nhập số ở một cấp, để tổng không bị cộng đôi. Xoá dòng kia hoặc chọn đúng cấp.", 409,
                       {"project_code_id": "Trùng nhánh với dòng đã có."})
    return node


def upsert_bid(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> BidEstimate:
    mode = edit_mode(db, project, access)
    reason = _reason_for(mode, data.get("reason"))
    node = _check_bid_node(db, project, data.get("project_code_id"), exclude_id=None)
    amount = money.parse_vnd(data.get("amount"), "amount")
    existing = next((b for b in bid_rows(db, project.id) if b.project_code_id == node.id), None)
    if existing:
        check_version(existing, data.get("version"))
        before = _bid_snapshot(existing)
        existing.amount, existing.note, existing.updated_by = amount, (data.get("note") or None), actor.id
        _audit(db, actor, "bid.update", "bid_estimate", existing, project, before, _bid_snapshot(existing),
               f"Sửa dự toán dự thầu mã {node.code}", ip, reason)
        db.commit()
        return existing
    b = BidEstimate(project_id=project.id, project_code_id=node.id, amount=amount, note=(data.get("note") or None),
                    created_by=actor.id, updated_by=actor.id)
    db.add(b)
    db.flush()
    _audit(db, actor, "bid.create", "bid_estimate", b, project, None, _bid_snapshot(b), f"Thêm dự toán dự thầu mã {node.code}", ip, reason)
    db.commit()
    return b


def remove_bid(db: Session, actor: User, access: Access, project: Project, bid_id: int, reason: str | None, ip: str | None = None) -> None:
    mode = edit_mode(db, project, access)
    b = db.get(BidEstimate, bid_id)
    if b is None or b.project_id != project.id or b.deleted_at is not None:
        raise not_found()
    why = _reason_for(mode, reason)
    before = _bid_snapshot(b)
    b.deleted_at, b.deleted_by = clock.now(), actor.id
    _audit(db, actor, "bid.remove", "bid_estimate", b, project, before, None, "Xoá dòng dự toán dự thầu", ip, why)
    db.commit()


# ---------------------------------------------------------------- lưu ý, tệp

def add_note(db: Session, actor: User, access: Access, project: Project, content: str, level: str, ip: str | None = None,
             reason: str | None = None) -> HandoverNote:
    mode = edit_mode(db, project, access)
    why = _reason_for(mode, reason)
    text = (content or "").strip()
    if not text:
        raise rule("validation", "Thiếu nội dung lưu ý.", "Nhập nội dung.", 422, {"content": "Nội dung là bắt buộc."})
    if level not in NOTE_LEVELS:
        raise rule("validation", "Mức lưu ý không hợp lệ.", "Chọn Thấp, Trung bình hoặc Cao.", 422, {"level": "Chọn mức."})
    n = HandoverNote(project_id=project.id, content=text[:2000], level=level, created_by=actor.id, updated_by=actor.id)
    db.add(n)
    db.flush()
    h = get_or_create_open(db, project, actor) if project.status == STATUS_HANDOVER else None
    if h and h.no_notes:
        h.no_notes = False
    _audit(db, actor, "note.create", "handover_note", n, project, None, {"content": n.content, "level": n.level}, "Thêm lưu ý quan trọng", ip, why)
    db.commit()
    return n


def remove_note(db: Session, actor: User, access: Access, project: Project, note_id: int, reason: str | None, ip: str | None = None) -> None:
    mode = edit_mode(db, project, access)
    n = db.get(HandoverNote, note_id)
    if n is None or n.project_id != project.id or n.deleted_at is not None:
        raise not_found()
    why = _reason_for(mode, reason)
    n.deleted_at, n.deleted_by = clock.now(), actor.id
    _audit(db, actor, "note.remove", "handover_note", n, project, {"content": n.content}, None, "Xoá lưu ý quan trọng", ip, why)
    db.commit()


def set_no_notes(db: Session, actor: User, access: Access, project: Project, value: bool, ip: str | None = None) -> Handover:
    mode = edit_mode(db, project, access)
    if mode != "draft":
        raise rule("b0_locked", "Chỉ chọn \"Không có lưu ý\" khi đang lập hồ sơ.", "", 409)
    h = get_or_create_open(db, project, actor)
    before = {"no_notes": h.no_notes}
    if value and notes_of(db, project.id):
        raise rule("notes_exist", "Đang có lưu ý nên không chọn \"Không có lưu ý\".", "Xoá các lưu ý hoặc bỏ chọn.", 409)
    h.no_notes = value
    h.updated_by = actor.id
    _audit(db, actor, "handover.no_notes", "handover", h, project, before, {"no_notes": value}, "Đặt 'Không có lưu ý'", ip)
    db.commit()
    return h


def notes_of(db: Session, project_id: int) -> list[HandoverNote]:
    return list(db.scalars(select(HandoverNote).where(HandoverNote.project_id == project_id, HandoverNote.deleted_at.is_(None))
                           .order_by(HandoverNote.id)))


def attachments_of(db: Session, project_id: int) -> list[Attachment]:
    return list(db.scalars(select(Attachment).where(Attachment.project_id == project_id, Attachment.owner_type == "handover",
                                                      Attachment.deleted_at.is_(None)).order_by(Attachment.id)))


def _attach_gate(db: Session, access: Access, project: Project, kind: str, note: str | None, reason: str | None,
                 need_note: bool = True) -> str | None:
    """Kiểm loại và quyền thêm đính kèm (tệp hoặc link); trả lý do cần ghi nhật ký (nếu có)."""
    if kind not in ATTACH_KINDS:
        raise rule("validation", "Loại tệp không hợp lệ.", "Chọn Hợp đồng, Bản vẽ, BOQ hợp đồng, Dự toán dự thầu hoặc Khác.", 422, {"kind": "Chọn loại tệp."})
    if project.status != STATUS_HANDOVER:
        # Từ khi PM/SM nhận: chỉ thêm tệp loại Khác kèm ghi chú (DT hoặc PM/SM).
        if not (can(access, "b0.edit", project.id) or can(access, "b0.accept", project.id)):
            raise rule("b0_forbidden", "Bạn không có quyền thêm tệp vào hồ sơ này.", "", 403)
        if kind != "KHAC" or (need_note and not (note or "").strip()):
            raise rule("b0_locked", "Hồ sơ đã bàn giao: chỉ thêm được tệp loại Khác kèm ghi chú.",
                       "Chọn loại Khác và nhập ghi chú cho tệp.", 409)
    else:
        mode = edit_mode(db, project, access)
        reason = _reason_for(mode, reason)
    return reason


def add_link(db: Session, actor: User, access: Access, project: Project, kinds: list[str], url: str,
             ip: str | None = None, reason: str | None = None) -> Attachment:
    """Đính kèm bằng đường link tới nơi chứa hồ sơ tổng hợp (Drive, SharePoint...); `kinds` là các loại tài liệu có trong link.

    Chỉ nhận http/https; không lưu tệp, không tải nội dung link. `kind` lưu loại đầu tiên, `link_kinds` lưu đủ danh sách.
    """
    kinds = [k for k in ATTACH_KINDS if k in set(kinds or [])]            # giữ thứ tự chuẩn, bỏ trùng
    if not kinds:
        raise rule("validation", "Chưa chọn loại tài liệu có trong link.", "Tích ít nhất một loại.", 422, {"kinds": "Chọn ít nhất một loại."})
    reason = _attach_gate(db, access, project, kinds[0], None, reason, need_note=False)
    if project.status != STATUS_HANDOVER and kinds != ["KHAC"]:
        raise rule("b0_locked", "Hồ sơ đã bàn giao: chỉ thêm được link loại Khác.", "Chỉ tích loại Khác.", 409)
    url = (url or "").strip()
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or len(url) > 2000:
        raise rule("validation", "Đường link không hợp lệ.", "Dán đầy đủ đường link bắt đầu bằng http:// hoặc https://.", 422,
                   {"url": "Nhập link bắt đầu bằng http:// hoặc https://."})
    name = (parsed.netloc + parsed.path)[:300]
    a = Attachment(project_id=project.id, owner_type="handover", kind=kinds[0], link_kinds=",".join(kinds), original_name=name,
                   stored_name=f"link-{secrets.token_hex(16)}", size=0, sha256=hashlib.sha256(url.encode("utf-8")).hexdigest(),
                   content_type="text/uri-list", url=url, created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    names = ", ".join(ATTACH_KINDS[k] for k in kinds)
    _audit(db, actor, "attachment.link", "attachment", a, project, None, {"kinds": kinds, "url": url}, f"Đính kèm link ({names})", ip, reason)
    db.commit()
    return a


def kinds_of(a: Attachment) -> list[str]:
    """Các loại tài liệu mà một đính kèm đại diện (tệp hoặc link: danh sách đã tích; không có thì chỉ loại chính)."""
    return a.link_kinds.split(",") if a.link_kinds else [a.kind]


def parse_kinds(kind: str | list[str] | None) -> list[str]:
    """Danh sách loại của một tệp: nhận một chuỗi (một loại, hoặc nhiều loại cách nhau bằng dấu phẩy) hoặc danh sách.

    Trả về theo thứ tự chuẩn, bỏ trùng. Loại lạ hoặc rỗng thì ném lỗi 422 (cùng thông điệp với `_attach_gate`).
    """
    raw = kind.split(",") if isinstance(kind, str) else list(kind or [])
    raw = [k.strip() for k in raw if k and k.strip()]
    if not raw or any(k not in ATTACH_KINDS for k in raw):
        raise rule("validation", "Loại tệp không hợp lệ.", "Chọn Hợp đồng, Bản vẽ, BOQ hợp đồng, Dự toán dự thầu hoặc Khác.", 422, {"kind": "Chọn loại tệp."})
    return [k for k in ATTACH_KINDS if k in set(raw)]


def add_attachment(db: Session, actor: User, access: Access, project: Project, kind: str | list[str], filename: str | None, data: bytes,
                   note: str | None, files_dir: str, ip: str | None = None, reason: str | None = None) -> Attachment:
    """Đính kèm tệp. `kind` là một loại hoặc nhiều loại (27/11/2026): `kind` lưu loại đầu, `link_kinds` lưu đủ khi có từ 2 loại."""
    kinds = parse_kinds(kind)
    for k in kinds:                                  # sau khi nhận bàn giao, mọi loại đều phải là Khác
        reason = _attach_gate(db, access, project, k, note, reason)
    name, ctype = files.validate_upload(filename, data, ("xlsm",))   # .xlsm: chỉ lưu và tải về, không chạy macro (27/11/2026)
    stored, digest = files.store_bytes(files_dir, data)
    a = Attachment(project_id=project.id, owner_type="handover", kind=kinds[0], link_kinds=(",".join(kinds) if len(kinds) > 1 else None),
                   original_name=name, stored_name=stored, size=len(data), sha256=digest, content_type=ctype, note=(note or None),
                   created_by=actor.id, updated_by=actor.id)
    db.add(a)
    db.flush()
    names = ", ".join(ATTACH_KINDS[k] for k in kinds)
    _audit(db, actor, "attachment.create", "attachment", a, project, None,
           {"kinds": kinds, "name": name, "size": len(data), "sha256": digest}, f"Đính kèm tệp {name} ({names})", ip, reason)
    db.commit()
    return a


def remove_attachment(db: Session, actor: User, access: Access, project: Project, attachment_id: int, reason: str | None,
                      ip: str | None = None) -> None:
    mode = edit_mode(db, project, access)
    a = db.get(Attachment, attachment_id)
    if a is None or a.project_id != project.id or a.deleted_at is not None:
        raise not_found()
    why = _reason_for(mode, reason)
    a.deleted_at, a.deleted_by = clock.now(), actor.id
    _audit(db, actor, "attachment.remove", "attachment", a, project, {"name": a.original_name}, None, f"Gỡ tệp {a.original_name}", ip, why)
    db.commit()


# ---------------------------------------------------------------- phiếu bàn giao

def checklist(db: Session, project: Project) -> list[dict]:
    """3 mục kiểm bắt buộc trước khi gửi (spec 003 mục 7; BOQ và dự toán bỏ khỏi điều kiện 27/11/2026). Mỗi mục: {key, label, ok}."""
    c = get_contract(db, project.id)
    atts = attachments_of(db, project.id)
    h = open_handover(db, project.id) or latest_handover(db, project.id)
    return [
        {"key": "contract", "label": "Hợp đồng đủ trường bắt buộc và có tệp loại Hợp đồng",
         "ok": bool(c and c.number and c.name and c.signed_date and c.investor and c.value is not None
                    and any("HOP_DONG" in kinds_of(a) for a in atts))},
        {"key": "drawings", "label": "Có ít nhất một tệp loại Bản vẽ", "ok": any("BAN_VE" in kinds_of(a) for a in atts)},
        {"key": "notes", "label": "Có lưu ý quan trọng, hoặc đã chọn \"Không có lưu ý\"",
         "ok": bool(notes_of(db, project.id)) or bool(h and h.no_notes)},
    ]


def warnings(db: Session, project: Project) -> list[str]:
    """Hết cảnh báo tổng BOQ lệch hợp đồng vì BOQ không còn nhập tay (27/11/2026); giữ hàm để API không đổi hình dạng."""
    return []


def submit_handover(db: Session, actor: User, access: Access, project: Project, ip: str | None = None) -> Handover:
    mode = edit_mode(db, project, access)
    if mode != "draft":
        raise rule("b0_locked", "Chỉ Phòng dự thầu gửi bàn giao khi đang lập hồ sơ.", "", 409)
    h = get_or_create_open(db, project, actor)
    missing = [c["label"] for c in checklist(db, project) if not c["ok"]]
    if missing:
        raise rule("handover_checklist", "Hồ sơ bàn giao chưa đủ nên chưa gửi được.", "Còn thiếu: " + "; ".join(missing) + ".", 422,
                   extra={"missing": missing})
    h.status, h.sent_by, h.sent_at, h.updated_by = "DA_GUI", actor.id, clock.now(), actor.id
    _audit(db, actor, "handover.submit", "handover", h, project, {"status": "NHAP"}, {"status": "DA_GUI"}, "Gửi bàn giao", ip)
    db.commit()
    return h


def accept_handover(db: Session, actor: User, access: Access, project: Project, ip: str | None = None) -> Handover:
    if not can(access, "b0.accept", project.id):
        raise rule("b0_forbidden", "Chỉ PM/SM của dự án nhận bàn giao.", "", 403)
    h = open_handover(db, project.id)
    if h is None or h.status != "DA_GUI":
        raise rule("handover_state", "Chưa có phiếu bàn giao đang chờ nhận.", "Phòng dự thầu cần gửi bàn giao trước.", 409)
    if not project.pm_user_id:
        raise rule("pm_missing", "Dự án chưa có PM/SM phụ trách.", "Quản trị viên đặt PM/SM ở Thông tin dự án rồi nhận bàn giao.", 409)
    h.status, h.decided_by, h.decided_at, h.updated_by = "DA_NHAN", actor.id, clock.now(), actor.id
    projects_svc.transition(db, actor, project, STATUS_BUDGET, ip)   # chuyển trạng thái và commit
    _audit(db, actor, "handover.accept", "handover", h, project, {"status": "DA_GUI"}, {"status": "DA_NHAN", "by": actor.id}, "Nhận bàn giao", ip)
    db.commit()
    return h


def return_handover(db: Session, actor: User, access: Access, project: Project, reason: str | None, ip: str | None = None) -> Handover:
    if not can(access, "b0.accept", project.id):
        raise rule("b0_forbidden", "Chỉ PM/SM của dự án trả lại bàn giao.", "", 403)
    why = require_reason(reason, 10)
    h = open_handover(db, project.id)
    if h is None or h.status != "DA_GUI":
        raise rule("handover_state", "Chưa có phiếu bàn giao đang chờ nhận.", "", 409)
    h.status, h.return_reason, h.decided_by, h.decided_at, h.updated_by = "NHAP", why, actor.id, clock.now(), actor.id
    h.sent_by = h.sent_at = None
    _audit(db, actor, "handover.return", "handover", h, project, {"status": "DA_GUI"}, {"status": "NHAP"}, "Trả lại bàn giao", ip, why)
    db.commit()
    return h
