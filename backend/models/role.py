"""Gán vai trò cho người dùng. Gỡ quyền là đặt `revoked_at`, không xoá dòng (R7, TC-G9)."""
from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .. import clock
from .base import Base, UTCDateTime


class RoleAssignment(Base):
    __tablename__ = "role_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # Rỗng với vai trò toàn hệ thống (QT); các vai trò khác bắt buộc có dự án (kiểm ở service).
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None, index=True)
    role: Mapped[str] = mapped_column(String(10))
    granted_by: Mapped[int | None] = mapped_column(Integer, default=None)
    granted_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    revoked_by: Mapped[int | None] = mapped_column(Integer, default=None)
