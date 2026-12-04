"""them ma dinh muc vao dong BOQ cua ke hoach dong tien (spec 023)

Revision ID: 0031
Revises: 0030
Create Date: 2026-12-04 16:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0031'
down_revision = '0030'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('cashflow_boq_lines') as batch:
        batch.add_column(sa.Column('norm_code', sa.String(length=40), nullable=True))
        batch.create_index('ix_cashflow_boq_lines_norm_code', ['norm_code'])


def downgrade() -> None:
    with op.batch_alter_table('cashflow_boq_lines') as batch:
        batch.drop_index('ix_cashflow_boq_lines_norm_code')
        batch.drop_column('norm_code')
