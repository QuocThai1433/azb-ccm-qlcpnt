"""Cây mã chi phí: mọi quy tắc kiểm tra ở MỘT chỗ (spec 002 mục 3, 4; plan 002 mục 4).

Danh mục chuẩn và cây mã của dự án là hai bảng cùng hình dạng, nên các hàm ở đây nhận `model` (lớp mô hình)
và dùng chung cho cả hai, cho nhập Excel và cho giao diện. Chia làm hai nửa:

1. **Hàm thuần** (không đụng CSDL): kiểm mã, cấp, đơn vị, chỗ đặt nút; phòng hiệu lực; lọc theo phạm vi;
   chuyển nút; cộng dồn tổng (`rollup`). Dễ test.
2. **Hàm ghi CSDL**: tạo, sửa, ngừng dùng nút, gắn phòng. Luôn ghi nhật ký trong cùng giao dịch với thay đổi.
"""
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock
from ..cost_codes import (CODE_MAX, LEVEL1_MAX, LEVEL1_MIN, LEVEL2_ROOT_MAX, LEVEL4_ROOT_MAX, MAX_LEVEL, UNITS)
from ..errors import AppError
from ..models import (CodeMapping, CostCodeTemplate, Department, ProjectCodeDepartment, ProjectCostCode,
                      TemplateCodeDepartment, User)
from ..permissions import Scope, can_access_code
from . import audit, code_usage

# =====================================================================================
# 1. HÀM THUẦN
# =====================================================================================


@dataclass(frozen=True)
class Node:
    """Ảnh chụp tối thiểu của một nút để tính toán mà không cần CSDL."""

    id: int
    code: str
    parent_id: int | None
    level: int
    is_active: bool = True
    name: str = ""
    unit: str | None = None
    sort_order: int = 0


def to_node(row: Any) -> Node:
    return Node(row.id, row.code, row.parent_id, row.level, row.is_active, row.name, row.unit, row.sort_order)


def code_key(code: str) -> str:
    """Khoá so khớp mã: không phân biệt hoa thường (D3)."""
    return code.strip().casefold()


def _field_error(key: str, field: str, status: int = 422, **fmt) -> AppError:
    err = AppError.from_key(key, status=status, **fmt)
    err.fields = {field: err.message}
    return err


def validate_code(raw: str | None, field: str = "code") -> str:
    """Mã sau khi bỏ dấu cách đầu cuối; không rỗng, ≤ 30 ký tự, không ký tự điều khiển."""
    code = (raw or "").strip()
    if not code or len(code) > CODE_MAX or any(ord(c) < 32 or ord(c) == 127 for c in code):
        raise _field_error("code_format", field, max=CODE_MAX)
    return code


def validate_name(raw: str | None, field: str = "name") -> str:
    name = (raw or "").strip()
    if not name or len(name) > 300:
        raise AppError.from_key("validation", status=422, fields={field: "Tên cần từ 1 đến 300 ký tự."})
    return name


def validate_unit(unit: str | None, level: int) -> str | None:
    """Đơn vị tính chỉ cho cấp 3–4 và phải nằm trong danh sách `UNITS` (không phân biệt hoa thường)."""
    value = (unit or "").strip()
    if not value:
        return None
    if level < 3:
        raise _field_error("unit_level", "unit")
    for allowed in UNITS:
        if allowed.casefold() == value.casefold():
            return allowed
    raise _field_error("unit_invalid", "unit", unit=value)


def _root_number(code: str) -> int | None:
    return int(code) if code.isdigit() else None


def check_level1_code(code: str, allow_out_of_range: bool) -> None:
    n = _root_number(code)
    if n is not None and LEVEL1_MIN <= n <= LEVEL1_MAX:
        return
    if allow_out_of_range:
        return
    raise _field_error("level1_range", "code")


def check_placement(root_code: str, level: int) -> None:
    """Cấp 2 chỉ dưới code 10–70; cấp 4 chỉ dưới code 10–60. Chỉ áp cho gốc là mã chuẩn 10–80.

    Gốc ngoài dải (do QT cho phép) không bị hạn chế vì spec chưa nói ý nghĩa của chúng.
    """
    n = _root_number(root_code)
    if n is None or not (LEVEL1_MIN <= n <= LEVEL1_MAX):
        return
    if level == 2 and n > LEVEL2_ROOT_MAX:
        raise _field_error("placement_l2", "parent_id")
    if level == 4 and n > LEVEL4_ROOT_MAX:
        raise _field_error("placement_l4", "parent_id")


