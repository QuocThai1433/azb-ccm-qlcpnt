"""Yêu cầu tự đăng ký (spec 009).

Yêu cầu nằm ở bảng riêng, **chưa tạo dòng `users`** cho tới khi Quản trị viên duyệt. Nhờ vậy mọi chỗ đang đọc
`users` (đăng nhập, danh sách, quyền) không phải biết thêm trạng thái "chờ", và một yêu cầu chưa duyệt
không thể đăng nhập hay có quyền. Mật khẩu chỉ lưu dạng mã băm.
"""
from datetime import datetime

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .. import clock
from .base import Base, UTCDateTime

PENDING, APPROVED, REJECTED = "pending", "approved", "rejected"
STATUSES = (PENDING, APPROVED, REJECTED)


class RegistrationRequest(Base):
    __tablename__ = "registration_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)      # chữ thường, duy nhất
    full_name: Mapped[str] = mapped_column(String(200))
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    password_hash: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(10), default=PENDING, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
    ip: Mapped[str | None] = mapped_column(String(45), default=None)
    decided_by: Mapped[int | None] = mapped_column(Integer, default=None)   # id người duyệt, không đặt khoá ngoại
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    reject_reason: Mapped[str | None] = mapped_column(String(300), default=None)
    user_id: Mapped[int | None] = mapped_column(Integer, default=None)      # người dùng được tạo khi duyệt


class RegistrationAttempt(Base):
    """Mỗi lần nộp form (kể cả lần lỗi) để giới hạn theo địa chỉ máy."""

    __tablename__ = "registration_attempts"
    __table_args__ = (Index("ix_registration_attempts_ip_at", "ip", "at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ip: Mapped[str] = mapped_column(String(45))
    at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
