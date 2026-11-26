"""Đăng nhập, đổi mật khẩu (spec 001 mục 4)."""
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..config import Settings
from ..errors import AppError
from ..models import User, UserSession, normalize_email
from ..security import passwords, sessions, throttle
from . import audit, registration


@dataclass
class LoginResult:
    user: User
    token: str
    session: UserSession


def _reject_login(db: Session, settings: Settings, key: str, ip: str | None, *, count: bool,
                  action: str, summary: str):
    """Mọi lý do đăng nhập hỏng đều trả đúng một câu, để không lộ email có tồn tại hay không (TC1)."""
    if count:
        throttle.record_failure(db, key, settings)
    audit.record(db, action=action, email=key, ip=ip, summary=summary)
    db.commit()
    raise AppError.from_key("invalid_credentials", status=401)


def authenticate(db: Session, settings: Settings, email: str, password: str, ip: str | None = None) -> LoginResult:
    key = normalize_email(email)

    # Đang bị khoá thì từ chối ngay, KHÔNG kiểm mật khẩu: đúng mật khẩu cũng không vào được (TC2).
    if throttle.is_locked(db, key):
        _reject_login(db, settings, key, ip, count=False, action="auth.login_blocked",
                      summary="Đăng nhập bị chặn vì tài khoản đang bị khoá tạm")

    user = db.scalar(select(User).where(User.email == key))
    usable = user is not None and user.is_active and user.deleted_at is None
    if not usable:
        if user is None:
            # Email chưa có tài khoản: có thể là yêu cầu đăng ký đang chờ hoặc bị từ chối (spec 009, TC6).
            # Chỉ khi mật khẩu đúng mới báo trạng thái; sai hoặc email lạ vẫn ra câu chung bên dưới.
            pending_state = registration.login_state(db, key, password)
            if pending_state is not None:
                audit.record(db, action=f"auth.login_{pending_state}", email=key, ip=ip,
                             summary="Đăng nhập khi yêu cầu đăng ký chưa được chấp nhận")
                db.commit()
                raise AppError.from_key(f"registration_{pending_state}", status=403)
        else:
            passwords.verify_dummy(password)  # tốn thời gian như thật, không lộ tài khoản bị vô hiệu qua độ trễ
        password_ok = False
    else:
        password_ok = passwords.verify_password(password, user.password_hash)
    if not password_ok:
        _reject_login(db, settings, key, ip, count=True, action="auth.login_failed", summary="Đăng nhập thất bại")

    throttle.record_success(db, key)
    if passwords.needs_rehash(user.password_hash):
        user.password_hash = passwords.hash_password(password)  # nâng tham số băm khi người dùng đăng nhập
    user.last_login_at = clock.now()
    token, sess = sessions.create_session(db, user, settings)
    audit.record(db, action="auth.login", user_id=user.id, email=user.email, object_type="user",
                 object_id=user.id, ip=ip, summary="Đăng nhập thành công")
    db.commit()
    return LoginResult(user=user, token=token, session=sess)


def logout(db: Session, user: User, sess: UserSession, ip: str | None = None) -> None:
    sessions.revoke_session(db, sess)
    audit.record(db, action="auth.logout", user_id=user.id, email=user.email, object_type="user",
                 object_id=user.id, ip=ip, summary="Đăng xuất")
    db.commit()


def change_password(db: Session, settings: Settings, user: User, sess: UserSession,
                    current_password: str, new_password: str, ip: str | None = None) -> None:
    if not passwords.verify_password(current_password, user.password_hash):
        raise AppError.from_key("wrong_current_password", fields={"current_password": "Mật khẩu hiện tại chưa đúng."})
    problems = passwords.validate_policy(new_password, user.email, settings.password_min_length)
    if new_password == current_password:
        problems.append("Mật khẩu mới phải khác mật khẩu hiện tại.")
    if problems:
        raise AppError.from_key("password_policy", status=422, fields={"new_password": " ".join(problems)})

    user.password_hash = passwords.hash_password(new_password)
    user.must_change_password = False
    sessions.revoke_all_for_user(db, user.id, except_id=sess.id)  # các phiên khác phải đăng nhập lại (TC5)
    audit.record(db, action="auth.change_password", user_id=user.id, email=user.email, object_type="user",
                 object_id=user.id, ip=ip, summary="Đổi mật khẩu")
    db.commit()
