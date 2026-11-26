"""Dự án (thêm cột), danh mục mã chuẩn, cây mã dự án, phòng phụ trách, ánh xạ mã; 8 nút cấp 1 khởi tạo

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-26
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None

# 8 nút cấp 1 theo spec 000 mục 5: (mã, tên, các mã phòng phụ trách mặc định). Code 80 chưa có tên và phòng (Q1);
# code 60 giao P.CCM theo mặc định của Q1. QT sửa được tất cả trong giao diện.
SEED_TEMPLATES = [
    ("10", "Prelims (chi phí chung)", ["CCM", "HSSE"]),
    ("20", "Thiết bị ván khuôn, cẩu", ["THIETBI", "BIENPHAP"]),
    ("30", "Vật tư", ["VT"]),
    ("40", "Nhân công", ["CCM"]),
    ("50", "Máy", ["CCM"]),
    ("60", "Thầu phụ", ["CCM"]),
    ("70", "Prelims (chi phí chung)", ["CCM", "HCNS"]),
    ("80", "(Chưa đặt tên)", []),
]


def _base_columns() -> list:
    """Cột chung của bảng nghiệp vụ (mixin BaseEntity)."""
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
    # ---- 1. Cột mới của bảng projects. code_key điền trước rồi mới đặt NOT NULL và duy nhất (dòng cũ vẫn hợp lệ).
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.add_column(sa.Column('code_key', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('location', sa.String(length=300), nullable=True))
        batch_op.add_column(sa.Column('investor', sa.String(length=300), nullable=True))
        batch_op.add_column(sa.Column('start_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('end_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('pm_user_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('period1_start', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('threshold5_bp', sa.Integer(), nullable=False, server_default='500'))
        batch_op.add_column(sa.Column('threshold6_bp', sa.Integer(), nullable=False, server_default='500'))
        batch_op.add_column(sa.Column('ncr_explain_days', sa.Integer(), nullable=False, server_default='7'))
        batch_op.add_column(sa.Column('status', sa.String(length=20), nullable=False, server_default='BAN_GIAO'))
    op.execute("UPDATE projects SET code_key = lower(code)")
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.alter_column('code_key', existing_type=sa.String(length=20), nullable=False)
        batch_op.create_unique_constraint(batch_op.f('uq_projects_code_key'), ['code_key'])
        batch_op.create_foreign_key(batch_op.f('fk_projects_pm_user_id_users'), 'users', ['pm_user_id'], ['id'])

    # ---- 2. Bảng mới.
    op.create_table('cost_code_templates',
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('code_key', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('unit', sa.String(length=20), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        *_base_columns(),
        sa.ForeignKeyConstraint(['parent_id'], ['cost_code_templates.id'], name=op.f('fk_cost_code_templates_parent_id_cost_code_templates')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_cost_code_templates')),
        sa.UniqueConstraint('code_key', name=op.f('uq_cost_code_templates_code_key')),
    )
    with op.batch_alter_table('cost_code_templates', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_cost_code_templates_parent_id'), ['parent_id'], unique=False)

    op.create_table('template_code_departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('template_id', sa.Integer(), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=False),
        sa.Column('removed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], name=op.f('fk_template_code_departments_department_id_departments')),
        sa.ForeignKeyConstraint(['template_id'], ['cost_code_templates.id'], name=op.f('fk_template_code_departments_template_id_cost_code_templates')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_template_code_departments')),
        sa.UniqueConstraint('template_id', 'department_id', name=op.f('uq_template_code_departments_template_id_department_id')),
    )
    with op.batch_alter_table('template_code_departments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_template_code_departments_department_id'), ['department_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_template_code_departments_template_id'), ['template_id'], unique=False)

    op.create_table('project_cost_codes',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('code_key', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('unit', sa.String(length=20), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('source_template_id', sa.Integer(), nullable=True),
        sa.Column('is_custom', sa.Boolean(), nullable=False),
        *_base_columns(),
        sa.ForeignKeyConstraint(['parent_id'], ['project_cost_codes.id'], name=op.f('fk_project_cost_codes_parent_id_project_cost_codes')),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_project_cost_codes_project_id_projects')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project_cost_codes')),
        sa.UniqueConstraint('project_id', 'code_key', name=op.f('uq_project_cost_codes_project_id_code_key')),
    )
    with op.batch_alter_table('project_cost_codes', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_project_cost_codes_parent_id'), ['parent_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_project_cost_codes_project_id'), ['project_id'], unique=False)

    op.create_table('project_code_departments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_code_id', sa.Integer(), nullable=False),
        sa.Column('department_id', sa.Integer(), nullable=False),
        sa.Column('removed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['department_id'], ['departments.id'], name=op.f('fk_project_code_departments_department_id_departments')),
        sa.ForeignKeyConstraint(['project_code_id'], ['project_cost_codes.id'], name=op.f('fk_project_code_departments_project_code_id_project_cost_codes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_project_code_departments')),
        sa.UniqueConstraint('project_code_id', 'department_id', name=op.f('uq_project_code_departments_project_code_id_department_id')),
    )
    with op.batch_alter_table('project_code_departments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_project_code_departments_department_id'), ['department_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_project_code_departments_project_code_id'), ['project_code_id'], unique=False)

    op.create_table('code_mappings',
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('source', sa.String(length=20), nullable=False),
        sa.Column('source_code', sa.String(length=50), nullable=False),
        sa.Column('source_code_key', sa.String(length=50), nullable=False),
        sa.Column('project_code_id', sa.Integer(), nullable=False),
        *_base_columns(),
        sa.ForeignKeyConstraint(['project_code_id'], ['project_cost_codes.id'], name=op.f('fk_code_mappings_project_code_id_project_cost_codes')),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_code_mappings_project_id_projects')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_code_mappings')),
    )
    with op.batch_alter_table('code_mappings', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_code_mappings_project_code_id'), ['project_code_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_code_mappings_project_id'), ['project_id'], unique=False)
        # Duy nhất từng phần: chỉ tính dòng chưa gỡ, để gỡ rồi thêm lại cùng mã nguồn được (D5).
        batch_op.create_index('uq_code_mappings_active', ['project_id', 'source', 'source_code_key'], unique=True,
                              sqlite_where=sa.text('deleted_at IS NULL'), postgresql_where=sa.text('deleted_at IS NULL'))

    # ---- 3. Dữ liệu khởi tạo: 8 nút cấp 1 và phòng mặc định (tra phòng theo mã; thiếu phòng nào thì bỏ qua dòng gắn đó).
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    templates = sa.table(
        'cost_code_templates',
        sa.column('id', sa.Integer), sa.column('code', sa.String), sa.column('code_key', sa.String),
        sa.column('name', sa.String), sa.column('level', sa.Integer), sa.column('is_active', sa.Boolean),
        sa.column('sort_order', sa.Integer), sa.column('created_at', sa.DateTime),
        sa.column('updated_at', sa.DateTime), sa.column('version', sa.Integer),
    )
    op.bulk_insert(templates, [
        {"code": code, "code_key": code.casefold(), "name": name, "level": 1, "is_active": True,
         "sort_order": int(code), "created_at": now, "updated_at": now, "version": 1}
        for code, name, _depts in SEED_TEMPLATES
    ])
    bind = op.get_bind()
    template_ids = dict(bind.execute(sa.text("SELECT code, id FROM cost_code_templates")).all())
    department_ids = dict(bind.execute(sa.text("SELECT code, id FROM departments")).all())
    links = sa.table('template_code_departments', sa.column('template_id', sa.Integer),
                     sa.column('department_id', sa.Integer))
    rows = [{"template_id": template_ids[code], "department_id": department_ids[d]}
            for code, _name, depts in SEED_TEMPLATES for d in depts if d in department_ids]
    if rows:
        op.bulk_insert(links, rows)


def downgrade() -> None:
    with op.batch_alter_table('code_mappings', schema=None) as batch_op:
        batch_op.drop_index('uq_code_mappings_active')
        batch_op.drop_index(batch_op.f('ix_code_mappings_project_id'))
        batch_op.drop_index(batch_op.f('ix_code_mappings_project_code_id'))
    op.drop_table('code_mappings')

    with op.batch_alter_table('project_code_departments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_project_code_departments_project_code_id'))
        batch_op.drop_index(batch_op.f('ix_project_code_departments_department_id'))
    op.drop_table('project_code_departments')

    with op.batch_alter_table('project_cost_codes', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_project_cost_codes_project_id'))
        batch_op.drop_index(batch_op.f('ix_project_cost_codes_parent_id'))
    op.drop_table('project_cost_codes')

    with op.batch_alter_table('template_code_departments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_template_code_departments_template_id'))
        batch_op.drop_index(batch_op.f('ix_template_code_departments_department_id'))
    op.drop_table('template_code_departments')

    with op.batch_alter_table('cost_code_templates', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_cost_code_templates_parent_id'))
    op.drop_table('cost_code_templates')

    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f('fk_projects_pm_user_id_users'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('uq_projects_code_key'), type_='unique')
        for column in ('status', 'ncr_explain_days', 'threshold6_bp', 'threshold5_bp', 'period1_start',
                       'pm_user_id', 'end_date', 'start_date', 'investor', 'location', 'code_key'):
            batch_op.drop_column(column)
