"""thanh toan: co hop dong, mua hang tap trung, chi phi BCH (spec 017)

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-01 22:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0019'
down_revision = '0018'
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
    op.create_table('payments',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=3), nullable=False),
        sa.Column('number', sa.String(length=80), nullable=False),
        sa.Column('pay_date', sa.Date(), nullable=False),
        sa.Column('package', sa.String(length=10), nullable=False),
        sa.Column('contract_id', sa.Integer(), nullable=True),
        sa.Column('partner_id', sa.Integer(), nullable=True),
        sa.Column('request_no', sa.Integer(), nullable=False),
        sa.Column('works_csv', sa.String(length=300), nullable=True),
        sa.Column('pay_type', sa.String(length=30), nullable=False),
        sa.Column('advance_value', sa.BigInteger(), nullable=True),
        sa.Column('recoup_value', sa.BigInteger(), nullable=True),
        sa.Column('prev_total_manual', sa.BigInteger(), nullable=True),
        sa.Column('custodian_user_id', sa.Integer(), nullable=True),
        sa.Column('process_id', sa.Integer(), nullable=True),
        sa.Column('note', sa.String(length=1000), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_payments_project_id_projects')),
        sa.ForeignKeyConstraint(['contract_id'], ['subcontracts.id'], name=op.f('fk_payments_contract_id_subcontracts')),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], name=op.f('fk_payments_partner_id_partners')),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'], name=op.f('fk_payments_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_payments')),
    )
    with op.batch_alter_table('payments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_payments_project_id'), ['project_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_payments_contract_id'), ['contract_id'], unique=False)

    op.create_table('payment_lines',
        sa.Column('payment_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.String(length=30), nullable=False),
        sa.Column('item', sa.String(length=500), nullable=False),
        sa.Column('unit', sa.String(length=30), nullable=True),
        sa.Column('contract_qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('unit_price', sa.BigInteger(), nullable=False),
        sa.Column('work_qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('formula', sa.String(length=300), nullable=True),
        sa.Column('amount', sa.BigInteger(), nullable=True),
        sa.Column('locked', sa.Boolean(), nullable=False),
        sa.Column('note', sa.String(length=500), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['payment_id'], ['payments.id'], name=op.f('fk_payment_lines_payment_id_payments')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_payment_lines')),
    )
    with op.batch_alter_table('payment_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_payment_lines_payment_id'), ['payment_id'], unique=False)
        batch_op.create_index('uq_payment_lines_seq', ['payment_id', 'seq'], unique=True, **_ACTIVE)


def downgrade() -> None:
    op.drop_table('payment_lines')
    op.drop_table('payments')
