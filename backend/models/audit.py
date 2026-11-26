"""Nhật ký hoạt động: chỉ thêm, không bao giờ sửa hay xoá (R8).

Ngoài việc không có API sửa/xoá, migration 0004 còn đặt trigger trong CSDL chặn UPDATE và DELETE
trên bảng này (phòng thủ chiều sâu: sửa tay trong DB cũng bị chặn).
Cố ý không đặt khoá ngoại: nhật ký phải tồn tại độc lập với mọi bảng khác.
"""
from datetime import datetime

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .. import clock
from .base import Base, UTCDateTime


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now, index=True)
    user_id: Mapped[int | None] = mapped_column(Integer, default=None, index=True)  # rỗng khi chưa biết ai (đăng nhập sai)
    email_snapshot: Mapped[str | None] = mapped_column(String(254), default=None)   # giữ tên đúng dù sau này đổi
    action: Mapped[str] = mapped_column(String(60), index=True)
    object_type: Mapped[str | None] = mapped_column(String(40), default=None)
    object_id: Mapped[int | None] = mapped_column(Integer, default=None)
    project_id: Mapped[int | None] = mapped_column(Integer, default=None, index=True)
    before_json: Mapped[str | None] = mapped_column(Text, default=None)
    after_json: Mapped[str | None] = mapped_column(Text, default=None)
    summary: Mapped[str | None] = mapped_column(Text, default=None)
    ip: Mapped[str | None] = mapped_column(String(45), default=None)
