"""Lệnh tạo quản trị viên đầu tiên (spec 001 TC18)."""
import re
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import cli
from backend.config import ROOT
from backend.db import make_engine
from backend.models import AuditLog, RoleAssignment, User
from tests.conftest import login

STRONG = "Mat-khau-tam-Manh-9"


def run(settings, *args, passwords=(STRONG, STRONG), texts=()):
    out: list[str] = []
    pw = iter(passwords)
    tx = iter(texts)
    code = cli.main(list(args), settings=settings, read_password=lambda _p: next(pw),
                    read_text=lambda _p: next(tx), out=out.append)
    return code, "\n".join(out)


def test_tc18_create_admin_cli_rules(settings, app, client):
    code, text = run(settings, "create-admin", "--email", "Boss@AZB.test", "--name", "Quan Tri Vien")
    assert code == 0 and "Đã tạo quản trị viên boss@azb.test" in text
    assert STRONG not in text  # mật khẩu không bao giờ được in ra

    # Người vừa tạo đăng nhập được, là QT, và bị buộc đổi mật khẩu.
    r = login(client, "boss@azb.test", STRONG)
    assert r.status_code == 200 and r.json()["user"]["must_change_password"] is True
    engine = make_engine(settings.database_url)
    with Session(engine) as db:
        assert db.scalar(select(RoleAssignment.role).join(User, User.id == RoleAssignment.user_id)
                         .where(User.email == "boss@azb.test")) == "QT"
        logged = db.scalars(select(AuditLog).where(AuditLog.action == "admin.create_first")).all()
        assert len(logged) == 1 and logged[0].email_snapshot == "boss@azb.test"   # có nhật ký, không có mật khẩu
        assert STRONG not in (logged[0].summary or "") + (logged[0].after_json or "")
    engine.dispose()

    # Khi đã có QT thì từ chối, trừ khi có cờ --force.
    code, text = run(settings, "create-admin", "--email", "khac@azb.test", "--name", "Nguoi Khac")
    assert code == 1 and "đã có quản trị viên" in text and "--force" in text
    code, _ = run(settings, "create-admin", "--email", "khac@azb.test", "--name", "Nguoi Khac", "--force")
    assert code == 0


def test_tc18_cli_validates_input(settings):
    code, text = run(settings, "create-admin", "--email", "khong-hop-le", "--name", "A")
    assert code == 1 and "Email chưa đúng dạng" in text
    code, text = run(settings, "create-admin", "--email", "a@azb.test", "--name", "A", passwords=("Password@123",) * 2)
    assert code == 1 and "quá phổ biến" in text
    code, text = run(settings, "create-admin", "--email", "a@azb.test", "--name", "A", passwords=(STRONG, "khac-hoan-toan"))
    assert code == 1 and "không giống nhau" in text
    code, text = run(settings, "create-admin", "--name", "A", texts=["a@azb.test"], passwords=(STRONG, STRONG))
    assert code == 0  # email thiếu thì được hỏi


def test_tc18_cli_explains_when_database_not_migrated(tmp_path):
    from backend.config import load_settings
    empty = load_settings({"CCM_DATABASE_URL": f"sqlite:///{(tmp_path / 'trong.db').as_posix()}"})
    code, text = run(empty, "create-admin", "--email", "a@azb.test", "--name", "A")
    assert code == 1 and "migrate.bat" in text


def test_tc18_reset_password_cli_unlocks_account(settings, app, client):
    run(settings, "create-admin", "--email", "boss@azb.test", "--name", "Quan Tri Vien")
    for _ in range(settings.login_max_failures):
        login(client, "boss@azb.test", "sai-mat-khau-xyz")
    assert login(client, "boss@azb.test", STRONG).status_code != 200   # đang bị khoá

    moi = "Mat-khau-moi-Manh-7"
    code, text = run(settings, "reset-password", "--email", "BOSS@azb.test", passwords=(moi, moi))
    assert code == 0 and "Đã đặt lại mật khẩu" in text and moi not in text
    r = login(client, "boss@azb.test", moi)
    assert r.status_code == 200 and r.json()["user"]["must_change_password"] is True

    code, text = run(settings, "reset-password", "--email", "khong-co@azb.test", passwords=(moi, moi))
    assert code == 1
    code, text = run(settings, "reset-password", "--email", "boss@azb.test", passwords=("ngan", "ngan"))
    assert code == 1
    code, text = run(settings, "reset-password", "--email", "boss@azb.test", passwords=(moi, "khac-hoan-toan"))
    assert code == 1 and "không giống nhau" in text


def test_tc18_no_default_account_anywhere(settings):
    # 1. Cơ sở dữ liệu vừa dựng bằng di trú không có người dùng nào.
    engine = make_engine(settings.database_url)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 0
    engine.dispose()
    # 2. Mã nguồn, script và hướng dẫn không chứa tài khoản hay mật khẩu mặc định.
    patterns = [re.compile(r"admin\s*/\s*admin", re.I),
                re.compile(r"""password\s*=\s*["'](admin|123456|password|matkhau)""", re.I),
                re.compile(r"""mật khẩu mặc định (là|:)\s*\S+""", re.I)]
    targets = list((ROOT / "backend").rglob("*.py")) + list((ROOT / "migrations").rglob("*.py")) \
        + list((ROOT / "scripts").glob("*.bat")) + [ROOT / "README.md"]
    guide = ROOT / "docs" / "huong-dan"
    if guide.exists():
        targets += list(guide.rglob("*.md"))
    for path in targets:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            assert not pat.search(text), f"{path} có vẻ chứa tài khoản/mật khẩu mặc định: {pat.pattern}"
