"""Phụ thuộc xác thực dùng cho route.

- `require_user`: bắt buộc đã đăng nhập, đã đổi mật khẩu tạm, và (với yêu cầu ghi) có CSRF hợp lệ.
- `require_user_allow_pending`: như trên nhưng cho phép người đang bị buộc đổi mật khẩu
  (chỉ dùng cho /auth/me, /auth/change-password, /auth/logout).
"""
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from .config import Settings
from .deps import get_db, get_settings
from .errors import AppError
from .models import User, UserSession
from .security import sessions

SESSION_COOKIE = "ccm_session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_HEADER = "X-CSRF-Token"


@dataclass
class AuthContext:
    user: User
    session: UserSession


def _resolve(request: Request, db: Session, settings: Settings) -> AuthContext:
    token = request.cookies.get(SESSION_COOKIE)
    sess = sessions.load_session(db, token, settings) if token else None
    if sess is None:
        raise AppError.from_key("unauthorized", status=401)
    user = db.get(User, sess.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise AppError.from_key("unauthorized", status=401)
    if request.method not in SAFE_METHODS and not sessions.verify_csrf(sess, request.headers.get(CSRF_HEADER)):
        raise AppError.from_key("csrf", status=403)
    return AuthContext(user=user, session=sess)


def require_user_allow_pending(request: Request, db: Session = Depends(get_db),
                               settings: Settings = Depends(get_settings)) -> AuthContext:
    return _resolve(request, db, settings)


def require_user(request: Request, db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)) -> AuthContext:
    ctx = _resolve(request, db, settings)
    if ctx.user.must_change_password:
        raise AppError.from_key("password_change_required", status=403)
    return ctx
