"""Hợp đồng và phụ lục hợp đồng thầu phụ (spec 016). Hợp đồng (`kind='HD'`) và phụ lục (`kind='PL'`, có `parent_id`) dùng
chung một bảng. Thành tiền, giá trị, tổng không lưu mà tính khi đọc (TC-G6). Trạng thái suy từ lần duyệt của spec 013."""
from datetime import date

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class Subcontract(BaseEntity, Base):
    __tablename__ = "subcontracts"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    kind: Mapped[str] = mapped_column(String(2))                          # HD hoặc PL
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("subcontracts.id"), default=None, index=True)
    number: Mapped[str] = mapped_column(String(80))
    doc_date: Mapped[date] = mapped_column(Date)
    package: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(String(1000))                    # nội dung hợp đồng / nội dung phụ lục
    fields_csv: Mapped[str | None] = mapped_column(String(200), default=None)    # lĩnh vực (nhiều mã, cách nhau dấu phẩy)
    works_csv: Mapped[str | None] = mapped_column(String(300), default=None)     # công việc (nhiều mã)
    contract_type: Mapped[str | None] = mapped_column(String(30), default=None)  # chỉ hợp đồng; phụ lục lấy từ hợp đồng
    partner_id: Mapped[int | None] = mapped_column(ForeignKey("partners.id"), default=None)   # chỉ hợp đồng
    account_id: Mapped[int | None] = mapped_column(ForeignKey("partner_accounts.id"), default=None)
    signer_name: Mapped[str | None] = mapped_column(String(200), default=None)
    signer_title: Mapped[str | None] = mapped_column(String(30), default=None)
    auth_no: Mapped[str | None] = mapped_column(String(100), default=None)
    auth_date: Mapped[date | None] = mapped_column(Date, default=None)
    currency: Mapped[str] = mapped_column(String(10), default="VND")
    by_actual: Mapped[bool] = mapped_column(Boolean, default=False)       # giá trị theo thực tế thi công
    tax_code: Mapped[str | None] = mapped_column(String(10), default=None)
    warranty_bp: Mapped[int] = mapped_column(Integer, default=0)          # % bảo hành theo phần vạn (5% = 500)
    warranty_months: Mapped[int | None] = mapped_column(Integer, default=None)
    adjustment: Mapped[int] = mapped_column(BigInteger, default=0)        # phụ lục: giá trị điều chỉnh (+/-), chưa VAT
    can_pay: Mapped[bool] = mapped_column(Boolean, default=False)         # phụ lục: được lập thanh toán
    adjust_terms: Mapped[bool] = mapped_column(Boolean, default=False)    # phụ lục: có điều chỉnh phương thức thanh toán
    process_id: Mapped[int | None] = mapped_column(ForeignKey("approval_processes.id"), default=None)
    # Trường 27–33 (hợp đồng) / 32–38 (phụ lục): phòng CCM nhập sau khi nhận bản cứng
    handling_dept: Mapped[str | None] = mapped_column(String(200), default=None)
    received_date: Mapped[date | None] = mapped_column(Date, default=None)
    from_date: Mapped[date | None] = mapped_column(Date, default=None)
    to_date: Mapped[date | None] = mapped_column(Date, default=None)
    hardcopy_note: Mapped[str | None] = mapped_column(String(200), default=None)     # trình ký file cứng
    distribution: Mapped[str | None] = mapped_column(String(300), default=None)
    distribution_date: Mapped[date | None] = mapped_column(Date, default=None)


class SubcontractLine(BaseEntity, Base):
    """Dòng bảng đơn giá khối lượng (Phụ lục A) của một hợp đồng hoặc phụ lục."""

    __tablename__ = "subcontract_lines"
    __table_args__ = (Index("uq_subcontract_lines_seq", "owner_id", "seq", unique=True, **_ACTIVE),)

    owner_id: Mapped[int] = mapped_column(ForeignKey("subcontracts.id"), index=True)
    seq: Mapped[str] = mapped_column(String(30))
    item: Mapped[str] = mapped_column(String(500))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)         # khối lượng theo phần nghìn
    unit_price: Mapped[int] = mapped_column(BigInteger, default=0)
    formula: Mapped[str | None] = mapped_column(String(300), default=None)   # "Tự áp công thức": =[1]*0.07


class PaymentTerm(BaseEntity, Base):
    """Phương thức thanh toán của hợp đồng (hoặc của phụ lục có điều chỉnh)."""

    __tablename__ = "payment_terms"

    owner_id: Mapped[int] = mapped_column(ForeignKey("subcontracts.id"), index=True)
    method: Mapped[str] = mapped_column(String(30))                       # mã danh mục PTTT
    percent_bp: Mapped[int] = mapped_column(Integer, default=0)
    days: Mapped[int] = mapped_column(Integer, default=0)
    guarantee: Mapped[bool] = mapped_column(Boolean, default=False)
