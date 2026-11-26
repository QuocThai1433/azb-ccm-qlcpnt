"""Cây mã của dự án qua HTTP: phạm vi theo phòng (TC7, kiểm đầu cuối TC8 của 001), ngừng dùng, khoá, thùng rác, quyền."""
import time

import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import CostCodeTemplate, ProjectCostCode
from backend.services import code_usage

TREE = [
    {"code": "20", "name": "Thiet bi", "depts": ["THIETBI"], "children": [{"code": "20.01", "name": "Cau thap", "depts": ["VT"]}]},
    {"code": "30", "name": "Vat tu", "depts": ["VT"], "children": [
        {"code": "30.01", "name": "Xi mang", "children": [{"code": "30.01.01", "name": "PC40", "unit": "kg"}]},
        {"code": "30.02", "name": "Cat"}]},
    {"code": "40", "name": "Nhan cong", "depts": ["CCM"], "children": [{"code": "40.01", "name": "Tho xay"}]},
]


@pytest.fixture()
def fake_usage():
    used: dict[int, int] = {}
    code_usage.register("dòng ngân sách (giả)", lambda db, n: used.get(n.id, 0))
    yield used
    code_usage.unregister("dòng ngân sách (giả)")


@pytest.fixture()
def world(make_user, make_project, make_tree, grant, put_in_department, login_as):
    """Dự án A có cây mã, dự án B riêng; người dùng đủ các vai trò. Trả về hàm `as_(email)` để đăng nhập."""
    pa, pb = make_project("DA-A", "Du an A"), make_project("DA-B", "Du an B")
    ids = make_tree(pa, TREE)
    ids_b = make_tree(pb, [{"code": "30", "name": "Vat tu B"}])
    people = {
        "admin": (None, "QT", None), "qs": (pa, "QS", None), "kt": (pa, "KT", None), "pm": (pa, "PM", None),
        "tp.vt": (pa, "TP", "VT"), "ct.vt": (pa, "CT", "VT"), "nv.ccm": (pa, "NV", "CCM"), "tp.hsse": (pa, "TP", "HSSE"),
        "other": (pb, "QS", None),
    }
    for name, (proj, role, dept) in people.items():
        uid = make_user(f"{name}@azb.test", full_name=name)
        grant(uid, role, proj)
        if dept:
            put_in_department(uid, dept)

    class W:
        pid, pid_b, node, node_b = pa, pb, ids, ids_b

        @staticmethod
        def as_(name):
            return login_as(f"{name}@azb.test")

    return W


def codes_of(resp, with_context=True):
    assert resp.status_code == 200, resp.text
    return {n["code"]: n["context_only"] for n in resp.json()["items"] if with_context or not n["context_only"]}


# ---------- TC7: kiểm đầu cuối TC8 của 001 ----------

def test_tc7_department_scope_end_to_end(world):
    url = f"/api/projects/{world.pid}/cost-codes"
    vt = codes_of(world.as_("tp.vt").get(url))
    # P.VT: code 30 và con cháu; 20.01 gắn riêng VT nên thấy, kèm tổ tiên 20 chỉ để hiện đường dẫn; không thấy code 40.
    assert vt == {"30": False, "30.01": False, "30.01.01": False, "30.02": False, "20.01": False, "20": True}
    assert not any(c.startswith("40") for c in vt)
    assert codes_of(world.as_("ct.vt").get(url)) == vt                              # CT cùng phòng VT: như nhau
    everything = {"20", "20.01", "30", "30.01", "30.01.01", "30.02", "40", "40.01"}
    for who in ("nv.ccm", "qs", "kt", "pm", "admin"):                              # P.CCM và các vai trò thấy cả cây
        got = codes_of(world.as_(who).get(url))
        assert set(got) == everything and not any(got.values()), who
    assert codes_of(world.as_("tp.hsse").get(url)) == {}                            # phòng không có code nào: không thấy gì
    # Nút chỉ làm đường dẫn không lộ gì ngoài mã, tên và cấp.
    ctx_node = next(n for n in world.as_("tp.vt").get(url).json()["items"] if n["code"] == "20")
    assert set(ctx_node) == {"id", "code", "name", "level", "parent_id", "context_only"}
    # Chọn mã khi nhập liệu: không có nút đường dẫn.
    pick = {n["code"] for n in world.as_("tp.vt").get(url + "/pickable").json()["items"]}
    assert pick == {"30", "30.01", "30.01.01", "30.02", "20.01"}


