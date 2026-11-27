"""B5: phiếu đổi ngân sách (VO hoặc code vượt) sinh Rev mới khi được duyệt (spec 010)."""
from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime


class ChangeRequest(BaseEntity, Base):
    __tablename__ = "change_requests"
    __table_args__ = (Index("uq_change_requests_number", "project_id", "number", unique=True),)

    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(6))                       # VO, VUOT
    title: Mapped[str] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(Text)
    link_note: Mapped[str | None] = mapped_column(String(500), default=None)
    contract_delta: Mapped[int] = mapped_column(BigInteger, default=0)
    status: Mapped[str] = mapped_column(String(10), default="NHAP")    # NHAP, CHO_PM, CHO_TGD, DA_DUYET
    cycle: Mapped[int] = mapped_column(Integer, default=1)
    new_rev_id: Mapped[int | None] = mapped_column(Integer, default=None)
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    approved_by: Mapped[int | None] = mapped_column(Integer, default=None)
    loss_reason: Mapped[str | None] = mapped_column(Text, default=None)


class ChangeLine(BaseEntity, Base):
    __tablename__ = "change_lines"
    __table_args__ = (
        Index("uq_change_lines_active", "change_id", "project_code_id", unique=True,
              sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )

    change_id: Mapped[int] = mapped_column(ForeignKey("change_requests.id"), index=True)
    project_code_id: Mapped[int] = mapped_column(ForeignKey("project_cost_codes.id"))
    delta: Mapped[int] = mapped_column(BigInteger)
    note: Mapped[str | None] = mapped_column(String(500), default=None)


class ChangeApproval(Base):
    """Lịch sử duyệt, chỉ thêm, gắn `cycle` của phiếu lúc đó."""

    __tablename__ = "change_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    change_id: Mapped[int] = mapped_column(ForeignKey("change_requests.id"), index=True)
    cycle: Mapped[int] = mapped_column(Integer)
    step: Mapped[str] = mapped_column(String(10))                      # PM, TGD
    user_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(15))                  # DUYET, TU_CHOI
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    at: Mapped[datetime] = mapped_column(UTCDateTime)
