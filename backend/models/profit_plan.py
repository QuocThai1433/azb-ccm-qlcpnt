"""Kế hoạch doanh thu chi phí, BCTC công trường (spec 015). Các bản cập nhật cùng `root_id` và cùng `plan_no`.
Doanh thu, chi phí, lợi nhuận, tỉ suất không lưu (TC-G6): tính từ dòng khi đọc. Trạng thái suy từ lần duyệt của spec 013."""
from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class ProfitPlan(BaseEntity, Base):
    __tablename__ = "profit_plans"
    __table_args__ = (Index("uq_profit_plans_revision", "root_id", "revision", unique=True, **_ACTIVE),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    root_id: Mapped[int | None] = mapped_column(Integer, default=None, index=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    plan_no: Mapped[str] = mapped_column(String(60))
    plan_date: Mapped[date] = mapped_column(Date)
    package: Mapped[str] = mapped_column(String(10))              # mã gói thầu (danh mục GOI_THAU)
    item: Mapped[str] = mapped_column(String(200))                # hạng mục (nhập)
    process_id: Mapped[int | None] = mapped_column(ForeignKey("approval_processes.id"), default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)


class ProfitPlanLine(BaseEntity, Base):
    __tablename__ = "profit_plan_lines"
    __table_args__ = (Index("uq_profit_plan_lines_seq", "plan_id", "seq", unique=True, **_ACTIVE),)

    plan_id: Mapped[int] = mapped_column(ForeignKey("profit_plans.id"), index=True)
    seq: Mapped[str] = mapped_column(String(30))
    kind: Mapped[str] = mapped_column(String(2))                  # DT doanh thu, CP chi phí
    partner_id: Mapped[int | None] = mapped_column(ForeignKey("partners.id"), default=None)   # chỉ dòng chi phí, có thể trống
    content: Mapped[str] = mapped_column(String(500))
    value: Mapped[int] = mapped_column(BigInteger, default=0)     # VND
    note: Mapped[str | None] = mapped_column(String(500), default=None)
