"""Nhập BOQ và dự toán dự thầu từ Excel (spec 003 mục 6). Cột là **cột tạm** (chưa có file mẫu, Q4)."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import money
from ..errors import AppError
from ..models import BoqLine, ProjectCostCode, User
from . import audit, code_mappings, code_tree as ct
from . import b0 as b0svc
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

BOQ_COLUMNS = [("seq", "STT", True), ("item", "Hạng mục", True), ("unit", "Đơn vị", False), ("qty", "Khối lượng", False),
               ("price", "Đơn giá", False), ("amount", "Thành tiền", False)]
BID_COLUMNS = [("code", "Mã chi phí", True), ("amount", "Số tiền", True), ("note", "Ghi chú", False)]
SEQ_RE = re.compile(r"\d+(\.\d+){0,2}")


def _money_err(call, row: int, column: str, errors: list[RowError]):
    try:
        return call()
    except AppError as e:
        errors.append(RowError(row, column, next(iter(e.fields.values()), e.message)))
        return None


def validate_boq(project_id: int):
    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        warnings: list[str] = []
        existing = {r.seq for r in b0svc.boq_rows(db, project_id)}
        seen: dict[str, int] = {}
        items: list[dict] = []
        full_seen: dict[tuple, int] = {}
        for number, raw in parsed.rows:
            seq, item = raw["seq"].strip(), raw["item"].strip()
            ok = True
            if not SEQ_RE.fullmatch(seq):
                errors.append(RowError(number, "STT", "STT phải là số hoặc số có dấu chấm, tối đa 3 cấp (ví dụ 1, 1.2, 1.2.3)."))
                continue
            if seq in seen:
                errors.append(RowError(number, "STT", f"STT '{seq}' bị trùng với dòng {seen[seq]} trong tệp."))
                ok = False
            seen.setdefault(seq, number)
            if seq in existing:
                errors.append(RowError(number, "STT", f"STT '{seq}' đã có trong BOQ của dự án."))
                ok = False
            if not item:
                errors.append(RowError(number, "Hạng mục", "Hạng mục không được để trống."))
                ok = False
            unit = raw["unit"].strip()
            if unit:
                match = [u for u in b0svc.BOQ_UNITS if u.casefold() == unit.casefold()]
                if not match:
                    errors.append(RowError(number, "Đơn vị", f"Đơn vị '{unit}' chưa có trong danh sách."))
                    ok = False
                else:
                    unit = match[0]
            is_group = not raw["qty"].strip() and not raw["price"].strip()
            qty = price = amount = 0
            if not is_group:
                if not raw["qty"].strip() or not raw["price"].strip():
                    errors.append(RowError(number, "Khối lượng" if not raw["qty"].strip() else "Đơn giá", "Dòng chi tiết cần có cả khối lượng và đơn giá."))
                    ok = False
                else:
                    q = _money_err(lambda: money.parse_milli(raw["qty"], "qty"), number, "Khối lượng", errors)
                    p = _money_err(lambda: money.parse_vnd(raw["price"], "price"), number, "Đơn giá", errors)
                    if q is None or p is None:
                        ok = False
                    else:
                        qty, price = q, p
                        amount = money.amount_of(q, p)
                        if raw["amount"].strip():
                            given = _money_err(lambda: money.parse_vnd(raw["amount"], "amount"), number, "Thành tiền", errors)
                            if given is not None and abs(given - amount) > 1:
                                errors.append(RowError(number, "Thành tiền", f"Thành tiền {given} lệch quá 1 đồng so với khối lượng × đơn giá = {amount}."))
                                ok = False
            level = seq.count(".") + 1
            if is_group and level == 3:
                errors.append(RowError(number, "Khối lượng", "Dòng cấp 3 là dòng chi tiết, cần khối lượng và đơn giá."))
                ok = False
            key = (seq, item, unit, qty, price)
            if key in full_seen and ok:
                warnings.append(f"Dòng {number} trùng hoàn toàn với dòng {full_seen[key]}.")
            full_seen[key] = number
            items.append({"row": number, "seq": seq, "item": item, "unit": unit or None, "qty": qty, "price": price,
                          "amount": amount, "is_group": is_group, "level": level, "ok": ok})
        by_seq = {i["seq"]: i for i in items}
        for i in items:
            if i["level"] > 1:
                parent = ".".join(i["seq"].split(".")[:-1])
                if parent not in by_seq and parent not in {r.seq for r in b0svc.boq_rows(db, project_id) if r.is_group}:
                    errors.append(RowError(i["row"], "STT", f"Nhóm cha '{parent}' không có trong tệp hay trong BOQ hiện tại."))
                elif parent in by_seq and not by_seq[parent]["is_group"]:
                    errors.append(RowError(i["row"], "STT", f"Dòng '{parent}' là dòng chi tiết nên không làm nhóm cha được."))
        return items, errors, warnings
    return validate


def write_boq(project_id: int):
    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        order = max([r.sort_order for r in b0svc.boq_rows(db, project_id)] + [0])
        by_seq = {r.seq: r for r in b0svc.boq_rows(db, project_id)}
        for level in (1, 2, 3):
            for i in [x for x in items if x["level"] == level]:
                parent = by_seq.get(".".join(i["seq"].split(".")[:-1])) if level > 1 else None
                order += 1
                r = BoqLine(project_id=project_id, parent_id=parent.id if parent else None, level=level, seq=i["seq"], item=i["item"][:500],
                            is_group=i["is_group"], unit=i["unit"], qty_milli=i["qty"], unit_price=i["price"], amount=i["amount"],
                            sort_order=order, created_by=actor.id, updated_by=actor.id)
                db.add(r)
                db.flush()
                by_seq[i["seq"]] = r
                audit.record(db, action="boq.create", user_id=actor.id, email=actor.email, object_type="boq_line", object_id=r.id,
                             project_id=project_id, after={"seq": r.seq, "item": r.item, "amount": r.amount, "via": "excel"},
                             summary=f"Nhập Excel: dòng BOQ {r.seq} {r.item}", ip=ip)
        return len(items)
    return write


def validate_bid(project_id: int):
    def validate(db: Session, parsed: Parsed):
        errors: list[RowError] = list(parsed.errors)
        rows = ct.load_rows(db, ProjectCostCode, project_id)
        by_id = ct.index(ct.to_node(r) for r in rows)
        by_key = {ct.code_key(n.code): n for n in by_id.values()}
        existing = {b.project_code_id for b in b0svc.bid_rows(db, project_id)}
        chosen: dict[int, int] = {}
        items: list[dict] = []
        for number, raw in parsed.rows:
            code = raw["code"].strip()
            node = by_key.get(ct.code_key(code))
            if node is None:
                try:
                    from . import code_mappings as cm  # noqa: F401  (ánh xạ nguồn KHAC)
                    from ..models import CodeMapping
                    m = db.scalar(select(CodeMapping).where(CodeMapping.project_id == project_id, CodeMapping.source == "KHAC",
                                                            CodeMapping.source_code_key == ct.code_key(code), CodeMapping.deleted_at.is_(None)))
                    node = by_id.get(m.project_code_id) if m else None
                except Exception:
                    node = None
            if node is None:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{code}' chưa có trong cây mã và chưa được ánh xạ. Thêm mã ở mục Mã chi phí hoặc thêm vào ánh xạ (nguồn Khác)."))
                continue
            if not ct.effective_active(by_id, node.id):
                errors.append(RowError(number, "Mã chi phí", f"Mã '{code}' đã ngừng dùng."))
                continue
            amount = _money_err(lambda: money.parse_vnd(raw["amount"], "amount"), number, "Số tiền", errors)
            if amount is None:
                continue
            if node.id in existing:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{code}' đã có dự toán. Sửa trực tiếp trên màn hình."))
                continue
            if node.id in chosen:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{code}' bị trùng với dòng {chosen[node.id]} trong tệp."))
                continue
            chosen[node.id] = number
            items.append({"row": number, "node": node.id, "code": node.code, "amount": amount, "note": raw["note"].strip() or None})
        # Chồng nhánh (cha và con cùng có số) trong tệp hoặc với dòng đã có
        for it in items:
            others = (set(chosen) | existing) - {it["node"]}
            anc = {a.id for a in ct.ancestors_of(by_id, it["node"])}
            desc = ct.subtree_ids(by_id, it["node"]) - {it["node"]}
            if others & (anc | desc):
                errors.append(RowError(it["row"], "Mã chi phí", f"Mã '{it['code']}' cùng nhánh với một mã khác đã có số. Mỗi nhánh chỉ nhập một cấp."))
        return items, errors, []
    return validate


def write_bid(project_id: int):
    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        from ..models import BidEstimate
        for it in items:
            b = BidEstimate(project_id=project_id, project_code_id=it["node"], amount=it["amount"], note=it["note"],
                            created_by=actor.id, updated_by=actor.id)
            db.add(b)
            db.flush()
            audit.record(db, action="bid.create", user_id=actor.id, email=actor.email, object_type="bid_estimate", object_id=b.id,
                         project_id=project_id, after={"code": it["code"], "amount": it["amount"], "via": "excel"},
                         summary=f"Nhập Excel: dự toán mã {it['code']}", ip=ip)
        return len(items)
    return write


def boq_spec(project_id: int) -> ImportSpec:
    return ImportSpec(kind="boq", columns=BOQ_COLUMNS, validate=validate_boq(project_id), write=write_boq(project_id), label="dòng BOQ",
                      guide=["Mỗi dòng là một nhóm hoặc một dòng chi tiết. STT dạng 1, 1.1, 1.1.1 (tối đa 3 cấp); nhóm cha có thể đứng sau dòng con.",
                             "Nhóm: chỉ có STT và Hạng mục (để trống khối lượng, đơn giá). Dòng chi tiết: có Khối lượng (tối đa 3 chữ số thập phân) và Đơn giá.",
                             "Thành tiền (tuỳ chọn) được kiểm với khối lượng × đơn giá, lệch quá 1 đồng thì báo lỗi.",
                             "Định dạng cột STT là Chữ để Excel không đổi 1.10 thành 1.1."])


def bid_spec(project_id: int) -> ImportSpec:
    return ImportSpec(kind="bid", columns=BID_COLUMNS, validate=validate_bid(project_id), write=write_bid(project_id), label="dòng dự toán",
                      guide=["Mỗi dòng là một mã chi phí và số tiền dự toán dự thầu (VND, nguyên đồng).",
                             "Mã phải có trong cây mã của dự án (hoặc ánh xạ nguồn Khác). Mỗi nhánh chỉ nhập số ở một cấp."])
