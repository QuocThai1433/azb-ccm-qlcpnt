"""Kiểm các cơ chế chung của nền tảng (spec 000: TC-G10, TC-G11, TC-G12; spec 001 mục khung)."""
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import String, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend import clock
from backend.app import create_app
from backend.config import ROOT, load_settings
from backend.db import make_engine, make_session_factory, session_scope
from backend.errors import AppError
from backend.models import Base, BaseEntity
from tests.conftest import alembic_config


# ---------- cấu hình và cô lập .env (TC-G10) ----------

def test_env_isolation(tmp_path, monkeypatch):
    """Một file .env giả ở thư mục hiện tại không được ảnh hưởng Settings; import config không kéo dotenv."""
    (tmp_path / ".env").write_text("CCM_PORT=9999\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_settings({}).port == 8100
    assert load_settings({"CCM_PORT": "8200"}).port == 8200

    out = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", "import sys, backend.config; print('dotenv' in sys.modules)"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    assert out.stdout.strip() == "False"


def test_settings_reject_bad_numbers_in_vietnamese():
    with pytest.raises(ValueError) as e:
        load_settings({"CCM_PORT": "abc"})
    assert "CCM_PORT" in str(e.value) and "số nguyên" in str(e.value)
    with pytest.raises(ValueError):
        load_settings({"CCM_PASSWORD_MIN_LENGTH": "3"})


def test_defaults_match_spec():
    s = load_settings({})
    assert (s.session_idle_minutes, s.session_max_hours) == (60, 12)
    assert (s.login_max_failures, s.login_window_minutes, s.login_lock_minutes) == (5, 15, 15)
    assert s.password_min_length == 10


# ---------- đồng hồ ----------

def test_fake_clock_controls_now(fake_clock):
    t0 = clock.now()
    fake_clock.advance(minutes=61)
    assert clock.now() - t0 == timedelta(minutes=61)


# ---------- kết nối CSDL ----------

def test_sqlite_pragmas(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'x' / 'a.db').as_posix()}")  # thư mục con chưa có
    with engine.connect() as c:
        assert c.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert c.execute(text("PRAGMA journal_mode")).scalar().lower() == "wal"
        assert c.execute(text("PRAGMA busy_timeout")).scalar() == 5000
    engine.dispose()


# ---------- mô hình giả để kiểm cơ chế chung ----------

class _TestBase(DeclarativeBase):
    pass


class _Widget(BaseEntity, _TestBase):
    __tablename__ = "widgets"
    name: Mapped[str] = mapped_column(String(50))


