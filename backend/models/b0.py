"""B0: hợp đồng, BOQ, dự toán dự thầu theo code, tệp đính kèm, lưu ý, phiếu bàn giao, lô nhập Excel (spec 003)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Boolean, Date, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class Contract(BaseEntity, Base):
    """Hợp đồng của dự án: 1 dự án = 1 hợp đồng (chỉ mục duy nhất theo `project_id`)."""

    __tablename__ = "contracts"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    number: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(300))
    signed_date: Mapped[date] = mapped_column(Date)
    investor: Mapped[str] = mapped_column(String(300))
    value: Mapped[int] = mapped_column(BigInteger)                 # VND chưa VAT
    vat_bp: Mapped[int | None] = mapped_column(Integer, default=None)   # VAT phần vạn, chỉ để tham khảo
    duration_days: Mapped[int | None] = mapped_column(Integer, default=None)
    completion_date: Mapped[date | None] = mapped_column(Date, default=None)
    payment_terms: Mapped[str | None] = mapped_column(Text, default=None)
    notes: Mapped[str | None] = mapped_column(Text, default=None)
    # Điều khoản tài chính theo mẫu Bravo (04/12/2026): tỷ lệ lưu phần vạn (10,5% = 1050), tạm ứng là số tiền VND.
    refund_bp: Mapped[int | None] = mapped_column(Integer, default=None)             # tỷ lệ hoàn ứng
    retention_bp: Mapped[int | None] = mapped_column(Integer, default=None)          # tỷ lệ giữ lại
    warranty_retention_bp: Mapped[int | None] = mapped_column(Integer, default=None)  # tỷ lệ giữ lại bảo hành
    payment_bp: Mapped[int | None] = mapped_column(Integer, default=None)            # tỷ lệ thanh toán
    advance_value: Mapped[int | None] = mapped_column(BigInteger, default=None)      # tạm ứng (VND)
    contract_end_date: Mapped[date | None] = mapped_column(Date, default=None)       # ngày kết thúc hợp đồng
    liquidation_date: Mapped[date | None] = mapped_column(Date, default=None)        # ngày thanh lý
    guarantee_end_date: Mapped[date | None] = mapped_column(Date, default=None)      # ngày kết thúc bảo lãnh


class BoqLine(BaseEntity, Base):
    """Dòng BOQ. Nhóm (`is_group`) chỉ có tên; thành tiền của nhóm luôn tính từ các dòng con khi hiển thị."""

    __tablename__ = "boq_lines"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("boq_lines.id"), default=None, index=True)
    level: Mapped[int] = mapped_column(Integer, default=1)          # 1 đến 3
    seq: Mapped[str] = mapped_column(String(30), default="")        # số thứ tự, ví dụ "1.2.3"
    item: Mapped[str] = mapped_column(String(500))
    is_group: Mapped[bool] = mapped_column(Boolean, default=False)
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    qty_milli: Mapped[int] = mapped_column(BigInteger, default=0)   # khối lượng, phần nghìn
    unit_price: Mapped[int] = mapped_column(BigInteger, default=0)  # đơn giá VND
    amount: Mapped[int] = mapped_column(BigInteger, default=0)      # = khối lượng × đơn giá, hệ thống tính
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class BidEstimate(BaseEntity, Base):
    """Dự toán dự thầu theo code: (nút mã chi phí của dự án, số tiền, ghi chú)."""

    __tablename__ = "bid_estimates"
    __table_args__ = (
        Index("uq_bid_estimates_active", "project_id", "project_code_id", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    amount: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(String(500), default=None)


class Attachment(BaseEntity, Base):
    """Tệp đính kèm (R10): lưu ngoài thư mục web, tên ngẫu nhiên, có mã băm SHA-256."""

    __tablename__ = "attachments"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    owner_type: Mapped[str] = mapped_column(String(30), default="handover")   # nơi gắn: handover, ncr...
    owner_id: Mapped[int | None] = mapped_column(Integer, default=None)
    kind: Mapped[str] = mapped_column(String(30))                              # HOP_DONG, BAN_VE, BOQ, DU_TOAN, KHAC
    original_name: Mapped[str] = mapped_column(String(300))
    stored_name: Mapped[str] = mapped_column(String(64), unique=True)
    size: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    content_type: Mapped[str] = mapped_column(String(100))
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    # Đính kèm bằng đường link (28/11/2026): có url thì không có tệp; stored_name = "link-<ngẫu nhiên>", size 0.
    url: Mapped[str | None] = mapped_column(String(2000), default=None)
    link_kinds: Mapped[str | None] = mapped_column(String(100), default=None)   # nhiều loại (link hoặc tệp tích nhiều loại): "HOP_DONG,BOQ,..."


class HandoverNote(BaseEntity, Base):
    """Lưu ý quan trọng khi bàn giao."""

    __tablename__ = "handover_notes"

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    content: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(10), default="TB")   # THAP, TB, CAO


class Handover(BaseEntity, Base):
    """Phiếu bàn giao. Mỗi dự án chỉ có một phiếu đang mở (NHAP hoặc DA_GUI), bảo đảm bằng chỉ mục từng phần."""

    __tablename__ = "handovers"
    __table_args__ = (
        Index("uq_handovers_open", "project_id", unique=True,
              sqlite_where=text("status IN ('NHAP', 'DA_GUI') AND deleted_at IS NULL"),
              postgresql_where=text("status IN ('NHAP', 'DA_GUI') AND deleted_at IS NULL")),
    )

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), default="NHAP")       # NHAP, DA_GUI, DA_NHAN
    no_notes: Mapped[bool] = mapped_column(Boolean, default=False)       # đã chọn "Không có lưu ý"
    sent_by: Mapped[int | None] = mapped_column(Integer, default=None)
    sent_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    decided_by: Mapped[int | None] = mapped_column(Integer, default=None)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    return_reason: Mapped[str | None] = mapped_column(Text, default=None)


class ImportGroup(BaseEntity, Base):
    """Lô nhập chung nhiều dự án (spec 021): một tệp Excel, nhiều lô con (`ImportBatch.group_id`), tệp gốc lưu một lần."""

    __tablename__ = "import_groups"

    kind: Mapped[str] = mapped_column(String(30))
    source: Mapped[str | None] = mapped_column(String(30), default=None)
    filename: Mapped[str] = mapped_column(String(300))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    rows: Mapped[int] = mapped_column(Integer, default=0)
    project_count: Mapped[int] = mapped_column(Integer, default=0)
    stored_name: Mapped[str | None] = mapped_column(String(64), default=None)


class ImportBatch(BaseEntity, Base):
    """Lô nhập từ Excel (BOQ, dự toán, Rev, kế hoạch, chi phí thực tế...). Giữ mã băm để cảnh báo nhập lại cùng tệp."""

    __tablename__ = "import_batches"

    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None, index=True)
    kind: Mapped[str] = mapped_column(String(30))
    source: Mapped[str | None] = mapped_column(String(30), default=None)
    filename: Mapped[str] = mapped_column(String(300))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    rows: Mapped[int] = mapped_column(Integer, default=0)
    stored_name: Mapped[str | None] = mapped_column(String(64), default=None)   # tệp gốc lưu để truy vết (R10)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("import_groups.id"), default=None, index=True)   # lô chung nhiều dự án (spec 021)
