"""Ánh xạ mã nguồn sang mã chi phí của dự án (TC8, TC9) và phạm vi theo phòng của ánh xạ."""
import pytest

from backend.db import session_scope
from backend.errors import AppError
from backend.services import code_tree as ct
from tests.test_002_project_codes import TREE, world  # noqa: F401  (fixture dùng chung)


def url(world, suffix=""):
    return f"/api/projects/{world.pid}/code-mappings{suffix}"


def add(c, world, source, code, node, **kw):
    return c.post(url(world), headers=c.csrf, json={"source": source, "source_code": code, "project_code_id": world.node[node]})


# ---------- TC8: quy mã nguồn ----------

def test_tc8_mapping_resolves_or_suggests(world, app):
    qs = world.as_("qs")
    r = add(qs, world, "BRAVO", "A12", "30.01")
    assert r.status_code == 200
    m = r.json()["mapping"]
    assert (m["source"], m["source_name"], m["source_code"], m["target_code"]) == ("BRAVO", "Bravo", "A12", "30.01")
    with session_scope(app.state.session_factory) as db:
        assert ct.resolve_source_code(db, world.pid, "BRAVO", "a12").id == world.node["30.01"]   # nhập dòng mã A12 → nút 30.01
        with pytest.raises(AppError) as e:
            ct.resolve_source_code(db, world.pid, "BRAVO", "KHONG-CO")
        assert e.value.status == 422 and e.value.extra["suggest_mapping"]["source_code"] == "KHONG-CO"


def test_tc8_unmapped_error_reaches_client_with_suggestion(app, world):
    """Lỗi trả ra HTTP có trường `suggest_mapping` để giao diện hiện nút "Thêm vào ánh xạ"."""
    from fastapi import APIRouter, Depends
    from backend.deps import get_db
    router = APIRouter()

    @router.get("/api/_probe_resolve")
    def probe(db=Depends(get_db)):
        ct.resolve_source_code(db, world.pid, "BRAVO", "ZZ9")

    app.include_router(router)
    from fastapi.testclient import TestClient
    r = TestClient(app).get("/api/_probe_resolve")
    assert r.status_code == 422 and r.json()["code"] == "source_unmapped"
    assert r.json()["suggest_mapping"] == {"source": "BRAVO", "source_code": "ZZ9"}


# ---------- TC9: một mã nguồn một nút ----------

def test_tc9_one_source_code_one_node(world):
    qs = world.as_("qs")
    assert add(qs, world, "BRAVO", "A12", "30.01").status_code == 200
    for dup in ("A12", "a12", "  A12  "):                                          # khác hoa thường hoặc dấu cách: vẫn trùng
        r = add(qs, world, "BRAVO", dup, "30.02")
        assert r.status_code == 409 and r.json()["code"] == "mapping_duplicate", dup
        assert "30.01" in r.json()["fields"]["source_code"]                         # nói rõ đang trỏ tới nút nào
    assert add(qs, world, "CONG_TRUONG", "A12", "30.02").status_code == 200        # cùng mã nhưng nguồn khác: được
    assert add(qs, world, "BRAVO", "B77", "30.01").status_code == 200              # hai mã nguồn cùng về một nút: được
    items = qs.get(url(world)).json()["items"]
    assert len(items) == 3 and sum(1 for i in items if i["target_code"] == "30.01") == 2
    # Gỡ rồi thêm lại cùng mã nguồn: được.
    mid = next(i["id"] for i in items if i["source_code"] == "A12" and i["source"] == "BRAVO")
    assert qs.post(url(world, f"/{mid}/remove"), headers=qs.csrf).status_code == 200
    assert len(qs.get(url(world)).json()["items"]) == 2
    assert add(qs, world, "BRAVO", "A12", "40.01").status_code == 200


