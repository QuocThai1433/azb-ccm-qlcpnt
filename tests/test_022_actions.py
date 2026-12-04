"""Spec 022 việc A: sửa/ghi trực tiếp trên dòng của danh sách gộp (TC1, TC8)."""
from sqlalchemy import select

from backend.db import session_scope
from backend.models import Project, Rev
from tests.world import bworld  # noqa: F401


def rows(client, step, code):
    groups = client.get(f"/api/cross/{step}").json()["groups"]
    return [r for g in groups if g["code"] == code for r in g["rows"]]


def test_tc1_edit_only_for_roles_that_can_draft(bworld):
    qs, pm = bworld.as_("qs"), bworld.as_("pm")
    mine = rows(qs, "b1", "B-02")[0]                                                   # Rev nháp, QS lập được
    assert mine["status"] == "NHAP" and mine["edit"] == {"kind": "rev_amount"}
    assert rows(pm, "b1", "B-02")[0]["edit"] is None                                   # PM không lập Rev
    assert rows(qs, "b1", "B-03")[0]["edit"] is None                                   # Rev đã gửi (chờ PM): QS không sửa


def test_tc1_edit_hidden_when_project_state_wrong(bworld):
    qs = bworld.as_("qs")
    with session_scope(bworld.app.state.session_factory) as db:
        db.get(Project, bworld.p["B-02"]).status = "THUC_HIEN"                         # Rev nháp nhưng dự án đã qua bước lập ngân sách
    groups = qs.get("/api/cross/b1").json()["groups"]
    row = next(r for g in groups if g["code"] == "B-02" for r in g["rows"])
    assert row["edit"] is None


def test_tc1_b7_and_b5_edit_need_running_project(bworld):
    qs = bworld.as_("qs")
    assert not [r for r in rows(qs, "b7", "B-05")]                                     # Lập kế hoạch: chưa tới lúc quyết toán
    with session_scope(bworld.app.state.session_factory) as db:
        db.get(Project, bworld.p["B-05"]).status = "THUC_HIEN"
    row = rows(qs, "b7", "B-05")[0]
    assert row["status"] == "NONE" and row["edit"] == {"kind": "settlement", "create": True}
    assert bworld.as_("pm").get("/api/cross/b7").json()["groups"] is not None


def test_tc8_direct_edit_uses_project_rules(bworld):
    """Sửa trực tiếp đi qua API của dự án: Rev đã duyệt bị khoá dù dòng đã hiện nút (dữ liệu đổi sau khi tải)."""
    qs = bworld.as_("qs")
    row = rows(qs, "b1", "B-02")[0]
    node = bworld.nodes["B-02"]["40.01"]
    ok = qs.put(f"/api/projects/{bworld.p['B-02']}/revs/{row['obj']}/lines", headers=qs.csrf, json={"project_code_id": node, "amount": 1_000_000})
    assert ok.status_code == 200, ok.text
    with session_scope(bworld.app.state.session_factory) as db:
        db.get(Rev, row["obj"]).status = "DA_DUYET"
    locked = qs.put(f"/api/projects/{bworld.p['B-02']}/revs/{row['obj']}/lines", headers=qs.csrf, json={"project_code_id": node, "amount": 2_000_000})
    assert locked.status_code in (403, 409) and locked.json()["code"] == "rev_locked"
    unseen = bworld.as_("qs").put(f"/api/projects/999999/revs/1/lines", headers=qs.csrf, json={"project_code_id": node, "amount": 1})
    assert unseen.status_code == 404
