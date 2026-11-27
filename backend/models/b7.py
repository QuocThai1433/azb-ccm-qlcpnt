"""B7: hồ sơ quyết toán và đóng dự án (spec 011)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class Settlement(BaseEntity, Base):
    """Mỗi dự án một hồ sơ. Các cột `snap_*` được chụp lúc gửi duyệt và không đổi sau đó."""

    __tablename__ = "settlements"
    __table_args__ = (Index("uq_settlements_project", "project_id", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    status: Mapped[str] = mapped_column(String(10), default="NHAP")    # NHAP, CHO_PM, CHO_TGD, DA_DUYET
    cycle: Mapped[int] = mapped_column(Integer, default=1)
    settle_value: Mapped[int] = mapped_column(BigInteger, default=0)   # giá trị quyết toán với chủ đầu tư
    settle_date: Mapped[date | None] = mapped_column(Date, default=None)
    lessons: Mapped[str | None] = mapped_column(Text, default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)
    snap_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    snap_contract: Mapped[int | None] = mapped_column(BigInteger, default=None)
    snap_budget: Mapped[int | None] = mapped_column(BigInteger, default=None)
    snap_rev_number: Mapped[int | None] = mapped_column(Integer, default=None)
    snap_actual: Mapped[int | None] = mapped_column(BigInteger, default=None)
    snap_periods: Mapped[int | None] = mapped_column(Integer, default=None)
    snap_ncr_closed: Mapped[int | None] = mapped_column(Integer, default=None)
    snap_rows: Mapped[str | None] = mapped_column(Text, default=None)  # JSON: theo code cấp 1 {code, name, budget, actual}
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    approved_by: Mapped[int | None] = mapped_column(Integer, default=None)
    loss_reason: Mapped[str | None] = mapped_column(Text, default=None)


class SettlementApproval(Base):
    __tablename__ = "settlement_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    settlement_id: Mapped[int] = mapped_column(ForeignKey("settlements.id"), index=True)
    cycle: Mapped[int] = mapped_column(Integer)
    step: Mapped[str] = mapped_column(String(10))                      # PM, TGD
    user_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(15))                  # DUYET, TU_CHOI
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
