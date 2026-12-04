"""Lô thao tác hàng loạt nhiều dự án (spec 022): duyệt, trả lại, chốt kỳ. Nhật ký từng dự án vẫn do dịch vụ của bước ghi."""
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity


class BulkOperation(BaseEntity, Base):
    __tablename__ = "bulk_operations"

    step: Mapped[str] = mapped_column(String(10))
    action: Mapped[str] = mapped_column(String(30))
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    reason: Mapped[str | None] = mapped_column(Text, default=None)
    total: Mapped[int] = mapped_column(Integer, default=0)
    ok_count: Mapped[int] = mapped_column(Integer, default=0)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0)


class BulkOperationItem(BaseEntity, Base):
    __tablename__ = "bulk_operation_items"

    bulk_id: Mapped[int] = mapped_column(ForeignKey("bulk_operations.id"), index=True)
    project_id: Mapped[int | None] = mapped_column(Integer, default=None)
    object_id: Mapped[int | None] = mapped_column(Integer, default=None)
    outcome: Mapped[str] = mapped_column(String(10))                       # ok | skipped
    code: Mapped[str | None] = mapped_column(String(60), default=None)
    message: Mapped[str | None] = mapped_column(Text, default=None)
    audit_id: Mapped[int | None] = mapped_column(Integer, default=None)    # dòng nhật ký mới nhất của người này ở dự án đó sau thao tác
