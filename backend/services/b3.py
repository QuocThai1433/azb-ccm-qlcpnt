"""B3: ghi nhận chi phí thực tế, kho, sản lượng, kiểm tra của phòng, bút toán điều chỉnh, chốt kỳ (spec 006)."""
from collections import defaultdict
from datetime import date
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock, money, roles as R
from ..cost_codes import STATUS_RUNNING
from ..models import CostLine, CostSourceRule, OutputLine, Period, Project, StockMove, User
from ..permissions import Access, can
from . import audit, b2 as b2svc, periods, weeks
from .budget_common import Tree, load_tree
from .common import check_version, not_found, require_reason, rule

DOC_TYPES = {"HOA_DON": "Hoá đơn", "NGHIEM_THU": "Nghiệm thu thầu phụ", "CHAM_CONG": "Chấm công", "XUAT_KHO": "Phiếu xuất kho",
             "DIEU_CHINH": "Điều chỉnh", "KHAC": "Khác"}
MANUAL_DOC_TYPES = ("HOA_DON", "NGHIEM_THU", "CHAM_CONG", "KHAC")
NEED_DOC_NO = ("HOA_DON", "NGHIEM_THU", "XUAT_KHO")
SOURCE_NAMES = {"NHAP_TAY": "Nhập tay", "BRAVO": "Bravo", "CONG_TRUONG": "Công trường (Excel)", "XUAT_KHO": "Xuất kho", "DIEU_CHINH": "Điều chỉnh"}
RULE_SOURCES = ("NHAP_TAY", "BRAVO", "CONG_TRUONG", "XUAT_KHO")
EDITABLE_SOURCES = ("NHAP_TAY", "BRAVO", "CONG_TRUONG")
CHECK_NAMES = {"MOI": "Mới", "DA_KIEM": "Đã kiểm tra", "CAN_XEM_LAI": "Cần xem lại"}
PRICE_WARN_PERCENT = 20

# Hàm gọi trong cùng giao dịch khi chốt kỳ: hook(db, actor, project, k). Spec 007 đăng ký hàm sinh báo cáo ở đây.
CLOSE_HOOKS: list[Callable[[Session, User, Project, int], None]] = []


# ---------------------------------------------------------------- nền

def _running(project: Project) -> None:
    if project.status != STATUS_RUNNING:
        raise rule("b3_state", "Chỉ ghi nhận thực tế khi dự án đã sang bước Thực hiện.", "Duyệt KH chi tiết v1 (B2) trước.")


def _need(access: Access, action: str, project: Project, text: str) -> None:
    if not can(access, action, project.id):
        raise rule("forbidden", text, "", 403)


def can_read(access: Access, project: Project) -> bool:
    return any(can(access, a, project.id) for a in ("b3.enter", "b3.verify", "reports.view", "b3.import"))


def _visible(access: Access, tree: Tree, project: Project) -> set[int] | None:
    return tree.visible_ids(access, project.id)


def _may_code(access: Access, tree: Tree, project: Project, nid: int, action: str = "b3.enter") -> bool:
    if not can(access, action, project.id):
        return False
    vis = _visible(access, tree, project)
    return vis is None or nid in vis


def _clean_code(db: Session, project: Project, tree: Tree, leaves: dict[int, int], nid: Any, field: str = "project_code_id") -> int:
    """Mã hợp lệ: lá của Rev hiệu lực hoặc con cháu của lá, còn dùng (spec 006 mục 3)."""
    if not isinstance(nid, int) or nid not in tree.by_id:
        raise rule("code_invalid", "Chưa chọn mã chi phí hợp lệ.", "Chọn một mã trong cây mã của dự án.", 422, {field: "Chọn mã chi phí."})
    if not tree.active(nid):
        raise rule("code_inactive", f"Mã {tree.code(nid)} đã ngừng dùng.", "Chọn mã khác đang dùng.", 422, {field: "Mã đã ngừng dùng."})
    if nid in leaves or tree.ancestors(nid) & set(leaves):
        return nid
    raise rule("code_not_leaf", f"Mã {tree.code(nid)} đứng trên mã lá của Rev nên chưa ghi chi phí được.", "Hãy chọn mã chi tiết hơn (mã lá hoặc mã con của lá).", 422,
               {field: "Chọn mã chi tiết hơn."})


def _period_of(project: Project, d: date) -> int:
    k = periods.period_of(project, d)
    if k is None:
        raise rule("before_period1", f"Ngày {d.strftime('%d/%m/%Y')} trước kỳ 1 của dự án.", "Nhập ngày từ ngày bắt đầu kỳ 1.", 422, {"date": "Ngày trước kỳ 1."})
    return k


def _ensure_open(db: Session, project: Project, d: date) -> int:
    k = _period_of(project, d)
    if k in periods.closed_numbers(db, project.id):
        raise rule("period_closed", f"Ngày {d.strftime('%d/%m/%Y')} thuộc kỳ {k} đã chốt nên không thêm, sửa, xoá được.",
                   "Tạo bút toán điều chỉnh ở kỳ đang mở (nút \"Tạo bút toán điều chỉnh\" trên dòng gốc).", 409)
    return k


