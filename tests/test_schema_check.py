"""Chống lặp lại lỗi "Hệ thống gặp sự cố" do CSDL trống/cũ (27/11/2026): xem backend/schema_check.py."""
import pytest
from alembic import command
from fastapi import APIRouter
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.app import create_app
from backend.config import load_settings
from backend.db import make_engine, session_scope
from backend.schema_check import alembic_config, ensure_schema, is_schema_error, read_state


def _settings(path):
    return load_settings({"CCM_DATABASE_URL": f"sqlite:///{path.as_posix()}"})


def test_csdl_trong_tu_nang_cap(tmp_path):
    s = _settings(tmp_path / "moi.db")
    state = ensure_schema(s)
    assert state.up_to_date and state.current is not None
    assert not list(tmp_path.glob("*.bak"))   # CSDL trống thì không cần sao lưu


def test_csdl_cu_duoc_sao_luu_roi_nang_cap(tmp_path):
    path = tmp_path / "cu.db"
    s = _settings(path)
    command.upgrade(alembic_config(s.database_url), "0005")   # dựng CSDL cũ thật, thiếu các bảng B0 trở đi
    engine = make_engine(s.database_url)
    assert not read_state(engine, s.database_url).up_to_date
    engine.dispose()
    state = ensure_schema(s)
    assert state.up_to_date
    assert len(list(tmp_path.glob("cu.db.truoc-nang-cap-*.bak"))) == 1


def test_da_moi_nhat_thi_khong_lam_gi(tmp_path, template_db):
    path = tmp_path / "ok.db"
    path.write_bytes(template_db.read_bytes())
    assert ensure_schema(_settings(path)).up_to_date
    assert not list(tmp_path.glob("*.bak"))


def test_csdl_khong_phai_sqlite_thi_dung_lai(monkeypatch):
    from backend import schema_check

    monkeypatch.setattr(schema_check, "make_engine", lambda url: make_engine("sqlite://"))
    s = load_settings({"CCM_DATABASE_URL": "postgresql://u:p@localhost/ccm"})
    with pytest.raises(SystemExit) as e:
        ensure_schema(s)
    assert "migrate.bat" in str(e.value)


def test_loi_thieu_bang_tra_thong_bao_ro_khong_phai_su_co(tmp_path):
    """CSDL thiếu bảng giữa chừng: API trả 503 `schema_outdated`, không lộ mã E-... mơ hồ."""
    s = _settings(tmp_path / "trong.db")        # cố ý KHÔNG nâng cấp
    app = create_app(s, frontend_dir=None)
    router = APIRouter()

    @router.get("/api/_doc_bang")
    def doc_bang():
        with session_scope(app.state.session_factory) as db:
            db.execute(text("SELECT * FROM bang_khong_ton_tai"))

    app.include_router(router)
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/_doc_bang")
    assert r.status_code == 503
    assert r.json()["code"] == "schema_outdated"
    assert "migrate.bat" in r.json()["how_to_fix"]


def test_is_schema_error_khong_nuot_loi_khac():
    assert not is_schema_error(ValueError("no such table"))