def test_tc7_direct_id_access_is_404_outside_scope(world):
    vt = world.as_("tp.vt")
    base = f"/api/projects/{world.pid}/cost-codes"
    assert vt.get(f"{base}/{world.node['40']}").status_code == 404                  # ngoài phạm vi phòng
    assert vt.get(f"{base}/{world.node['20']}").status_code == 404                  # nút đường dẫn
    assert vt.get(f"{base}/{world.node['30.01']}").status_code == 200
    other = world.as_("other")                                                      # người của dự án khác
    assert other.get(base).status_code == 404 and other.get(f"{base}/{world.node['30']}").status_code == 404
    # Nút của dự án B gọi bằng đường dẫn dự án A: 404 (không lộ sang dự án khác).
    qs = world.as_("qs")
    assert qs.get(f"{base}/{world.node_b['30']}").status_code == 404
    assert qs.patch(f"{base}/{world.node_b['30']}", headers=qs.csrf, json={"name": "x"}).status_code == 404
    assert qs.post(f"{base}/{world.node_b['30']}/trash", headers=qs.csrf, json={}).status_code == 404
    assert qs.put(f"{base}/{world.node_b['30']}/departments", headers=qs.csrf, json={"department_ids": []}).status_code == 404


def test_tc7_detail_shows_mappings_and_usage(world, fake_usage):
    qs = world.as_("qs")
    fake_usage[world.node["30.02"]] = 4
    d = qs.get(f"/api/projects/{world.pid}/cost-codes/{world.node['30.02']}").json()["node"]
    assert d["locked"] is True and d["usage"] == [{"name": "dòng ngân sách (giả)", "count": 4}] and d["mappings"] == []
    assert qs.get(f"/api/projects/{world.pid}/cost-codes/{world.node['30.01']}").json()["node"]["locked"] is False


# ---------- quyền sửa ----------

def test_codes_edit_permission(world):
    base = f"/api/projects/{world.pid}/cost-codes"
    body = {"parent_id": world.node["30"], "code": "30.77", "name": "Moi"}
    for who, status in (("admin", 200), ("qs", 200), ("nv.ccm", 200), ("pm", 403), ("tp.vt", 403), ("kt", 403), ("ct.vt", 403)):
        c = world.as_(who)
        body["code"] = f"X-{who}"
        assert c.post(base, headers=c.csrf, json=body).status_code == status, who
    other = world.as_("other")                                                      # người của dự án khác: 404, không lộ dự án
    assert other.post(base, headers=other.csrf, json=body).status_code == 404


def test_project_cannot_add_or_move_to_level1(world):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    r = qs.post(base, headers=qs.csrf, json={"parent_id": None, "code": "55", "name": "Moi"})
    assert r.status_code == 422 and r.json()["code"] == "level1_fixed"
    r = qs.patch(f"{base}/{world.node['30.02']}", headers=qs.csrf, json={"parent_id": None})
    assert r.status_code == 422 and r.json()["code"] == "level1_fixed"
    r = qs.post(base, headers=qs.csrf, json={"parent_id": world.node["30"], "code": "30.55", "name": "Rieng"})
    assert r.status_code == 200 and r.json()["node"]["is_custom"] is True and r.json()["node"]["level"] == 2


# ---------- TC6: nút ngừng dùng ----------

def test_tc6_inactive_code_hidden_for_new_entries(world):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    assert qs.post(f"{base}/{world.node['30.01']}/deactivate", headers=qs.csrf, json={}).status_code == 200
    pick = {n["code"] for n in qs.get(base + "/pickable").json()["items"]}
    assert "30.01" not in pick and "30.01.01" not in pick                           # cả nhánh dưới nó
    assert {"30", "30.02", "40"} <= pick
    assert "30.01.01" not in codes_of(qs.get(base + "?include_inactive=false"))
    allnodes = {n["code"]: n for n in qs.get(base).json()["items"]}                 # báo cáo cũ vẫn thấy
    assert allnodes["30.01.01"]["effective_active"] is False and allnodes["30.01"]["is_active"] is False
    assert allnodes["30.01.01"]["is_active"] is True                                # cờ riêng của nút cháu không đổi
    assert qs.post(f"{base}/{world.node['30.01']}/activate", headers=qs.csrf, json={}).status_code == 200
    assert "30.01.01" in {n["code"] for n in qs.get(base + "/pickable").json()["items"]}


