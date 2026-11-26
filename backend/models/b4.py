"""B4: báo cáo kỳ bất biến, cờ VO, NCR (spec 007)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class PeriodReport(Base):
    """Báo cáo kỳ sinh khi chốt và **không bao giờ đổi** (không có đường sửa)."""

    __tablename__ = "period_reports"
    __table_args__ = (Index("uq_period_reports", "project_id", "period_number", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    period_number: Mapped[int] = mapped_column(Integer)
    rev_id: Mapped[int] = mapped_column(ForeignKey("revs.id"))
    plan_version_id: Mapped[int] = mapped_column(ForeignKey("plan_versions.id"))
    threshold5_bp: Mapped[int] = mapped_column(Integer)
    threshold6_bp: Mapped[int] = mapped_column(Integer)
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime)
    generated_by: Mapped[int] = mapped_column(Integer)


class ReportRow(Base):
    __tablename__ = "report_rows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("period_reports.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    code: Mapped[str] = mapped_column(String(30))
    name: Mapped[str] = mapped_column(String(300))
    level: Mapped[int] = mapped_column(Integer)
    parent_code_id: Mapped[int | None] = mapped_column(Integer, default=None)
    bac: Mapped[int] = mapped_column(BigInteger)
    pv_period: Mapped[int] = mapped_column(BigInteger)
    pv_cum: Mapped[int] = mapped_column(BigInteger)
    ac_period: Mapped[int] = mapped_column(BigInteger)
    ac_cum: Mapped[int] = mapped_column(BigInteger)
    ac_unchecked_cum: Mapped[int] = mapped_column(BigInteger)
    level_name: Mapped[str] = mapped_column(String(10))                  # ON, CHU_Y, VUOT
    vo_flag: Mapped[bool] = mapped_column(Boolean, default=False)


class VoFlag(BaseEntity, Base):
    """Cờ "VO chờ xử lý" trên code cấp 1 (lối vào nhánh ⑤ trước khi có B5)."""

    __tablename__ = "vo_flags"
    __table_args__ = (Index("uq_vo_flags", "project_id", "project_code_id", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    note: Mapped[str | None] = mapped_column(String(500), default=None)


class Ncr(BaseEntity, Base):
    __tablename__ = "ncrs"
    __table_args__ = (Index("uq_ncrs_number", "project_id", "seq", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    number: Mapped[str] = mapped_column(String(60))                      # NCR-<mã dự án>-001
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    period_number: Mapped[int] = mapped_column(Integer)
    bac: Mapped[int] = mapped_column(BigInteger)
    ac: Mapped[int] = mapped_column(BigInteger)
    fc: Mapped[int] = mapped_column(BigInteger)
    ov_text: Mapped[str] = mapped_column(String(20))
    cause: Mapped[str | None] = mapped_column(Text, default=None)
    action: Mapped[str | None] = mapped_column(Text, default=None)
    due_date: Mapped[date] = mapped_column(Date)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), default=None)
    status: Mapped[str] = mapped_column(String(15), default="MO")        # MO, DA_GIAI_TRINH, DONG
    conclusion: Mapped[str | None] = mapped_column(String(20), default=None)
    ref_ncr_id: Mapped[int | None] = mapped_column(Integer, default=None)
    closed_by: Mapped[int | None] = mapped_column(Integer, default=None)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


class NcrEvent(Base):
    __tablename__ = "ncr_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ncr_id: Mapped[int] = mapped_column(ForeignKey("ncrs.id"), index=True)
    user_id: Mapped[int | None] = mapped_column(Integer, default=None)
    text: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
