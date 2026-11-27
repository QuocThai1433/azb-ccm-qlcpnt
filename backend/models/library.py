"""Thư viện mẫu dùng chung cả hệ thống: cây thư mục theo bước B0–B7 và file mẫu (spec 010)."""
from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity


class LibraryFolder(BaseEntity, Base):
    """Thư mục. `parent_id` rỗng = thư mục gốc; 8 thư mục gốc mang `step_code` (B0…B7) và bị khoá."""

    __tablename__ = "library_folders"
    __table_args__ = (
        # Không trùng tên trong cùng thư mục cha (không phân biệt hoa thường), chỉ tính bản ghi chưa xoá.
        Index("uq_library_folders_name", "parent_id", "name_key", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    parent_id: Mapped[int | None] = mapped_column(ForeignKey("library_folders.id"), index=True, default=None)
    name: Mapped[str] = mapped_column(String(100))
    name_key: Mapped[str] = mapped_column(String(100))                      # tên viết thường, dùng cho chỉ mục duy nhất
    step_code: Mapped[str | None] = mapped_column(String(2), unique=True, default=None)   # B0…B7, chỉ thư mục gốc
    deleted_with_id: Mapped[int | None] = mapped_column(Integer, default=None)            # xoá dây chuyền theo thư mục này


class LibraryFile(BaseEntity, Base):
    """File mẫu (R10 + xlsm): lưu ngoài thư mục web, tên ngẫu nhiên, có mã băm SHA-256."""

    __tablename__ = "library_files"

    folder_id: Mapped[int] = mapped_column(ForeignKey("library_folders.id"), index=True)
    original_name: Mapped[str] = mapped_column(String(300))
    stored_name: Mapped[str] = mapped_column(String(64), unique=True)
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    content_type: Mapped[str] = mapped_column(String(100))
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    deleted_with_id: Mapped[int | None] = mapped_column(Integer, default=None)
