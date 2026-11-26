"""Nhật ký hoạt động.

*** Hiện là chỗ giữ chỗ (việc T014). Việc T022 thay bằng bản ghi thật vào bảng `audit_log` ***
Chữ ký hàm `record()` đã cố định để mã gọi không phải đổi lại khi nối nhật ký thật.
"""
from typing import Any

from sqlalchemy.orm import Session


def record(db: Session, *, action: str, user_id: int | None = None, email: str | None = None,
           object_type: str | None = None, object_id: int | None = None, project_id: int | None = None,
           before: dict[str, Any] | None = None, after: dict[str, Any] | None = None,
           summary: str = "", ip: str | None = None) -> None:
    """Ghi một dòng nhật ký, trong cùng giao dịch với thay đổi nghiệp vụ (chưa làm, xem T022)."""
    return None
