"""hop dong va phu luc hop dong thau phu (spec 016)

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-01 18:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0018'
down_revision = '0017'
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
    op.create_table('subcontracts',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=2), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('number', sa.String(length=80), nullable=False),
        sa.Column('doc_date', sa.Date(), nullable=False),
        sa.Column('package', sa.String(length=10), nullable=False),
        sa.Column('content', sa.String(length=1000), nullable=False),
        sa.Column('fields_csv', sa.String(length=200), nullable=True),
        sa.Column('works_csv', sa.String(length=300), nullable=True),
        sa.Column('contract_type', sa.String(length=30), nullable=True),
        sa.Column('partner_id', sa.Integer(), nullable=True),
        sa.Column('account_id', sa.Integer(), nullable=True),
        sa.Column('signer_name', sa.String(length=200), nullable=True),
        sa.Column('signer_title', sa.String(length=30), nullable=True),
        sa.Column('auth_no', sa.String(length=100), nullable=True),
        sa.Column('auth_date', sa.Date(), nullable=True),
        sa.Column('currency', sa.String(length=10), nullable=False),
        sa.Column('by_actual', sa.Boolean(), nullable=False),
        sa.Column('tax_code', sa.String(length=10), nullable=True),
        sa.Column('warranty_bp', sa.Integer(), nullable=False),
        sa.Column('warranty_months', sa.Integer(), nullable=True),
        sa.Column('adjustment', sa.BigInteger(), nullable=False),
        sa.Column('can_pay', sa.Boolean(), nullable=False),
        sa.Column('adjust_terms', sa.Boolean(), nullable=False),
        sa.Column('process_id', sa.Integer(), nullable=True),
        sa.Column('handling_dept', sa.String(length=200), nullable=True),
        sa.Column('received_date', sa.Date(), nullable=True),
        sa.Column('from_date', sa.Date(), nullable=True),
        sa.Column('to_date', sa.Date(), nullable=True),
        sa.Column('hardcopy_note', sa.String(length=200), nullable=True),
        sa.Column('distribution', sa.String(length=300), nullable=True),
        sa.Column('distribution_date', sa.Date(), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_subcontracts_project_id_projects')),
        sa.ForeignKeyConstraint(['parent_id'], ['subcontracts.id'], name=op.f('fk_subcontracts_parent_id_subcontracts')),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], name=op.f('fk_subcontracts_partner_id_partners')),
        sa.ForeignKeyConstraint(['account_id'], ['partner_accounts.id'], name=op.f('fk_subcontracts_account_id_partner_accounts')),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'], name=op.f('fk_subcontracts_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_subcontracts')),
    )
    with op.batch_alter_table('subcontracts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_subcontracts_project_id'), ['project_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_subcontracts_parent_id'), ['parent_id'], unique=False)

    op.create_table('subcontract_lines',
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.String(length=30), nullable=False),
        sa.Column('item', sa.String(length=500), nullable=False),
        sa.Column('unit', sa.String(length=30), nullable=True),
        sa.Column('qty_milli', sa.BigInteger(), nullable=False),
        sa.Column('unit_price', sa.BigInteger(), nullable=False),
        sa.Column('formula', sa.String(length=300), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['owner_id'], ['subcontracts.id'], name=op.f('fk_subcontract_lines_owner_id_subcontracts')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_subcontract_lines')),
    )
    with op.batch_alter_table('subcontract_lines', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_subcontract_lines_owner_id'), ['owner_id'], unique=False)
        batch_op.create_index('uq_subcontract_lines_seq', ['owner_id', 'seq'], unique=True, **_ACTIVE)

    op.create_table('payment_terms',
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('method', sa.String(length=30), nullable=False),
        sa.Column('percent_bp', sa.Integer(), nullable=False),
        sa.Column('days', sa.Integer(), nullable=False),
        sa.Column('guarantee', sa.Boolean(), nullable=False),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['owner_id'], ['subcontracts.id'], name=op.f('fk_payment_terms_owner_id_subcontracts')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_payment_terms')),
    )
    with op.batch_alter_table('payment_terms', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_payment_terms_owner_id'), ['owner_id'], unique=False)


def downgrade() -> None:
    op.drop_table('payment_terms')
    op.drop_table('subcontract_lines')
    op.drop_table('subcontracts')
