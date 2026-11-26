"""Phòng ban, dự án (bản tối thiểu), vai trò, và 8 phòng ban khởi tạo

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-26
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None

# Phòng ban khởi tạo theo tài liệu team (mã, tên). QT đổi tên hoặc thêm phòng sau trong giao diện.
SEED_DEPARTMENTS = [
    ("VT", "Phòng Vật tư (VT)"),
    ("CCM", "Phòng CCM"),
    ("HSSE", "Phòng HSSE"),
    ("THIETBI", "Phòng Thiết bị"),
    ("BIENPHAP", "Phòng Biện pháp"),
    ("HCNS", "Phòng HCNS"),
    ("DUTHAU", "Phòng Dự thầu"),
    ("KETOAN", "Phòng Kế toán"),
]


def upgrade() -> None:
    op.create_table('departments',
    sa.Column('code', sa.String(length=30), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('created_by', sa.Integer(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.Column('updated_by', sa.Integer(), nullable=True),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.Integer(), nullable=True),
    sa.Column('delete_reason', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_departments')),
    sa.UniqueConstraint('code', name=op.f('uq_departments_code'))
    )
    op.create_table('projects',
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=300), nullable=False),
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('created_by', sa.Integer(), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.Column('updated_by', sa.Integer(), nullable=True),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('deleted_at', sa.DateTime(), nullable=True),
    sa.Column('deleted_by', sa.Integer(), nullable=True),
    sa.Column('delete_reason', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_projects')),
    sa.UniqueConstraint('code', name=op.f('uq_projects_code'))
    )
    op.create_table('role_assignments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('project_id', sa.Integer(), nullable=True),
    sa.Column('role', sa.String(length=10), nullable=False),
    sa.Column('granted_by', sa.Integer(), nullable=True),
    sa.Column('granted_at', sa.DateTime(), nullable=False),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.Column('revoked_by', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_role_assignments_project_id_projects')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_role_assignments_user_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_role_assignments'))
    )
    with op.batch_alter_table('role_assignments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_role_assignments_project_id'), ['project_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_role_assignments_user_id'), ['user_id'], unique=False)

    op.create_table('user_departments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('department_id', sa.Integer(), nullable=False),
    sa.Column('removed_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['department_id'], ['departments.id'], name=op.f('fk_user_departments_department_id_departments')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_departments_user_id_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_user_departments')),
    sa.UniqueConstraint('user_id', 'department_id', name=op.f('uq_user_departments_user_id_department_id'))
    )
    with op.batch_alter_table('user_departments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_user_departments_department_id'), ['department_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_user_departments_user_id'), ['user_id'], unique=False)

    # Dữ liệu khởi tạo: 8 phòng ban (thời điểm lưu UTC, không múi giờ, giống kiểu cột).
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    departments = sa.table(
        'departments',
        sa.column('code', sa.String), sa.column('name', sa.String), sa.column('is_active', sa.Boolean),
        sa.column('sort_order', sa.Integer), sa.column('created_at', sa.DateTime),
        sa.column('updated_at', sa.DateTime), sa.column('version', sa.Integer),
    )
    op.bulk_insert(departments, [
        {"code": code, "name": name, "is_active": True, "sort_order": i * 10,
         "created_at": now, "updated_at": now, "version": 1}
        for i, (code, name) in enumerate(SEED_DEPARTMENTS, start=1)
    ])


def downgrade() -> None:
    with op.batch_alter_table('user_departments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_user_departments_user_id'))
        batch_op.drop_index(batch_op.f('ix_user_departments_department_id'))

    op.drop_table('user_departments')
    with op.batch_alter_table('role_assignments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_role_assignments_user_id'))
        batch_op.drop_index(batch_op.f('ix_role_assignments_project_id'))

    op.drop_table('role_assignments')
    op.drop_table('projects')
    op.drop_table('departments')
