"""Ghi lần dời ngày hoàn thành dự kiến của dự án (spec 020)

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-02 09:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.add_column(sa.Column('end_moved_at', sa.DateTime(), nullable=True))
        b.add_column(sa.Column('end_moved_from', sa.Date(), nullable=True))
        b.add_column(sa.Column('end_moved_reason', sa.String(length=500), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.drop_column('end_moved_reason')
        b.drop_column('end_moved_from')
        b.drop_column('end_moved_at')