def index(nodes: Iterable[Node]) -> dict[int, Node]:
    return {n.id: n for n in nodes}


def children_map(by_id: dict[int, Node]) -> dict[int | None, list[Node]]:
    out: dict[int | None, list[Node]] = {}
    for n in by_id.values():
        out.setdefault(n.parent_id, []).append(n)
    for kids in out.values():
        kids.sort(key=lambda k: (k.sort_order, k.code, k.id))
    return out


def ancestors_of(by_id: dict[int, Node], node_id: int) -> list[Node]:
    """Tổ tiên từ cha gần nhất lên gốc (không gồm chính nút). Có bảo vệ vòng lặp."""
    out: list[Node] = []
    seen = {node_id}
    cur = by_id[node_id].parent_id
    while cur is not None and cur in by_id and cur not in seen:
        out.append(by_id[cur])
        seen.add(cur)
        cur = by_id[cur].parent_id
    return out


def root_of(by_id: dict[int, Node], node_id: int) -> Node:
    chain = ancestors_of(by_id, node_id)
    return chain[-1] if chain else by_id[node_id]


def subtree_ids(by_id: dict[int, Node], node_id: int) -> set[int]:
    """Nút và mọi nút con cháu."""
    kids = children_map(by_id)
    out, stack = set(), [node_id]
    while stack:
        cur = stack.pop()
        out.add(cur)
        stack.extend(k.id for k in kids.get(cur, []))
    return out


def effective_active(by_id: dict[int, Node], node_id: int) -> bool:
    """"Đang dùng thật": chính nút và mọi tổ tiên đều đang dùng (ngừng dùng cả nhánh, D6)."""
    node = by_id[node_id]
    return node.is_active and all(a.is_active for a in ancestors_of(by_id, node_id))


def effective_departments(by_id: dict[int, Node], own: dict[int, set[int]]) -> dict[int, frozenset[int]]:
    """Phòng hiệu lực của từng nút: phòng khai riêng nếu có, không thì của tổ tiên gần nhất có khai."""
    memo: dict[int, frozenset[int]] = {}

    def resolve(node_id: int) -> frozenset[int]:
        if node_id in memo:
            return memo[node_id]
        path = []
        cur: int | None = node_id
        result: frozenset[int] = frozenset()
        while cur is not None and cur in by_id:
            if cur in memo:
                result = memo[cur]
                break
            if own.get(cur):
                result = frozenset(own[cur])
                memo[cur] = result
                break
            path.append(cur)
            cur = by_id[cur].parent_id
        for p in path:
            memo[p] = result
        return memo[node_id] if node_id in memo else result

    return {nid: resolve(nid) for nid in by_id}


def filter_by_scope(by_id: dict[int, Node], effective: dict[int, frozenset[int]], scope: Scope) -> list[tuple[Node, bool]]:
    """Các nút người này được thấy, kèm cờ `context_only`.

    Người `all_codes` thấy hết. Người khác thấy nút có phòng hiệu lực giao với phòng của mình, và **tổ tiên của
    các nút đó chỉ để hiện đường dẫn** (`context_only=True`: hiện tên, không chọn được, không có số liệu).
    """
    if scope.all_codes:
        return [(n, False) for n in by_id.values()]
    direct = {nid for nid in by_id if can_access_code(scope, effective.get(nid, frozenset()))}
    context: set[int] = set()
    for nid in direct:
        context.update(a.id for a in ancestors_of(by_id, nid))
    context -= direct
    return [(by_id[nid], nid in context) for nid in by_id if nid in direct or nid in context]


def plan_move(by_id: dict[int, Node], node_id: int, new_parent_id: int | None) -> dict[int, int]:
    """Kiểm việc chuyển nút sang cha mới, trả về cấp mới của cả nhánh `{id: cấp}`.

    Từ chối: chuyển vào chính nhánh của nó (vòng lặp), làm nhánh vượt 4 cấp, hoặc vi phạm chỗ đặt cấp 2 và 4.
    """
    node = by_id[node_id]
    own_branch = subtree_ids(by_id, node_id)
    if new_parent_id is not None:
        if new_parent_id not in by_id:
            raise AppError.from_key("parent_invalid", status=422,
                                    fields={"parent_id": "Nút cha không tồn tại trong cây này."})
        if new_parent_id in own_branch:
            raise _field_error("tree_cycle", "parent_id")
        base_level = by_id[new_parent_id].level + 1
        new_root = root_of(by_id, new_parent_id)
    else:
        base_level = 1
        new_root = node
    offset = base_level - node.level
    levels = {nid: by_id[nid].level + offset for nid in own_branch}
    if max(levels.values()) > MAX_LEVEL:
        raise _field_error("tree_depth", "parent_id")
    if new_parent_id is None:
        pass   # gốc mới: kiểm dải mã cấp 1 do hàm gọi xử lý
    else:
        for nid, lv in levels.items():
            check_placement(new_root.code, lv)
    return levels


