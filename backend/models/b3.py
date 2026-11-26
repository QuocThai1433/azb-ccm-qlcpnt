"""B3: kỳ, nguồn tính chi phí, dòng chi phí thực tế, kho, sản lượng (spec 006)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class Period(BaseEntity, Base):
    """Kỳ 14 ngày. Tạo khi chốt (hoặc khi cần); trạng thái MO hoặc DA_CHOT."""

    __tablename__ = "periods"
    __table_args__ = (Index("uq_periods", "project_id", "number", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="MO")
    closed_by: Mapped[int | None] = mapped_column(Integer, default=None)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


class CostSourceRule(BaseEntity, Base):
    """Nguồn được cộng vào chi phí thực tế (AC) theo code cấp 1; nguồn khác chỉ để đối chiếu."""

    __tablename__ = "cost_source_rules"
    __table_args__ = (Index("uq_cost_source_rules", "project_id", "root_code_id", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    root_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    sources: Mapped[str] = mapped_column(String(200))                    # ví dụ "BRAVO,NHAP_TAY"


class CostLine(BaseEntity, Base):
    __tablename__ = "cost_lines"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"), index=True)
    doc_type: Mapped[str] = mapped_column(String(20))                    # HOA_DON, NGHIEM_THU, CHAM_CONG, XUAT_KHO, DIEU_CHINH, KHAC
    doc_no: Mapped[str | None] = mapped_column(String(100), default=None)
    party: Mapped[str | None] = mapped_column(String(300), default=None)
    amount: Mapped[int] = mapped_column(BigInteger)                      # VND, số âm chỉ cho điều chỉnh
    description: Mapped[str | None] = mapped_column(String(1000), default=None)
    source: Mapped[str] = mapped_column(String(15))                      # NHAP_TAY, BRAVO, CONG_TRUONG, XUAT_KHO, DIEU_CHINH
    check_status: Mapped[str] = mapped_column(String(10), default="MOI")  # MOI, DA_KIEM, CAN_XEM_LAI
    check_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    checked_by: Mapped[int | None] = mapped_column(Integer, default=None)
    checked_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    adjust_of_id: Mapped[int | None] = mapped_column(ForeignKey("cost_lines.id"), default=None)
    adjust_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    work_days_milli: Mapped[int | None] = mapped_column(BigInteger, default=None)   # chấm công: số công theo đội và ngày
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("import_batches.id"), default=None)
    stock_move_id: Mapped[int | None] = mapped_column(Integer, default=None)


class StockMove(BaseEntity, Base):
    __tablename__ = "stock_moves"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    kind: Mapped[str] = mapped_column(String(5))                         # NHAP, XUAT
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    qty_milli: Mapped[int] = mapped_column(BigInteger)
    unit_price: Mapped[int] = mapped_column(BigInteger)
    doc_no: Mapped[str | None] = mapped_column(String(100), default=None)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    cost_line_id: Mapped[int | None] = mapped_column(Integer, default=None)


class OutputLine(BaseEntity, Base):
    """Sản lượng thực hiện (chưa dùng tính tiền, chuẩn bị cho EVM đợt sau)."""

    __tablename__ = "output_lines"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    party: Mapped[str | None] = mapped_column(String(300), default=None)
    qty_milli: Mapped[int] = mapped_column(BigInteger)
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
