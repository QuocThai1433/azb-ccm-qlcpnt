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
from sqlalchemy import Integer, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend.models import (BaseEntity, CostCodeTemplate, Department, Project, ProjectCodeDepartment,
                            ProjectCostCode, RoleAssignment, TemplateCodeDepartment, User, UserDepartment)
from backend.security import passwords
from backend.services import inbox, trash

pytest_plugins = ["tests.world"]   # fixture `biz`: dự án thử đủ vai trò cho test B0 đến B6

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
    return load_settings({"CCM_DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
                          "CCM_REGISTER_EMAIL_DOMAIN": "azb.test",
                          "CCM_FILES_DIR": str(tmp_path / "files")})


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
            project = Project(code=code, code_key=code.casefold(), name=name)
            db.add(project)
            db.flush()
            return project.id

    return _make


@pytest.fixture()
def make_template(app):
    """Thêm nút vào danh mục mã chuẩn (bảng đã có sẵn 8 nút cấp 1 từ migration), trả về id.

    `parent` là mã của nút cha (hoặc None); `depts` là các mã phòng phụ trách mặc định.
    """

    def _make(code, name="Nut thu nghiem", parent=None, depts=(), active=True, unit=None):
        with session_scope(app.state.session_factory) as db:
            parent_row = db.scalar(select(CostCodeTemplate).where(CostCodeTemplate.code_key == parent.casefold())) if parent else None
            row = CostCodeTemplate(code=code, code_key=code.casefold(), name=name,
                                   level=(parent_row.level + 1) if parent_row else 1,
                                   parent_id=parent_row.id if parent_row else None, is_active=active, unit=unit)
            db.add(row)
            db.flush()
            for d in depts:
                dept = db.scalar(select(Department.id).where(Department.code == d))
                db.add(TemplateCodeDepartment(template_id=row.id, department_id=dept))
            return row.id

    return _make


@pytest.fixture()
def make_tree(app):
    """Dựng cây mã cho một dự án từ mô tả lồng nhau, trả về `{mã: id}`.

    Mỗi nút là dict: `{"code": "30", "name": "Vat tu", "depts": ["VT"], "unit": "kg", "active": True, "children": [...]}`.
    Chỉ `code` là bắt buộc. Cấp tính theo độ sâu.
    """

    def _make(project_id, nodes):
        ids: dict[str, int] = {}

        def add(db, node, parent_id, level, order):
            row = ProjectCostCode(project_id=project_id, code=node["code"], code_key=node["code"].casefold(),
                                  name=node.get("name", node["code"]), level=level, parent_id=parent_id,
                                  unit=node.get("unit"), is_active=node.get("active", True), sort_order=order,
                                  is_custom=node.get("custom", False))
            db.add(row)
            db.flush()
            ids[node["code"]] = row.id
            for d in node.get("depts", ()):
                db.add(ProjectCodeDepartment(
                    project_code_id=row.id, department_id=db.scalar(select(Department.id).where(Department.code == d))))
            for i, child in enumerate(node.get("children", ())):
                add(db, child, row.id, level + 1, i)

        with session_scope(app.state.session_factory) as db:
            for i, node in enumerate(nodes):
                add(db, node, None, 1, i)
        return ids

    return _make


@pytest.fixture()
def make_pm(app, make_user, grant):
    """Tạo một người dùng có vai trò PM/SM ở dự án (chưa đặt làm PM phụ trách), trả về id người dùng."""

    def _make(project_id, email="pm@azb.test"):
        user_id = make_user(email, full_name="PM Thu Nghiem")
        grant(user_id, "PM", project_id)
        return user_id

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
def dept_id(app):
    """Tra id phòng ban theo mã (ví dụ "VT")."""

    def _id(code):
        with session_scope(app.state.session_factory) as db:
            return db.scalar(select(Department.id).where(Department.code == code))

    return _id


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


class _FakeBase(DeclarativeBase):
    pass


class Widget(BaseEntity, _FakeBase):
    """Mô hình giả cho test thùng rác (bản 001 chưa có bảng nghiệp vụ thật)."""

    __tablename__ = "widgets"
    project_id: Mapped[int | None] = mapped_column(Integer, default=None)
    name: Mapped[str] = mapped_column(String(50))
    used_count: Mapped[int] = mapped_column(Integer, default=0)   # số nơi đang dùng, để kiểm TC13


@pytest.fixture()
def widget_type(app):
    """Đăng ký mô hình giả vào thùng rác, tạo bảng trong CSDL tạm của test."""
    _FakeBase.metadata.create_all(app.state.engine)
    trash.register(trash.TrashType(
        name="widget", label="Vật thử", model=Widget, describe=lambda o: o.name,
        project_column=Widget.project_id, restore_action="b2.edit",
        usage_counters=lambda db, o: [("dòng thực tế", o.used_count)]))
    yield "widget"
    trash.unregister("widget")


@pytest.fixture()
def make_widget(app, widget_type):
    def _make(project_id=None, name="Cai A", used=0, deleted_by=None):
        with session_scope(app.state.session_factory) as db:
            w = Widget(project_id=project_id, name=name, used_count=used)
            if deleted_by is not None:
                w.deleted_at, w.deleted_by = clock.now(), deleted_by
            db.add(w)
            db.flush()
            return w.id

    return _make


@pytest.fixture()
def inbox_providers():
    """Chụp sổ nhà cung cấp việc chờ tôi, trả lại nguyên trạng sau test."""
    saved = inbox.providers()
    for name in list(saved):          # bắt đầu từ sổ trống: nhà cung cấp thật của các tính năng không lẫn vào số đếm của test
        inbox.unregister_provider(name)
    yield inbox
    for name in list(inbox.providers()):
        inbox.unregister_provider(name)
    for name, fn in saved.items():
        inbox.register_provider(name, fn)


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
