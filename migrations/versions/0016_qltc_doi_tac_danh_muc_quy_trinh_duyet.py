"""QLTC nen: doi tac, danh muc dung chung, quy trinh duyet (spec 013)

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-01 10:00:00.000000

Nap san danh muc va quy trinh duyet MAU (QT sua duoc trong giao dien). Migration khong import ma ung dung.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

revision = '0016'
down_revision = '0015'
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


# (kind, code, name, value, note)
CATALOG = [
    *[("GOI_THAU", c, n, None, None) for c, n in
      [("XD", "Xây dựng"), ("ME", "Cơ điện"), ("TK", "Thiết kế"), ("PB", "Phòng/Ban/Trung tâm")]],
    *[("LINH_VUC", c, n, None, None) for c, n in
      [("XD", "Xây dựng"), ("CD", "Cơ điện"), ("NT", "Nội thất"), ("HT", "Hạ tầng"), ("KHAC", "Khác")]],
    *[("LOAI_HD", c, n, None, None) for c, n in
      [("GK", "Hợp đồng giao khoán"), ("NTP", "Hợp đồng nhà thầu phụ"), ("NCC", "Hợp đồng nhà cung cấp"),
       ("DV", "Hợp đồng dịch vụ"), ("NGUYEN_TAC", "Hợp đồng nguyên tắc")]],
    *[("CONG_VIEC", c, n, None, None) for c, n in
      [("NHAN_CONG", "Nhân công"), ("VAT_TU", "Vật tư"), ("THIET_BI", "Thiết bị"), ("DICH_VU", "Dịch vụ"),
       ("THIET_KE", "Thiết kế")]],
    ("LOAI_TT", "01", "Thanh toán hàng kỳ", None, None),
    ("LOAI_TT", "02", "Thanh toán tạm ứng", None, None),
    ("LOAI_TT", "03", "Thanh toán bảo hành", None, None),
    ("LOAI_TT", "04", "Thanh toán đơn hàng không có hợp đồng", None, None),
    *[("CHUC_VU", c, n, None, None) for c, n in
      [("TGD", "Tổng giám đốc"), ("GD", "Giám đốc"), ("PGD", "Phó giám đốc"), ("CT", "Chủ tịch"),
       ("DDPL", "Đại diện pháp luật")]],
    ("PTTT", "TAM_UNG", "Tạm ứng", None, "Tạm ứng theo tỉ lệ giá trị hợp đồng"),
    ("PTTT", "THEO_DOT", "Thanh toán theo đợt", None, "Thanh toán theo khối lượng thực hiện từng đợt"),
    ("PTTT", "GIU_BH", "Giữ lại bảo hành", None, "Giữ lại một phần giá trị để bảo hành"),
    ("PTTT", "QUYET_TOAN", "Quyết toán", None, "Thanh toán phần còn lại khi quyết toán"),
    ("THUE", "0", "Thuế 0%", 0, None),
    ("THUE", "5", "Thuế 5%", 500, None),
    ("THUE", "8", "Thuế 8%", 800, None),
    ("THUE", "10", "Thuế 10%", 1000, None),
    ("TIEN_TE", "VND", "Đồng Việt Nam", None, None),
    ("TIEN_TE", "USD", "Đô la Mỹ", None, None),
    *[("GIAI_DOAN", c, n, None, None) for c, n in
      [("CHUAN_BI", "Chuẩn bị"), ("PHAN_NGAM", "Phần ngầm"), ("PHAN_THAN", "Phần thân"),
       ("HOAN_THIEN", "Hoàn thiện")]],
]

DOC_TYPES = {"KHKK": "Duyệt kế hoạch ký kết hợp đồng", "BCTC": "Duyệt kế hoạch doanh thu chi phí",
             "HD": "Duyệt hợp đồng, phụ lục", "TT": "Duyệt thanh toán", "QT": "Duyệt quyết toán hợp đồng"}
PACKAGES = {"KHKK": ("XD", "ME", "TK"), "BCTC": ("XD", "ME", "TK"), "HD": ("XD", "ME", "TK", "PB"),
            "TT": ("XD", "ME", "TK", "PB"), "QT": ("XD", "ME", "TK", "PB")}
# Ba bước mẫu: công trường -> phòng CCM -> Tổng giám đốc (bộ phận, cấp bậc, vai trò, ngày, trả về bước)
STEPS = [("Công trường", "Chỉ huy trưởng", "CHT", 1, 0), ("Phòng CCM", "Trưởng phòng", "TP", 2, 1),
         ("Ban Tổng giám đốc", "Tổng giám đốc", "TGD", 3, 2)]


def upgrade() -> None:
    op.create_table('partners',
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('kind', sa.String(length=5), nullable=False),
        sa.Column('address', sa.String(length=500), nullable=True),
        sa.Column('tax_code', sa.String(length=30), nullable=True),
        sa.Column('note', sa.String(length=1000), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False),
        *_entity_columns(),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_partners')),
    )
    with op.batch_alter_table('partners', schema=None) as batch_op:
        batch_op.create_index('uq_partners_code', ['code'], unique=True, **_ACTIVE)

    op.create_table('partner_accounts',
        sa.Column('partner_id', sa.Integer(), nullable=False),
        sa.Column('account_no', sa.String(length=50), nullable=False),
        sa.Column('bank_name', sa.String(length=200), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        *_entity_columns(),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], name=op.f('fk_partner_accounts_partner_id_partners')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_partner_accounts')),
    )
    with op.batch_alter_table('partner_accounts', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_partner_accounts_partner_id'), ['partner_id'], unique=False)

    catalog = op.create_table('catalog_items',
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('code', sa.String(length=30), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('value', sa.BigInteger(), nullable=True),
        sa.Column('note', sa.String(length=500), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        *_entity_columns(),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_catalog_items')),
    )
    with op.batch_alter_table('catalog_items', schema=None) as batch_op:
        batch_op.create_index('uq_catalog_items_code', ['kind', 'code'], unique=True, **_ACTIVE)

    processes = op.create_table('approval_processes',
        sa.Column('code', sa.String(length=40), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('doc_type', sa.String(length=10), nullable=False),
        sa.Column('package', sa.String(length=10), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        *_entity_columns(),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_processes')),
    )
    with op.batch_alter_table('approval_processes', schema=None) as batch_op:
        batch_op.create_index('uq_approval_processes_code', ['code'], unique=True, **_ACTIVE)

    steps = op.create_table('approval_process_steps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('process_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('level', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=10), nullable=False),
        sa.Column('days', sa.Integer(), nullable=False),
        sa.Column('can_return', sa.Boolean(), nullable=False),
        sa.Column('return_to_seq', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'],
                                name=op.f('fk_approval_process_steps_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_process_steps')),
    )
    with op.batch_alter_table('approval_process_steps', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_approval_process_steps_process_id'), ['process_id'], unique=False)
        batch_op.create_index('uq_approval_process_steps', ['process_id', 'seq'], unique=True)

    op.create_table('approval_instances',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('doc_type', sa.String(length=10), nullable=False),
        sa.Column('doc_id', sa.Integer(), nullable=False),
        sa.Column('doc_label', sa.String(length=300), nullable=True),
        sa.Column('project_id', sa.Integer(), nullable=True),
        sa.Column('process_id', sa.Integer(), nullable=False),
        sa.Column('submitted_by', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('current_seq', sa.Integer(), nullable=False),
        sa.Column('cycle', sa.Integer(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('step_started_at', sa.DateTime(), nullable=False),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], name=op.f('fk_approval_instances_project_id_projects')),
        sa.ForeignKeyConstraint(['process_id'], ['approval_processes.id'],
                                name=op.f('fk_approval_instances_process_id_approval_processes')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_instances')),
    )
    with op.batch_alter_table('approval_instances', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_approval_instances_project_id'), ['project_id'], unique=False)
        batch_op.create_index('uq_approval_instances_live', ['doc_type', 'doc_id'], unique=True,
                              sqlite_where=sa.text("status IN ('DANG_DUYET', 'DA_DUYET')"),
                              postgresql_where=sa.text("status IN ('DANG_DUYET', 'DA_DUYET')"))

    op.create_table('approval_instance_steps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('instance_id', sa.Integer(), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('department', sa.String(length=100), nullable=False),
        sa.Column('level', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=10), nullable=False),
        sa.Column('days', sa.Integer(), nullable=False),
        sa.Column('can_return', sa.Boolean(), nullable=False),
        sa.Column('return_to_seq', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['instance_id'], ['approval_instances.id'],
                                name=op.f('fk_approval_instance_steps_instance_id_approval_instances')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_instance_steps')),
    )
    with op.batch_alter_table('approval_instance_steps', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_approval_instance_steps_instance_id'), ['instance_id'], unique=False)
        batch_op.create_index('uq_approval_instance_steps', ['instance_id', 'seq'], unique=True)

    op.create_table('approval_actions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('instance_id', sa.Integer(), nullable=False),
        sa.Column('cycle', sa.Integer(), nullable=False),
        sa.Column('seq', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('decision', sa.String(length=10), nullable=False),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('return_to_seq', sa.Integer(), nullable=True),
        sa.Column('at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['instance_id'], ['approval_instances.id'],
                                name=op.f('fk_approval_actions_instance_id_approval_instances')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_approval_actions')),
    )
    with op.batch_alter_table('approval_actions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_approval_actions_instance_id'), ['instance_id'], unique=False)

    # ---- nạp sẵn ----
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    common = {"version": 1, "created_at": now, "updated_at": now}
    order: dict[str, int] = {}
    rows = []
    for kind, code, name, value, note in CATALOG:
        order[kind] = order.get(kind, 0) + 1
        rows.append({"kind": kind, "code": code, "name": name, "value": value, "note": note,
                     "sort_order": order[kind], "active": True, **common})
    op.bulk_insert(catalog, rows)

    proc_rows, step_rows, pid = [], [], 0
    for doc_type, title in DOC_TYPES.items():
        for pkg in PACKAGES[doc_type]:
            pid += 1
            proc_rows.append({"id": pid, "code": f"{pkg}-{doc_type}", "name": f"{pkg} – {title} (mẫu)",
                              "doc_type": doc_type, "package": pkg, "active": True, **common})
            for i, (dept, level, role, days, back) in enumerate(STEPS, 1):
                step_rows.append({"process_id": pid, "seq": i, "department": dept, "level": level, "role": role,
                                  "days": days, "can_return": True, "return_to_seq": back, "active": True})
    op.bulk_insert(processes, proc_rows)
    op.bulk_insert(steps, step_rows)


def downgrade() -> None:
    for table in ('approval_actions', 'approval_instance_steps', 'approval_instances', 'approval_process_steps',
                  'approval_processes', 'catalog_items', 'partner_accounts', 'partners'):
        op.drop_table(table)
