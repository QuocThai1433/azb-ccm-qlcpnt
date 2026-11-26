"""Phân trang dùng chung cho mọi danh sách (R12: mặc định 50 dòng, tối đa 200)."""
from dataclasses import dataclass

from fastapi import Query
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


@dataclass
class PageParams:
    page: int = 1
    page_size: int = DEFAULT_PAGE_SIZE


def escape_like(text: str) -> str:
    """Escape %, _ và \\ để chúng được hiểu đúng nghĩa đen trong LIKE. Dùng kèm `escape="\\\\"`."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def like_pattern(q: str) -> str:
    """Mẫu tìm 'chứa' cho LIKE. Dùng: `.ilike(like_pattern(q), escape="\\\\")`."""
    return "%" + escape_like(q) + "%"


def page_params(page: int = Query(1, ge=1), page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE)) -> PageParams:
    return PageParams(page=page, page_size=page_size)


def paginate(db: Session, stmt: Select, params: PageParams):
    """Trả về (các dòng của trang, tổng số dòng). `stmt` đã có WHERE và ORDER BY."""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.limit(params.page_size).offset((params.page - 1) * params.page_size)).all()
    return rows, total