def rollup(nodes: Iterable[Node], leaf_values: dict[int, int]) -> dict[int, int]:
    """Tổng của từng nút = tổng **các nút con** (TC-G6, TC11). Số nguyên VND, không dùng số thực.

    Nút lá lấy giá trị của chính nó (mặc định 0). Nút vừa có con vừa có giá trị riêng bị từ chối: đó là lỗi lập
    trình (sẽ cộng đôi), không phải lỗi người dùng. Không lưu kết quả ở đâu cả, luôn tính khi hiển thị.
    """
    by_id = index(nodes)
    kids = children_map(by_id)
    for nid, value in leaf_values.items():
        if nid in by_id and kids.get(nid) and value:
            raise ValueError(f"Nút {by_id[nid].code} có nút con, không được gán giá trị riêng (sẽ cộng đôi).")
    totals: dict[int, int] = {}

    def total(nid: int) -> int:
        if nid in totals:
            return totals[nid]
        children = kids.get(nid, [])
        totals[nid] = sum(total(c.id) for c in children) if children else int(leaf_values.get(nid, 0))
        return totals[nid]

    for nid in by_id:
        total(nid)
    return totals


# =====================================================================================
# 2. GHI CSDL
# =====================================================================================

def resolve_source_code(db: Session, project_id: int, source: str, source_code: str) -> ProjectCostCode:
    """Quy mã của nguồn khác (Bravo, Excel công trường…) về nút của dự án (spec 002 TC8).

    Thứ tự: bảng ánh xạ trước, rồi đến mã trùng khớp ngay với mã trong cây. Không có thì báo lỗi kèm
    `suggest_mapping` để giao diện hiện nút "Thêm vào ánh xạ" bấm được ngay. 003, 004, 006 gọi hàm này khi nhập Excel.
    """
    key = code_key(source_code)
    mapping = db.scalar(select(CodeMapping).where(
        CodeMapping.project_id == project_id, CodeMapping.source == source,
        CodeMapping.source_code_key == key, CodeMapping.deleted_at.is_(None)))
    if mapping is not None:
        node = db.get(ProjectCostCode, mapping.project_code_id)
        if node is not None and node.deleted_at is None:
            return node
    node = db.scalar(select(ProjectCostCode).where(
        ProjectCostCode.project_id == project_id, ProjectCostCode.code_key == key, ProjectCostCode.deleted_at.is_(None)))
    if node is not None:
        return node
    raise AppError.from_key("source_unmapped", status=422, source=source, source_code=source_code.strip(),
                            extra={"suggest_mapping": {"source": source, "source_code": source_code.strip()}})

_UNSET: Any = object()   # phân biệt "không gửi trường này" với "gửi rỗng"

_KIND = {
    CostCodeTemplate: ("catalog_code", "mã chuẩn"),
    ProjectCostCode: ("project_code", "mã chi phí"),
}


def check_version(obj: Any, expected: int | None) -> None:
    if expected is not None and obj.version != expected:
        raise AppError.from_key("conflict", status=409)


def load_rows(db: Session, model: type, project_id: int | None = None, include_deleted: bool = False) -> list[Any]:
    stmt = select(model)
    if model is ProjectCostCode:
        stmt = stmt.where(ProjectCostCode.project_id == project_id)
    if not include_deleted:
        stmt = stmt.where(model.deleted_at.is_(None))
    return list(db.scalars(stmt.order_by(model.sort_order, model.id)))


def get_row(db: Session, model: type, node_id: int, project_id: int | None = None) -> Any:
    """Nút chưa xoá thuộc đúng cây (đúng dự án). Sai cây thì 404, không lộ nút của dự án khác."""
    row = db.get(model, node_id)
    if row is None or row.deleted_at is not None or (model is ProjectCostCode and row.project_id != project_id):
        raise AppError.from_key("not_found", status=404)
    return row


def _snapshot(row: Any) -> dict:
    return {"code": row.code, "name": row.name, "level": row.level, "parent_id": row.parent_id,
            "unit": row.unit, "is_active": row.is_active}


