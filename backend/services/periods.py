"""Kỳ của dự án: suy kỳ từ ngày, trạng thái chốt, tuần bị khoá (spec 006 mục 2, spec 008 mục 3)."""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Period, Project
from . import weeks
from .common import rule


def p1_start(project: Project) -> date:
    if project.period1_start is None:
        raise rule("period1_missing", "Dự án chưa có ngày bắt đầu kỳ 1.", "Quản trị viên hoặc PM/SM nhập ngày bắt đầu kỳ 1 (một ngày thứ Hai) ở Thông tin dự án.", 409)
    return project.period1_start


def period_of(project: Project, d: date) -> int | None:
    return weeks.period_number(p1_start(project), d)


def closed_numbers(db: Session, project_id: int) -> set[int]:
    return {p.number for p in db.scalars(select(Period).where(Period.project_id == project_id, Period.status == "DA_CHOT", Period.deleted_at.is_(None)))}


def last_closed(db: Session, project_id: int) -> int:
    nums = closed_numbers(db, project_id)
    return max(nums) if nums else 0


def is_closed_date(db: Session, project: Project, d: date) -> bool:
    k = weeks.period_number(p1_start(project), d)
    return k is not None and k in closed_numbers(db, project.id)


def locked_weeks(db: Session, project: Project, week_list: list[date]) -> set[date]:
    """Tuần thuộc kỳ đã chốt (khoá, giữ nguyên số)."""
    if project.period1_start is None:
        return set()
    closed = closed_numbers(db, project.id)
    return {w for w in week_list if (weeks.week_period(project.period1_start, w) or 0) in closed}


def current_period(project: Project, today: date) -> int | None:
    return weeks.period_number(p1_start(project), today)


def period_end(project: Project, k: int) -> date:
    return weeks.period_bounds(p1_start(project), k)[1]


def get_or_create(db: Session, project_id: int, k: int, actor_id: int | None = None) -> Period:
    p = db.scalar(select(Period).where(Period.project_id == project_id, Period.number == k))
    if p is None:
        p = Period(project_id=project_id, number=k, status="MO", created_by=actor_id, updated_by=actor_id)
        db.add(p)
        db.flush()
    return p


_ = timedelta
