"""so phien ban KH chi tiet khong tinh ban da xoa (thung rac)

Revision ID: 0014
Revises: 0013
Create Date: 2026-11-27 15:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None

WHERE = sa.text("deleted_at IS NULL")


def upgrade() -> None:
    with op.batch_alter_table('plan_versions', schema=None) as batch_op:
        batch_op.drop_index('uq_plan_versions_number')
        batch_op.create_index('uq_plan_versions_number', ['project_id', 'number'], unique=True, sqlite_where=WHERE, postgresql_where=WHERE)


def downgrade() -> None:
    with op.batch_alter_table('plan_versions', schema=None) as batch_op:
        batch_op.drop_index('uq_plan_versions_number', sqlite_where=WHERE, postgresql_where=WHERE)
        batch_op.create_index('uq_plan_versions_number', ['project_id', 'number'], unique=True)
