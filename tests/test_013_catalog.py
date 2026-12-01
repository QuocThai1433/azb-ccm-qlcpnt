"""013: đối tác và danh mục dùng chung (TC1, TC2, TC11, TC12 phần nhật ký)."""
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, CatalogItem, Partner
from backend.permissions import load_access
from backend.services import trash
from backend.models import User


def mk_partner(c, code="NTP01", name="Cong ty A", expect=200, **extra):
    r = c.post("/api/qltc/partners", headers=c.csrf, json={"code": code, "name": name, "kind": "NTP", **extra})
    assert r.status_code == expect, r.text
    return r.json()["partner"] if expect == 200 else r.json()


@pytest.fixture()
def nobody(app, make_user, login_as):
    make_user("nobody@azb.test", full_name="Nobody")
    return login_as("nobody@azb.test")


# ---------- TC1: đối tác ----------

def test_tc1_permissions(biz, nobody):
    assert nobody.get("/api/qltc/partners").status_code == 403           # không vai trò, không phòng CCM
    for who in ("pm", "dt", "tp.vt", "ct.vt"):                           # có vai trò: xem được, không sửa
        c = biz.as_(who)
        assert c.get("/api/qltc/partners").status_code == 200, who
        assert c.post("/api/qltc/partners", headers=c.csrf, json={"code": "X", "name": "X"}).status_code == 403, who
    for who in ("admin", "qs", "nv.ccm"):                                # QT, QS (anywhere), phòng CCM: sửa được
        c = biz.as_(who)
        mk_partner(c, f"OK-{who.upper()}".replace(".", ""), "Ten " + who)
    assert len(biz.as_("pm").get("/api/qltc/partners").json()["items"]) == 3


def test_tc1_partner_crud_and_validation(biz):
    c = biz.as_("qs")
    p = mk_partner(c, "ntp-01", " Cong ty Xay dung A ", address="So 1", tax_code="0101")
    assert p["code"] == "NTP-01" and p["name"] == "Cong ty Xay dung A" and p["kind_name"] == "Nhà thầu phụ"
    assert mk_partner(c, "NTP-01", "Trung ma", expect=409)["code"] == "partner_code_taken"
    assert mk_partner(c, "", "Khong ma", expect=422)["code"] == "code_bad"
    assert mk_partner(c, "A B", "Ma co dau cach", expect=422)["code"] == "code_bad"
    assert mk_partner(c, "OK2", "", expect=422)["code"] == "name_required"
    assert c.post("/api/qltc/partners", headers=c.csrf, json={"code": "K1", "name": "K", "kind": "ZZ"}).status_code == 422
    # sửa, khoá phiên bản
    r = c.patch(f"/api/qltc/partners/{p['id']}", headers=c.csrf, json={"name": "Cong ty A moi", "version": p["version"]})
    assert r.status_code == 200 and r.json()["partner"]["name"] == "Cong ty A moi"
    stale = c.patch(f"/api/qltc/partners/{p['id']}", headers=c.csrf, json={"name": "Cu", "version": p["version"]})
    assert stale.status_code == 409
    # tìm kiếm và lọc
    mk_partner(c, "NCC-01", "Nha cung cap thep", kind="NCC")
    items = c.get("/api/qltc/partners", params={"kind": "NCC"}).json()["items"]
    assert [i["code"] for i in items] == ["NCC-01"]
    assert [i["code"] for i in c.get("/api/qltc/partners", params={"q": "thep"}).json()["items"]] == ["NCC-01"]
    assert [i["code"] for i in c.get("/api/qltc/partners", params={"q": "0101"}).json()["items"]] == ["NTP-01"]


def test_tc1_deactivate_keeps_partner_but_can_hide(biz):
    c = biz.as_("admin")
    p = mk_partner(c, "NTP-09", "Ngung dung")
    c.patch(f"/api/qltc/partners/{p['id']}", headers=c.csrf, json={"active": False, "version": p["version"]})
    all_items = c.get("/api/qltc/partners").json()["items"]
    assert any(i["code"] == "NTP-09" and i["active"] is False for i in all_items)
    assert not c.get("/api/qltc/partners", params={"include_inactive": "false"}).json()["items"]


