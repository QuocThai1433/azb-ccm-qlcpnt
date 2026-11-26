"""Migration 0005 của spec 002: lược đồ, dữ liệu khởi tạo, và chạy xuống rồi lên lại (plan 002 giai đoạn A)."""
from alembic import command
from sqlalchemy import text

from backend.db import make_engine
from tests.conftest import alembic_config


def _upgrade(tmp_path, revision="head"):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    command.upgrade(alembic_config(url), revision)
    return url


def test_seed_catalog(tmp_path):
    """Đúng 8 nút cấp 1; code 30 gắn P.VT; code 80 chưa có phòng (Q1); code 60 giao P.CCM."""
    url = _upgrade(tmp_path)
    engine = make_engine(url)
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT code, level, parent_id, is_active FROM cost_code_templates ORDER BY code")).all()
        assert [r[0] for r in rows] == ["10", "20", "30", "40", "50", "60", "70", "80"]
        assert all(r[1] == 1 and r[2] is None and r[3] == 1 for r in rows)
        links = conn.execute(text(
            "SELECT t.code, d.code FROM template_code_departments l "
            "JOIN cost_code_templates t ON t.id = l.template_id JOIN departments d ON d.id = l.department_id")).all()
    engine.dispose()
    by_code: dict[str, set[str]] = {}
    for code, dept in links:
        by_code.setdefault(code, set()).add(dept)
    assert by_code["30"] == {"VT"}
    assert by_code["10"] == {"CCM", "HSSE"}
    assert by_code["20"] == {"THIETBI", "BIENPHAP"}
    assert by_code["70"] == {"CCM", "HCNS"}
    assert by_code["60"] == {"CCM"}
    assert "80" not in by_code


def test_migration_keeps_existing_projects(tmp_path):
    """Dự án đã có từ 001 nhận mặc định và code_key = chữ thường của mã."""
    url = _upgrade(tmp_path, "0005")
    engine = make_engine(url)
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO projects (code, name, created_at, updated_at, version) "
            "VALUES ('HN-01', 'Du an cu', '2026-11-01 00:00:00', '2026-11-01 00:00:00', 1)"))
    engine.dispose()
    command.upgrade(alembic_config(url), "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        row = conn.execute(text(
            "SELECT code, code_key, status, threshold5_bp, threshold6_bp, ncr_explain_days FROM projects")).one()
    engine.dispose()
    assert tuple(row) == ("HN-01", "hn-01", "BAN_GIAO", 500, 500, 7)


def test_migration_downgrade_upgrade(tmp_path):
    """Xuống 0005 rồi lên lại không lỗi và vẫn có dữ liệu khởi tạo."""
    url = _upgrade(tmp_path)
    cfg = alembic_config(url)
    command.downgrade(cfg, "0005")
    engine = make_engine(url)
    with engine.connect() as conn:
        tables = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
        columns = {r[1] for r in conn.execute(text("PRAGMA table_info(projects)"))}
    engine.dispose()
    assert "cost_code_templates" not in tables and "code_mappings" not in tables
    assert "code_key" not in columns and "status" not in columns
    command.upgrade(cfg, "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM cost_code_templates")).scalar() == 8
    engine.dispose()