def _parse_date(value: Any, field: str = "date") -> date:
    if isinstance(value, date):
        d = value
    else:
        try:
            d = date.fromisoformat(str(value))
        except ValueError:
            raise rule("date_invalid", "Ngày chưa đúng.", "Nhập ngày dạng dd/mm/yyyy.", 422, {field: "Ngày chưa đúng."}) from None
    if d > clock.today():
        raise rule("date_future", "Không nhập chi phí có ngày ở tương lai.", "Nhập ngày đã phát sinh.", 422, {field: "Ngày ở tương lai."})
    return d


def _audit(db: Session, actor: User, action: str, obj, project: Project, otype: str, before, after, summary: str, ip) -> None:
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type=otype, object_id=obj.id, project_id=project.id,
                 before=before, after=after, summary=summary, ip=ip)


def _snap(l: CostLine) -> dict:
    return {"date": l.date.isoformat(), "project_code_id": l.project_code_id, "doc_type": l.doc_type, "doc_no": l.doc_no, "amount": l.amount, "source": l.source}


def _ctx(db: Session, project: Project) -> tuple[Tree, dict[int, int]]:
    return load_tree(db, project.id), b2svc.leaf_budgets(db, project)


# ---------------------------------------------------------------- nguồn tính chi phí

def default_sources(root_code: str) -> set[str]:
    return {"XUAT_KHO", "NHAP_TAY"} if root_code == "30" else {"BRAVO", "NHAP_TAY"}


def source_rules(db: Session, project: Project, tree: Tree) -> dict[int, set[str]]:
    saved = {r.root_code_id: set(r.sources.split(",")) for r in db.scalars(select(CostSourceRule).where(CostSourceRule.project_id == project.id, CostSourceRule.deleted_at.is_(None)))}
    return {n.id: saved.get(n.id) or default_sources(n.code) for n in tree.level1()}


def set_source_rule(db: Session, actor: User, access: Access, project: Project, root_id: int, sources: list[str], ip: str | None = None) -> dict:
    if not (access.is_admin or R.PM in access.roles_in(project.id)):
        raise rule("forbidden", "Chỉ quản trị viên và PM/SM đổi nguồn tính chi phí.", "", 403)
    tree = load_tree(db, project.id)
    if root_id not in tree.by_id or tree.by_id[root_id].level != 1:
        raise rule("code_invalid", "Chỉ đặt nguồn tính cho mã cấp 1.", "", 422)
    clean = sorted({s for s in sources if s in RULE_SOURCES}, key=RULE_SOURCES.index)
    if not clean or len(clean) != len(set(sources)):
        raise rule("sources_invalid", "Chọn ít nhất một nguồn hợp lệ.", "Nguồn: Nhập tay, Bravo, Công trường, Xuất kho.", 422)
    row = db.scalar(select(CostSourceRule).where(CostSourceRule.project_id == project.id, CostSourceRule.root_code_id == root_id))
    before = {"sources": row.sources} if row else {"sources": ",".join(sorted(default_sources(tree.code(root_id))))}
    if row is None:
        row = CostSourceRule(project_id=project.id, root_code_id=root_id, sources=",".join(clean), created_by=actor.id, updated_by=actor.id)
        db.add(row)
    else:
        row.sources, row.deleted_at, row.updated_by = ",".join(clean), None, actor.id
    db.flush()
    _audit(db, actor, "b3.source_rule", row, project, "cost_source_rule", before, {"sources": row.sources, "code": tree.code(root_id)},
           f"Đổi nguồn tính chi phí của mã {tree.code(root_id)}: {row.sources}", ip)
    db.commit()
    return {"root_id": root_id, "sources": clean}


def is_counted(line: CostLine, rules: dict[int, set[str]], tree: Tree) -> bool:
    if line.source == "DIEU_CHINH":
        return True
    return line.source in rules.get(tree.root_of(line.project_code_id).id, set())


# ---------------------------------------------------------------- dòng chi phí

def lines_of(db: Session, project_id: int) -> list[CostLine]:
    return list(db.scalars(select(CostLine).where(CostLine.project_id == project_id, CostLine.deleted_at.is_(None)).order_by(CostLine.date, CostLine.id)))


def get_line(db: Session, project_id: int, line_id: int) -> CostLine:
    l = db.get(CostLine, line_id)
    if l is None or l.project_id != project_id or l.deleted_at is not None:
        raise not_found()
    return l


def line_dict(l: CostLine, project: Project, tree: Tree, rules: dict[int, set[str]], closed: set[int]) -> dict:
    k = periods.period_of(project, l.date)
    return {"id": l.id, "date": l.date.isoformat(), "period": k, "period_closed": k in closed, "project_code_id": l.project_code_id,
            "code": tree.code(l.project_code_id), "code_name": tree.name(l.project_code_id), "doc_type": l.doc_type, "doc_type_name": DOC_TYPES.get(l.doc_type, l.doc_type),
            "doc_no": l.doc_no, "party": l.party, "amount": l.amount, "description": l.description, "source": l.source, "source_name": SOURCE_NAMES.get(l.source, l.source),
            "counted": is_counted(l, rules, tree), "check_status": l.check_status, "check_name": CHECK_NAMES[l.check_status], "check_reason": l.check_reason,
            "adjust_of_id": l.adjust_of_id, "adjust_reason": l.adjust_reason, "work_days_milli": l.work_days_milli, "version": l.version, "created_by": l.created_by}


