"""Định mức nội bộ AZB: đơn vị, bộ môn, loại công tác, WBS, mã định mức, tài nguyên, công thức (spec 024)

Revision ID: 0030
Revises: 0029
Create Date: 2026-12-04 16:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '0030'
down_revision = '0029'
branch_labels = None
depends_on = None


def _pk():
    return sa.Column('id', sa.Integer(), primary_key=True)


def upgrade() -> None:
    op.create_table('norm_units', _pk(),
                    sa.Column('code', sa.String(10), nullable=False), sa.Column('unit_code', sa.String(30), nullable=False),
                    sa.Column('name', sa.String(100), nullable=False), sa.Column('name_en', sa.String(100)),
                    sa.Column('kind', sa.String(30)), sa.Column('base_unit', sa.String(30)), sa.Column('factor', sa.Float()),
                    sa.Column('note', sa.String(300)), sa.UniqueConstraint('code', name='uq_norm_units_code'))
    op.create_table('norm_disciplines', _pk(),
                    sa.Column('code', sa.String(10), nullable=False), sa.Column('pt_qs_code', sa.String(20)),
                    sa.Column('disc_code', sa.String(40)), sa.Column('name', sa.String(200), nullable=False),
                    sa.Column('name_en', sa.String(200)), sa.Column('phase', sa.String(100)), sa.Column('note', sa.String(300)),
                    sa.UniqueConstraint('code', name='uq_norm_disciplines_code'))
    op.create_table('norm_work_types', _pk(),
                    sa.Column('code', sa.String(10), nullable=False), sa.Column('wt_code', sa.String(20)),
                    sa.Column('name', sa.String(200), nullable=False), sa.Column('name_en', sa.String(200)),
                    sa.Column('form', sa.String(30)), sa.UniqueConstraint('code', name='uq_norm_work_types_code'))
    op.create_table('norm_wbs', _pk(),
                    sa.Column('code', sa.String(10), nullable=False), sa.Column('wbs_code', sa.String(80)),
                    sa.Column('name', sa.String(300), nullable=False), sa.Column('discipline_code', sa.String(10)),
                    sa.Column('work_type_code', sa.String(10)), sa.Column('note', sa.String(300)),
                    sa.UniqueConstraint('code', name='uq_norm_wbs_code'))
    op.create_index('ix_norm_wbs_discipline_code', 'norm_wbs', ['discipline_code'])
    op.create_index('ix_norm_wbs_work_type_code', 'norm_wbs', ['work_type_code'])
    op.create_table('norms', _pk(),
                    sa.Column('code', sa.String(40), nullable=False), sa.Column('status', sa.String(20), nullable=False),
                    sa.Column('discipline_code', sa.String(10)), sa.Column('work_type_code', sa.String(10)),
                    sa.Column('wbs_code', sa.String(10)), sa.Column('unit_code', sa.String(10)),
                    sa.Column('description', sa.String(500), nullable=False), sa.Column('unit_text', sa.String(30)),
                    sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()),
                    sa.UniqueConstraint('code', name='uq_norms_code'))
    for col in ('discipline_code', 'work_type_code', 'wbs_code'):
        op.create_index(f'ix_norms_{col}', 'norms', [col])
    op.create_table('norm_resources', _pk(),
                    sa.Column('code', sa.String(40), nullable=False), sa.Column('name', sa.String(500), nullable=False),
                    sa.Column('unit_code', sa.String(10)), sa.Column('unit_text', sa.String(30)),
                    sa.Column('res_type', sa.String(5), nullable=False), sa.Column('material_group', sa.String(100)),
                    sa.Column('supply_package', sa.String(100)), sa.Column('lead_time_days', sa.Integer()),
                    sa.UniqueConstraint('code', name='uq_norm_resources_code'))
    op.create_index('ix_norm_resources_res_type', 'norm_resources', ['res_type'])
    op.create_table('norm_recipes', _pk(),
                    sa.Column('source_id', sa.Integer(), nullable=False), sa.Column('norm_code', sa.String(40), nullable=False),
                    sa.Column('res_code', sa.String(40), nullable=False), sa.Column('res_type', sa.String(5), nullable=False),
                    sa.Column('qty', sa.Float(), nullable=False), sa.Column('waste', sa.Float(), nullable=False, server_default='0'),
                    sa.Column('unit_text', sa.String(30)), sa.UniqueConstraint('source_id', name='uq_norm_recipes_source_id'))
    op.create_index('ix_norm_recipes_norm_code', 'norm_recipes', ['norm_code'])
    op.create_index('ix_norm_recipes_res_code', 'norm_recipes', ['res_code'])


def downgrade() -> None:
    for t in ('norm_recipes', 'norm_resources', 'norms', 'norm_wbs', 'norm_work_types', 'norm_disciplines', 'norm_units'):
        op.drop_table(t)
