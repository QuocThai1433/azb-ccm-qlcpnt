"""Kế hoạch dòng tiền từ BOQ và tiến độ tổng (spec 023). Mỗi lần nhập file là một bản (`number` tăng dần), không sửa đè.
Số tuần, kỳ, tháng, luỹ kế không lưu (TC-G6): tính từ hạng mục và dòng BOQ khi đọc."""
from datetime import date

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class CashflowPlan(BaseEntity, Base):
    __tablename__ = "cashflow_plans"
    __table_args__ = (Index("uq_cashflow_plans_number", "project_id", "number", unique=True, **_ACTIVE),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)                  # số bản của dự án: 1, 2, 3...
    filename: Mapped[str] = mapped_column(String(255), default="")
    sha256: Mapped[str] = mapped_column(String(64), default="")
    note: Mapped[str | None] = mapped_column(String(1000), default=None)


class CashflowItem(BaseEntity, Base):
    """Một hạng mục của tiến độ tổng: khoảng ngày thực hiện."""
    __tablename__ = "cashflow_items"
    __table_args__ = (Index("uq_cashflow_items_code", "plan_id", "code", unique=True, **_ACTIVE),)

    plan_id: Mapped[int] = mapped_column(ForeignKey("cashflow_plans.id"), index=True)
    code: Mapped[str] = mapped_column(String(60))                 # mã hạng mục, khoá nối với BOQ
    name: Mapped[str] = mapped_column(String(300), default="")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)


class CashflowBoqLine(BaseEntity, Base):
    """Một dòng BOQ: vùng CĐT (thu) và vùng ngân sách (chi). Thành tiền = khối lượng × đơn giá làm tròn đồng."""
    __tablename__ = "cashflow_boq_lines"

    plan_id: Mapped[int] = mapped_column(ForeignKey("cashflow_plans.id"), index=True)
    item_code: Mapped[str] = mapped_column(String(60), index=True)
    seq: Mapped[str] = mapped_column(String(30), default="")
    name: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)
    rev_unit_price: Mapped[int] = mapped_column(BigInteger, default=0)
    rev_amount: Mapped[int] = mapped_column(BigInteger, default=0)
    cost_unit_price: Mapped[int] = mapped_column(BigInteger, default=0)
    cost_amount: Mapped[int] = mapped_column(BigInteger, default=0)
    norm_code: Mapped[str | None] = mapped_column(String(40), default=None, index=True)   # mã định mức (spec 024), tuỳ chọn
