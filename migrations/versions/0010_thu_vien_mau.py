"""thu vien mau: thu muc va file mau dung chung (spec 010)

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-27 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime, timezone

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None

# Tên 8 thư mục gốc theo docs/nghiep-vu.md (giữ đồng bộ với backend/services/library.py::ROOT_FOLDERS).
ROOTS = [
    ("B0", "B0 Hợp đồng & bàn giao"), ("B1", "B1 KH tổng thể"), ("B2", "B2 KH chi tiết"),
    ("B3", "B3 Ghi nhận thực tế"), ("B4", "B4 So sánh, đánh giá"), ("B5", "B5 Kiểm soát thay đổi ngân sách"),
    ("B6", "B6 Điều chỉnh KH chi tiết"), ("B7", "B7 Đóng dự án & quyết toán"),
]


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
    folders = op.create_table('library_folders',
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('name_key', sa.String(length=100), nullable=False),
        sa.Column('step_code', sa.String(length=2), nullable=True),
        sa.Column('deleted_with_id', sa.Integer(), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['parent_id'], ['library_folders.id'], name=op.f('fk_library_folders_parent_id_library_folders')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_library_folders')),
        sa.UniqueConstraint('step_code', name=op.f('uq_library_folders_step_code')),
    )
    with op.batch_alter_table('library_folders', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_library_folders_parent_id'), ['parent_id'], unique=False)
        batch_op.create_index('uq_library_folders_name', ['parent_id', 'name_key'], unique=True,
                              sqlite_where=sa.text('deleted_at IS NULL'), postgresql_where=sa.text('deleted_at IS NULL'))

    op.create_table('library_files',
        sa.Column('folder_id', sa.Integer(), nullable=False),
        sa.Column('original_name', sa.String(length=300), nullable=False),
        sa.Column('stored_name', sa.String(length=64), nullable=False),
        sa.Column('size', sa.BigInteger(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('note', sa.String(length=500), nullable=True),
        sa.Column('deleted_with_id', sa.Integer(), nullable=True),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['folder_id'], ['library_folders.id'], name=op.f('fk_library_files_folder_id_library_folders')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_library_files')),
        sa.UniqueConstraint('stored_name', name=op.f('uq_library_files_stored_name')),
    )
    with op.batch_alter_table('library_files', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_library_files_folder_id'), ['folder_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_library_files_sha256'), ['sha256'], unique=False)

    now = datetime.now(timezone.utc).replace(tzinfo=None)    # cột UTC không múi giờ (UTCDateTime)
    op.bulk_insert(folders, [
        {"parent_id": None, "name": name, "name_key": name.lower(), "step_code": code, "version": 1,
         "created_at": now, "updated_at": now}
        for code, name in ROOTS
    ])


def downgrade() -> None:
    with op.batch_alter_table('library_files', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_library_files_sha256'))
        batch_op.drop_index(batch_op.f('ix_library_files_folder_id'))
    op.drop_table('library_files')
    with op.batch_alter_table('library_folders', schema=None) as batch_op:
        batch_op.drop_index('uq_library_folders_name', sqlite_where=sa.text('deleted_at IS NULL'), postgresql_where=sa.text('deleted_at IS NULL'))
        batch_op.drop_index(batch_op.f('ix_library_folders_parent_id'))
    op.drop_table('library_folders')
