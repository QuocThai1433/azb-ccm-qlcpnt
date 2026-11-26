"""Lịch tuần, kỳ và tháng (spec 005 mục 2, spec 000 R6). Toàn hàm thuần, dễ test.

- Tuần: thứ Hai đến Chủ nhật. Kỳ: 14 ngày liền nhau, kỳ 1 bắt đầu từ ngày bắt đầu kỳ 1 của dự án (luôn là thứ Hai).
- Một tuần tính vào tháng chứa **ngày thứ Hai** của tuần đó.
"""
from collections import defaultdict
from datetime import date, timedelta

PERIOD_DAYS = 14


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


def is_monday(d: date) -> bool:
    return d.weekday() == 0


def schedule(start: date, end: date, extra_weeks: int = 0) -> list[date]:
    """Các thứ Hai từ tuần chứa ngày khởi công đến tuần chứa ngày hoàn thành, cộng thêm `extra_weeks` tuần."""
    first, last = monday_of(start), monday_of(end)
    if last < first:
        last = first
    weeks, cur = [], first
    while cur <= last + timedelta(weeks=extra_weeks):
        weeks.append(cur)
        cur += timedelta(weeks=1)
    return weeks


def period_number(p1_start: date, d: date) -> int | None:
    """Kỳ chứa ngày `d` (1, 2, 3...). Ngày trước kỳ 1 thì trả về None."""
    delta = (d - p1_start).days
    return None if delta < 0 else delta // PERIOD_DAYS + 1


def period_bounds(p1_start: date, k: int) -> tuple[date, date]:
    start = p1_start + timedelta(days=(k - 1) * PERIOD_DAYS)
    return start, start + timedelta(days=PERIOD_DAYS - 1)


def week_period(p1_start: date, week_start: date) -> int | None:
    return period_number(p1_start, week_start)


def month_key(week_start: date) -> str:
    return f"{week_start.year:04d}-{week_start.month:02d}"


def aggregate(values: dict[date, int], mode: str, p1_start: date | None = None) -> dict[str, int]:
    """Gộp số tiền theo tuần (khoá = ngày ISO), kỳ ("K1", "K2"...) hoặc tháng ("2026-11"). Tổng luôn bằng nhau."""
    out: dict[str, int] = defaultdict(int)
    for week, amount in values.items():
        if mode == "week":
            key = week.isoformat()
        elif mode == "month":
            key = month_key(week)
        elif mode == "period":
            k = week_period(p1_start, week) if p1_start else None
            key = f"K{k}" if k else "K0"
        else:
            raise ValueError(mode)
        out[key] += amount
    return dict(out)