def _audit(db: Session, actor: User, action: str, model: type, row: Any, project_id: int | None,
           before: dict | None, after: dict | None, summary: str, ip: str | None) -> None:
    kind, _label = _KIND[model]
    audit.record(db, action=f"{kind}.{action}", user_id=actor.id, email=actor.email, object_type=kind,
                 object_id=row.id, project_id=project_id, before=before, after=after, summary=summary, ip=ip)


def _all_keys_taken(db: Session, model: type, key: str, project_id: int | None, exclude_id: int | None = None) -> bool:
    """Mã đã có chưa (kể cả nút trong thùng rác, vì mã luôn giữ chỗ, D4)?"""
    stmt = select(model.id).where(model.code_key == key)
    if model is ProjectCostCode:
        stmt = stmt.where(ProjectCostCode.project_id == project_id)
    if exclude_id is not None:
        stmt = stmt.where(model.id != exclude_id)
    return db.scalar(stmt) is not None


def create_node(db: Session, actor: User, model: type, *, project_id: int | None, parent_id: int | None, code: str,
                name: str, unit: str | None = None, allow_out_of_range: bool = False, is_custom: bool = False,
                source_template_id: int | None = None, sort_order: int | None = None, ip: str | None = None,
                commit: bool = True, allow_level1: bool = True) -> Any:
    """Thêm một nút vào danh mục chuẩn hoặc cây mã của dự án, qua đủ mọi quy tắc.

    `allow_level1=False` cho cây của dự án: dự án chỉ thêm nút cấp 2 đến 4, cấp 1 lấy từ danh mục chuẩn.
    """
    code = validate_code(code)
    name = validate_name(name)
    rows = load_rows(db, model, project_id)
    by_id = index(to_node(r) for r in rows)
    if parent_id is None:
        if not allow_level1:
            raise _field_error("level1_fixed", "parent_id")
        level = 1
        check_level1_code(code, allow_out_of_range)
    else:
        if parent_id not in by_id:
            raise AppError.from_key("parent_invalid", status=422, fields={"parent_id": "Nút cha không tồn tại trong cây này."})
        level = by_id[parent_id].level + 1
        if level > MAX_LEVEL:
            raise _field_error("tree_depth", "parent_id")
        check_placement(root_of(by_id, parent_id).code, level)
    unit = validate_unit(unit, level)
    key = code_key(code)
    if _all_keys_taken(db, model, key, project_id):
        raise _field_error("code_duplicate", "code", status=409, code=code)
    if sort_order is None:
        sort_order = max((r.sort_order for r in rows if r.parent_id == parent_id), default=-1) + 1
    kwargs: dict[str, Any] = dict(code=code, code_key=key, name=name, level=level, parent_id=parent_id, unit=unit,
                                  is_active=True, sort_order=sort_order, created_by=actor.id, updated_by=actor.id)
    if model is ProjectCostCode:
        kwargs.update(project_id=project_id, is_custom=is_custom, source_template_id=source_template_id)
    row = model(**kwargs)
    db.add(row)
    try:
        db.flush()
    except IntegrityError:   # hai người thêm cùng một mã cùng lúc: chỉ mục duy nhất của CSDL là chốt chặn cuối
        db.rollback()
        raise _field_error("code_duplicate", "code", status=409, code=code) from None
    _audit(db, actor, "create", model, row, project_id, None, _snapshot(row), f"Thêm {_KIND[model][1]} {row.code} – {row.name}", ip)
    if commit:
        db.commit()
    return row


