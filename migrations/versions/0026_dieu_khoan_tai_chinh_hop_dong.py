"""Hợp đồng B0: tỷ lệ hoàn ứng, giữ lại, giữ lại bảo hành, thanh toán và tạm ứng và 3 ngày kết thúc/thanh lý/bảo lãnh (theo mẫu Bravo)

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-04 09:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None

_DATES = ('contract_end_date', 'liquidation_date', 'guarantee_end_date')
_COLS = ('refund_bp', 'retention_bp', 'warranty_retention_bp', 'payment_bp')


def upgrade() -> None:
    with op.batch_alter_table('contracts') as b:
        for name in _COLS:
            b.add_column(sa.Column(name, sa.Integer(), nullable=True))
        b.add_column(sa.Column('advance_value', sa.BigInteger(), nullable=True))
        for name in _DATES:
            b.add_column(sa.Column(name, sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('contracts') as b:
        for name in reversed(_DATES):
            b.drop_column(name)
        b.drop_column('advance_value')
        for name in reversed(_COLS):
            b.drop_column(name)