def list_lines(db: Session, project: Project, access: Access, *, period: int | None = None, code_id: int | None = None, source: str | None = None,
               check: str | None = None) -> dict:
    if not can_read(access, project):
        raise rule("forbidden", "Bạn chưa có quyền xem chi phí thực tế của dự án này.", "", 403)
    tree = load_tree(db, project.id)
    rules, closed, vis = source_rules(db, project, tree), periods.closed_numbers(db, project.id), _visible(access, tree, project)
    sub = ({code_id} | tree.descendants(code_id)) if code_id else None
    out = []
    for l in lines_of(db, project.id):
        if (vis is not None and l.project_code_id not in vis) or (sub is not None and l.project_code_id not in sub):
            continue
        d = line_dict(l, project, tree, rules, closed)
        if (period and d["period"] != period) or (source and l.source != source) or (check and l.check_status != check):
            continue
        out.append(d)
    counted = sum(x["amount"] for x in out if x["counted"])
    return {"lines": out, "total_counted": counted, "total_reference": sum(x["amount"] for x in out if not x["counted"]),
            "can_enter": can(access, "b3.enter", project.id), "can_verify": can(access, "b3.verify", project.id),
            "can_import": can(access, "b3.import", project.id), "can_close": can(access, "period.close", project.id)}


def _fields(db: Session, project: Project, access: Access, tree: Tree, leaves: dict, data: dict, *, source: str, line: CostLine | None = None) -> dict:
    d = _parse_date(data.get("date"))
    nid = _clean_code(db, project, tree, leaves, data.get("project_code_id"))
    if not _may_code(access, tree, project, nid):
        raise rule("forbidden", f"Bạn chỉ nhập chi phí cho các mã được giao, không gồm mã {tree.code(nid)}.", "", 403)
    doc_type = data.get("doc_type") or "KHAC"
    if doc_type not in MANUAL_DOC_TYPES:
        raise rule("doc_type_invalid", "Loại chứng từ chưa đúng.", "Chọn: Hoá đơn, Nghiệm thu thầu phụ, Chấm công hoặc Khác.", 422, {"doc_type": "Chọn loại chứng từ."})
    doc_no = (data.get("doc_no") or "").strip() or None
    if doc_type in NEED_DOC_NO and not doc_no:
        raise rule("doc_no_required", f"Loại {DOC_TYPES[doc_type]} cần số chứng từ.", "Nhập số chứng từ.", 422, {"doc_no": "Nhập số chứng từ."})
    amount = money.parse_vnd(data.get("amount"), "amount")
    work = None
    if doc_type == "CHAM_CONG":
        if data.get("work_days") in (None, ""):
            raise rule("work_days_required", "Chấm công cần số công.", "Nhập số công của đội trong ngày.", 422, {"work_days": "Nhập số công."})
        work = money.parse_milli(data.get("work_days"), "work_days")
    return {"date": d, "project_code_id": nid, "doc_type": doc_type, "doc_no": doc_no, "party": ((data.get("party") or "").strip() or None),
            "amount": amount, "description": ((data.get("description") or "").strip()[:1000] or None), "work_days_milli": work, "source": source}


def create_line(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None, commit: bool = True) -> CostLine:
    _running(project)
    _need(access, "b3.enter", project, "Chỉ kế toán, mua hàng, chỉ huy trưởng, QS và công trường được giao nhập chi phí.")
    tree, leaves = _ctx(db, project)
    f = _fields(db, project, access, tree, leaves, data, source="NHAP_TAY")
    _ensure_open(db, project, f["date"])
    l = CostLine(project_id=project.id, created_by=actor.id, updated_by=actor.id, **f)
    db.add(l)
    db.flush()
    _audit(db, actor, "cost.create", l, project, "cost_line", None, _snap(l), f"Thêm chi phí {l.amount} đ vào mã {tree.code(l.project_code_id)}", ip)
    if commit:                                                         # spec 021: ghi nhiều dự án thì người gọi tự chốt một lần
        db.commit()
    return l


def update_line(db: Session, actor: User, access: Access, project: Project, line_id: int, data: dict, version: int | None, ip: str | None = None) -> CostLine:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền sửa chi phí.")
    l = get_line(db, project.id, line_id)
    if l.source not in EDITABLE_SOURCES:
        raise rule("line_locked", "Dòng này sinh tự động (phiếu xuất kho hoặc bút toán điều chỉnh) nên không sửa trực tiếp.", "Sửa phiếu kho, hoặc tạo bút toán điều chỉnh mới.", 409)
    _ensure_open(db, project, l.date)
    check_version(l, version)
    tree, leaves = _ctx(db, project)
    if not _may_code(access, tree, project, l.project_code_id):
        raise rule("forbidden", "Dòng này thuộc mã bạn không được giao.", "", 403)
    f = _fields(db, project, access, tree, leaves, {**data, "doc_type": data.get("doc_type") or l.doc_type}, source=l.source)
    _ensure_open(db, project, f["date"])
    before = _snap(l)
    for key, value in f.items():
        setattr(l, key, value)
    l.check_status, l.check_reason, l.checked_by, l.checked_at, l.updated_by = "MOI", None, None, None, actor.id
    l.version += 1
    _audit(db, actor, "cost.update", l, project, "cost_line", before, _snap(l), "Sửa dòng chi phí", ip)
    db.commit()
    return l


