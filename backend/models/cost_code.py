"""Danh mục mã chi phí chuẩn của công ty, cây mã của từng dự án, gắn code với phòng, ánh xạ mã nguồn.

Hai cây (chuẩn và dự án) là hai bảng riêng cùng hình dạng: sửa danh mục chuẩn không bao giờ chạm tới
dự án đã tạo (spec 002 TC3, quyết định D8). Mã luôn giữ chỗ kể cả khi nút nằm trong thùng rác (D4).
"""
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from ..cost_codes import CODE_MAX, NAME_MAX, SOURCE_CODE_MAX
from .base import Base, BaseEntity, UTCDateTime


class CostCodeTemplate(BaseEntity, Base):
    """Nút của danh mục chuẩn công ty (cấp 1 đến 4)."""

    __tablename__ = "cost_code_templates"

    code: Mapped[str] = mapped_column(String(CODE_MAX))
    code_key: Mapped[str] = mapped_column(String(CODE_MAX), unique=True)   # mã đã strip + casefold (D3)
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    level: Mapped[int] = mapped_column(Integer)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("cost_code_templates.id"), index=True, default=None)
    unit: Mapped[str | None] = mapped_column(String(20), default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class TemplateCodeDepartment(Base):
    """Phòng phụ trách mặc định của nút chuẩn (sao sang dự án khi tạo, spec 002 A1). Bỏ = đặt `removed_at`."""

    __tablename__ = "template_code_departments"
    __table_args__ = (UniqueConstraint("template_id", "department_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("cost_code_templates.id"), index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    removed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


class ProjectCostCode(BaseEntity, Base):
    """Nút trong cây mã của một dự án (bản sao từ danh mục chuẩn lúc tạo, rồi sửa riêng)."""

    __tablename__ = "project_cost_codes"
    __table_args__ = (UniqueConstraint("project_id", "code_key"),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    code: Mapped[str] = mapped_column(String(CODE_MAX))
    code_key: Mapped[str] = mapped_column(String(CODE_MAX))
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    level: Mapped[int] = mapped_column(Integer)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("project_cost_codes.id"), index=True, default=None)
    unit: Mapped[str | None] = mapped_column(String(20), default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    # Chỉ để tham khảo nguồn gốc; không ràng buộc khoá ngoại để sửa hay xoá chuẩn không ảnh hưởng dự án.
    source_template_id: Mapped[int | None] = mapped_column(Integer, default=None)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)


class ProjectCodeDepartment(Base):
    """Phòng phụ trách nút của dự án. Nút không khai riêng thì kế thừa của tổ tiên gần nhất (tính khi đọc)."""

    __tablename__ = "project_code_departments"
    __table_args__ = (UniqueConstraint("project_code_id", "department_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"), index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    removed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


class CodeMapping(BaseEntity, Base):
    """Ánh xạ (nguồn, mã nguồn) → nút của dự án. Gỡ = đặt `deleted_at`; chỉ mục duy nhất chỉ tính dòng chưa gỡ (D5)."""

    __tablename__ = "code_mappings"
    __table_args__ = (
        Index("uq_code_mappings_active", "project_id", "source", "source_code_key", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    source: Mapped[str] = mapped_column(String(20))
    source_code: Mapped[str] = mapped_column(String(SOURCE_CODE_MAX))
    source_code_key: Mapped[str] = mapped_column(String(SOURCE_CODE_MAX))
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"), index=True)
