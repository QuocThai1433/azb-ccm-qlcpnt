"""Dự án (bản tối thiểu của spec 001 để gán quyền và chọn dự án; spec 002 sẽ thêm cột bằng migration)."""
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity


class Project(BaseEntity, Base):
    __tablename__ = "projects"

    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(300))
