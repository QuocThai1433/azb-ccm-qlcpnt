"""Nhật ký hoạt động (spec 000 R8, TC-G8; spec 001 mục 5, TC11).

`record()` chỉ thêm một dòng vào phiên CSDL đang mở và **không commit**: dòng nhật ký nằm trong cùng giao
dịch với thay đổi nghiệp vụ, nên không có thay đổi nào thiếu nhật ký và không có nhật ký nào của thay đổi
đã bị huỷ. Các trường nhạy cảm bị che trước khi lưu, nên mật khẩu hay mã phiên không bao giờ lọt vào đây.
"""
import json
from datetime import datetime
from typing import Any

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from ..models import AuditLog, User
from ..pagination import PageParams, escape_like, like_pattern, paginate

# Khoá bị che (so khớp không phân biệt hoa thường, ở mọi tầng lồng nhau).
SENSITIVE_KEYS = frozenset({
    "password", "password_hash", "temp_password", "new_password", "current_password",
    "token", "token_hash", "csrf_token", "session_token", "secret", "file_hash",
})
REDACTED = "***"


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: (REDACTED if str(k).lower() in SENSITIVE_KEYS else redact(v)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value


def _dump(data: dict[str, Any] | None) -> str | None:
    if data is None:
        return None
    return json.dumps(redact(data), ensure_ascii=False, default=str, sort_keys=True)


def record(db: Session, *, action: str, user_id: int | None = None, email: str | None = None,
           object_type: str | None = None, object_id: int | None = None, project_id: int | None = None,
           before: dict[str, Any] | None = None, after: dict[str, Any] | None = None,
           summary: str = "", ip: str | None = None) -> AuditLog:
    entry = AuditLog(user_id=user_id, email_snapshot=email, action=action, object_type=object_type,
                     object_id=object_id, project_id=project_id, before_json=_dump(before),
                     after_json=_dump(after), summary=summary or None, ip=ip)
    db.add(entry)
    return entry


def _loads(text: str | None):
    return None if text is None else json.loads(text)


def entry_out(entry: AuditLog, user_name: str | None) -> dict:
    return {
        "id": entry.id,
        "at": entry.at.isoformat(),
        "user_id": entry.user_id,
        "user_name": user_name,
        "email": entry.email_snapshot,
        "action": entry.action,
        "object_type": entry.object_type,
        "object_id": entry.object_id,
        "project_id": entry.project_id,
        "summary": entry.summary,
        "ip": entry.ip,
        "before": _loads(entry.before_json),
        "after": _loads(entry.after_json),
    }


def list_entries(db: Session, params: PageParams, *, allowed_project_ids: set[int] | None, user_id: int | None = None,
                 project_id: int | None = None, action: str | None = None, object_type: str | None = None,
                 date_from: datetime | None = None, date_to: datetime | None = None, q: str | None = None):
    """Danh sách nhật ký, mới nhất trước. `allowed_project_ids=None` nghĩa là xem được toàn hệ thống (QT)."""
    stmt: Select = select(AuditLog)
    if allowed_project_ids is not None:
        stmt = stmt.where(AuditLog.project_id.in_(allowed_project_ids or {-1}))
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if project_id is not None:
        stmt = stmt.where(AuditLog.project_id == project_id)
    if action:
        # "user" khớp mọi hành động bắt đầu bằng "user." (nhóm); "user.create" khớp đúng hành động đó.
        stmt = stmt.where(or_(AuditLog.action == action,
                              AuditLog.action.like(escape_like(action.rstrip(".")) + ".%", escape="\\")))
    if object_type:
        stmt = stmt.where(AuditLog.object_type == object_type)
    if date_from is not None:
        stmt = stmt.where(AuditLog.at >= date_from)
    if date_to is not None:
        stmt = stmt.where(AuditLog.at <= date_to)
    if q and q.strip():
        like = like_pattern(q.strip())
        stmt = stmt.where(or_(AuditLog.summary.ilike(like, escape="\\"), AuditLog.email_snapshot.ilike(like, escape="\\")))
    rows, total = paginate(db, stmt.order_by(AuditLog.id.desc()), params)
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({r.user_id for r in rows if r.user_id})))}
    return [entry_out(r, names.get(r.user_id)) for r in rows], total