@pytest.fixture()
def widget_factory(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    _TestBase.metadata.create_all(engine)
    yield make_session_factory(engine)
    engine.dispose()


def test_utc_datetime_roundtrip(widget_factory):
    with session_scope(widget_factory) as s:
        s.add(_Widget(name="a"))
    with session_scope(widget_factory) as s:
        w = s.query(_Widget).one()
        assert w.created_at.tzinfo == timezone.utc
        assert abs(clock.now() - w.created_at) < timedelta(seconds=5)
        assert w.version == 1 and w.deleted_at is None


def test_naive_datetime_is_rejected(widget_factory):
    with pytest.raises(Exception):
        with session_scope(widget_factory) as s:
            s.add(_Widget(name="a", created_at=datetime(2026, 1, 1)))  # thiếu múi giờ


def test_optimistic_locking_conflict(widget_factory):
    """TC-G12: hai phiên cùng sửa một dòng, phiên lưu sau nhận 409 và dữ liệu phiên trước không bị ghi đè."""
    with session_scope(widget_factory) as s:
        s.add(_Widget(name="goc"))
    with pytest.raises(AppError) as err:
        with session_scope(widget_factory) as s2:
            w2 = s2.query(_Widget).one()
            with session_scope(widget_factory) as s1:  # người thứ nhất sửa và lưu trước
                s1.query(_Widget).one().name = "nguoi-1"
            w2.name = "nguoi-2"  # người thứ hai lưu sau với bản đã cũ
    assert err.value.status == 409
    assert "Người khác vừa sửa" in err.value.message
    with session_scope(widget_factory) as s:
        w = s.query(_Widget).one()
        assert w.name == "nguoi-1" and w.version == 2


# ---------- di trú Alembic ----------

def test_migrations_match_models(tmp_path):
    """Chạy `upgrade head` trên DB trống rồi so với mô hình: không được lệch (tránh quên viết migration)."""
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    command.upgrade(alembic_config(url), "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        diff = compare_metadata(ctx, Base.metadata)
    engine.dispose()
    assert diff == [], f"Mô hình và di trú đang lệch nhau: {diff}"


# ---------- không xoá cứng dữ liệu nghiệp vụ (TC-G9) ----------

def test_no_hard_delete_of_business_data(app):
    from tests.conftest import api_operations
    assert [op for op in api_operations(app) if op[0] == "DELETE"] == []   # không có route DELETE nào

    # Mã nguồn không được gọi xoá cứng. Bảng kỹ thuật (phiên, bộ đếm đăng nhập) hiện cũng chỉ được
    # thu hồi/đặt lại, không xoá dòng; nếu sau này cần dọn phiên hết hạn thì thêm đúng tệp đó vào danh sách.
    # rate_limit.py dọn các dòng đếm số lần nộp đăng ký quá 24 giờ (spec 009): bảng kỹ thuật, không phải dữ liệu nghiệp vụ.
    allowed: set[str] = {"backend/security/rate_limit.py"}
    forbidden = [re.compile(r"\.delete\("), re.compile(r"(?<![\w.])delete\("), re.compile(r"DELETE\s+FROM", re.I)]
    offenders = []
    for path in (ROOT / "backend").rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel in allowed:
            continue
        source = path.read_text(encoding="utf-8")
        for pattern in forbidden:
            if pattern.search(source):
                offenders.append((rel, pattern.pattern))
    assert offenders == [], f"Có chỗ xoá cứng: {offenders}"


# ---------- ứng dụng (TC-G11, tiêu đề bảo mật) ----------

def test_health_ok(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_security_headers_present(client):
    r = client.get("/api/health")
    csp = r.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "same-origin"
    assert r.headers["cache-control"] == "no-store"


def test_hsts_only_when_served_over_https(settings):
    from dataclasses import replace
    plain = TestClient(create_app(settings, frontend_dir=None))
    secure = TestClient(create_app(replace(settings, cookie_secure=True), frontend_dir=None))
    assert "strict-transport-security" not in plain.get("/api/health").headers
    assert secure.get("/api/health").headers["strict-transport-security"].startswith("max-age=")


def test_unhandled_error_is_vietnamese_without_internals(settings):
    """TC-G11: ép lỗi bất ngờ, người dùng chỉ thấy câu tiếng Việt kèm mã tham chiếu, không lộ chi tiết."""
    app = create_app(settings, frontend_dir=None)

    @app.get("/api/_boom")
    def boom():
        raise RuntimeError(r"chi tiet nhay cam C:\secret\path SELECT * FROM users")

    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/_boom")
    assert r.status_code == 500
    body = r.json()
    assert body["code"] == "internal"
    assert "Hệ thống gặp sự cố" in body["message"] and "E-" in body["message"]
    raw = r.text
    assert "secret" not in raw and "SELECT" not in raw and "Traceback" not in raw


def test_unknown_api_path_returns_vietnamese_json(client):
    r = client.get("/api/khong-co")
    assert r.status_code == 404
    assert r.json()["code"] == "not_found" and "Không tìm thấy" in r.json()["message"]


def test_validation_error_is_vietnamese(settings):
    app = create_app(settings, frontend_dir=None)

    @app.post("/api/_echo")
    def echo(payload: dict):
        return payload

    with TestClient(app) as c:
        r = c.post("/api/_echo", content="khong-phai-json", headers={"content-type": "application/json"})
    assert r.status_code == 422
    assert r.json()["code"] == "validation" and "chưa hợp lệ" in r.json()["message"]