# ---------- TC5 qua API ----------

def test_tc5_used_code_is_locked_via_api(world, fake_usage):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    nid = world.node["30.02"]
    fake_usage[nid] = 2
    r = qs.patch(f"{base}/{nid}", headers=qs.csrf, json={"code": "30.99"})
    assert r.status_code == 409 and r.json()["code"] == "code_locked"
    r = qs.patch(f"{base}/{nid}", headers=qs.csrf, json={"parent_id": world.node["40"]})
    assert r.status_code == 409 and r.json()["code"] == "code_locked"
    r = qs.post(f"{base}/{nid}/trash", headers=qs.csrf, json={})
    assert r.status_code == 409 and r.json()["code"] == "in_use"
    assert qs.patch(f"{base}/{nid}", headers=qs.csrf, json={"name": "Cat moi"}).status_code == 200
    assert qs.post(f"{base}/{nid}/deactivate", headers=qs.csrf, json={}).status_code == 200


def test_tc5_trash_blocked_by_children(world):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    r = qs.post(f"{base}/{world.node['30.01']}/trash", headers=qs.csrf, json={})     # còn nút con 30.01.01
    assert r.status_code == 409 and r.json()["code"] == "in_use" and "nút con" in r.json()["message"]


# ---------- TC17: thùng rác ----------

def test_tc17_trash_and_restore_code(world):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    leaf = world.node["30.01.01"]
    assert qs.post(f"{base}/{leaf}/trash", headers=qs.csrf, json={"reason": "nhap nham"}).status_code == 200
    assert "30.01.01" not in codes_of(qs.get(base))
    # Mã vẫn được giữ chỗ khi nút nằm trong thùng rác.
    r = qs.post(base, headers=qs.csrf, json={"parent_id": world.node["30.02"], "code": "30.01.01", "name": "Trung"})
    assert r.status_code == 409 and r.json()["code"] == "code_duplicate"
    listed = qs.get(f"/api/trash?project_id={world.pid}").json()
    assert any(i["type"] == "project_code" and i["id"] == leaf for i in listed["items"])
    # Người không có quyền sửa mã không thấy và không khôi phục được.
    vt = world.as_("tp.vt")
    assert vt.post(f"/api/trash/project_code/{leaf}/restore", headers=vt.csrf).status_code == 403
    assert qs.post(f"/api/trash/project_code/{leaf}/restore", headers=qs.csrf).status_code == 200
    assert codes_of(qs.get(base))["30.01.01"] is False
    # Nút cha vào thùng rác sau con: không khôi phục con trước cha.
    assert qs.post(f"{base}/{leaf}/trash", headers=qs.csrf, json={}).status_code == 200
    assert qs.post(f"{base}/{world.node['30.01']}/trash", headers=qs.csrf, json={}).status_code == 200
    r = qs.post(f"/api/trash/project_code/{leaf}/restore", headers=qs.csrf)
    assert r.status_code == 409 and r.json()["code"] == "restore_blocked"
    assert qs.post(f"/api/trash/project_code/{world.node['30.01']}/restore", headers=qs.csrf).status_code == 200
    assert qs.post(f"/api/trash/project_code/{leaf}/restore", headers=qs.csrf).status_code == 200


# ---------- phòng phụ trách ----------

