"""Mô-đun QLTC (spec 013): đối tác, danh mục dùng chung, bộ máy quy trình duyệt."""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, BaseEntity, UTCDateTime

_ACTIVE = {"sqlite_where": text("deleted_at IS NULL"), "postgresql_where": text("deleted_at IS NULL")}


class Partner(BaseEntity, Base):
    """Đối tác: đội thi công (DTC), nhà thầu phụ (NTP), nhà cung cấp (NCC) hoặc loại khác."""

    __tablename__ = "partners"
    __table_args__ = (Index("uq_partners_code", "code", unique=True, **_ACTIVE),)

    code: Mapped[str] = mapped_column(String(30))
    name: Mapped[str] = mapped_column(String(300))
    kind: Mapped[str] = mapped_column(String(5), default="NTP")
    address: Mapped[str | None] = mapped_column(String(500), default=None)
    tax_code: Mapped[str | None] = mapped_column(String(30), default=None)
    note: Mapped[str | None] = mapped_column(String(1000), default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Danh mục đối tượng (theo Bravo, 03/12/2026): nhóm (BET, TXD, VXD, VLK, TP...), loại, liên hệ.
    group_code: Mapped[str | None] = mapped_column(String(10), default=None, index=True)
    object_type: Mapped[str | None] = mapped_column(String(30), default=None)     # Tổ chức, Cá nhân, Hộ kinh doanh
    legal_form: Mapped[str | None] = mapped_column(String(60), default=None)       # Công ty TNHH, cổ phần...
    province: Mapped[str | None] = mapped_column(String(100), default=None)
    contact: Mapped[str | None] = mapped_column(String(200), default=None)
    phone: Mapped[str | None] = mapped_column(String(60), default=None)
    bravo_id: Mapped[int | None] = mapped_column(Integer, default=None)


class PartnerAccount(BaseEntity, Base):
    __tablename__ = "partner_accounts"

    partner_id: Mapped[int] = mapped_column(ForeignKey("partners.id"), index=True)
    account_no: Mapped[str] = mapped_column(String(50))
    bank_name: Mapped[str] = mapped_column(String(200))
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)


