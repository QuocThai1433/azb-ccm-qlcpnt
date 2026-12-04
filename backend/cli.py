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


def reset_user_password(db: Session, settings: Settings, email: str, password: str) -> User:
    """Đặt lại mật khẩu bằng dòng lệnh khi quản trị viên quên mật khẩu và không ai đăng nhập được để đặt hộ.

    Cũng mở khoá đăng nhập, bật lại tài khoản nếu bị vô hiệu, đăng xuất mọi phiên, buộc đổi mật khẩu lần sau.
    """
    from .security import sessions, throttle
    key = normalize_email(email)
    user = db.query(User).filter(User.email == key).first()
    if user is None:
        raise AppError.from_key("not_found", status=404)
    problems = passwords.validate_policy(password, key, settings.password_min_length)
    if problems:
        raise AppError.from_key("password_policy", status=422, fields={"password": " ".join(problems)})
    user.password_hash = passwords.hash_password(password)
    user.must_change_password = True
    user.is_active = True
    sessions.revoke_all_for_user(db, user.id)
    throttle.record_success(db, key)   # xoá bộ đếm sai và khoá
    audit.record(db, action="admin.reset_password_cli", email=key, object_type="user", object_id=user.id,
                 summary="Đặt lại mật khẩu bằng lệnh dòng lệnh")   # không ghi mật khẩu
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
    r = sub.add_parser("reset-password", help="Đặt lại mật khẩu và mở khoá một tài khoản")
    r.add_argument("--email", help="Email tài khoản (bỏ qua thì được hỏi)")
    i = sub.add_parser("import-catalog", help="Nhập Danh mục đối tượng và Danh mục công việc từ file Excel của Bravo")
    i.add_argument("--file", required=True, help="Đường dẫn file Excel (AZB_DATA_NGUON_NCC_VATTU_v01.xlsx)")
    n = sub.add_parser("import-norms", help="Nạp định mức nội bộ AZB (bộ môn, WBS, mã định mức, tài nguyên, công thức) từ file Excel master")
    n.add_argument("--file", required=True, help="Đường dẫn file Excel (AZB_DINHMUC_MASTER_STRUCTURE_v4...xlsx)")
    args = parser.parse_args(argv)

    settings = settings or load_settings()
    if args.command == "import-norms":
        return _import_norms_command(args, settings, out)
    if args.command == "import-catalog":
        return _import_catalog_command(args, settings, out)
    if args.command == "reset-password":
        return _reset_password_command(args, settings, read_password, read_text, out)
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


def _import_catalog_command(args, settings, out) -> int:
    """Nhập danh mục từ Excel. Chạy lại được nhiều lần: trùng mã thì cập nhật, không sinh bản sao."""
    from .services import object_catalog
    engine = make_engine(settings.database_url)
    try:
        with session_scope(make_session_factory(engine)) as db:
            result = object_catalog.import_workbook(db, args.file)
    except FileNotFoundError:
        out(f"Không thấy file {args.file}. Kiểm tra đường dẫn rồi chạy lại.")
        return 1
    except OperationalError:
        out("Cơ sở dữ liệu chưa được nâng cấp. Chạy scripts\\migrate.bat trước, rồi chạy lại lệnh này.")
        return 1
    finally:
        engine.dispose()
    out(f"Đã nhập: đối tượng mới {result['partners_new']}, cập nhật {result['partners_updated']}, tài khoản ngân hàng mới "
        f"{result['accounts_new']}; nhóm công việc {result['groups']}; công việc mới {result['items_new']}, cập nhật {result['items_updated']}.")
    return 0


def _import_norms_command(args, settings, out) -> int:
    """Nạp định mức từ Excel. Chạy lại được nhiều lần: trùng mã thì cập nhật, không sinh bản sao."""
    from .services import norms
    engine = make_engine(settings.database_url)
    try:
        with session_scope(make_session_factory(engine)) as db:
            r = norms.import_workbook(db, args.file)
    except FileNotFoundError:
        out(f"Không thấy file {args.file}. Kiểm tra đường dẫn rồi chạy lại.")
        return 1
    except AppError as err:
        out(err.message)
        if err.how_to_fix:
            out(err.how_to_fix)
        return 1
    except OperationalError:
        out("Cơ sở dữ liệu chưa được nâng cấp. Chạy scripts\\migrate.bat trước, rồi chạy lại lệnh này.")
        return 1
    finally:
        engine.dispose()
    out("Đã nạp định mức (mới / cập nhật): "
        + ", ".join(f"{label} {r[k + '_new']}/{r[k + '_updated']}" for k, label in (
            ("units", "đơn vị"), ("disciplines", "bộ môn"), ("work_types", "loại công tác"), ("wbs", "WBS"),
            ("norms", "mã định mức"), ("resources", "tài nguyên"), ("recipes", "dòng công thức")))
        + (f". Bỏ {r['recipes_skipped']} dòng công thức có mã lạ." if r["recipes_skipped"] else "."))
    return 0


def _reset_password_command(args, settings, read_password, read_text, out) -> int:
    email = args.email or read_text("Email tài khoản cần đặt lại mật khẩu: ")
    password = read_password("Mật khẩu tạm mới (gõ không hiện): ")
    if password != read_password("Nhập lại mật khẩu tạm: "):
        out("Hai lần nhập mật khẩu không giống nhau. Chạy lại lệnh.")
        return 1
    engine = make_engine(settings.database_url)
    try:
        with session_scope(make_session_factory(engine)) as db:
            user = reset_user_password(db, settings, email, password)
            done_email = user.email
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
    out(f"Đã đặt lại mật khẩu và mở khoá {done_email}. Đăng nhập rồi đổi mật khẩu theo yêu cầu.")
    return 0


if __name__ == "__main__":
    load_dotenv_file()
    sys.exit(main())