def remove_line(db: Session, actor: User, access: Access, project: Project, line_id: int, reason: str | None, ip: str | None = None) -> None:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền xoá chi phí.")
    l = get_line(db, project.id, line_id)
    if l.source not in EDITABLE_SOURCES:
        raise rule("line_locked", "Dòng này sinh tự động nên không xoá trực tiếp.", "Xoá phiếu kho, hoặc tạo bút toán điều chỉnh.", 409)
    _ensure_open(db, project, l.date)
    tree = load_tree(db, project.id)
    if not _may_code(access, tree, project, l.project_code_id):
        raise rule("forbidden", "Dòng này thuộc mã bạn không được giao.", "", 403)
    from . import trash
    trash.soft_delete(db, actor, "cost_line", l.id, reason, ip)


# ---------------------------------------------------------------- kiểm tra của phòng

def verify(db: Session, actor: User, access: Access, project: Project, line_ids: list[int], decision: str, reason: str | None, ip: str | None = None) -> dict:
    _running(project)
    _need(access, "b3.verify", project, "Chỉ trưởng phòng và nhân viên phòng kiểm tra chi phí.")
    if decision not in ("DA_KIEM", "CAN_XEM_LAI"):
        raise rule("decision_invalid", "Quyết định chưa đúng.", "Chọn Đã kiểm tra hoặc Cần xem lại.", 422)
    why = require_reason(reason, 10) if decision == "CAN_XEM_LAI" else None
    tree = load_tree(db, project.id)
    closed = periods.closed_numbers(db, project.id)
    updated, skipped = [], []
    for lid in line_ids:
        l = db.get(CostLine, lid)
        if l is None or l.project_id != project.id or l.deleted_at is not None:
            skipped.append({"id": lid, "reason": "Không tìm thấy dòng."})
        elif not _may_code(access, tree, project, l.project_code_id, "b3.verify"):
            skipped.append({"id": lid, "reason": "Dòng thuộc mã ngoài phòng của bạn."})
        elif l.created_by == actor.id:
            skipped.append({"id": lid, "reason": "Người nhập không tự kiểm dòng của mình."})
        elif periods.period_of(project, l.date) in closed:
            skipped.append({"id": lid, "reason": "Dòng thuộc kỳ đã chốt."})
        else:
            before = l.check_status
            l.check_status, l.check_reason, l.checked_by, l.checked_at, l.updated_by = decision, why, actor.id, clock.now(), actor.id
            l.version += 1
            _audit(db, actor, "cost.verify", l, project, "cost_line", {"check": before}, {"check": decision, "reason": why}, f"Kiểm tra dòng chi phí: {CHECK_NAMES[decision]}", ip)
            updated.append(lid)
    if not updated and skipped:
        db.rollback()
        raise rule("verify_forbidden", skipped[0]["reason"], "", 403, extra={"skipped": skipped})
    db.commit()
    return {"updated": updated, "skipped": skipped}


# ---------------------------------------------------------------- bút toán điều chỉnh

def adjust(db: Session, actor: User, access: Access, project: Project, line_id: int, amount: Any, reason: str | None,
           move_to_code_id: int | None, ip: str | None = None) -> list[CostLine]:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền tạo bút toán điều chỉnh.")
    why = require_reason(reason, 10)
    src = get_line(db, project.id, line_id)
    tree, leaves = _ctx(db, project)
    if not _may_code(access, tree, project, src.project_code_id):
        raise rule("forbidden", "Dòng gốc thuộc mã bạn không được giao.", "", 403)
    today = clock.today()
    _ensure_open(db, project, today)
    out = []

    def add(nid: int, value: int) -> None:
        l = CostLine(project_id=project.id, date=today, project_code_id=nid, doc_type="DIEU_CHINH", doc_no=src.doc_no, party=src.party, amount=value,
                     description=f"Điều chỉnh dòng #{src.id}: {why}", source="DIEU_CHINH", adjust_of_id=src.id, adjust_reason=why, created_by=actor.id, updated_by=actor.id)
        db.add(l)
        db.flush()
        out.append(l)

    if move_to_code_id:
        nid = _clean_code(db, project, tree, leaves, move_to_code_id, "move_to_code_id")
        if not _may_code(access, tree, project, nid):
            raise rule("forbidden", f"Bạn không được giao mã {tree.code(nid)}.", "", 403)
        x = money.parse_vnd(amount, "amount") if amount not in (None, "") else src.amount
        if x <= 0:
            raise rule("amount_invalid", "Số tiền chuyển phải lớn hơn 0.", "", 422, {"amount": "Nhập số dương."})
        add(src.project_code_id, -x)
        add(nid, x)
    else:
        x = money.parse_vnd(amount, "amount", allow_negative=True)
        if x == 0:
            raise rule("amount_invalid", "Số tiền điều chỉnh phải khác 0.", "Nhập số âm để giảm, số dương để tăng.", 422, {"amount": "Nhập số khác 0."})
        add(src.project_code_id, x)
    for l in out:
        _audit(db, actor, "cost.adjust", l, project, "cost_line", None, {**_snap(l), "of": src.id, "reason": why}, f"Bút toán điều chỉnh {l.amount} đ cho dòng #{src.id}", ip)
    db.commit()
    return out


