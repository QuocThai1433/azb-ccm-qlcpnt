"""Danh mục đối tượng (nhóm, liên hệ) và Danh mục công việc, nhập từ Excel của Bravo (03/12/2026)."""
import openpyxl
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Partner, PartnerAccount, WorkGroup, WorkItem
from backend.services import object_catalog


@pytest.fixture()
def xlsx(tmp_path):
    """File Excel nhỏ có đủ ba trang tính mà lệnh nhập đọc, với dữ liệu tự dựng (không chạm file thật)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NCC_MASTER"
    ws.append(["ma_ncc", "bravo_id", "nhom_ncc", "ten_ncc_chuan", "loai_doi_tuong", "loai_hinh_dn", "mst", "dia_chi",
               "tinh_moi_2025", "nguoi_lien_he", "dien_thoai", "ngan_hang", "chi_nhanh_nh", "ma_nh_bravo", "so_tai_khoan",
               "ban_ghi_chinh", "trung_mst_voi", "ghi_chu_qc"])
    ws.append(["NCC-1", 11, "BET", "CÔNG TY BÊ TÔNG A", "Tổ chức", "Công ty TNHH", "0300000001", "1 Đường A", "Hà Nội", None, None,
               "ACB", "CN 1", None, "123456", "Có", None, None])
    ws.append(["NCCTP-2", 12, "TP", "ĐỘI THẦU PHỤ B", "Cá nhân", None, "0300000002", None, None, "Ông B", "0900", None, None, "4775",
               "999", "Không", "NCC-1", None])
    ws.append(["NCC-3", 13, "VLK", "CÔNG TY C", "Tổ chức", None, None, None, None, None, None, None, None, None, None, "Có", None, None])
    g = wb.create_sheet("DM_NHOM_VT")
    g.append(["ma_nhom", "ten_nhom", "cap", "ma_nhom_cha", "loai_chi_phi"])
    g.append(["1000", "CÔNG TÁC PHỤC VỤ", 1, None, "CPC"])
    g.append(["1200", "TẠM BAN ĐẦU", 2, "1000", "CPC"])
    g.append(["1200.01", "Văn phòng", 3, "1200", "CPC"])
    v = wb.create_sheet("VT_MASTER")
    v.append(["id_bravo", "ma_vt", "ten_vt", "dvt_chuan", "ma_nhom_cha", "ma_nhom_cha_theo_ma", "loai_chi_phi", "nhom_vt",
              "duong_dan", "dang_su_dung"])
    v.append([1, "1200.01.01", "Container VP", "Cái", "1200.01", None, "CPC", "DV", "A > B > C", "Có"])
    v.append([2, "1200.01.02", "Bàn họp", "Cái", "1200.01", None, "CPC", "NVL", None, "Không"])
    v.append([3, "9999.01", None, None, "KHONGCO", None, "VL", "NVL", None, "Có"])      # không tên, nhóm lạ
    path = tmp_path / "danh-muc.xlsx"
    wb.save(path)
    wb.close()
    return str(path)


def test_import_is_idempotent_and_maps_fields(app, xlsx):
    with session_scope(app.state.session_factory) as db:
        first = object_catalog.import_workbook(db, xlsx)
        second = object_catalog.import_workbook(db, xlsx)
    assert first["partners_new"] == 3 and first["items_new"] == 3 and first["groups"] == 3
    assert second["partners_new"] == 0 and second["items_new"] == 0     # chạy lại không sinh bản sao
    with session_scope(app.state.session_factory) as db:
        assert db.query(Partner).count() == 3 and db.query(WorkItem).count() == 3
        a = db.scalar(select(Partner).where(Partner.code == "NCC-1"))
        assert (a.kind, a.group_code, a.object_type, a.province) == ("NCC", "BET", "Tổ chức", "Hà Nội")
        b = db.scalar(select(Partner).where(Partner.code == "NCCTP-2"))
        assert b.kind == "NTP" and "Trùng mã số thuế với NCC-1" in b.note and b.contact == "Ông B"
        accounts = db.scalars(select(PartnerAccount).order_by(PartnerAccount.id)).all()
        assert len(accounts) == 2 and accounts[0].bank_name == "ACB - CN 1" and accounts[1].bank_name == "Chưa rõ (mã Bravo 4775)"
        stopped = db.scalar(select(WorkItem).where(WorkItem.code == "1200.01.02"))
        assert stopped.active is False and stopped.group_code == "1200.01"
        odd = db.scalar(select(WorkItem).where(WorkItem.code == "9999.01"))
        assert odd.name == "9999.01" and odd.group_code is None           # thiếu tên: dùng mã; nhóm lạ: chưa vào nhóm
        assert db.query(AuditLog).filter(AuditLog.action == "catalog.import_excel").count() == 2


def test_work_tree_counts_and_filter(app, xlsx):
    with session_scope(app.state.session_factory) as db:
        object_catalog.import_workbook(db, xlsx)
        tree = object_catalog.work_tree(db)
        counts = {g["code"]: g["count"] for g in tree["groups"]}
        assert counts == {"1000": 2, "1200": 2, "1200.01": 2} and tree["ungrouped"] == 1   # nhóm cha cộng cả nhóm con
        from backend.pagination import PageParams
        rows, total = object_catalog.list_items(db, PageParams(1, 50), group="1000")
        assert total == 2
        rows, total = object_catalog.list_items(db, PageParams(1, 50), group="-")
        assert total == 1 and rows[0]["code"] == "9999.01"
        rows, total = object_catalog.list_items(db, PageParams(1, 50), q="bàn", include_inactive=False)
        assert total == 0                                                  # "Bàn họp" đã ngừng dùng


def test_work_item_api_permissions_and_crud(biz, app, xlsx):
    with session_scope(app.state.session_factory) as db:
        object_catalog.import_workbook(db, xlsx)
    pm = biz.as_("pm")                                                     # có vai trò: xem được, không sửa
    assert pm.get("/api/qltc/work-tree").status_code == 200
    assert pm.get("/api/qltc/work-items", params={"group": "1000"}).json()["total"] == 2
    assert pm.post("/api/qltc/work-items", headers=pm.csrf, json={"code": "X1", "name": "X"}).status_code == 403
    c = biz.as_("qs")
    r = c.post("/api/qltc/work-items", headers=c.csrf, json={"code": "n.01", "name": "Công việc mới", "unit": "m2",
                                                             "group_code": "1200.01", "cost_type": "VL"})
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["code"] == "N.01" and item["cost_type_name"] == "Vật liệu"
    assert c.post("/api/qltc/work-items", headers=c.csrf, json={"code": "N.01", "name": "Trùng"}).status_code == 409
    assert c.post("/api/qltc/work-items", headers=c.csrf, json={"code": "N.02", "name": "Sai nhóm", "group_code": "NOPE"}).status_code == 422
    r = c.patch(f"/api/qltc/work-items/{item['id']}", headers=c.csrf, json={"name": "Đã sửa", "active": False, "version": item["version"]})
    assert r.status_code == 200 and r.json()["item"]["active"] is False
    stale = c.patch(f"/api/qltc/work-items/{item['id']}", headers=c.csrf, json={"name": "Cũ", "version": item["version"]})
    assert stale.status_code == 409                                         # hai người cùng sửa: bản cũ bị từ chối
    with session_scope(app.state.session_factory) as db:
        actions = {a for (a,) in db.execute(select(AuditLog.action)).all()}
    assert {"work_item.create", "work_item.update"} <= actions


def test_partner_groups_filter_and_validation(biz):
    c = biz.as_("qs")
    r = c.post("/api/qltc/partners", headers=c.csrf, json={"code": "B1", "name": "Bê tông 1", "group_code": "BET", "phone": "0900"})
    assert r.status_code == 200, r.text
    assert r.json()["partner"]["kind"] == "NCC"                             # kind theo nhóm khi không nêu
    c.post("/api/qltc/partners", headers=c.csrf, json={"code": "T1", "name": "Thầu 1", "group_code": "TP"})
    assert c.post("/api/qltc/partners", headers=c.csrf, json={"code": "Z1", "name": "Z", "group_code": "NOPE"}).status_code == 422
    meta = c.get("/api/qltc/meta").json()
    assert {"code": "BET", "name": "Bê tông", "parent": "NCC"} in meta["partner_groups"]
    assert [p["code"] for p in c.get("/api/qltc/partners", params={"group": "NCC"}).json()["items"]] == ["B1"]   # nhóm cha gồm nhóm con
    assert [p["code"] for p in c.get("/api/qltc/partners", params={"group": "TP"}).json()["items"]] == ["T1"]
