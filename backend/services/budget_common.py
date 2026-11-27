"""Cây mã của dự án nạp một lần để tính toán B1 đến B4 (phòng hiệu lực, lá, phạm vi, cộng dồn)."""
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from ..models import ProjectCostCode
from ..permissions import Access, get_scope
from . import code_tree as ct


@dataclass
class Tree:
    by_id: dict[int, ct.Node]
    kids: dict[int | None, list[ct.Node]]
    eff: dict[int, frozenset[int]]            # phòng hiệu lực của từng nút
    rows: dict[int, ProjectCostCode] = field(default_factory=dict)

    def code(self, nid: int) -> str:
        return self.by_id[nid].code

    def name(self, nid: int) -> str:
        return self.by_id[nid].name

    def level1(self) -> list[ct.Node]:
        return [n for n in self.kids.get(None, []) if n.level == 1]

    def active(self, nid: int) -> bool:
        return ct.effective_active(self.by_id, nid)

    def root_of(self, nid: int) -> ct.Node:
        return ct.root_of(self.by_id, nid)

    def ancestors(self, nid: int) -> set[int]:
        return {a.id for a in ct.ancestors_of(self.by_id, nid)}

    def descendants(self, nid: int) -> set[int]:
        return ct.subtree_ids(self.by_id, nid) - {nid}

    def visible_ids(self, access: Access, project_id: int) -> set[int] | None:
        """Nút người này được thấy (không tính nút chỉ làm đường dẫn). `None` = thấy tất cả."""
        scope = get_scope(access, project_id)
        if scope.all_codes:
            return None
        return {n.id for n, ctx in ct.filter_by_scope(self.by_id, self.eff, scope) if not ctx}

    def rollup(self, leaf_values: dict[int, int]) -> dict[int, int]:
        return ct.rollup(self.by_id.values(), leaf_values)


def load_tree(db: Session, project_id: int) -> Tree:
    rows = ct.load_rows(db, ProjectCostCode, project_id)
    flat = ct.index(ct.to_node(r) for r in rows)
    kids = ct.children_map(flat)
    # Xếp theo thứ tự cây (cha rồi tới các con, anh em theo sort_order): màn hình và file xuất đi theo thứ tự này.
    by_id: dict[int, ct.Node] = {}
    stack = list(reversed(kids.get(None, [])))
    while stack:
        n = stack.pop()
        by_id[n.id] = n
        stack.extend(reversed(kids.get(n.id, [])))
    own = ct.own_departments(db, ProjectCostCode, by_id)
    return Tree(by_id=by_id, kids=kids, eff=ct.effective_departments(by_id, own),
                rows={r.id: r for r in rows})
