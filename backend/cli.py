"""Lệnh quản trị chạy bằng dòng lệnh, không qua web.

    python -X utf8 -m backend.cli create-admin        (hoặc scripts\\create-admin.bat)

Dùng để tạo **quản trị viên đầu tiên** khi hệ thống mới cài. Không có tài khoản hay mật khẩu mặc định
nào: mật khẩu được hỏi bằng `getpass` (gõ không hiện trên màn hình, không để lại trong lịch sử lệnh) và
không bao giờ được in ra. Người được tạo bị buộc đổi mật khẩu ở lần đăng nhập đầu.
"""
import argparse
import getpass
import sys
from collections.abc import Callable

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from . import roles as R
from .config import Settings, load_dotenv_file, load_settings
from .db import make_engine, make_session_factory, session_scope
from .errors import AppError
from .models import RoleAssignment, User, normalize_email
from .security import passwords
from .services import audit
from .services.users import EMAIL_RE, active_admin_ids


def create_first_admin(db: Session, settings: Settings, email: str, full_name: str, password: str,
                       force: bool = False) -> User:
    if active_admin_ids(db) and not force:
        raise AppError.from_key("admin_exists", status=409)
    key = normalize_email(email)
    if not EMAIL_RE.match(key) or len(key) > 254:
        raise AppError.from_key("email_invalid", status=422)
    name = full_name.strip()
    if not name:
        raise AppError.from_key("validation", status=422, fields={"full_name": "Họ tên là bắt buộc."})
    if db.query(User).filter(User.email == key).first() is not None:
        raise AppError.from_key("email_taken", status=409)
    problems = passwords.validate_policy(password, key, settings.password_min_length)
    if problems:
        raise AppError.from_key("password_policy", status=422, fields={"password": " ".join(problems)})
    user = User(email=key, full_name=name, password_hash=passwords.hash_password(password),
                must_change_password=True, is_active=True)
    db.add(user)
    db.flush()
    db.add(RoleAssignment(user_id=user.id, project_id=None, role=R.QT, granted_by=None))
    audit.record(db, action="admin.create_first", email=key, object_type="user", object_id=user.id,
                 summary="Tạo quản trị viên bằng lệnh dòng lệnh")
    db.commit()
    return user


def main(argv: list[str] | None = None, *, settings: Settings | None = None,
         read_password: Callable[[str], str] = getpass.getpass,
         read_text: Callable[[str], str] = input, out: Callable[[str], None] = print) -> int:
    parser = argparse.ArgumentParser(prog="backend.cli", description="Lệnh quản trị CCM")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("create-admin", help="Tạo quản trị viên đầu tiên")
    p.add_argument("--email", help="Email đăng nhập (bỏ qua thì được hỏi)")
    p.add_argument("--name", help="Họ tên (bỏ qua thì được hỏi)")
    p.add_argument("--force", action="store_true", help="Cho phép tạo thêm khi đã có quản trị viên")
    args = parser.parse_args(argv)

    settings = settings or load_settings()
    email = args.email or read_text("Email quản trị viên: ")
    name = args.name or read_text("Họ tên: ")
    password = read_password("Mật khẩu tạm (gõ không hiện): ")
    if password != read_password("Nhập lại mật khẩu tạm: "):
        out("Hai lần nhập mật khẩu không giống nhau. Chạy lại lệnh.")
        return 1

    engine = make_engine(settings.database_url)
    try:
        with session_scope(make_session_factory(engine)) as db:
            user = create_first_admin(db, settings, email, name, password, force=args.force)
            created_email = user.email
    except AppError as err:
        out(err.message)
        for detail in err.fields.values():
            out(f"  - {detail}")
        if err.how_to_fix:
            out(err.how_to_fix)
        return 1
    except OperationalError:
        out("Cơ sở dữ liệu chưa được khởi tạo. Chạy scripts\\migrate.bat trước, rồi chạy lại lệnh này.")
        return 1
    finally:
        engine.dispose()
    out(f"Đã tạo quản trị viên {created_email}. Đăng nhập rồi đổi mật khẩu theo yêu cầu.")
    return 0


if __name__ == "__main__":
    load_dotenv_file()
    sys.exit(main())
