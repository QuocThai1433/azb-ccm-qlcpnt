"""Phiên đăng nhập (bảng kỹ thuật, không phải dữ liệu nghiệp vụ).

Mã phiên thật chỉ nằm trong cookie của trình duyệt; DB chỉ giữ SHA-256 của nó, nên lộ DB cũng không
chiếm được phiên đang mở.
"""
from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .. import clock
from .base import Base, UTCDateTime


class UserSession(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
    idle_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)      # hết hạn nếu không thao tác
    absolute_expires_at: Mapped[datetime] = mapped_column(UTCDateTime)  # hết hạn tuyệt đối
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
