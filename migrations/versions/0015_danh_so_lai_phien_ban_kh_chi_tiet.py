"""danh so lai phien ban KH chi tiet cho lien tuc (v1, v5 -> v1, v2)

Revision ID: 0015
Revises: 0014
Create Date: 2026-11-27 16:00:00.000000

Du lieu cu tao luc ma con dem ca ban da xoa nen co lo hong (v1 roi v5). Danh lai so cac ban CHUA XOA theo thu tu cu
thanh 1, 2, 3... Cac bang khac tham chieu phien ban theo id nen khong anh huong. Ban trong thung rac giu so cu;
neu khoi phuc ma so bi chiem thi tu duoc danh so tiep (guard o backend/services/b2.py).
"""
from alembic import op
import sqlalchemy as sa

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    rows = conn.execute(sa.text(
        "SELECT id, project_id, number FROM plan_versions WHERE deleted_at IS NULL ORDER BY project_id, number")).fetchall()
    seq: dict[int, int] = {}
    # Duyet tang dan: so moi luon <= so cu nen khong bao gio dung do chi muc duy nhat.
    for vid, pid, number in rows:
        seq[pid] = seq.get(pid, 0) + 1
        if number != seq[pid]:
            conn.execute(sa.text("UPDATE plan_versions SET number = :n WHERE id = :id"), {"n": seq[pid], "id": vid})


def downgrade() -> None:
    pass   # khong khoi phuc duoc so cu (khong luu); so lien tuc van hop le