class CatalogItem(BaseEntity, Base):
    """Danh mục dùng chung: gói thầu, lĩnh vực, loại hợp đồng, công việc, loại thanh toán, chức vụ, PTTT, thuế, tiền tệ."""

    __tablename__ = "catalog_items"
    __table_args__ = (Index("uq_catalog_items_code", "kind", "code", unique=True, **_ACTIVE),)

    kind: Mapped[str] = mapped_column(String(20))
    code: Mapped[str] = mapped_column(String(30))
    name: Mapped[str] = mapped_column(String(300))
    value: Mapped[int | None] = mapped_column(BigInteger, default=None)   # ví dụ thuế theo phần vạn (1000 = 10%)
    note: Mapped[str | None] = mapped_column(String(500), default=None)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class ApprovalProcess(BaseEntity, Base):
    __tablename__ = "approval_processes"
    __table_args__ = (Index("uq_approval_processes_code", "code", unique=True, **_ACTIVE),)

    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(300))
    doc_type: Mapped[str] = mapped_column(String(10))      # KHKK, BCTC, HD, TT, QT
    package: Mapped[str] = mapped_column(String(10))       # mã gói thầu: XD, ME, TK, PB
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class ApprovalProcessStep(Base):
    __tablename__ = "approval_process_steps"
    __table_args__ = (Index("uq_approval_process_steps", "process_id", "seq", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    process_id: Mapped[int] = mapped_column(ForeignKey("approval_processes.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    department: Mapped[str] = mapped_column(String(100))   # bộ phận duyệt
    level: Mapped[str] = mapped_column(String(100))        # cấp bậc duyệt
    role: Mapped[str] = mapped_column(String(10))          # vai trò được duyệt
    days: Mapped[int] = mapped_column(Integer, default=1)  # số ngày xử lý
    can_return: Mapped[bool] = mapped_column(Boolean, default=True)
    return_to_seq: Mapped[int] = mapped_column(Integer, default=0)   # 0 = về người lập
    active: Mapped[bool] = mapped_column(Boolean, default=True)      # bước bị bỏ khi sửa quy trình: tắt, không xoá cứng


class ApprovalInstance(Base):
    """Một lần duyệt của một hồ sơ. Các bước được chụp lúc gửi (`approval_instance_steps`)."""

    __tablename__ = "approval_instances"
    __table_args__ = (
        Index("uq_approval_instances_live", "doc_type", "doc_id", unique=True,
              sqlite_where=text("status IN ('DANG_DUYET', 'DA_DUYET')"),
              postgresql_where=text("status IN ('DANG_DUYET', 'DA_DUYET')")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    doc_type: Mapped[str] = mapped_column(String(10))
    doc_id: Mapped[int] = mapped_column(Integer)
    doc_label: Mapped[str | None] = mapped_column(String(300), default=None)   # "TT-001 – Thanh toán đợt 1"
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), default=None, index=True)
    process_id: Mapped[int] = mapped_column(ForeignKey("approval_processes.id"))
    submitted_by: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default="DANG_DUYET")   # DANG_DUYET, DA_DUYET, TRA_VE
    current_seq: Mapped[int] = mapped_column(Integer, default=1)
    cycle: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    step_started_at: Mapped[datetime] = mapped_column(UTCDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)


class ApprovalInstanceStep(Base):
    __tablename__ = "approval_instance_steps"
    __table_args__ = (Index("uq_approval_instance_steps", "instance_id", "seq", unique=True),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey("approval_instances.id"), index=True)
    seq: Mapped[int] = mapped_column(Integer)
    department: Mapped[str] = mapped_column(String(100))
    level: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10))
    days: Mapped[int] = mapped_column(Integer, default=1)
    can_return: Mapped[bool] = mapped_column(Boolean, default=True)
    return_to_seq: Mapped[int] = mapped_column(Integer, default=0)
    user_id: Mapped[int | None] = mapped_column(Integer, default=None)   # người được chọn duyệt bước này


class ApprovalAction(Base):
    __tablename__ = "approval_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    instance_id: Mapped[int] = mapped_column(ForeignKey("approval_instances.id"), index=True)
    cycle: Mapped[int] = mapped_column(Integer)
    seq: Mapped[int] = mapped_column(Integer)                 # 0 = hành động của người gửi (gửi duyệt)
    user_id: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(10))         # GUI, DUYET, TRA_VE
    comment: Mapped[str | None] = mapped_column(Text, default=None)
    return_to_seq: Mapped[int | None] = mapped_column(Integer, default=None)
    at: Mapped[datetime] = mapped_column(UTCDateTime)


class WorkGroup(Base):
    """Nhóm của Danh mục công việc (cây nhiều cấp, theo cột `parent_code`)."""

    __tablename__ = "work_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(300))
    level: Mapped[int] = mapped_column(Integer, default=1)
    parent_code: Mapped[str | None] = mapped_column(String(30), default=None)
    cost_type: Mapped[str | None] = mapped_column(String(10), default=None)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class WorkItem(BaseEntity, Base):
    """Công việc / vật tư trong Danh mục công việc. Không xoá: chỉ ngừng dùng (`active`)."""

    __tablename__ = "work_items"
    __table_args__ = (Index("uq_work_items_code", "code", unique=True),)

    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(400))
    unit: Mapped[str | None] = mapped_column(String(30), default=None)
    group_code: Mapped[str | None] = mapped_column(String(30), default=None, index=True)
    cost_type: Mapped[str | None] = mapped_column(String(10), default=None)     # CPC, BPTC, VL, NC, MTC, BCH, TP
    item_kind: Mapped[str | None] = mapped_column(String(10), default=None)     # NVL, TB, DV
    path: Mapped[str | None] = mapped_column(String(500), default=None)
    bravo_id: Mapped[int | None] = mapped_column(Integer, default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