def test_tc1_accounts_exactly_one_default(biz):
    c = biz.as_("nv.ccm")
    p = mk_partner(c)
    a1 = c.post(f"/api/qltc/partners/{p['id']}/accounts", headers=c.csrf,
                json={"account_no": "0011 223344", "bank_name": "Ngan hang A"}).json()["account"]
    a2 = c.post(f"/api/qltc/partners/{p['id']}/accounts", headers=c.csrf,
                json={"account_no": "9988", "bank_name": "Ngan hang B"}).json()["account"]
    assert a1["is_default"] is True and a2["is_default"] is False          # tài khoản đầu tiên tự là mặc định

    def accounts():
        return c.get("/api/qltc/partners").json()["items"][0]["accounts"]

    assert sum(a["is_default"] for a in accounts()) == 1
    c.patch(f"/api/qltc/partner-accounts/{a2['id']}", headers=c.csrf, json={"is_default": True, "version": a2["version"]})
    assert {a["id"]: a["is_default"] for a in accounts()} == {a1["id"]: False, a2["id"]: True}
    dup = c.post(f"/api/qltc/partners/{p['id']}/accounts", headers=c.csrf, json={"account_no": "9988", "bank_name": "Ngan hang B"})
    assert dup.status_code == 409
    bad = c.post(f"/api/qltc/partners/{p['id']}/accounts", headers=c.csrf, json={"account_no": "12;DROP", "bank_name": "X"})
    assert bad.status_code == 422
    c.post(f"/api/qltc/partner-accounts/{a2['id']}/remove", headers=c.csrf)    # xoá mặc định: tài khoản còn lại lên thay
    left = accounts()
    assert [a["id"] for a in left] == [a1["id"]] and left[0]["is_default"] is True


def test_tc1_remove_goes_to_trash_and_restore_guard(biz, app):
    c = biz.as_("admin")
    p = mk_partner(c, "NTP-77", "Se xoa")
    assert c.post(f"/api/qltc/partners/{p['id']}/remove", headers=c.csrf, json={"reason": "nhap nham"}).status_code == 200
    assert c.get("/api/qltc/partners").json()["items"] == []
    with session_scope(app.state.session_factory) as db:
        row = db.get(Partner, p["id"])
        assert row is not None and row.deleted_at is not None and row.delete_reason == "nhap nham"   # không xoá cứng
    mk_partner(c, "NTP-77", "Dung lai ma")                                 # mã đã xoá được dùng lại
    with session_scope(app.state.session_factory) as db:
        admin = db.scalar(select(User).where(User.email == "admin@azb.test"))
        with pytest.raises(AppError) as err:
            trash.restore(db, admin, load_access(db, admin), "partner", p["id"])
        assert err.value.code == "restore_code_taken"
    assert c.post("/api/qltc/partners/99999/remove", headers=c.csrf, json={}).status_code == 404


# ---------- TC2: danh mục ----------

def test_tc2_seeded_catalogs_present(biz):
    c = biz.as_("pm")
    kinds = {k["code"] for k in c.get("/api/qltc/meta").json()["catalog_kinds"]}
    assert kinds == {"GOI_THAU", "LINH_VUC", "LOAI_HD", "CONG_VIEC", "LOAI_TT", "CHUC_VU", "PTTT", "THUE", "TIEN_TE", "GIAI_DOAN"}
    items = c.get("/api/qltc/catalogs").json()["items"]
    assert {i["kind"] for i in items} == kinds                            # mỗi loại có dữ liệu nạp sẵn
    by_kind: dict[str, list] = {}
    for i in items:
        by_kind.setdefault(i["kind"], []).append(i)
    assert {i["code"] for i in by_kind["GOI_THAU"]} == {"XD", "ME", "TK", "PB"}
    assert any(i["code"] == "04" and "không có hợp đồng" in i["name"] for i in by_kind["LOAI_TT"])   # sổ tay mục 8.2
    assert any(i["name"] == "Thanh toán hàng kỳ" for i in by_kind["LOAI_TT"])                       # sổ tay mục 6.2
    assert {i["value"] for i in by_kind["THUE"]} == {0, 500, 800, 1000}
    assert [i["sort_order"] for i in by_kind["GOI_THAU"]] == [1, 2, 3, 4]
    assert [i["code"] for i in c.get("/api/qltc/catalogs", params={"kind": "TIEN_TE"}).json()["items"]] == ["VND", "USD"]