# ---------------------------------------------------------------- kho

def _stock_line(db: Session, project: Project, m: StockMove, actor: User, tree: Tree) -> CostLine:
    l = db.get(CostLine, m.cost_line_id) if m.cost_line_id else None
    amount = money.amount_of(m.qty_milli, m.unit_price)
    if l is None:
        l = CostLine(project_id=project.id, created_by=actor.id, date=m.date, project_code_id=m.project_code_id, doc_type="XUAT_KHO", source="XUAT_KHO",
                     doc_no=m.doc_no, amount=amount, description="Phiếu xuất kho", updated_by=actor.id, stock_move_id=m.id)
        db.add(l)
        db.flush()
        m.cost_line_id = l.id
    else:
        l.date, l.project_code_id, l.doc_no, l.amount, l.updated_by = m.date, m.project_code_id, m.doc_no, amount, actor.id
        l.version += 1
    return l


def _stock_fields(db: Session, project: Project, access: Access, tree: Tree, leaves: dict, data: dict) -> dict:
    kind = data.get("kind")
    if kind not in ("NHAP", "XUAT"):
        raise rule("kind_invalid", "Loại phiếu chưa đúng.", "Chọn phiếu nhập hoặc phiếu xuất.", 422, {"kind": "Chọn loại phiếu."})
    nid = _clean_code(db, project, tree, leaves, data.get("project_code_id"))
    if not _may_code(access, tree, project, nid):
        raise rule("forbidden", f"Bạn không được giao mã {tree.code(nid)}.", "", 403)
    doc_no = (data.get("doc_no") or "").strip() or None
    if kind == "XUAT" and not doc_no:
        raise rule("doc_no_required", "Phiếu xuất cần số phiếu.", "Nhập số phiếu.", 422, {"doc_no": "Nhập số phiếu."})
    qty = money.parse_milli(data.get("qty"), "qty")
    if qty <= 0:
        raise rule("qty_invalid", "Số lượng phải lớn hơn 0.", "", 422, {"qty": "Nhập số lượng lớn hơn 0."})
    return {"date": _parse_date(data.get("date")), "kind": kind, "project_code_id": nid, "qty_milli": qty,
            "unit_price": money.parse_vnd(data.get("unit_price"), "unit_price"), "doc_no": doc_no, "note": ((data.get("note") or "").strip()[:500] or None)}


def stock_warnings(db: Session, project_id: int, m: StockMove) -> list[str]:
    out = []
    moves = list(db.scalars(select(StockMove).where(StockMove.project_id == project_id, StockMove.project_code_id == m.project_code_id, StockMove.deleted_at.is_(None))))
    if m.kind == "XUAT":
        stock = sum(x.qty_milli if x.kind == "NHAP" else -x.qty_milli for x in moves if x.date <= m.date)
        if stock < 0:
            out.append(f"Xuất vượt tồn: tồn tính đến ngày {m.date.strftime('%d/%m/%Y')} là {money.milli_to_str(stock)} (âm). Kiểm tra phiếu nhập còn thiếu.")
        prev = [x for x in moves if x.kind == "NHAP" and x.date <= m.date]
        if prev:
            last = max(prev, key=lambda x: (x.date, x.id))
            if last.unit_price and abs(m.unit_price - last.unit_price) * 100 > PRICE_WARN_PERCENT * last.unit_price:
                out.append(f"Đơn giá xuất {m.unit_price} đ lệch hơn {PRICE_WARN_PERCENT}% so với đơn giá nhập gần nhất ({last.unit_price} đ).")
    return out


