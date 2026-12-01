"""Kế hoạch ký kết hợp đồng (spec 014). Trạng thái hồ sơ suy từ lần duyệt của spec 013, không lưu ở đây."""
from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class ContractPlan(BaseEntity, Base):
    """Một bản của kế hoạch ký kết. Các bản cập nhật cùng `root_id` (id của bản 1) và cùng `plan_no`."""

    __tablename__ = "contract_plans"
    __table_args__ = (Index("uq_contract_plans_revision", "root_id", "revision", unique=True, **_ACTIVE),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    root_id: Mapped[int | None] = mapped_column(Integer, default=None, index=True)   # None chỉ trong lúc tạo bản 1
    revision: Mapped[int] = mapped_column(Integer, default=1)
    plan_no: Mapped[str] = mapped_column(String(60))
    plan_date: Mapped[date] = mapped_column(Date)
    package: Mapped[str] = mapped_column(String(10))            # mã gói thầu (danh mục GOI_THAU)
    stage: Mapped[str | None] = mapped_column(String(30), default=None)   # mã giai đoạn (danh mục GIAI_DOAN)
    process_id: Mapped[int | None] = mapped_column(ForeignKey("approval_processes.id"), default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)


class ContractPlanLine(BaseEntity, Base):
    __tablename__ = "contract_plan_lines"
    __table_args__ = (Index("uq_contract_plan_lines_seq", "plan_id", "seq", unique=True, **_ACTIVE),)

    plan_id: Mapped[int] = mapped_column(ForeignKey("contract_plans.id"), index=True)
    seq: Mapped[str] = mapped_column(String(30))
    partner_id: Mapped[int] = mapped_column(ForeignKey("partners.id"))
    work: Mapped[str] = mapped_column(String(500))
    sign_value: Mapped[int] = mapped_column(BigInteger, default=0)       # giá trị ký kết dự kiến (VND)
    payment_value: Mapped[int] = mapped_column(BigInteger, default=0)    # giá trị dự trù thanh toán (VND)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
