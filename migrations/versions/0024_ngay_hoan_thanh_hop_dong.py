"""Ngày hoàn thành theo kế hoạch chốt hợp đồng của dự án (để so tiến độ: vượt hay trễ bao nhiêu ngày)

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-03 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.add_column(sa.Column('end_baseline', sa.Date(), nullable=True))
    # Dự án có sẵn: lấy ngày trước lần dời gần nhất (nếu từng dời), không thì ngày hoàn thành hiện tại.
    op.execute("UPDATE projects SET end_baseline = COALESCE(end_moved_from, end_date)")


def downgrade() -> None:
    with op.batch_alter_table('projects') as b:
        b.drop_column('end_baseline')
