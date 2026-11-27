"""Migration 0015: đánh số lại phiên bản KH chi tiết cho liên tục (v1, v5 -> v1, v2)."""
import sqlalchemy as sa
from alembic import command

from tests.conftest import alembic_config


def test_renumber_gap(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    cfg = alembic_config(url)
    command.upgrade(cfg, "0014")
    eng = sa.create_engine(url)
    ins = ("INSERT INTO plan_versions (project_id, number, status, based_rev_id, extra_weeks, created_at, updated_at, version, deleted_at) "
           "VALUES (:p, :n, 'DA_DUYET', 1, 0, '2026-01-01', '2026-01-01', 1, :d)")
    with eng.begin() as c:
        for p, n, d in [(1, 1, None), (1, 2, "2026-02-01"), (1, 5, None), (2, 1, None), (2, 3, None)]:
            c.execute(sa.text(ins), {"p": p, "n": n, "d": d})
    command.upgrade(cfg, "0015")
    with eng.connect() as c:
        live = c.execute(sa.text("SELECT project_id, number FROM plan_versions WHERE deleted_at IS NULL ORDER BY project_id, id")).fetchall()
        trash = c.execute(sa.text("SELECT number FROM plan_versions WHERE deleted_at IS NOT NULL")).scalars().all()
    eng.dispose()
    assert live == [(1, 1), (1, 2), (2, 1), (2, 2)]
    assert trash == [2]   # bản trong thùng rác giữ số cũ
