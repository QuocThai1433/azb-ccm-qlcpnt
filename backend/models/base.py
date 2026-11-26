"""Nền chung của mọi mô hình dữ liệu.

- `Base`: gốc khai báo, có quy ước đặt tên ràng buộc (Alembic cần tên để sửa bảng ở SQLite).
- `UTCDateTime`: lưu thời điểm UTC, luôn trả ra có múi giờ UTC (SQLite không tự nhớ múi giờ).
- `BaseEntity`: các cột chung của bảng nghiệp vụ (xem plan 001 mục 3). Là mixin để test dựng
  được mô hình giả trên một `Base` riêng mà không làm bẩn lược đồ thật.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, MetaData, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column
from sqlalchemy.types import TypeDecorator

from .. import clock

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class UTCDateTime(TypeDecorator):
    """Thời điểm UTC: ghi vào DB dạng không múi giờ (UTC), đọc ra có múi giờ UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Thời điểm phải có múi giờ (UTC). Dùng clock.now().")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


class BaseEntity:
    """Cột chung của bảng nghiệp vụ. Tên bảng khai ở từng mô hình."""

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now)
    created_by: Mapped[int | None] = mapped_column(Integer, default=None)  # id người dùng, không đặt khoá ngoại
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=clock.now, onupdate=clock.now)
    updated_by: Mapped[int | None] = mapped_column(Integer, default=None)
    # Khoá lạc quan (R9): SQLAlchemy tự tăng số này mỗi lần sửa và từ chối ghi nếu số đã cũ.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # Xoá mềm (R7): không có xoá cứng với dữ liệu nghiệp vụ.
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    deleted_by: Mapped[int | None] = mapped_column(Integer, default=None)
    delete_reason: Mapped[str | None] = mapped_column(Text, default=None)

    @declared_attr.directive
    def __mapper_args__(cls):
        return {"version_id_col": cls.version}
