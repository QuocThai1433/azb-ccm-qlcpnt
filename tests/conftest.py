"""Dụng cụ dùng chung cho mọi test.

Nguyên tắc (spec 000 TC-G10): dữ liệu tạm, không đọc `.env` thật, không phụ thuộc máy chạy.
- `template_db`: dựng một CSDL SQLite bằng Alembic **một lần mỗi lần chạy test**; mỗi test sao chép ra tệp riêng.
- `settings`: cấu hình giả trỏ vào tệp riêng đó.
- `fake_clock`: đồng hồ giả để kiểm khoá đăng nhập và hết phiên.
"""
import os
import shutil

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from backend import clock
from backend.app import create_app
from backend.config import ROOT, load_settings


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
