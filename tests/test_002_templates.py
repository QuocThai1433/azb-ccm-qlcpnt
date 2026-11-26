"""Danh mục mã chuẩn của công ty: quyền, thêm sửa, ngừng dùng, thùng rác, phòng mặc định (TC4, TC17, TC18)."""
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, CostCodeTemplate, User
from backend.services import code_tree as ct

BASE = "/api/cost-code-catalog"


@pytest.fixture()
def people(make_user, make_project, grant, put_in_department, login_as):
    p = make_project("DA-1")
    spec = {"admin": (None, "QT", None), "tp.ccm": (p, "TP", "CCM"), "nv.ccm": (p, "NV", "CCM"), "qs": (p, "QS", None),
            "pm": (p, "PM", None), "tp.vt": (p, "TP", "VT")}
    for name, (proj, role, dept) in spec.items():
        uid = make_user(f"{name}@azb.test")
        grant(uid, role, proj)
        if dept:
            put_in_department(uid, dept)
    return lambda name: login_as(f"{name}@azb.test")


def by_code(c, **params):
    return {n["code"]: n for n in c.get(BASE, params=params).json()["items"]}


# ---------- TC18: quyền ----------

def test_tc18_catalog_routes_permission(people):
    n30 = by_code(people("admin"))["30"]["id"]
    for i, (who, ok) in enumerate((("admin", True), ("tp.ccm", True), ("nv.ccm", True), ("qs", False), ("pm", False), ("tp.vt", False))):
        c = people(who)
        assert (c.get(BASE).status_code == 200) is ok, who
        r = c.post(BASE, headers=c.csrf, json={"parent_id": n30, "code": f"30.9{i}", "name": "Thu"})
        assert (r.status_code == 200) is ok, who
        if not ok:
            assert r.status_code == 403
        else:
            nid = r.json()["node"]["id"]
            assert c.patch(f"{BASE}/{nid}", headers=c.csrf, json={"name": "Thu 2"}).status_code == 200
            c.post(f"{BASE}/{nid}/trash", headers=c.csrf, json={})
    assert people("qs").post(f"{BASE}/1/deactivate", headers=people("qs").csrf, json={}).status_code == 403


def test_anonymous_cannot_read_catalog(client):
    assert client.get(BASE).status_code == 401


# ---------- thêm, sửa ----------

def test_catalog_seed_and_crud_and_audit(people, app):
    c = people("tp.ccm")
    seeded = by_code(c)
    assert set(seeded) == {"10", "20", "30", "40", "50", "60", "70", "80"}
    assert seeded["30"]["department_ids"] and seeded["80"]["name"] == "(Chưa đặt tên)" and seeded["80"]["department_ids"] == []
    n30 = seeded["30"]["id"]
    r = c.post(BASE, headers=c.csrf, json={"parent_id": n30, "code": "30.01", "name": "Xi mang"})
    assert r.status_code == 200 and r.json()["node"]["level"] == 2
    child = r.json()["node"]
    r = c.post(BASE, headers=c.csrf, json={"parent_id": child["id"], "code": "30.01.01", "name": "PC40", "unit": "kg"})
    assert r.status_code == 200 and r.json()["node"]["unit"] == "kg"
    assert c.post(BASE, headers=c.csrf, json={"parent_id": n30, "code": "30.01", "name": "Trung"}).status_code == 409
    r = c.patch(f"{BASE}/{child['id']}", headers=c.csrf, json={"name": "Xi mang PC", "version": child["version"]})
    assert r.status_code == 200 and r.json()["node"]["name"] == "Xi mang PC"
    r = c.patch(f"{BASE}/{child['id']}", headers=c.csrf, json={"name": "Cu", "version": child["version"]})   # bản đã cũ
    assert r.status_code == 409 and r.json()["code"] == "conflict"
    with session_scope(app.state.session_factory) as db:
        actions = [a.action for a in db.scalars(select(AuditLog).where(AuditLog.object_type == "catalog_code"))]
    assert actions.count("catalog_code.create") == 2 and "catalog_code.update" in actions


def test_level1_out_of_range_only_for_admin(people):
    tp, admin = people("tp.ccm"), people("admin")
    r = tp.post(BASE, headers=tp.csrf, json={"code": "95", "name": "Ngoai dai"})
    assert r.status_code == 422 and r.json()["code"] == "level1_range"
    r = tp.post(BASE, headers=tp.csrf, json={"code": "95", "name": "Ngoai dai", "allow_out_of_range": True})
    assert r.status_code == 403                                                      # chỉ QT được bật cờ
    r = admin.post(BASE, headers=admin.csrf, json={"code": "95", "name": "Ngoai dai", "allow_out_of_range": True})
    assert r.status_code == 200 and r.json()["node"]["level"] == 1


def test_tc4_catalog_enforces_levels(people):
    c = people("admin")
    parent = by_code(c)["30"]["id"]
    for code, depth_parent in (("30.01", parent),):
        node = c.post(BASE, headers=c.csrf, json={"parent_id": depth_parent, "code": code, "name": "c2"}).json()["node"]
    n3 = c.post(BASE, headers=c.csrf, json={"parent_id": node["id"], "code": "30.01.01", "name": "c3"}).json()["node"]
    n4 = c.post(BASE, headers=c.csrf, json={"parent_id": n3["id"], "code": "30.01.01.01", "name": "c4"}).json()["node"]
    r = c.post(BASE, headers=c.csrf, json={"parent_id": n4["id"], "code": "30.01.01.01.01", "name": "c5"})
    assert r.status_code == 422 and r.json()["code"] == "tree_depth"


