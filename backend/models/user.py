"""Người dùng. Không xoá người dùng, chỉ vô hiệu (`is_active=False`) để giữ nguyên nhật ký và dữ liệu cũ."""
from datetime import datetime

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class User(BaseEntity, Base):
    __tablename__ = "users"

    # Email luôn lưu chữ thường, bỏ khoảng trắng hai đầu (dùng normalize_email) và duy nhất.
    email: Mapped[str] = mapped_column(String(254), unique=True)
    full_name: Mapped[str] = mapped_column(String(200))
    password_hash: Mapped[str] = mapped_column(String(300))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


def normalize_email(email: str) -> str:
    return email.strip().lower()
