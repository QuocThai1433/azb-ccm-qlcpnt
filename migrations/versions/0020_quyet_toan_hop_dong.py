"""quyet toan hop dong thau phu (spec 018)

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-01 23:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0020'
down_revision = '0019'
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
    op.create_table('contract_settlements',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('contract_id', sa.Integer(), nullable=False),
        sa.Column('number', sa.String(length=80), nullable=False),
        sa.Column('doc_date', sa.Date(), nullable=False),
        sa.Column('package', sa.String(length=10), nullable=False),
        sa.Column('signer_name', sa.String(length=200), nullable=True),
        sa.Column('signer_title', sa.String(length=30), nullable=True),
        sa.Column('auth_no', sa.String(length=100), nullable=True),
        sa.Column('auth_date', sa.Date(), nullable=True),
        sa.Column('guarantee', sa.Boolean(), nullable=False),
        sa.Column('warranty_start', sa.Date(), nullable=True),
        sa.Column('process_id', sa.Integer(), nullable=True),
        sa.Column('note', sa.String(length=1000), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_contract_settlements_project_id_projects')),
        sa.ForeignKeyConstraint(['contract_id'], ['subcontracts.id'], name=op.f('fk_contract_settlements_contract_id_subcontracts')),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'], name=op.f('fk_contract_settlements_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_contract_settlements')),
    )
    with op.batch_alter_table('contract_settlements', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contract_settlements_project_id'), ['project_id'], unique=False)
        batch_op.create_index('uq_contract_settlements_contract', ['contract_id'], unique=True, **_ACTIVE)

    op.create_table('contract_settlement_lines',
        sa.Column('settlement_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.String(length=30), nullable=False),
        sa.Column('item', sa.String(length=500), nullable=False),
        sa.Column('unit', sa.String(length=30), nullable=True),
        sa.Column('contract_qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('unit_price', sa.BigInteger(), nullable=False),
        sa.Column('work_qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('formula', sa.String(length=300), nullable=True),
        sa.Column('locked', sa.Boolean(), nullable=False),
        sa.Column('note', sa.String(length=500), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['settlement_id'], ['contract_settlements.id'], name=op.f('fk_contract_settlement_lines_settlement_id_contract_settlements')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_contract_settlement_lines')),
    )
    with op.batch_alter_table('contract_settlement_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_contract_settlement_lines_settlement_id'), ['settlement_id'], unique=False)
        batch_op.create_index('uq_contract_settlement_lines_seq', ['settlement_id', 'seq'], unique=True, **_ACTIVE)


def downgrade() -> None:
    op.drop_table('contract_settlement_lines')
    op.drop_table('contract_settlements')
