"""ke hoach ky ket hop dong KHKK (spec 014)

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-01 14:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0017'
down_revision = '0016'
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
    op.create_table('contract_plans',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('root_id', sa.Integer(), nullable=True),
        sa.Column('revision', sa.Integer(), nullable=False),
        sa.Column('plan_no', sa.String(length=60), nullable=False),
        sa.Column('plan_date', sa.Date(), nullable=False),
        sa.Column('package', sa.String(length=10), nullable=False),
        sa.Column('stage', sa.String(length=30), nullable=True),
        sa.Column('process_id', sa.Integer(), nullable=True),
        sa.Column('note', sa.String(length=1000), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_contract_plans_project_id_projects')),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'], name=op.f('fk_contract_plans_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_contract_plans')),
    )
    with op.batch_alter_table('contract_plans', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contract_plans_project_id'), ['project_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_contract_plans_root_id'), ['root_id'], unique=False)
        batch_op.create_index('uq_contract_plans_revision', ['root_id', 'revision'], unique=True, **_ACTIVE)

    op.create_table('contract_plan_lines',
        sa.Column('plan_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.String(length=30), nullable=False),
        sa.Column('partner_id', sa.Integer(), nullable=False),
        sa.Column('work', sa.String(length=500), nullable=False),
        sa.Column('sign_value', sa.BigInteger(), nullable=False),
        sa.Column('payment_value', sa.BigInteger(), nullable=False),
        sa.Column('note', sa.String(length=500), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['plan_id'], ['contract_plans.id'], name=op.f('fk_contract_plan_lines_plan_id_contract_plans')),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], name=op.f('fk_contract_plan_lines_partner_id_partners')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_contract_plan_lines')),
    )
    with op.batch_alter_table('contract_plan_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contract_plan_lines_plan_id'), ['plan_id'], unique=False)
        batch_op.create_index('uq_contract_plan_lines_seq', ['plan_id', 'seq'], unique=True, **_ACTIVE)


def downgrade() -> None:
    op.drop_table('contract_plan_lines')
    op.drop_table('contract_plans')
