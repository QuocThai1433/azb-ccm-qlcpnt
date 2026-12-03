"""lo nhap chung nhieu du an (spec 021)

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
    op.create_table('import_groups',
        sa.Column('kind', sa.String(length=30), nullable=False),
        sa.Column('source', sa.String(length=30), nullable=True),
        sa.Column('filename', sa.String(length=300), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('rows', sa.Integer(), nullable=False),
        sa.Column('project_count', sa.Integer(), nullable=False),
        sa.Column('stored_name', sa.String(length=64), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('updated_by', sa.Integer(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('deleted_by', sa.Integer(), nullable=True),
        sa.Column('delete_reason', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_import_groups')),
    )
    with op.batch_alter_table('import_groups', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_import_groups_sha256'), ['sha256'], unique=False)
    with op.batch_alter_table('import_batches', schema=None) as batch_op:
        batch_op.add_column(sa.Column('group_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(batch_op.f('fk_import_batches_group_id_import_groups'), 'import_groups', ['group_id'], ['id'])
        batch_op.create_index(batch_op.f('ix_import_batches_group_id'), ['group_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('import_batches', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_import_batches_group_id'))
        batch_op.drop_constraint(batch_op.f('fk_import_batches_group_id_import_groups'), type_='foreignkey')
        batch_op.drop_column('group_id')
    op.drop_table('import_groups')
