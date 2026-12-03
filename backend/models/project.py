"""Dự án (spec 002 mục 2). Trạng thái do dịch vụ chuyển trạng thái đổi, không có API nhận trường `status`."""
from datetime import date, datetime

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..cost_codes import (NCR_DAYS_DEFAULT, PROJECT_CODE_MAX, STATUS_HANDOVER, THRESHOLD_DEFAULT_BP)
from .base import Base, BaseEntity, UTCDateTime


class Project(BaseEntity, Base):
    __tablename__ = "projects"

    code: Mapped[str] = mapped_column(String(PROJECT_CODE_MAX), unique=True)
    code_key: Mapped[str] = mapped_column(String(PROJECT_CODE_MAX), unique=True)   # mã casefold, so khớp không phân biệt hoa thường
    name: Mapped[str] = mapped_column(String(300))
    location: Mapped[str | None] = mapped_column(String(300), default=None)
    investor: Mapped[str | None] = mapped_column(String(300), default=None)
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    end_date: Mapped[date | None] = mapped_column(Date, default=None)
    # Ngày hoàn thành theo kế hoạch chốt hợp đồng (ghi một lần, không đổi khi dời hạn): mốc để tính vượt/trễ tiến độ.
    end_baseline: Mapped[date | None] = mapped_column(Date, default=None)
    # Lần dời ngày hoàn thành dự kiến gần nhất (dự án trễ): hệ thống tự ghi khi đổi sang ngày muộn hơn.
    end_moved_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    end_moved_from: Mapped[date | None] = mapped_column(Date, default=None)
    end_moved_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    # Ảnh đại diện (03/12/2026): tên tệp đã lưu (ngẫu nhiên, ngoài thư mục web), đuôi png/jpg và thời điểm đổi (làm mã `?v=` chống giữ bản cũ).
    cover_stored: Mapped[str | None] = mapped_column(String(64), default=None)
    cover_ext: Mapped[str | None] = mapped_column(String(8), default=None)
    cover_at: Mapped[datetime | None] = mapped_column(UTCDateTime, default=None)
    # PM/SM phụ trách chính; người này cũng có dòng vai trò PM ở dự án (quyết định D1).
    pm_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), default=None)
    period1_start: Mapped[date | None] = mapped_column(Date, default=None)   # phải là thứ Hai (R6)
    # Ngưỡng lưu số nguyên "phần vạn": 5,00 % = 500 (D2).
    threshold5_bp: Mapped[int] = mapped_column(Integer, default=THRESHOLD_DEFAULT_BP)
    threshold6_bp: Mapped[int] = mapped_column(Integer, default=THRESHOLD_DEFAULT_BP)
    ncr_explain_days: Mapped[int] = mapped_column(Integer, default=NCR_DAYS_DEFAULT)
    status: Mapped[str] = mapped_column(String(20), default=STATUS_HANDOVER)
