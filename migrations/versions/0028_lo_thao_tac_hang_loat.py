"""lo thao tac hang loat nhieu du an (spec 022)

Revision ID: 0028
Revises: 0027
Create Date: 2026-12-04 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0028'
down_revision = '0027'
branch_labels = None
depends_on = None


def _base() -> list:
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
    op.create_table('bulk_operations',
        sa.Column('step', sa.String(length=10), nullable=False),
        sa.Column('action', sa.String(length=30), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('total', sa.Integer(), nullable=False),
        sa.Column('ok_count', sa.Integer(), nullable=False),
        sa.Column('skipped_count', sa.Integer(), nullable=False),
        *_base(),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_bulk_operations')),
    )
    with op.batch_alter_table('bulk_operations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_bulk_operations_user_id'), ['user_id'], unique=False)
    op.create_table('bulk_operation_items',
        sa.Column('bulk_id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=True),
        sa.Column('object_id', sa.Integer(), nullable=True),
        sa.Column('outcome', sa.String(length=10), nullable=False),
        sa.Column('code', sa.String(length=60), nullable=True),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('audit_id', sa.Integer(), nullable=True),
        *_base(),
        sa.ForeignKeyConstraint(['bulk_id'], ['bulk_operations.id'], name=op.f('fk_bulk_operation_items_bulk_id_bulk_operations')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_bulk_operation_items')),
    )
    with op.batch_alter_table('bulk_operation_items', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_bulk_operation_items_bulk_id'), ['bulk_id'], unique=False)


def downgrade() -> None:
    op.drop_table('bulk_operation_items')
    op.drop_table('bulk_operations')
