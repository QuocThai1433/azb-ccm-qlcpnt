"""Các phụ thuộc dùng chung cho route (lấy phiên CSDL, cấu hình)."""
from collections.abc import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from .config import Settings


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    """Một phiên CSDL cho mỗi yêu cầu. Service tự `commit()` khi ghi; không commit thì tự huỷ khi đóng."""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()
