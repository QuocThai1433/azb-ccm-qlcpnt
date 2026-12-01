"""Quyết toán hợp đồng thầu phụ (spec 018). Mỗi hợp đồng có tối đa một hồ sơ quyết toán. Mọi tổng không lưu, tính khi đọc;
trạng thái suy từ lần duyệt của spec 013."""
from datetime import date

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class ContractSettlement(BaseEntity, Base):
    __tablename__ = "contract_settlements"
    __table_args__ = (Index("uq_contract_settlements_contract", "contract_id", unique=True, **_ACTIVE),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("subcontracts.id"))
    number: Mapped[str] = mapped_column(String(80))
    doc_date: Mapped[date] = mapped_column(Date)
    package: Mapped[str] = mapped_column(String(10))
    signer_name: Mapped[str | None] = mapped_column(String(200), default=None)     # đại diện ký quyết toán (mặc định theo hợp đồng)
    signer_title: Mapped[str | None] = mapped_column(String(30), default=None)
    auth_no: Mapped[str | None] = mapped_column(String(100), default=None)
    auth_date: Mapped[date | None] = mapped_column(Date, default=None)
    guarantee: Mapped[bool] = mapped_column(Boolean, default=False)                # có bảo lãnh bảo hành (thay cho giữ lại)
    warranty_start: Mapped[date | None] = mapped_column(Date, default=None)        # ngày nghiệm thu bàn giao
    process_id: Mapped[int | None] = mapped_column(ForeignKey("approval_processes.id"), default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)


class ContractSettlementLine(BaseEntity, Base):
    """Dòng bill quyết toán, tải từ đợt thanh toán cuối. Không có chức năng xoá dòng."""

    __tablename__ = "contract_settlement_lines"
    __table_args__ = (Index("uq_contract_settlement_lines_seq", "settlement_id", "seq", unique=True, **_ACTIVE),)

    settlement_id: Mapped[int] = mapped_column(ForeignKey("contract_settlements.id"), index=True)
    seq: Mapped[str] = mapped_column(String(30))
    item: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    contract_qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)
    unit_price: Mapped[int] = mapped_column(BigInteger, default=0)
    work_qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)             # khối lượng quyết toán
    formula: Mapped[str | None] = mapped_column(String(300), default=None)
    locked: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
