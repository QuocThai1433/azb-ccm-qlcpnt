"""Đồng hồ của ứng dụng.

Mọi nơi cần "bây giờ" phải gọi `clock.now()` (không gọi `datetime.now()` rải rác) để test thay được
bằng đồng hồ giả, kiểm các tiêu chí về thời gian như khoá đăng nhập và hết phiên.
Thời điểm luôn là UTC có múi giờ; giao diện đổi sang Asia/Ho_Chi_Minh khi hiển thị.
"""
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

_override: Callable[[], datetime] | None = None
VN_TZ = timezone(timedelta(hours=7))   # Asia/Ho_Chi_Minh (không có giờ mùa hè)


def now() -> datetime:
    if _override is not None:
        return _override()
    return datetime.now(timezone.utc)


def today():
    """Ngày hôm nay theo giờ Việt Nam (dùng cho 'không nhập ngày ở tương lai', chốt kỳ...)."""
    return now().astimezone(VN_TZ).date()


def set_clock(fn: Callable[[], datetime]) -> None:
    global _override
    _override = fn


def reset_clock() -> None:
    global _override
    _override = None


class FakeClock:
    """Đồng hồ giả cho test: đứng yên cho tới khi `advance()`."""

    def __init__(self, start: datetime | None = None):
        self.current = start or datetime(2026, 12, 1, 8, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> datetime:
        self.current = self.current + timedelta(**kwargs)
        return self.current
