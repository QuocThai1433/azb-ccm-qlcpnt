"""Sổ "mã chi phí này đang được dùng ở đâu" (spec 002 TC5, plan 002 mục 4 và 9).

Nút đã có số liệu dùng thì không đổi mã, không chuyển nhánh, không xoá (chỉ đổi tên, ngừng dùng, đổi phòng).
Bộ đếm "số liệu thật" do các spec sau đăng ký (002 chưa có số liệu nào). Riêng việc **xoá** còn bị chặn bởi
ánh xạ mã đang trỏ vào nút và nút con chưa xoá (`DELETE_BLOCKERS`), vì hai thứ đó không làm mã "đã có số liệu".
Spec 004, 005, 006 đăng ký bộ đếm như sau:

    from backend.services import code_usage
    code_usage.register("dòng ngân sách", lambda db, node: db.scalar(select(func.count())...))

Mỗi bộ đếm nhận (phiên CSDL, nút của dự án) và trả về một số nguyên (số nơi đang dùng).
"""
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import CodeMapping, ProjectCostCode

Counter = Callable[[Session, Any], int]

_COUNTERS: dict[str, Counter] = {}


def register(name: str, counter: Counter) -> None:
    _COUNTERS[name] = counter


def unregister(name: str) -> None:
    _COUNTERS.pop(name, None)


def usage_of(db: Session, node: Any) -> list[tuple[str, int]]:
    """Các nơi đang dùng nút (chỉ trả những nơi có số lớn hơn 0)."""
    result = []
    for name, counter in _COUNTERS.items():
        n = int(counter(db, node))
        if n > 0:
            result.append((name, n))
    return result


def is_used(db: Session, node: Any) -> bool:
    return bool(usage_of(db, node))


# ---- bộ đếm có sẵn ----

def _mappings(db: Session, node: ProjectCostCode) -> int:
    return db.scalar(select(func.count()).select_from(CodeMapping)
                     .where(CodeMapping.project_code_id == node.id, CodeMapping.deleted_at.is_(None))) or 0


def _children(db: Session, node: ProjectCostCode) -> int:
    return db.scalar(select(func.count()).select_from(ProjectCostCode)
                     .where(ProjectCostCode.parent_id == node.id, ProjectCostCode.deleted_at.is_(None))) or 0


# Ánh xạ và nút con chặn **xoá**, nhưng không coi là "đã có số liệu" (chặn đổi mã). Hai nhóm tách riêng:
# `DELETE_BLOCKERS` dùng cho thùng rác, `_COUNTERS` (số liệu thật) dùng cho khoá mã và nhánh.
DELETE_BLOCKERS: dict[str, Counter] = {"ánh xạ mã": _mappings, "nút con": _children}


def blockers_of(db: Session, node: Any) -> list[tuple[str, int]]:
    """Mọi thứ chặn việc xoá nút: số liệu thật (bộ đếm đã đăng ký) cộng ánh xạ và nút con."""
    result = list(usage_of(db, node))
    for name, counter in DELETE_BLOCKERS.items():
        n = int(counter(db, node))
        if n > 0:
            result.append((name, n))
    return result
