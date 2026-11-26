"""Khoá đăng nhập khi sai mật khẩu liên tiếp (spec 001 mục 4, TC2).

Đếm theo email, kể cả email không có trong hệ thống, để kẻ thử không phân biệt được hai trường hợp.
"""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..config import Settings
from ..models import LoginThrottle


def _get(db: Session, key: str) -> LoginThrottle | None:
    return db.scalar(select(LoginThrottle).where(LoginThrottle.email_key == key))


def _reset(row: LoginThrottle) -> None:
    row.failed_count = 0
    row.first_failed_at = None
    row.locked_until = None


def is_locked(db: Session, key: str) -> bool:
    """Đang bị khoá? Khoá đã hết hạn thì xoá bộ đếm luôn để lần sau tính lại từ đầu."""
    row = _get(db, key)
    if row is None or row.locked_until is None:
        return False
    if clock.now() >= row.locked_until:
        _reset(row)
        db.flush()
        return False
    return True


def record_failure(db: Session, key: str, settings: Settings) -> None:
    now = clock.now()
    row = _get(db, key)
    if row is None:
        row = LoginThrottle(email_key=key, failed_count=0)
        db.add(row)
    window = timedelta(minutes=settings.login_window_minutes)
    if row.first_failed_at is None or now - row.first_failed_at > window:
        row.failed_count = 1          # cửa sổ cũ đã trôi qua, đếm lại từ lần sai này
        row.first_failed_at = now
    else:
        row.failed_count += 1
    if row.failed_count >= settings.login_max_failures:
        row.locked_until = now + timedelta(minutes=settings.login_lock_minutes)
    db.flush()


def record_success(db: Session, key: str) -> None:
    row = _get(db, key)
    if row is not None:
        _reset(row)
        db.flush()
