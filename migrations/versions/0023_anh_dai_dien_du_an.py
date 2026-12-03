"""Ảnh đại diện của dự án (hiện làm nền slide ở Trang chủ)

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-03 16:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.add_column(sa.Column('cover_stored', sa.String(length=64), nullable=True))
        b.add_column(sa.Column('cover_ext', sa.String(length=8), nullable=True))
        b.add_column(sa.Column('cover_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.drop_column('cover_at')
        b.drop_column('cover_ext')
        b.drop_column('cover_stored')
