"""Migration 0025 của spec 021: lô nhập chung nhiều dự án (TC8 hỗ trợ)."""
from alembic import command
from sqlalchemy import inspect, text

from backend.db import make_engine
from tests.conftest import alembic_config


def test_upgrade_keeps_old_batches_and_adds_group(tmp_path):
    """Lô nhập cũ giữ nguyên, `group_id` rỗng; bảng `import_groups` có đủ cột; xuống rồi lên lại được."""
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = alembic_config(url)
    command.upgrade(cfg, "0024")
    engine = make_engine(url)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO projects (code, code_key, name, created_at, updated_at, version) VALUES ('P1', 'p1', 'x', '2026-12-01 00:00:00', '2026-12-01 00:00:00', 1)"))
        conn.execute(text(
            "INSERT INTO import_batches (project_id, kind, filename, sha256, rows, created_at, updated_at, version) "
            "VALUES (1, 'cost', 'a.xlsx', 'abc', 3, '2026-12-01 00:00:00', '2026-12-01 00:00:00', 1)"))
    engine.dispose()
    command.upgrade(cfg, "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        row = conn.execute(text("SELECT filename, rows, group_id FROM import_batches")).one()
        assert tuple(row) == ("a.xlsx", 3, None)
        cols = {c["name"] for c in inspect(conn).get_columns("import_groups")}
    assert {"kind", "source", "filename", "sha256", "rows", "project_count", "stored_name", "deleted_at"} <= cols
    engine.dispose()
    command.downgrade(cfg, "0024")
    command.upgrade(cfg, "head")
