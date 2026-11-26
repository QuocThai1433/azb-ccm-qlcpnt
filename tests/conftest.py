"""Dụng cụ dùng chung cho mọi test.

Nguyên tắc (spec 000 TC-G10): dữ liệu tạm, không đọc `.env` thật, không phụ thuộc máy chạy.
- `template_db`: dựng một CSDL SQLite bằng Alembic **một lần mỗi lần chạy test**; mỗi test sao chép ra tệp riêng.
- `settings`: cấu hình giả trỏ vào tệp riêng đó.
- `fake_clock`: đồng hồ giả để kiểm khoá đăng nhập và hết phiên.
- `make_user`: tạo người dùng bằng dữ liệu giả.
- `fast_scrypt`: hạ chi phí băm mật khẩu cho test chạy nhanh (trừ test có dấu `@pytest.mark.real_scrypt`).
"""
import os
import shutil

import pytest
from alembic import command
from alembic.config import Config
from fastapi import Depends
from fastapi.testclient import TestClient

from backend import clock
from backend.app import create_app
from backend.auth_deps import AuthContext, require_user
from backend.config import ROOT, load_settings
from backend.db import session_scope
from sqlalchemy import select

from backend.models import Department, Project, RoleAssignment, User, UserDepartment
from backend.security import passwords

GOOD_PASSWORD = "Mat-khau-du-manh-1"


def alembic_config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(autouse=True)
def _isolate_environment(monkeypatch):
    """Xoá mọi biến CCM_* của máy khỏi môi trường test."""
    for name in [n for n in os.environ if n.startswith("CCM_")]:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def fast_scrypt(request, monkeypatch):
    if request.node.get_closest_marker("real_scrypt"):
        return
    monkeypatch.setattr(passwords, "SCRYPT_N", 2 ** 10)


@pytest.fixture(scope="session")
def template_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("template") / "template.db"
    command.upgrade(alembic_config(f"sqlite:///{path.as_posix()}"), "head")
    return path


@pytest.fixture()
def settings(tmp_path, template_db):
    db_path = tmp_path / "ccm.db"
    shutil.copy(template_db, db_path)
    return load_settings({"CCM_DATABASE_URL": f"sqlite:///{db_path.as_posix()}"})


@pytest.fixture()
def fake_clock():
    fc = clock.FakeClock()
    clock.set_clock(fc)
    yield fc
    clock.reset_clock()


@pytest.fixture()
def app(settings):
    return create_app(settings, frontend_dir=None)


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def make_user(app):
    """Tạo người dùng giả, trả về id. Mặc định đã đổi mật khẩu và đang hoạt động."""

    def _make(email="a@azb.test", password=GOOD_PASSWORD, full_name="Nguoi Dung", must_change=False, active=True):
        with session_scope(app.state.session_factory) as db:
            user = User(email=email, full_name=full_name, password_hash=passwords.hash_password(password),
                        must_change_password=must_change, is_active=active)
            db.add(user)
            db.flush()
            return user.id

    return _make


@pytest.fixture()
def make_project(app):
    """Tạo dự án giả (spec 002 mới có chức năng tạo dự án thật), trả về id."""

    def _make(code="DA001", name="Du an thu nghiem"):
        with session_scope(app.state.session_factory) as db:
            project = Project(code=code, name=name)
            db.add(project)
            db.flush()
            return project.id

    return _make


@pytest.fixture()
def grant(app):
    """Gán vai trò thẳng vào DB (bỏ qua API), trả về id dòng gán."""

    def _grant(user_id, role, project_id=None):
        with session_scope(app.state.session_factory) as db:
            row = RoleAssignment(user_id=user_id, role=role, project_id=project_id)
            db.add(row)
            db.flush()
            return row.id

    return _grant


@pytest.fixture()
def put_in_department(app):
    """Cho người dùng vào phòng (theo mã phòng, ví dụ "VT")."""

    def _put(user_id, dept_code):
        with session_scope(app.state.session_factory) as db:
            dept_id = db.scalar(select(Department.id).where(Department.code == dept_code))
            db.add(UserDepartment(user_id=user_id, department_id=dept_id))
            return dept_id

    return _put


@pytest.fixture()
def login_as(app):
    """Trả về một TestClient đã đăng nhập (mỗi người một client, cookie riêng) kèm header CSRF."""
    clients = []

    def _login(email, password=GOOD_PASSWORD):
        c = TestClient(app)
        clients.append(c)
        r = c.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, r.text
        c.csrf = {"X-CSRF-Token": r.json()["csrf_token"]}
        return c

    yield _login
    for c in clients:
        c.close()


@pytest.fixture()
def probe_app(app):
    """App có thêm hai route thử, dùng `require_user`, để kiểm hàng rào đăng nhập và CSRF."""

    @app.get("/api/_whoami")
    def whoami(ctx: AuthContext = Depends(require_user)):
        return {"email": ctx.user.email}

    @app.post("/api/_probe_post")
    def probe_post(ctx: AuthContext = Depends(require_user)):
        return {"ok": True}

    return app


def api_operations(app) -> list[tuple[str, str]]:
    """Liệt kê mọi (phương thức, đường dẫn) của /api, dùng cho các test quét (TC-G2, TC-G9...).

    FastAPI 0.162 gom route vào các đối tượng _IncludedRouter nên không duyệt `app.routes` được;
    bảng OpenAPI đủ và ổn định. Vì vậy mọi route phải để `include_in_schema=True` (mặc định).
    """
    ops = []
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if method.lower() in ("get", "post", "put", "patch", "delete"):
                ops.append((method.upper(), path))
    return sorted(ops)


def login(client: TestClient, email: str = "a@azb.test", password: str = GOOD_PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})
