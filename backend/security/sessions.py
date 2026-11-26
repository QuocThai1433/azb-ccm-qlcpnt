"""Phiên đăng nhập và CSRF.

Hết hạn theo hai mốc (spec 001 mục 4): không thao tác quá `session_idle_minutes`, hoặc quá
`session_max_hours` kể từ lúc đăng nhập. Mã phiên chỉ có ở cookie; DB giữ SHA-256 của nó.
"""
import hashlib
import hmac
import secrets
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import clock
from ..config import Settings
from ..models import User, UserSession

TOUCH_INTERVAL = timedelta(minutes=1)  # ghi `last_seen_at` tối đa mỗi phút một lần, đỡ ghi DB ở mọi yêu cầu


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User, settings: Settings) -> tuple[str, UserSession]:
    """Tạo phiên mới. Trả về (mã phiên để đặt vào cookie, bản ghi phiên). Chưa commit."""
    now = clock.now()
    token = secrets.token_urlsafe(32)
    sess = UserSession(
        token_hash=hash_token(token),
        user_id=user.id,
        csrf_token=secrets.token_urlsafe(32),
        created_at=now,
        last_seen_at=now,
        idle_expires_at=now + timedelta(minutes=settings.session_idle_minutes),
        absolute_expires_at=now + timedelta(hours=settings.session_max_hours),
    )
    db.add(sess)
    db.flush()
    return token, sess


def load_session(db: Session, token: str, settings: Settings) -> UserSession | None:
    """Tìm phiên còn hiệu lực từ mã trong cookie; hết hạn hoặc bị thu hồi thì trả None."""
    sess = db.scalar(select(UserSession).where(UserSession.token_hash == hash_token(token)))
    if sess is None or sess.revoked_at is not None:
        return None
    now = clock.now()
    if now >= sess.idle_expires_at or now >= sess.absolute_expires_at:
        return None
    if now - sess.last_seen_at >= TOUCH_INTERVAL:
        sess.last_seen_at = now
        sess.idle_expires_at = now + timedelta(minutes=settings.session_idle_minutes)
        db.commit()
    return sess


def revoke_session(db: Session, sess: UserSession) -> None:
    if sess.revoked_at is None:
        sess.revoked_at = clock.now()


def revoke_all_for_user(db: Session, user_id: int, except_id: int | None = None) -> None:
    """Thu hồi mọi phiên còn hiệu lực của một người (trừ phiên `except_id` nếu có)."""
    stmt = update(UserSession).where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
    if except_id is not None:
        stmt = stmt.where(UserSession.id != except_id)
    db.execute(stmt.values(revoked_at=clock.now()))


def verify_csrf(sess: UserSession, header_value: str | None) -> bool:
    if not header_value:
        return False
    return hmac.compare_digest(sess.csrf_token, header_value)