def update_node(db: Session, actor: User, model: type, node_id: int, *, project_id: int | None, version: int | None,
                name: Any = _UNSET, code: Any = _UNSET, parent_id: Any = _UNSET, unit: Any = _UNSET,
                sort_order: Any = _UNSET, allow_out_of_range: bool = False, ip: str | None = None,
                allow_level1: bool = True) -> Any:
    """Sửa nút. Nút đã có số liệu dùng thì không đổi mã và không đổi cha (TC5); chuyển nhánh theo `plan_move` (TC16)."""
    row = get_row(db, model, node_id, project_id)
    check_version(row, version)
    before = _snapshot(row)
    rows = load_rows(db, model, project_id)
    by_id = index(to_node(r) for r in rows)
    used = model is ProjectCostCode and code_usage.is_used(db, row)

    if name is not _UNSET:
        row.name = validate_name(name)

    new_code = row.code
    if code is not _UNSET and validate_code(code) != row.code:
        if used:
            raise AppError.from_key("code_locked", status=409)
        new_code = validate_code(code)
        if _all_keys_taken(db, model, code_key(new_code), project_id, exclude_id=row.id):
            raise _field_error("code_duplicate", "code", status=409, code=new_code)

    moving = parent_id is not _UNSET and parent_id != row.parent_id
    if moving:
        if parent_id is None and not allow_level1:
            raise _field_error("level1_fixed", "parent_id")
        if used:
            raise AppError.from_key("code_locked", status=409)
        levels = plan_move(by_id, row.id, parent_id)
        if parent_id is None:
            check_level1_code(new_code, allow_out_of_range)
        for r in rows:
            if r.id in levels:
                r.level = levels[r.id]
        row.parent_id = parent_id
    elif code is not _UNSET and row.level == 1 and new_code != row.code:
        check_level1_code(new_code, allow_out_of_range)

    if new_code != row.code:
        row.code, row.code_key = new_code, code_key(new_code)
    if unit is not _UNSET:
        row.unit = validate_unit(unit, row.level)
    elif row.unit and row.level < 3:
        row.unit = None   # chuyển lên cấp 1–2 thì đơn vị tính không còn nghĩa
    if sort_order is not _UNSET and sort_order is not None:
        row.sort_order = int(sort_order)
    row.updated_by = actor.id
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _field_error("code_duplicate", "code", status=409, code=new_code) from None
    _audit(db, actor, "update", model, row, project_id, before, _snapshot(row), f"Sửa {_KIND[model][1]} {row.code} – {row.name}", ip)
    db.commit()
    return row


def set_active(db: Session, actor: User, model: type, node_id: int, active: bool, *, project_id: int | None,
               version: int | None = None, ip: str | None = None) -> Any:
    """Ngừng dùng hoặc bật lại **một nút**; cả nhánh dưới nó cùng không còn "đang dùng thật" (D6, TC15)."""
    row = get_row(db, model, node_id, project_id)
    check_version(row, version)
    before = _snapshot(row)
    row.is_active = active
    row.updated_by = actor.id
    _audit(db, actor, "activate" if active else "deactivate", model, row, project_id, before, _snapshot(row),
           f"{'Bật lại' if active else 'Ngừng dùng'} {_KIND[model][1]} {row.code} – {row.name}", ip)
    db.commit()
    return row


def valid_departments(db: Session, department_ids: Iterable[int]) -> set[int]:
    ids = set(department_ids)
    if not ids:
        return set()
    found = set(db.scalars(select(Department.id).where(Department.id.in_(ids), Department.is_active.is_(True),
                                                       Department.deleted_at.is_(None))))
    if found != ids:
        raise AppError.from_key("department_invalid", status=422, fields={"department_ids": "Có phòng ban không tồn tại hoặc đã ngừng dùng."})
    return ids


def own_departments(db: Session, model: type, node_ids: Iterable[int]) -> dict[int, set[int]]:
    """Phòng khai riêng (chưa bỏ) của từng nút."""
    link, fk = (ProjectCodeDepartment, ProjectCodeDepartment.project_code_id) if model is ProjectCostCode \
        else (TemplateCodeDepartment, TemplateCodeDepartment.template_id)
    ids = list(node_ids)
    out: dict[int, set[int]] = {}
    if not ids:
        return out
    for node_id, dept_id in db.execute(select(fk, link.department_id).where(fk.in_(ids), link.removed_at.is_(None))):
        out.setdefault(node_id, set()).add(dept_id)
    return out


def set_departments(db: Session, actor: User, model: type, node_id: int, department_ids: Iterable[int], *,
                    project_id: int | None, ip: str | None = None) -> Any:
    """Đặt danh sách phòng khai riêng của nút (rỗng = kế thừa từ nút cha). Bỏ phòng = đặt `removed_at`."""
    row = get_row(db, model, node_id, project_id)
    wanted = valid_departments(db, department_ids)
    link, fk_name = (ProjectCodeDepartment, "project_code_id") if model is ProjectCostCode else (TemplateCodeDepartment, "template_id")
    before = sorted(own_departments(db, model, [row.id]).get(row.id, set()))
    existing = {r.department_id: r for r in db.scalars(select(link).where(getattr(link, fk_name) == row.id))}
    now = clock.now()
    for dept_id, rel in existing.items():
        if dept_id in wanted:
            rel.removed_at = None
        elif rel.removed_at is None:
            rel.removed_at = now
    for dept_id in wanted - set(existing):
        db.add(link(**{fk_name: row.id, "department_id": dept_id}))
    row.updated_by = actor.id
    _audit(db, actor, "departments", model, row, project_id, {"department_ids": before},
           {"department_ids": sorted(wanted)}, f"Đổi phòng phụ trách của {row.code} – {row.name}", ip)
    db.commit()
    return row