def add_move(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> tuple[StockMove, list[str]]:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền nhập kho.")
    tree, leaves = _ctx(db, project)
    f = _stock_fields(db, project, access, tree, leaves, data)
    _ensure_open(db, project, f["date"])
    m = StockMove(project_id=project.id, created_by=actor.id, updated_by=actor.id, **f)
    db.add(m)
    db.flush()
    if m.kind == "XUAT":
        _stock_line(db, project, m, actor, tree)
    _audit(db, actor, "stock.create", m, project, "stock_move", None, {"kind": m.kind, "qty_milli": m.qty_milli, "unit_price": m.unit_price}, f"Phiếu {m.kind.lower()} kho mã {tree.code(m.project_code_id)}", ip)
    warnings = stock_warnings(db, project.id, m)
    db.commit()
    return m, warnings


def get_move(db: Session, project_id: int, move_id: int) -> StockMove:
    m = db.get(StockMove, move_id)
    if m is None or m.project_id != project_id or m.deleted_at is not None:
        raise not_found()
    return m


def update_move(db: Session, actor: User, access: Access, project: Project, move_id: int, data: dict, version: int | None, ip: str | None = None) -> tuple[StockMove, list[str]]:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền sửa phiếu kho.")
    m = get_move(db, project.id, move_id)
    _ensure_open(db, project, m.date)
    check_version(m, version)
    tree, leaves = _ctx(db, project)
    f = _stock_fields(db, project, access, tree, leaves, {**data, "kind": m.kind})
    _ensure_open(db, project, f["date"])
    before = {"qty_milli": m.qty_milli, "unit_price": m.unit_price}
    for k, v in f.items():
        setattr(m, k, v)
    m.updated_by = actor.id
    m.version += 1
    if m.kind == "XUAT":
        _stock_line(db, project, m, actor, tree)
    _audit(db, actor, "stock.update", m, project, "stock_move", before, {"qty_milli": m.qty_milli, "unit_price": m.unit_price}, "Sửa phiếu kho", ip)
    warnings = stock_warnings(db, project.id, m)
    db.commit()
    return m, warnings


def remove_move(db: Session, actor: User, access: Access, project: Project, move_id: int, reason: str | None, ip: str | None = None) -> None:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền xoá phiếu kho.")
    m = get_move(db, project.id, move_id)
    _ensure_open(db, project, m.date)
    now = clock.now()
    m.deleted_at, m.deleted_by, m.delete_reason = now, actor.id, (reason or "").strip() or None
    if m.cost_line_id:
        l = db.get(CostLine, m.cost_line_id)
        if l is not None:
            l.deleted_at, l.deleted_by, l.delete_reason = now, actor.id, "Xoá phiếu xuất kho"
    _audit(db, actor, "stock.remove", m, project, "stock_move", {"kind": m.kind}, None, "Xoá phiếu kho (xoá mềm)", ip)
    db.commit()


def stock_report(db: Session, project: Project, access: Access, date_from: date | None = None, date_to: date | None = None) -> dict:
    """Báo cáo kho theo ngày và vật tư: nhập, xuất, tồn luỹ kế (số lượng)."""
    if not can_read(access, project):
        raise rule("forbidden", "Bạn chưa có quyền xem kho.", "", 403)
    tree = load_tree(db, project.id)
    vis = _visible(access, tree, project)
    moves = [m for m in db.scalars(select(StockMove).where(StockMove.project_id == project.id, StockMove.deleted_at.is_(None)).order_by(StockMove.date, StockMove.id))
             if vis is None or m.project_code_id in vis]
    cum: dict[int, int] = defaultdict(int)
    days: dict[tuple[date, int], dict] = {}
    for m in moves:
        cum[m.project_code_id] += m.qty_milli if m.kind == "NHAP" else -m.qty_milli
        row = days.setdefault((m.date, m.project_code_id), {"date": m.date.isoformat(), "project_code_id": m.project_code_id, "code": tree.code(m.project_code_id),
                                                           "name": tree.name(m.project_code_id), "in_milli": 0, "out_milli": 0, "stock_milli": 0})
        row["in_milli" if m.kind == "NHAP" else "out_milli"] += m.qty_milli
        row["stock_milli"] = cum[m.project_code_id]
    rows = [r for (d, _), r in sorted(days.items(), key=lambda kv: (kv[0][0], tree.code(kv[0][1]))) if (not date_from or d >= date_from) and (not date_to or d <= date_to)]
    return {"rows": rows, "stock": [{"project_code_id": n, "code": tree.code(n), "name": tree.name(n), "stock_milli": q} for n, q in sorted(cum.items(), key=lambda kv: tree.code(kv[0]))],
            "moves": [{"id": m.id, "date": m.date.isoformat(), "kind": m.kind, "code": tree.code(m.project_code_id), "project_code_id": m.project_code_id, "qty_milli": m.qty_milli,
                       "unit_price": m.unit_price, "doc_no": m.doc_no, "note": m.note, "version": m.version} for m in moves]}


# ---------------------------------------------------------------- sản lượng

def add_output(db: Session, actor: User, access: Access, project: Project, data: dict, ip: str | None = None) -> OutputLine:
    _running(project)
    _need(access, "b3.enter", project, "Bạn chưa có quyền nhập sản lượng.")
    tree, leaves = _ctx(db, project)
    nid = _clean_code(db, project, tree, leaves, data.get("project_code_id"))
    if tree.by_id[nid].level < 3:
        raise rule("code_not_leaf", f"Sản lượng ghi từ mã cấp 3 trở xuống; mã {tree.code(nid)} chưa đủ chi tiết.", "Chọn mã chi tiết hơn.", 422, {"project_code_id": "Chọn mã cấp 3 trở xuống."})
    if not _may_code(access, tree, project, nid):
        raise rule("forbidden", f"Bạn không được giao mã {tree.code(nid)}.", "", 403)
    o = OutputLine(project_id=project.id, date=_parse_date(data.get("date")), project_code_id=nid, party=((data.get("party") or "").strip() or None),
                   qty_milli=money.parse_milli(data.get("qty"), "qty"), unit=data.get("unit"), note=((data.get("note") or "").strip()[:500] or None),
                   created_by=actor.id, updated_by=actor.id)
    db.add(o)
    db.flush()
    _audit(db, actor, "output.create", o, project, "output_line", None, {"code": tree.code(nid), "qty_milli": o.qty_milli}, f"Sản lượng mã {tree.code(nid)}", ip)
    db.commit()
    return o


def outputs(db: Session, project: Project, access: Access) -> dict:
    if not can_read(access, project):
        raise rule("forbidden", "Bạn chưa có quyền xem sản lượng.", "", 403)
    tree = load_tree(db, project.id)
    vis = _visible(access, tree, project)
    rows = [o for o in db.scalars(select(OutputLine).where(OutputLine.project_id == project.id, OutputLine.deleted_at.is_(None)).order_by(OutputLine.date, OutputLine.id))
            if vis is None or o.project_code_id in vis]
    by_key: dict[tuple, int] = defaultdict(int)
    for o in rows:
        by_key[(tree.code(o.project_code_id), o.party or "")] += o.qty_milli
    return {"lines": [{"id": o.id, "date": o.date.isoformat(), "code": tree.code(o.project_code_id), "party": o.party, "qty_milli": o.qty_milli, "unit": o.unit, "note": o.note} for o in rows],
            "totals": [{"code": c, "party": p, "qty_milli": q} for (c, p), q in sorted(by_key.items())]}


def remove_output(db: Session, actor: User, access: Access, project: Project, output_id: int, ip: str | None = None) -> None:
    _need(access, "b3.enter", project, "Bạn chưa có quyền xoá sản lượng.")
    o = db.get(OutputLine, output_id)
    if o is None or o.project_id != project.id or o.deleted_at is not None:
        raise not_found()
    o.deleted_at, o.deleted_by = clock.now(), actor.id
    _audit(db, actor, "output.remove", o, project, "output_line", {"qty_milli": o.qty_milli}, None, "Xoá dòng sản lượng (xoá mềm)", ip)
    db.commit()


# ---------------------------------------------------------------- đối chiếu và số cộng dồn

def reconciliation(db: Session, project: Project, access: Access) -> dict:
    """Theo code cấp 1 × kỳ: tổng từng nguồn, tổng được tính, chênh lệch giữa nguồn chính và các nguồn đối chiếu (spec 006 mục 4)."""
    if not can_read(access, project):
        raise rule("forbidden", "Bạn chưa có quyền xem bảng đối chiếu.", "", 403)
    tree = load_tree(db, project.id)
    rules, vis = source_rules(db, project, tree), _visible(access, tree, project)
    cells: dict[tuple[int, int], dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for l in lines_of(db, project.id):
        if vis is not None and l.project_code_id not in vis:
            continue
        k = periods.period_of(project, l.date) or 0
        cells[(tree.root_of(l.project_code_id).id, k)][l.source] += l.amount
    rows = []
    for (rid, k), per in sorted(cells.items(), key=lambda kv: (tree.code(kv[0][0]), kv[0][1])):
        sources = rules.get(rid, set())
        counted = sum(v for s, v in per.items() if s in sources or s == "DIEU_CHINH")
        main = next((s for s in RULE_SOURCES if s in sources and s != "NHAP_TAY"), "NHAP_TAY")
        reference = sum(v for s, v in per.items() if s not in sources and s != "DIEU_CHINH")
        rows.append({"root_code": tree.code(rid), "root_name": tree.name(rid), "period": k, "by_source": dict(per), "counted": counted,
                     "main_source": main, "main_total": per.get(main, 0), "reference_total": reference, "diff": per.get(main, 0) - reference,
                     "counted_sources": sorted(sources)})
    return {"rows": rows, "rules": [{"root_id": rid, "code": tree.code(rid), "name": tree.name(rid), "sources": sorted(s)} for rid, s in rules.items()]}


def counted_sums(db: Session, project: Project) -> dict[tuple[int, int], list[int]]:
    """{(nút lá hoặc con, kỳ): [số được tính, trong đó chưa kiểm tra]} cho B4."""
    tree = load_tree(db, project.id)
    rules = source_rules(db, project, tree)
    out: dict[tuple[int, int], list[int]] = defaultdict(lambda: [0, 0])
    for l in lines_of(db, project.id):
        if not is_counted(l, rules, tree):
            continue
        k = periods.period_of(project, l.date)
        if k is None:
            continue
        cell = out[(l.project_code_id, k)]
        cell[0] += l.amount
        if l.check_status != "DA_KIEM":
            cell[1] += l.amount
    return out


# ---------------------------------------------------------------- kỳ và chốt kỳ

def precheck(db: Session, project: Project, k: int) -> dict:
    tree = load_tree(db, project.id)
    rules = source_rules(db, project, tree)
    leaves = b2svc.leaf_budgets(db, project)
    in_period = [l for l in lines_of(db, project.id) if periods.period_of(project, l.date) == k]
    unchecked = [l for l in in_period if l.check_status == "MOI"]
    review = [l for l in in_period if l.check_status == "CAN_XEM_LAI"]
    budget_by_root: dict[int, int] = defaultdict(int)
    for nid, b in leaves.items():
        budget_by_root[tree.root_of(nid).id] += b
    missing = []
    for rid, sources in rules.items():
        main = next((s for s in RULE_SOURCES if s in sources and s != "NHAP_TAY"), None)
        if main and budget_by_root.get(rid, 0) > 0 and not any(l.source == main and tree.root_of(l.project_code_id).id == rid for l in in_period):
            missing.append({"code": tree.code(rid), "name": tree.name(rid), "source": SOURCE_NAMES[main]})
    warnings = bool(unchecked or review or missing)
    return {"period": k, "lines": len(in_period), "unchecked_count": len(unchecked), "unchecked_amount": sum(l.amount for l in unchecked),
            "review_count": len(review), "review_amount": sum(l.amount for l in review), "missing_main_source": missing, "has_warnings": warnings}


def periods_overview(db: Session, project: Project, access: Access) -> dict:
    if not can_read(access, project):
        raise rule("forbidden", "Bạn chưa có quyền xem kỳ.", "", 403)
    if project.period1_start is None:
        return {"periods": [], "can_close": False, "message": "Dự án chưa có ngày bắt đầu kỳ 1."}
    today = clock.today()
    cur = periods.period_of(project, today) or 0
    closed = periods.closed_numbers(db, project.id)
    rows = []
    for k in range(1, cur + 1):
        start, end = weeks.period_bounds(project.period1_start, k)
        ended = today > end
        rows.append({"number": k, "start": start.isoformat(), "end": end.isoformat(), "status": "DA_CHOT" if k in closed else "MO", "ended": ended,
                     "closable": ended and k not in closed and (k == 1 or (k - 1) in closed)})
    return {"periods": rows, "can_close": can(access, "period.close", project.id), "current": cur}


def close_period(db: Session, actor: User, access: Access, project: Project, k: int, acknowledged: bool, ip: str | None = None) -> Period:
    _running(project)
    _need(access, "period.close", project, "Chỉ QS chốt kỳ.")
    if project.period1_start is None:
        raise rule("period1_missing", "Dự án chưa có ngày bắt đầu kỳ 1.", "Nhập ngày này ở Thông tin dự án.")
    closed = periods.closed_numbers(db, project.id)
    if k in closed:
        raise rule("period_closed", f"Kỳ {k} đã chốt.", "", 409)
    _, end = weeks.period_bounds(project.period1_start, k)
    if k < 1 or clock.today() <= end:
        raise rule("period_not_ended", f"Kỳ {k} chưa kết thúc (hết ngày {end.strftime('%d/%m/%Y')}) nên chưa chốt được.", "Chờ qua ngày cuối kỳ rồi chốt.", 409)
    if k > 1 and (k - 1) not in closed:
        raise rule("period_order", f"Phải chốt kỳ {k - 1} trước kỳ {k}.", "Chốt lần lượt từng kỳ.", 409)
    check = precheck(db, project, k)
    if check["has_warnings"] and not acknowledged:
        raise rule("ack_required", "Kỳ còn cảnh báo (dòng chưa kiểm tra, cần xem lại hoặc thiếu dữ liệu nguồn chính).", "Xem bảng kiểm rồi tick \"Tôi đã xem các cảnh báo\" để chốt.", 422,
                   {"acknowledged": "Cần xác nhận đã xem cảnh báo."}, {"precheck": check})
    p = periods.get_or_create(db, project.id, k, actor.id)
    p.status, p.closed_by, p.closed_at, p.updated_by = "DA_CHOT", actor.id, clock.now(), actor.id
    try:
        db.flush()
        for hook in CLOSE_HOOKS:
            hook(db, actor, project, k)
        _audit(db, actor, "period.close", p, project, "period", {"status": "MO"}, {"status": "DA_CHOT", "number": k, "unchecked": check["unchecked_count"]}, f"Chốt kỳ {k}", ip)
        db.commit()
    except Exception as e:
        db.rollback()
        if hasattr(e, "status") and hasattr(e, "code"):
            raise
        raise rule("close_failed", f"Không sinh được báo cáo kỳ {k} nên kỳ chưa được chốt.", "Thử lại; nếu vẫn lỗi, báo quản trị viên.", 500) from e
    return p


# ---------------------------------------------------------------- thùng rác

def _register_trash() -> None:
    from . import trash

    def guard(db: Session, l: CostLine) -> None:
        from .common import project_or_404
        if l.source not in EDITABLE_SOURCES:
            raise rule("line_locked", "Dòng sinh tự động không khôi phục riêng được.", "Khôi phục phiếu kho tương ứng.", 409)
        _ensure_open(db, project_or_404(db, l.project_id), l.date)

    trash.register(trash.TrashType(name="cost_line", label="Dòng chi phí thực tế", model=CostLine,
                                   describe=lambda o: f"{o.date.strftime('%d/%m/%Y')} · {o.amount:,} đ".replace(",", "."), project_column=CostLine.project_id,
                                   restore_action="b3.enter", restore_guard=guard))


_register_trash()
