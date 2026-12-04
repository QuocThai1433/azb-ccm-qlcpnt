"""Migration 0028 của spec 022: bảng lô thao tác hàng loạt."""
from alembic import command
from sqlalchemy import inspect

from backend.db import make_engine
from tests.conftest import alembic_config


def test_upgrade_creates_bulk_tables_and_roundtrips(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = alembic_config(url)
    command.upgrade(cfg, "0027")
    command.upgrade(cfg, "head")
    engine = make_engine(url)
    with engine.connect() as conn:
        insp = inspect(conn)
        ops = {c["name"] for c in insp.get_columns("bulk_operations")}
        items = {c["name"] for c in insp.get_columns("bulk_operation_items")}
    assert {"step", "action", "user_id", "reason", "total", "ok_count", "skipped_count"} <= ops
    assert {"bulk_id", "project_id", "object_id", "outcome", "code", "message", "audit_id"} <= items
    engine.dispose()
    command.downgrade(cfg, "0027")
    command.upgrade(cfg, "head")
