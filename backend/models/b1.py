"""B1: Rev (ngân sách mục tiêu), dòng Rev, lịch sử xác nhận và duyệt (spec 004)."""
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class Rev(BaseEntity, Base):
    """Rev: mỗi dự án chỉ có **một Rev chưa duyệt** (chỉ mục từng phần); Rev duyệt gần nhất là baseline (R4)."""

    __tablename__ = "revs"
    __table_args__ = (
        Index("uq_revs_open", "project_id", unique=True,
              sqlite_where=text("status != 'DA_DUYET' AND deleted_at IS NULL"),
              postgresql_where=text("status != 'DA_DUYET' AND deleted_at IS NULL")),
        Index("uq_revs_number", "project_id", "number", unique=True),
    )

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)                      # 1, 2...
    status: Mapped[str] = mapped_column(String(15), default="NHAP")   # NHAP, LAY_Y_KIEN, CHO_PM, CHO_TGD, DA_DUYET
    cycle: Mapped[int] = mapped_column(Integer, default=1)            # tăng mỗi lần bị trả về Nháp: xác nhận cũ thuộc "bản trước"
    source: Mapped[str] = mapped_column(String(10), default="blank")  # bid, excel, blank
    bid_total_at_create: Mapped[int] = mapped_column(BigInteger, default=0)   # để cảnh báo "dự toán đã đổi sau khi tạo Rev"
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    approved_by: Mapped[int | None] = mapped_column(Integer, default=None)
    loss_reason: Mapped[str | None] = mapped_column(Text, default=None)   # lý do "duyệt dù lãi âm"
    contract_value: Mapped[int | None] = mapped_column(BigInteger, default=None)   # giá trị hợp đồng tại Rev này (Rev từ B5); trống = lấy ở hợp đồng
    change_id: Mapped[int | None] = mapped_column(Integer, default=None)           # phiếu đổi ngân sách sinh ra Rev này (B5)


class RevLine(BaseEntity, Base):
    __tablename__ = "rev_lines"
    __table_args__ = (
        Index("uq_rev_lines_active", "rev_id", "project_code_id", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    rev_id: Mapped[int] = mapped_column(ForeignKey("revs.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    amount: Mapped[int] = mapped_column(BigInteger, default=0)
    note: Mapped[str | None] = mapped_column(String(500), default=None)


class RevApproval(Base):
    """Lịch sử xác nhận và duyệt. Chỉ thêm, không sửa; gắn với `cycle` của Rev lúc đó."""

    __tablename__ = "rev_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rev_id: Mapped[int] = mapped_column(ForeignKey("revs.id"), index=True)
    cycle: Mapped[int] = mapped_column(Integer)
    step: Mapped[str] = mapped_column(String(10))                     # DEPT, PM, TGD
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), default=None)
    user_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(15))                 # DONG_Y, YEU_CAU_SUA, DUYET, TU_CHOI
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