def test_mapping_validation(world, fake_usage=None):
    qs = world.as_("qs")
    assert add(qs, world, "LA", "A1", "30").status_code == 422                     # nguồn lạ
    assert qs.post(url(world), headers=qs.csrf, json={"source": "BRAVO", "source_code": "  ", "project_code_id": world.node["30"]}).status_code == 422
    assert qs.post(url(world), headers=qs.csrf, json={"source": "BRAVO", "source_code": "x" * 51, "project_code_id": world.node["30"]}).status_code == 422
    r = qs.post(url(world), headers=qs.csrf, json={"source": "BRAVO", "source_code": "A1", "project_code_id": world.node_b["30"]})
    assert r.status_code == 422 and r.json()["code"] == "target_invalid"           # nút của dự án khác
    assert qs.post(url(world), headers=qs.csrf, json={"source": "BRAVO", "source_code": "A1", "project_code_id": 99999}).status_code == 422
    qs.post(f"/api/projects/{world.pid}/cost-codes/{world.node['30.01']}/deactivate", headers=qs.csrf, json={})
    r = add(qs, world, "BRAVO", "A1", "30.01.01")                                  # nút nằm trong nhánh ngừng dùng
    assert r.status_code == 422 and r.json()["code"] == "target_invalid"


def test_mapping_update_and_conflicts(world):
    qs = world.as_("qs")
    m1 = add(qs, world, "BRAVO", "A1", "30.01").json()["mapping"]
    m2 = add(qs, world, "BRAVO", "A2", "30.02").json()["mapping"]
    r = qs.patch(url(world, f"/{m1['id']}"), headers=qs.csrf, json={"project_code_id": world.node["40"], "version": m1["version"]})
    assert r.status_code == 200 and r.json()["mapping"]["target_code"] == "40"
    r = qs.patch(url(world, f"/{m1['id']}"), headers=qs.csrf, json={"source_code": "a2"})        # va vào A2
    assert r.status_code == 409 and r.json()["code"] == "mapping_duplicate"
    r = qs.patch(url(world, f"/{m1['id']}"), headers=qs.csrf, json={"name": "x", "version": m1["version"]})   # bản đã cũ
    assert r.status_code == 409 and r.json()["code"] == "conflict"
    assert qs.patch(url(world, f"/{m2['id']}"), headers=qs.csrf, json={"source": "KHAC"}).status_code == 200
    assert qs.post(url(world, "/99999/remove"), headers=qs.csrf).status_code == 404
    other_project = world.as_("other")
    assert other_project.post(url(world, f"/{m2['id']}/remove"), headers=other_project.csrf).status_code == 404


# ---------- quyền và phạm vi ----------

def test_mapping_permissions_and_scope(world):
    qs, vt = world.as_("qs"), world.as_("tp.vt")
    add(qs, world, "BRAVO", "V1", "30.02")                                          # của P.VT
    add(qs, world, "BRAVO", "C1", "40.01")                                          # của P.CCM
    add(qs, world, "BRAVO", "T1", "20")                                             # của P.Thiết bị (nút đường dẫn với VT)
    assert {i["source_code"] for i in qs.get(url(world)).json()["items"]} == {"V1", "C1", "T1"}
    assert {i["source_code"] for i in vt.get(url(world)).json()["items"]} == {"V1"}    # VT chỉ thấy ánh xạ vào nút của mình
    assert [i["source_code"] for i in qs.get(url(world), params={"q": "c1"}).json()["items"]] == ["C1"]
    assert [i["source_code"] for i in qs.get(url(world), params={"source": "BRAVO"}).json()["items"]] == ["C1", "T1", "V1"]
    # Ghi: QT, QS, TP/NV của P.CCM được; PM, TP phòng VT, KT không.
    for who, status in (("admin", 200), ("nv.ccm", 200), ("pm", 403), ("tp.vt", 403), ("kt", 403)):
        c = world.as_(who)
        r = c.post(url(world), headers=c.csrf, json={"source": "KHAC", "source_code": f"P-{who}", "project_code_id": world.node["30"]})
        assert r.status_code == status, who
    other = world.as_("other")
    assert other.get(url(world)).status_code == 404
    assert qs.get("/api/code-mapping-sources").json()["items"][0] == {"key": "BRAVO", "name": "Bravo"}
