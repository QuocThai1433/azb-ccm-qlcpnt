"""Thanh toán (spec 017): có hợp đồng (NTP), mua hàng tập trung (MH), chi phí BCH. Thành tiền và mọi tổng không lưu, tính khi đọc;
trạng thái suy từ lần duyệt của spec 013."""
from datetime import date

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class Payment(BaseEntity, Base):
    __tablename__ = "payments"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    kind: Mapped[str] = mapped_column(String(3))                           # NTP, MH, BCH
    number: Mapped[str] = mapped_column(String(80))
    pay_date: Mapped[date] = mapped_column(Date)
    package: Mapped[str] = mapped_column(String(10))
    contract_id: Mapped[int | None] = mapped_column(ForeignKey("subcontracts.id"), default=None, index=True)   # NTP có hợp đồng
    partner_id: Mapped[int | None] = mapped_column(ForeignKey("partners.id"), default=None)
    request_no: Mapped[int] = mapped_column(Integer, default=1)            # yêu cầu thanh toán số
    works_csv: Mapped[str | None] = mapped_column(String(300), default=None)
    pay_type: Mapped[str] = mapped_column(String(30), default="01")        # mã danh mục LOAI_TT
    advance_value: Mapped[int | None] = mapped_column(BigInteger, default=None)    # None = tự theo hợp đồng
    recoup_value: Mapped[int | None] = mapped_column(BigInteger, default=None)     # None = tự tính
    prev_total_manual: Mapped[int | None] = mapped_column(BigInteger, default=None)   # MH, BCH đợt đầu: số liệu kế toán
    custodian_user_id: Mapped[int | None] = mapped_column(Integer, default=None)     # BCH: người giữ quỹ
    process_id: Mapped[int | None] = mapped_column(ForeignKey("approval_processes.id"), default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)


class PaymentLine(BaseEntity, Base):
    """Dòng bill (NTP) hoặc dòng chi tiết (MH, BCH). Bill không có chức năng xoá dòng."""

    __tablename__ = "payment_lines"
    __table_args__ = (Index("uq_payment_lines_seq", "payment_id", "seq", unique=True, **_ACTIVE),)

    payment_id: Mapped[int] = mapped_column(ForeignKey("payments.id"), index=True)
    seq: Mapped[str] = mapped_column(String(30))
    item: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    contract_qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)   # khối lượng hợp đồng
    unit_price: Mapped[int] = mapped_column(BigInteger, default=0)
    work_qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)       # khối lượng thi công (lũy kế)
    formula: Mapped[str | None] = mapped_column(String(300), default=None)
    amount: Mapped[int | None] = mapped_column(BigInteger, default=None)     # MH, BCH: số tiền gồm VAT
    locked: Mapped[bool] = mapped_column(Boolean, default=False)             # dòng tải từ hợp đồng/đợt trước: chỉ sửa khối lượng thi công
    note: Mapped[str | None] = mapped_column(String(500), default=None)
