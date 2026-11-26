"""Hiển thị cây mã (danh mục chuẩn và cây của dự án) và đăng ký thùng rác cho nút mã (spec 002 mục 3, 4).

Hàm ghi nằm ở `code_tree.py`; file này lo phần **đọc**: dựng cây trả về cho giao diện, đã lọc theo phạm vi của người xem
(R14: lọc ở máy chủ, giao diện không bao giờ nhận nút ngoài phạm vi), và danh sách nút "chọn được" cho các ô chọn mã.
"""
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import CodeMapping, CostCodeTemplate, ProjectCostCode
from ..permissions import Access, Scope, get_scope
from . import code_tree as ct
from . import code_usage, trash


def _full_scope() -> Scope:
    return Scope(roles=frozenset(), department_ids=frozenset(), all_codes=True)


def tree_out(db: Session, model: type, project_id: int | None = None, access: Access | None = None, *,
             include_inactive: bool = True) -> list[dict]:
    """Cây dạng danh sách phẳng, đã sắp theo thứ tự hiển thị (cha trước con).

    - Dự án: lọc theo `get_scope(access, project_id)`; nút chỉ làm đường dẫn có `context_only=true` và chỉ lộ mã, tên, cấp.
    - Danh mục chuẩn: người gọi đã có quyền `catalog.edit`, thấy hết.
    - `include_inactive=False`: bỏ nút không "đang dùng thật" (ngừng dùng cả nhánh).
    """
    rows = ct.load_rows(db, model, project_id)
    by_row = {r.id: r for r in rows}
    by_id = ct.index(ct.to_node(r) for r in rows)
    own = ct.own_departments(db, model, by_id)
    eff = ct.effective_departments(by_id, own)
    if model is ProjectCostCode and access is not None:
        visible = {n.id: ctx for n, ctx in ct.filter_by_scope(by_id, eff, get_scope(access, project_id))}
    else:
        visible = {nid: False for nid in by_id}
    kids = ct.children_map(by_id)

    out: list[dict] = []

    def walk(parent_id: int | None) -> None:
        for node in kids.get(parent_id, []):
            if node.id in visible:
                active = ct.effective_active(by_id, node.id)
                if include_inactive or active:
                    out.append(_node_out(by_row[node.id], model, active, visible[node.id], own, eff, bool(kids.get(node.id))))
            walk(node.id)   # nút bị ẩn vẫn duyệt xuống: nút con của nó có thể thuộc phạm vi (đã được tính ở `visible`)

    walk(None)
    return out


def _node_out(row: Any, model: type, effective_active: bool, context_only: bool, own: dict, eff: dict, has_children: bool) -> dict:
    base = {"id": row.id, "code": row.code, "name": row.name, "level": row.level, "parent_id": row.parent_id,
            "context_only": context_only}
    if context_only:
        return base
    base.update({
        "unit": row.unit, "is_active": row.is_active, "effective_active": effective_active,
        "sort_order": row.sort_order, "version": row.version, "has_children": has_children,
        "department_ids": sorted(own.get(row.id, ())), "effective_department_ids": sorted(eff.get(row.id, ())),
    })
    if model is ProjectCostCode:
        base["is_custom"] = row.is_custom
    return base


def pickable(db: Session, project_id: int, access: Access) -> list[dict]:
    """Nút dùng được cho dữ liệu mới: đang dùng thật và nằm trong phạm vi (TC6). Bỏ nút chỉ làm đường dẫn."""
    return [{"id": n["id"], "code": n["code"], "name": n["name"], "level": n["level"], "parent_id": n["parent_id"],
             "unit": n.get("unit"), "is_leaf": not n["has_children"]}
            for n in tree_out(db, ProjectCostCode, project_id, access, include_inactive=False) if not n["context_only"]]


def node_detail(db: Session, project_id: int, node_id: int, access: Access) -> dict:
    """Chi tiết một nút của dự án (nơi đang dùng, ánh xạ trỏ tới nó). Nút ngoài phạm vi trả 404."""
    nodes = {n["id"]: n for n in tree_out(db, ProjectCostCode, project_id, access)}
    node = nodes.get(node_id)
    if node is None or node["context_only"]:
        raise AppError.from_key("not_found", status=404)
    row = ct.get_row(db, ProjectCostCode, node_id, project_id)
    mappings = db.scalars(select(CodeMapping).where(CodeMapping.project_code_id == node_id, CodeMapping.deleted_at.is_(None))
                          .order_by(CodeMapping.source, CodeMapping.source_code))
    return {**node, "usage": [{"name": n, "count": c} for n, c in code_usage.usage_of(db, row)],
            "locked": code_usage.is_used(db, row),
            "mappings": [{"id": m.id, "source": m.source, "source_code": m.source_code} for m in mappings]}


# ---------- thùng rác ----------

def _template_blockers(db: Session, node: CostCodeTemplate) -> list[tuple[str, int]]:
    n = db.scalar(select(func.count()).select_from(CostCodeTemplate)
                  .where(CostCodeTemplate.parent_id == node.id, CostCodeTemplate.deleted_at.is_(None))) or 0
    return [("nút con", n)] if n else []


def _restore_guard(model: type):
    def guard(db: Session, node: Any) -> None:
        if node.parent_id is not None:
            parent = db.get(model, node.parent_id)
            if parent is None or parent.deleted_at is not None:
                raise AppError.from_key("restore_blocked", status=409)
    return guard


def register_trash_types() -> None:
    trash.register(trash.TrashType(
        name="catalog_code", label="Mã chuẩn", model=CostCodeTemplate,
        describe=lambda o: f"{o.code} – {o.name}", project_column=None, restore_action="catalog.edit",
        usage_counters=_template_blockers, restore_guard=_restore_guard(CostCodeTemplate)))
    trash.register(trash.TrashType(
        name="project_code", label="Mã chi phí", model=ProjectCostCode,
        describe=lambda o: f"{o.code} – {o.name}", project_column=ProjectCostCode.project_id, restore_action="codes.edit",
        usage_counters=code_usage.blockers_of, restore_guard=_restore_guard(ProjectCostCode)))


register_trash_types()
