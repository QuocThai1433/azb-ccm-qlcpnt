"""B2: kế hoạch chi tiết theo lá × tuần, kế hoạch cung ứng, phiên bản và duyệt (spec 005, 008)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class PlanVersion(BaseEntity, Base):
    """Phiên bản KH chi tiết v1, v2... Chỉ **một** phiên bản đang mở (NHAP hoặc CHO_PM) mỗi dự án."""

    __tablename__ = "plan_versions"
    __table_args__ = (
        Index("uq_plan_versions_open", "project_id", unique=True,
              sqlite_where=text("status IN ('NHAP', 'CHO_PM') AND deleted_at IS NULL"),
              postgresql_where=text("status IN ('NHAP', 'CHO_PM') AND deleted_at IS NULL")),
        # Chỉ tính bản chưa xoá: bỏ nháp v2 rồi thì bản mới lại là v2 (lão đại dặn 27/11/2026).
        Index("uq_plan_versions_number", "project_id", "number", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="NHAP")     # NHAP, CHO_PM, DA_DUYET
    based_rev_id: Mapped[int] = mapped_column(ForeignKey("revs.id"))
    extra_weeks: Mapped[int] = mapped_column(Integer, default=0)        # số tuần thêm ngoài lịch mặc định
    reason: Mapped[str | None] = mapped_column(Text, default=None)       # lý do chỉnh (008)
    link_note: Mapped[str | None] = mapped_column(String(300), default=None)   # kỳ, báo cáo hoặc NCR liên quan (008)
    submitted_by: Mapped[int | None] = mapped_column(Integer, default=None)
    approved_by: Mapped[int | None] = mapped_column(Integer, default=None)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    reject_reason: Mapped[str | None] = mapped_column(Text, default=None)


class PlanCell(BaseEntity, Base):
    __tablename__ = "plan_cells"
    __table_args__ = (Index("uq_plan_cells", "version_id", "project_code_id", "week_start", unique=True),)

    version_id: Mapped[int] = mapped_column(ForeignKey("plan_versions.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    week_start: Mapped[date] = mapped_column(Date)                       # thứ Hai của tuần
    amount: Mapped[int] = mapped_column(BigInteger, default=0)


class SupplyLine(BaseEntity, Base):
    __tablename__ = "supply_lines"

    version_id: Mapped[int] = mapped_column(ForeignKey("plan_versions.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))                        # THAU_PHU, CO_GIOI, THIET_BI, VAT_TU
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    description: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)
    week_start: Mapped[date | None] = mapped_column(Date, default=None)
    supplier: Mapped[str | None] = mapped_column(String(300), default=None)
    note: Mapped[str | None] = mapped_column(String(500), default=None)


class PlanApproval(Base):
    __tablename__ = "plan_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("plan_versions.id"), index=True)
    user_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(10))                    # GUI, DUYET, TU_CHOI
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
