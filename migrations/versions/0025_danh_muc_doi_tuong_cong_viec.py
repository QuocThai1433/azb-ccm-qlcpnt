"""Danh mục đối tượng (đối tác thêm nhóm, MST, liên hệ...) và Danh mục công việc (nhóm + công việc), theo file Bravo

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-03 14:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('partners') as b:
        b.add_column(sa.Column('group_code', sa.String(10), nullable=True))
        b.add_column(sa.Column('object_type', sa.String(30), nullable=True))
        b.add_column(sa.Column('legal_form', sa.String(60), nullable=True))
        b.add_column(sa.Column('province', sa.String(100), nullable=True))
        b.add_column(sa.Column('contact', sa.String(200), nullable=True))
        b.add_column(sa.Column('phone', sa.String(60), nullable=True))
        b.add_column(sa.Column('bravo_id', sa.Integer(), nullable=True))
        b.create_index('ix_partners_group_code', ['group_code'])

    op.create_table(
        'work_groups',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('code', sa.String(30), nullable=False),
        sa.Column('name', sa.String(300), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('parent_code', sa.String(30), nullable=True),
        sa.Column('cost_type', sa.String(10), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.UniqueConstraint('code', name='uq_work_groups_code'),
    )
    op.create_table(
        'work_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('code', sa.String(40), nullable=False),
        sa.Column('name', sa.String(400), nullable=False),
        sa.Column('unit', sa.String(30), nullable=True),
        sa.Column('group_code', sa.String(30), nullable=True),
        sa.Column('cost_type', sa.String(10), nullable=True),
        sa.Column('item_kind', sa.String(10), nullable=True),
        sa.Column('path', sa.String(500), nullable=True),
        sa.Column('bravo_id', sa.Integer(), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('updated_by', sa.Integer(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.Integer(), nullable=True),
        sa.Column('delete_reason', sa.Text(), nullable=True),
    )
    op.create_index('uq_work_items_code', 'work_items', ['code'], unique=True)
    op.create_index('ix_work_items_group_code', 'work_items', ['group_code'])


def downgrade() -> None:
    op.drop_index('ix_work_items_group_code', table_name='work_items')
    op.drop_index('uq_work_items_code', table_name='work_items')
    op.drop_table('work_items')
    op.drop_table('work_groups')
    with op.batch_alter_table('partners') as b:
        b.drop_index('ix_partners_group_code')
        for c in ('bravo_id', 'phone', 'contact', 'province', 'legal_form', 'object_type', 'group_code'):
            b.drop_column(c)
