"""Thùng rác (spec 001 mục 6; TC12, TC13; R7, TC-G9).

Không có xoá cứng với dữ liệu nghiệp vụ: xoá = đánh dấu `deleted_at` (kèm người xoá, lý do), bản ghi biến
khỏi danh sách và báo cáo nhưng còn trong thùng rác để khôi phục. Mỗi mô hình nghiệp vụ tự **đăng ký** vào
sổ này (spec 002 trở đi); 001 chỉ dựng cơ chế và test bằng một mô hình giả.
"""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..errors import AppError
from ..models import User
from ..pagination import PageParams
from ..permissions import PERMISSIONS, Access, can
from . import audit


@dataclass(frozen=True)
class TrashType:
    name: str                                   # khoá ngắn dùng trong đường dẫn, ví dụ "cost_code"
    label: str                                  # tên loại hiển thị, ví dụ "Mã chi phí"
    model: type                                 # lớp mô hình (có cột deleted_at, deleted_by, delete_reason)
    describe: Callable[[Any], str]              # mô tả một bản ghi cho người đọc, ví dụ "30 – Vật tư"
    project_column: Any | None = None           # cột project_id của mô hình; None = không thuộc dự án nào
    restore_action: str | None = None           # hành động quyền cần để khôi phục; None = chỉ QT
    usage_counters: Callable[[Session, Any], list[tuple[str, int]]] | None = None
    # usage_counters(db, obj) trả về các nơi đang dùng bản ghi: [("dòng thực tế", 12), ...]
    restore_guard: Callable[[Session, Any], None] | None = None
    # restore_guard(db, obj) ném AppError nếu chưa nên khôi phục (ví dụ nút cha vẫn nằm trong thùng rác)
    after_restore: Callable[[Session, Any], None] | None = None
    # after_restore(db, obj) chạy trong cùng giao dịch sau khi bỏ dấu xoá (ví dụ khôi phục luôn cây con, spec 010)
    hide_cascaded: bool = False
    # True: danh sách Thùng rác bỏ qua bản ghi có `deleted_with_id` (xoá dây chuyền theo một thư mục cha)


_REGISTRY: dict[str, TrashType] = {}


def register(trash_type: TrashType) -> None:
    _REGISTRY[trash_type.name] = trash_type


def unregister(name: str) -> None:
    _REGISTRY.pop(name, None)


def registered() -> dict[str, TrashType]:
    return dict(_REGISTRY)


def _get_type(name: str) -> TrashType:
    t = _REGISTRY.get(name)
    if t is None:
        raise AppError.from_key("not_found", status=404)
    return t


def _project_of(t: TrashType, obj: Any) -> int | None:
    return getattr(obj, t.project_column.key) if t.project_column is not None else None


def soft_delete(db: Session, actor: User, type_name: str, obj_id: int, reason: str | None = None,
                ip: str | None = None) -> Any:
    """Xoá mềm một bản ghi. Quyền xoá do tính năng gọi hàm này tự kiểm trước.

    Bản ghi đang được nơi khác dùng thì từ chối, nêu số nơi dùng (TC13).
    """
    t = _get_type(type_name)
    obj = db.get(t.model, obj_id)
    if obj is None or obj.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    if t.usage_counters is not None:
        used = [(label, n) for label, n in t.usage_counters(db, obj) if n > 0]
        if used:
            raise AppError.from_key("in_use", status=409, count=sum(n for _, n in used),
                                    detail=", ".join(f"{label}: {n}" for label, n in used))
    obj.deleted_at = clock.now()
    obj.deleted_by = actor.id
    obj.delete_reason = (reason or "").strip() or None
    audit.record(db, action="trash.delete", user_id=actor.id, email=actor.email, object_type=t.name,
                 object_id=obj.id, project_id=_project_of(t, obj), summary=f"Xoá {t.label}: {t.describe(obj)}",
                 ip=ip)
    db.commit()
    return obj


def _can_restore(access: Access, t: TrashType, project_id: int | None) -> bool:
    if access.is_admin:
        return True
    if t.restore_action is None:
        return False
    if project_id is None:
        # Loại không thuộc dự án (ví dụ danh mục mã chuẩn): chỉ dùng được hành động phạm vi toàn hệ thống.
        return PERMISSIONS[t.restore_action].scope == "system" and can(access, t.restore_action)
    return can(access, t.restore_action, project_id)


def list_trash(db: Session, access: Access, params: PageParams, project_id: int | None, q: str | None = None,
               type_prefix: str | None = None):
    """Liệt kê mục đã xoá mà người này **có quyền khôi phục** (người khác không thấy nội dung đã xoá)."""
    rows: list[dict] = []
    for t in _REGISTRY.values():
        if type_prefix and not t.name.startswith(type_prefix):
            continue
        stmt = select(t.model).where(t.model.deleted_at.is_not(None))
        if t.project_column is not None:
            if project_id is not None:
                stmt = stmt.where(t.project_column == project_id)
        elif project_id is not None:
            continue  # loại không thuộc dự án thì chỉ hiện khi không lọc theo dự án
        for obj in db.scalars(stmt):
            if t.hide_cascaded and getattr(obj, "deleted_with_id", None) is not None:
                continue
            pid = _project_of(t, obj)
            if not _can_restore(access, t, pid):
                continue
            text = t.describe(obj)
            if q and q.strip().lower() not in text.lower():
                continue
            rows.append({"type": t.name, "type_label": t.label, "id": obj.id, "label": text,
                         "project_id": pid, "deleted_at": obj.deleted_at, "deleted_by": obj.deleted_by,
                         "reason": obj.delete_reason})
    rows.sort(key=lambda r: r["deleted_at"], reverse=True)
    total = len(rows)
    start = (params.page - 1) * params.page_size
    page = rows[start:start + params.page_size]
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({r["deleted_by"] for r in page if r["deleted_by"]})))}
    for r in page:
        r["deleted_by_name"] = names.get(r["deleted_by"])
        r["deleted_at"] = r["deleted_at"].isoformat()
    return page, total


def restore(db: Session, actor: User, access: Access, type_name: str, obj_id: int, ip: str | None = None) -> Any:
    t = _get_type(type_name)
    obj = db.get(t.model, obj_id)
    if obj is None or obj.deleted_at is None:
        raise AppError.from_key("not_found", status=404)
    pid = _project_of(t, obj)
    if not _can_restore(access, t, pid):
        raise AppError.from_key("forbidden", status=403)
    if t.restore_guard is not None:
        t.restore_guard(db, obj)
    obj.deleted_at = None
    obj.deleted_by = None
    obj.delete_reason = None
    if t.after_restore is not None:
        t.after_restore(db, obj)
    audit.record(db, action="trash.restore", user_id=actor.id, email=actor.email, object_type=t.name,
                 object_id=obj.id, project_id=pid, summary=f"Khôi phục {t.label}: {t.describe(obj)}", ip=ip)
    db.commit()
    return obj
