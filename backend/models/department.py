"""Phòng ban và việc người dùng thuộc phòng nào."""
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class Department(BaseEntity, Base):
    """Danh mục phòng ban do QT quản lý. Đổi tên, ngừng dùng được; không xoá."""

    __tablename__ = "departments"

    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class UserDepartment(Base):
    """Người dùng thuộc phòng nào (nhiều–nhiều). Bỏ khỏi phòng = đặt `removed_at`, không xoá dòng."""

    __tablename__ = "user_departments"
    __table_args__ = (UniqueConstraint("user_id", "department_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    removed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