def test_tc2_catalog_crud(biz, app):
    c = biz.as_("qs")
    r = c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "CONG_VIEC", "code": "san-lap", "name": "San lap"})
    assert r.status_code == 200, r.text
    item = r.json()["item"]
    assert item["code"] == "SAN-LAP" and item["sort_order"] == 6          # xếp cuối loại
    dup = c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "CONG_VIEC", "code": "SAN-LAP", "name": "Trung"})
    assert dup.status_code == 409
    assert c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "CHUC_VU", "code": "SAN-LAP", "name": "Khac loai"}).status_code == 200
    assert c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "ZZ", "code": "A", "name": "A"}).status_code == 422
    assert c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "THUE", "code": "15", "name": "Thue 15"}).status_code == 422
    assert c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "THUE", "code": "150", "name": "x", "value": 20000}).status_code == 422
    ok = c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "THUE", "code": "15", "name": "Thue 15%", "value": 1500})
    assert ok.status_code == 200 and ok.json()["item"]["value"] == 1500
    # sửa: mã không đổi, ngừng dùng được
    r = c.patch(f"/api/qltc/catalogs/{item['id']}", headers=c.csrf,
                json={"code": "KHAC", "name": "San lap mat bang", "active": False, "version": item["version"]})
    assert r.status_code == 200 and r.json()["item"]["code"] == "SAN-LAP" and r.json()["item"]["active"] is False
    assert all(i["code"] != "SAN-LAP" for i in c.get("/api/qltc/catalogs", params={"kind": "CONG_VIEC", "include_inactive": "false"}).json()["items"])
    assert c.post(f"/api/qltc/catalogs/{item['id']}/remove", headers=c.csrf, json={}).status_code == 200
    with session_scope(app.state.session_factory) as db:
        assert db.get(CatalogItem, item["id"]).deleted_at is not None
    pm = biz.as_("pm")
    assert pm.post("/api/qltc/catalogs", headers=pm.csrf, json={"kind": "CONG_VIEC", "code": "Z", "name": "Z"}).status_code == 403


# ---------- TC11: vai trò mới ----------

def test_tc11_new_roles_listed_and_assignable(biz, app, make_user):
    admin = biz.as_("admin")
    roles = {r["code"]: r for r in admin.get("/api/roles").json()["items"]}
    for code, name in (("GS", "Giám sát"), ("TK", "Thư ký"), ("CTDA", "Chủ trì dự án")):
        assert roles[code]["name"] == name and roles[code]["system"] is False
    uid = make_user("gs@azb.test", full_name="Giam sat")
    r = admin.post(f"/api/users/{uid}/roles", headers=admin.csrf, json={"role": "GS", "project_id": biz.pid})
    assert r.status_code in (200, 201), r.text
    gs = biz.as_("gs")                                                    # có vai trò nên xem được danh mục, không sửa
    assert gs.get("/api/qltc/catalogs").status_code == 200
    assert gs.post("/api/qltc/partners", headers=gs.csrf, json={"code": "Q", "name": "Q"}).status_code == 403


# ---------- TC12: nhật ký ----------

def test_tc12_audit_of_writes(biz, app):
    c = biz.as_("admin")
    p = mk_partner(c, "NTP-AU", "Audit")
    c.patch(f"/api/qltc/partners/{p['id']}", headers=c.csrf, json={"note": "x", "version": p["version"]})
    a = c.post(f"/api/qltc/partners/{p['id']}/accounts", headers=c.csrf, json={"account_no": "123", "bank_name": "B"}).json()["account"]
    c.patch(f"/api/qltc/partner-accounts/{a['id']}", headers=c.csrf, json={"bank_name": "B2", "version": a["version"]})
    c.post(f"/api/qltc/partner-accounts/{a['id']}/remove", headers=c.csrf)
    i = c.post("/api/qltc/catalogs", headers=c.csrf, json={"kind": "GIAI_DOAN", "code": "AU", "name": "Audit"}).json()["item"]
    c.patch(f"/api/qltc/catalogs/{i['id']}", headers=c.csrf, json={"name": "Audit 2", "version": i["version"]})
    c.post(f"/api/qltc/catalogs/{i['id']}/remove", headers=c.csrf, json={})
    c.post(f"/api/qltc/partners/{p['id']}/remove", headers=c.csrf, json={})
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)))
    assert {"partner.create", "partner.update", "partner.account_add", "partner.account_update", "partner.account_remove",
            "catalog.create", "catalog.update", "trash.delete"} <= actions