def test_set_departments_and_inheritance(world, dept_id):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    r = qs.put(f"{base}/{world.node['30.02']}/departments", headers=qs.csrf, json={"department_ids": [dept_id("HSSE")]})
    assert r.status_code == 200 and r.json()["node"]["department_ids"] == [dept_id("HSSE")]
    assert r.json()["node"]["effective_department_ids"] == [dept_id("HSSE")]
    nodes = {n["code"]: n for n in qs.get(base).json()["items"]}
    assert nodes["30.01"]["department_ids"] == [] and nodes["30.01"]["effective_department_ids"] == [dept_id("VT")]   # kế thừa từ 30
    hsse = codes_of(world.as_("tp.hsse").get(base))
    assert hsse == {"30.02": False, "30": True}                                      # giờ P.HSSE thấy 30.02 (+ đường dẫn 30)
    assert "30.02" not in codes_of(world.as_("tp.vt").get(base))                    # VT không còn thấy: khai riêng ghi đè kế thừa
    r = qs.put(f"{base}/{world.node['30.02']}/departments", headers=qs.csrf, json={"department_ids": []})   # bỏ khai riêng
    assert r.json()["node"]["effective_department_ids"] == [dept_id("VT")]
    assert qs.put(f"{base}/{world.node['30.02']}/departments", headers=qs.csrf, json={"department_ids": [99999]}).status_code == 422


# ---------- khoá lạc quan ----------

def test_tc_g12_code_edit_conflict(world):
    qs = world.as_("qs")
    base = f"/api/projects/{world.pid}/cost-codes"
    node = next(n for n in qs.get(base).json()["items"] if n["code"] == "30.02")
    assert qs.patch(f"{base}/{node['id']}", headers=qs.csrf, json={"name": "A", "version": node["version"]}).status_code == 200
    r = qs.patch(f"{base}/{node['id']}", headers=qs.csrf, json={"name": "B", "version": node["version"]})
    assert r.status_code == 409 and r.json()["code"] == "conflict"


# ---------- hiệu năng cây lớn ----------

def test_large_tree_performance(app, make_project, make_user, grant, login_as, make_tree, capsys):
    """3.000 nút: đọc cả cây và sao chép từ danh mục chuẩn đều dưới vài giây (ngưỡng rộng, thời gian đo in ra)."""
    pid = make_project("BIG-1")
    spec = [{"code": str(10 + i), "children": [
        {"code": f"{10 + i}.{j:02d}", "children": [{"code": f"{10 + i}.{j:02d}.{k:02d}", "unit": "kg"} for k in range(30)]}
        for j in range(10)]} for i in range(10)]
    make_tree(pid, spec)                                                              # 10 + 100 + 3.000 = 3.110 nút
    uid = make_user("qs@azb.test")
    grant(uid, "QS", pid)
    c = login_as("qs@azb.test")
    t0 = time.perf_counter()
    r = c.get(f"/api/projects/{pid}/cost-codes")
    read_s = time.perf_counter() - t0
    assert r.status_code == 200 and len(r.json()["items"]) == 3110
    levels = {n["code"]: n["level"] for n in r.json()["items"]}
    assert levels["10"] == 1 and levels["10.00"] == 2 and levels["10.00.29"] == 3
    # Sao chép: dựng danh mục chuẩn 3.000 nút rồi tạo dự án.
    with session_scope(app.state.session_factory) as db:
        roots = {t.code: t.id for t in db.scalars(select(CostCodeTemplate).where(CostCodeTemplate.level == 1))}
        for j in range(10):
            mid = CostCodeTemplate(code=f"30.{j:02d}", code_key=f"30.{j:02d}", name="m", level=2, parent_id=roots["30"])
            db.add(mid)
            db.flush()
            db.add_all([CostCodeTemplate(code=f"30.{j:02d}.{k:03d}", code_key=f"30.{j:02d}.{k:03d}", name="l", level=3,
                                         parent_id=mid.id) for k in range(300)])
    admin = make_user("admin@azb.test")
    grant(admin, "QT")
    a = login_as("admin@azb.test")
    t0 = time.perf_counter()
    r = a.post("/api/projects", headers=a.csrf, json={"code": "BIG-2", "name": "Copy lon"})
    copy_s = time.perf_counter() - t0
    assert r.status_code == 200
    with session_scope(app.state.session_factory) as db:
        n = db.scalar(select(ProjectCostCode.id).where(ProjectCostCode.project_id == r.json()["project"]["id"]).limit(1))
        assert n is not None
        total = len(db.scalars(select(ProjectCostCode.id).where(ProjectCostCode.project_id == r.json()["project"]["id"])).all())
    assert total == 8 + 10 + 3000
    with capsys.disabled():
        print(f"\n[đo] đọc cây {3110} nút: {read_s:.2f} s; tạo dự án sao {total} nút: {copy_s:.2f} s")
    assert read_s < 5 and copy_s < 8
