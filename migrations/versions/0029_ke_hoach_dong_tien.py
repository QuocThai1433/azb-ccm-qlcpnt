"""ke hoach dong tien tu BOQ va tien do tong (spec 023)

Revision ID: 0029
Revises: 0028
Create Date: 2026-12-04 15:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0029'
down_revision = '0028'
branch_labels = None
depends_on = None

_ACTIVE = {"sqlite_where": sa.text('deleted_at IS NULL'), "postgresql_where": sa.text('deleted_at IS NULL')}


def _entity_columns() -> list:
    return [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('updated_by', sa.Integer(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.Integer(), nullable=True),
        sa.Column('delete_reason', sa.Text(), nullable=True),
    ]


def upgrade() -> None:
    op.create_table('cashflow_plans',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('number', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('note', sa.String(length=1000), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_cashflow_plans_project_id_projects')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_cashflow_plans')),
    )
    with op.batch_alter_table('cashflow_plans', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_cashflow_plans_project_id'), ['project_id'], unique=False)
        batch_op.create_index('uq_cashflow_plans_number', ['project_id', 'number'], unique=True, **_ACTIVE)

    op.create_table('cashflow_items',
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=60), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['plan_id'], ['cashflow_plans.id'], name=op.f('fk_cashflow_items_plan_id_cashflow_plans')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_cashflow_items')),
    )
    with op.batch_alter_table('cashflow_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_cashflow_items_plan_id'), ['plan_id'], unique=False)
        batch_op.create_index('uq_cashflow_items_code', ['plan_id', 'code'], unique=True, **_ACTIVE)

    op.create_table('cashflow_boq_lines',
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('item_code', sa.String(length=60), nullable=False),
        sa.Column('seq', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=500), nullable=False),
        sa.Column('unit', sa.String(length=30), nullable=True),
        sa.Column('qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('rev_unit_price', sa.BigInteger(), nullable=False),
        sa.Column('rev_amount', sa.BigInteger(), nullable=False),
        sa.Column('cost_unit_price', sa.BigInteger(), nullable=False),
        sa.Column('cost_amount', sa.BigInteger(), nullable=False),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['plan_id'], ['cashflow_plans.id'], name=op.f('fk_cashflow_boq_lines_plan_id_cashflow_plans')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_cashflow_boq_lines')),
    )
    with op.batch_alter_table('cashflow_boq_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_cashflow_boq_lines_plan_id'), ['plan_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_cashflow_boq_lines_item_code'), ['item_code'], unique=False)


def downgrade() -> None:
    op.drop_table('cashflow_boq_lines')
    op.drop_table('cashflow_items')
    op.drop_table('cashflow_plans')