def test_unique_index_is_last_line_of_defence(app, make_user, monkeypatch):
    """Hai người thêm cùng mã cùng lúc: kiểm trước không thấy nhưng chỉ mục duy nhất của CSDL vẫn chặn, báo lỗi hiểu được."""
    uid = make_user("actor@azb.test")
    with session_scope(app.state.session_factory) as db:
        actor = db.get(User, uid)
        ct.create_node(db, actor, CostCodeTemplate, project_id=None, parent_id=None, code="55", name="Mot")
        monkeypatch.setattr(ct, "_all_keys_taken", lambda *a, **k: False)    # giả vờ kiểm trước không thấy
        with pytest.raises(AppError) as e:
            ct.create_node(db, actor, CostCodeTemplate, project_id=None, parent_id=None, code="55", name="Hai")
        assert e.value.code == "code_duplicate" and e.value.status == 409


# ---------- ngừng dùng ----------

def test_catalog_deactivate_and_activate(people):
    c = people("nv.ccm")
    n = by_code(c)["40"]
    r = c.post(f"{BASE}/{n['id']}/deactivate", headers=c.csrf, json={"version": n["version"]})
    assert r.status_code == 200 and r.json()["node"]["is_active"] is False
    assert "40" not in by_code(c, include_inactive="false")
    r = c.post(f"{BASE}/{n['id']}/activate", headers=c.csrf, json={})
    assert r.json()["node"]["is_active"] is True


# ---------- phòng mặc định ----------

def test_catalog_default_departments(people, dept_id):
    c = people("tp.ccm")
    n80 = by_code(c)["80"]
    r = c.put(f"{BASE}/{n80['id']}/departments", headers=c.csrf, json={"department_ids": [dept_id("HCNS"), dept_id("VT")]})
    assert r.status_code == 200 and sorted(r.json()["node"]["department_ids"]) == sorted([dept_id("HCNS"), dept_id("VT")])
    r = c.put(f"{BASE}/{n80['id']}/departments", headers=c.csrf, json={"department_ids": [dept_id("VT")]})
    assert r.json()["node"]["department_ids"] == [dept_id("VT")]
    assert c.put(f"{BASE}/{n80['id']}/departments", headers=c.csrf, json={"department_ids": [987654]}).status_code == 422


# ---------- TC17: thùng rác của danh mục chuẩn ----------

def test_tc17_catalog_trash_keeps_code_reserved(people):
    tp, qs = people("tp.ccm"), people("qs")
    n30 = by_code(tp)["30"]["id"]
    child = tp.post(BASE, headers=tp.csrf, json={"parent_id": n30, "code": "30.09", "name": "Tam"}).json()["node"]
    # Nút còn con thì không vào thùng rác.
    sub = tp.post(BASE, headers=tp.csrf, json={"parent_id": child["id"], "code": "30.09.01", "name": "Con"}).json()["node"]
    r = tp.post(f"{BASE}/{child['id']}/trash", headers=tp.csrf, json={})
    assert r.status_code == 409 and r.json()["code"] == "in_use"
    assert tp.post(f"{BASE}/{sub['id']}/trash", headers=tp.csrf, json={"reason": "thua"}).status_code == 200
    assert "30.09.01" not in by_code(tp)
    # Mã vẫn giữ chỗ trong thùng rác.
    r = tp.post(BASE, headers=tp.csrf, json={"parent_id": child["id"], "code": "30.09.01", "name": "Moi"})
    assert r.status_code == 409 and r.json()["code"] == "code_duplicate"
    # Quyền khôi phục: QS không, TP của P.CCM có (loại không thuộc dự án nên cần quyền phạm vi hệ thống).
    assert qs.post(f"/api/trash/catalog_code/{sub['id']}/restore", headers=qs.csrf).status_code == 403
    assert tp.post(f"/api/trash/catalog_code/{sub['id']}/restore", headers=tp.csrf).status_code == 200
    assert "30.09.01" in by_code(tp)
    # Không khôi phục con khi cha đang ở thùng rác.
    tp.post(f"{BASE}/{sub['id']}/trash", headers=tp.csrf, json={})
    tp.post(f"{BASE}/{child['id']}/trash", headers=tp.csrf, json={})
    r = tp.post(f"/api/trash/catalog_code/{sub['id']}/restore", headers=tp.csrf)
    assert r.status_code == 409 and r.json()["code"] == "restore_blocked"


def test_catalog_trash_visible_only_to_those_who_can_restore(people):
    tp, qs = people("tp.ccm"), people("qs")
    n = tp.post(BASE, headers=tp.csrf, json={"parent_id": by_code(tp)["30"]["id"], "code": "30.50", "name": "X"}).json()["node"]
    tp.post(f"{BASE}/{n['id']}/trash", headers=tp.csrf, json={})
    assert any(i["type"] == "catalog_code" for i in tp.get("/api/trash").json()["items"])
    assert qs.get("/api/trash").status_code == 422                                  # QS phải chọn dự án, và không thấy mục chuẩn của công ty
