"""Giới hạn số lần nộp đăng ký theo địa chỉ máy (spec 009, TC8).

Đếm **mọi lần nộp được nhận**, kể cả lần sau đó bị báo lỗi, vì email đăng ký có thể bịa vô hạn nên không đếm
theo email được. Chỉ tin địa chỉ máy mà máy chủ thấy (`request.client.host`), không đọc `X-Forwarded-For`.
"""
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import clock
from ..errors import AppError
from ..models import RegistrationAttempt

WINDOW = timedelta(hours=1)
KEEP = timedelta(hours=24)


def check_and_record(db: Session, ip: str | None, max_per_hour: int) -> None:
    """Ghi một lần nộp mới, hoặc báo 429 nếu địa chỉ này đã nộp đủ số lần trong giờ qua."""
    now = clock.now()
    key = ip or "unknown"
    db.execute(delete(RegistrationAttempt).where(RegistrationAttempt.at < now - KEEP))   # dọn dòng cũ
    used = db.scalar(select(func.count()).select_from(RegistrationAttempt).where(
        RegistrationAttempt.ip == key, RegistrationAttempt.at > now - WINDOW)) or 0
    if used >= max_per_hour:
        db.commit()
        raise AppError.from_key("register_rate_limited", status=429)
    db.add(RegistrationAttempt(ip=key, at=now))
    db.commit()   # lần nộp lỗi sau đó vẫn phải được tính
