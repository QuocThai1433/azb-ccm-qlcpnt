"""B1: nhập Rev từ Excel và việc chờ tôi của Rev (spec 004)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import money
from ..errors import AppError
from ..models import CodeMapping, Project, Rev, RevLine, User
from ..permissions import Access, can
from . import audit, b1 as svc, inbox
from .budget_common import Tree, load_tree
from .excel_import import Parsed, RowError
from .imports_common import ImportSpec

REV_COLUMNS = [("code", "Mã chi phí", True), ("amount", "Số tiền", True), ("note", "Ghi chú", False)]


def _resolve(db: Session, tree: Tree, project_id: int, code: str):
    from . import code_tree as ct
    key = ct.code_key(code)
    for n in tree.by_id.values():
        if ct.code_key(n.code) == key:
            return n
    m = db.scalar(select(CodeMapping).where(CodeMapping.project_id == project_id, CodeMapping.source == "KHAC",
                                            CodeMapping.source_code_key == key, CodeMapping.deleted_at.is_(None)))
    return tree.by_id.get(m.project_code_id) if m else None


def rev_spec(project_id: int, rev_id: int) -> ImportSpec:
    def validate(db: Session, parsed: Parsed):
        errors = list(parsed.errors)
        tree = load_tree(db, project_id)
        chosen: dict[int, int] = {}
        items = []
        for number, raw in parsed.rows:
            node = _resolve(db, tree, project_id, raw["code"].strip())
            if node is None:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{raw['code'].strip()}' chưa có trong cây mã và chưa được ánh xạ. Thêm mã hoặc thêm vào ánh xạ (nguồn Khác)."))
                continue
            if not tree.active(node.id):
                errors.append(RowError(number, "Mã chi phí", f"Mã '{node.code}' đã ngừng dùng."))
                continue
            try:
                amount = money.parse_vnd(raw["amount"], "amount")
            except AppError as e:
                errors.append(RowError(number, "Số tiền", next(iter(e.fields.values()), e.message)))
                continue
            if node.id in chosen:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{node.code}' bị trùng với dòng {chosen[node.id]}."))
                continue
            chosen[node.id] = number
            items.append({"row": number, "node": node.id, "code": node.code, "amount": amount, "note": raw["note"].strip() or None})
        ids = set(chosen)
        for it in items:
            others = ids - {it["node"]}
            if others & (tree.ancestors(it["node"]) | tree.descendants(it["node"])):
                errors.append(RowError(it["row"], "Mã chi phí", f"Mã '{it['code']}' cùng nhánh với mã khác trong tệp. Mỗi nhánh chỉ nhập số ở nút lá."))
        return items, errors, []

    def write(db: Session, actor: User, items: list[dict], ip: str | None) -> int:
        rev = db.get(Rev, rev_id)
        project = db.get(Project, project_id)
        tree = load_tree(db, project_id)
        by_node = {l.project_code_id: l for l in svc.lines_of(db, rev_id)}
        from .. import clock
        for it in items:
            anc, desc = tree.ancestors(it["node"]), tree.descendants(it["node"])
            for a in anc:
                if a in by_node and by_node[a].amount == 0:
                    by_node[a].deleted_at, by_node[a].deleted_by = clock.now(), actor.id
                    del by_node[a]
            if any(d in by_node for d in desc) or any(a in by_node for a in anc):
                raise AppError.from_key("conflict", status=409)
            l = by_node.get(it["node"])
            if l:
                l.amount, l.note, l.updated_by = it["amount"], it["note"], actor.id
            else:
                l = RevLine(rev_id=rev_id, project_code_id=it["node"], amount=it["amount"], note=it["note"], created_by=actor.id, updated_by=actor.id)
                db.add(l)
                by_node[it["node"]] = l
        db.flush()
        audit.record(db, action="rev.import_lines", user_id=actor.id, email=actor.email, object_type="rev", object_id=rev_id, project_id=project_id,
                     after={"rows": len(items), "via": "excel"}, summary=f"Nhập Excel vào Rev{rev.number:02d}: {len(items)} dòng", ip=ip)
        _ = project
        return len(items)

    return ImportSpec(kind="rev", columns=REV_COLUMNS, validate=validate, write=write, label="dòng Rev",
                      guide=["Mỗi dòng là một mã chi phí và số tiền ngân sách (VND, nguyên đồng). Mã có thể ở bất kỳ cấp nào nhưng mỗi nhánh chỉ nhập số ở nút lá.",
                             "Mã đã có dòng trong Rev thì được cập nhật số mới. Rev phải đang ở Nháp."])


def _items_provider(db: Session, access: Access, user: User) -> list[inbox.InboxItem]:
    """Việc chờ tôi của B1: Rev trả về Nháp (QS), phòng cần xác nhận (TP), chờ PM/SM, chờ Tổng GĐ."""
    out = []
    for pid in access.project_roles:
        rev = svc.open_rev(db, pid)
        if rev is None:
            continue
        p = db.get(Project, pid)
        label = f"Rev{rev.number:02d} dự án {p.code}"
        link = f"/du-an/b1?project={pid}"
        if rev.status == "NHAP" and rev.cycle > 1 and can(access, "b1.draft", pid):
            out.append(inbox.InboxItem("rev_returned", f"{label} bị trả về, cần sửa", rev.updated_at, link, project_id=pid))
        if rev.status == "LAY_Y_KIEN" and can(access, "b1.confirm", pid):
            tree = load_tree(db, pid)
            need = svc.required_departments(tree, svc.lines_of(db, rev.id))
            done = svc.confirmed_departments(db, rev)
            for d in need - done:
                if d in access.department_ids:
                    out.append(inbox.InboxItem("rev_confirm", f"Xác nhận phần của phòng mình trong {label}", rev.updated_at, link,
                                               project_id=pid, code_department_ids=frozenset({d})))
        if rev.status == "CHO_PM" and can(access, "b1.approve_pm", pid):
            out.append(inbox.InboxItem("rev_approve_pm", f"Duyệt {label}", rev.updated_at, link, project_id=pid))
        if rev.status == "CHO_TGD" and can(access, "b1.approve_final", pid):
            out.append(inbox.InboxItem("rev_approve_final", f"Duyệt cuối {label}", rev.updated_at, link, project_id=pid))
    return out


inbox.register_provider("b1", _items_provider)
