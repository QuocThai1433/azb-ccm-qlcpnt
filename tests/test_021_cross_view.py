"""Spec 021 việc A: xem gộp nhiều dự án theo bước B0 đến B7 (TC1, TC2, TC3)."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from backend import clock
from backend.db import session_scope
from backend.models import ChangeRequest, Contract, PlanCell, PlanVersion, Project, Rev, RevLine, Settlement
from backend.services import cross_view as svc
from tests.test_005_b2 import LEAVES
from tests.test_006_b3 import close_db, put_line, rn  # noqa: F401  (fixture rn dùng chung)
from tests.test_007_b4 import overrun

URL = "/api/cross"


def get(client, step, **q):
    r = client.get(f"{URL}/{step}", params=q)
    assert r.status_code == 200, r.text
    return r.json()


def codes(data) -> list[str]:
    return [g["code"] for g in data["groups"]]


@pytest.fixture()
def multi(rn, make_project, make_tree, grant, make_user, app):
    """Thêm B-02 (Lập ngân sách, có hợp đồng và Rev nháp) và B-03 (đã đóng). `qs` có ở B-01 và B-02, `kt` chỉ ở B-01."""
    from tests.world import TREE
    out = {}
    for code, status in (("B-02", "LAP_NGAN_SACH"), ("B-03", "DONG")):
        pid = make_project(code, f"Du an {code}")
        make_tree(pid, TREE)
        with session_scope(app.state.session_factory) as db:
            db.get(Project, pid).status = status
            db.add(Contract(project_id=pid, number=f"HD-{code}", name="HD", signed_date=clock.today(), investor="B", value=500_000_000))
            db.add(Rev(project_id=pid, number=1, status="NHAP", cycle=1, source="blank"))
        out[code] = pid
    uid = {}
    with session_scope(app.state.session_factory) as db:
        from backend.models import User
        uid = {u.email: u.id for u in db.scalars(select(User))}
    grant(uid["qs@azb.test"], "QS", out["B-02"])
    grant(uid["qs@azb.test"], "QS", out["B-03"])
    rn.other = out
    return rn


# ---------- TC1: ai thấy dự án nào ----------

def test_tc1_visibility_by_role_and_closed_and_trash(multi):
    assert codes(get(multi.as_("admin"), "b0")) == ["B-01", "B-02"]                       # QT thấy mọi dự án đang chạy
    assert codes(get(multi.as_("admin"), "b0", include_closed="true")) == ["B-01", "B-02", "B-03"]
    assert codes(get(multi.as_("qs"), "b0")) == ["B-01", "B-02"]                          # qs có ở B-01 và B-02
    assert get(multi.as_("kt"), "b0") ["groups"] == []                                    # kt không có quyền xem giá trị hợp đồng
    assert codes(get(multi.as_("kt"), "b3")) == ["B-01"]                                  # kt chỉ ở B-01
    with session_scope(multi.app.state.session_factory) as db:
        db.get(Project, multi.other["B-02"]).deleted_at = clock.now()                    # vào Thùng rác thì biến mất
    assert codes(get(multi.as_("admin"), "b0")) == ["B-01"]


def test_tc1_user_without_role_sees_nothing_and_unknown_step(multi, make_user, login_as):
    make_user("la@azb.test", full_name="la")
    la = login_as("la@azb.test")
    for step in svc.STEPS:
        assert get(la, step)["groups"] == []
    assert multi.as_("admin").get(f"{URL}/b9").status_code == 404
    from fastapi.testclient import TestClient
    assert TestClient(multi.app).get(f"{URL}/b0").status_code == 401                      # chưa đăng nhập


def test_tc1_money_not_sent_without_right(multi):
    """CHT xem được báo cáo nhưng không có quyền xem giá trị hợp đồng: B0 không có nhóm nào, số hợp đồng không bị gửi ra."""
    r = multi.as_("cht").get(f"{URL}/b0")
    assert r.status_code == 200 and r.json()["groups"] == []
    assert "1000000000" not in r.text and "500000000" not in r.text
    b5 = get(multi.as_("cht"), "b5")
    assert b5["groups"] == [] or all(row["cells"]["delta"] is None for g in b5["groups"] for row in g["rows"])


# ---------- TC2: đúng dòng và tổng ở từng bước ----------

def test_tc2_b0_b1_b2(multi):
    pm = multi.as_("pm")
    (g,) = get(pm, "b0")["groups"]
    assert g["code"] == "B-01" and g["total"] == 1_000_000_000 and g["rows"][0]["cells"]["value"] == 1_000_000_000
    # B1: Rev01 lập ở B1 + Rev02 sinh từ B5 (có change_id): hiện đúng nguồn, không có chữ "chờ phòng xác nhận"
    with session_scope(multi.app.state.session_factory) as db:
        r2 = Rev(project_id=multi.pid, number=2, status="DA_DUYET", cycle=1, source="blank", change_id=7, approved_at=clock.now())
        db.add(r2)
        db.flush()
        for code, amount in LEAVES.items():
            db.add(RevLine(rev_id=r2.id, project_code_id=multi.node[code], amount=amount + 1))
    (g1,) = [x for x in get(pm, "b1")["groups"] if x["code"] == "B-01"]
    nums = {r["cells"]["number"]: r["cells"] for r in g1["rows"]}
    assert nums["Rev01"]["source"] == "Lập ở B1" and nums["Rev02"]["source"].startswith("Phiếu đổi ngân sách")
    assert g1["total"] == sum(LEAVES.values()) + len(LEAVES)                               # tổng của nhóm = Rev hiệu lực (Rev02)
    assert [x["cells"]["status"] for x in g1["rows"]] == ["Đã duyệt", "Đã duyệt"]
    # B-02 chỉ có Rev nháp (chưa có Rev hiệu lực): có dòng, không có tổng
    g2 = [x for x in get(multi.as_("admin"), "b1")["groups"] if x["code"] == "B-02"][0]
    assert g2["total"] is None and g2["rows"][0]["status"] == "NHAP"
    # B2: kế hoạch v1 đã duyệt; thêm v2 nháp
    with session_scope(multi.app.state.session_factory) as db:
        v1 = db.scalar(select(PlanVersion).where(PlanVersion.project_id == multi.pid))
        db.add(PlanCell(version_id=v1.id, project_code_id=multi.node["40.01"], week_start=multi.p1, amount=12_000_000))
        db.add(PlanVersion(project_id=multi.pid, number=2, status="NHAP", based_rev_id=v1.based_rev_id, reason="Doi ke hoach", link_note="Ky 2"))
    (p1,) = [x for x in get(pm, "b2")["groups"] if x["code"] == "B-01"]
    assert [r["cells"]["number"] for r in p1["rows"]] == ["v2", "v1"] and p1["total"] == 12_000_000
    (a1,) = get(pm, "b6")["groups"]                                                        # B6 chỉ gồm v2 trở đi
    assert [r["cells"]["number"] for r in a1["rows"]] == ["v2"] and a1["rows"][0]["cells"]["reason"] == "Doi ke hoach"


def test_tc2_b3_periods_lines_and_scope(multi):
    close_db(multi, 1)
    put_line(multi, "NHAP_TAY", "40.01", 3_000_000, d=multi.p1 + timedelta(days=1), doc_no="A")
    put_line(multi, "NHAP_TAY", "40.01", 2_000_000, d=multi.p1 + timedelta(days=15), doc_no="B")
    put_line(multi, "BRAVO", "30.01.01", 700_000, d=multi.p1 + timedelta(days=2), doc_no="C")   # nguồn đối chiếu của mã 30: không tính
    qs = multi.as_("qs")
    (g,) = [x for x in get(qs, "b3")["groups"] if x["code"] == "B-01"]
    by = {r["cells"]["number"]: r["cells"] for r in g["rows"]}
    assert by["Kỳ 1"]["total"] == 3_000_000 and by["Kỳ 1"]["status"] == "Đã chốt" and by["Kỳ 2"]["total"] == 2_000_000 and by["Kỳ 4"]["status"] == "Đang mở"
    assert g["total"] == 5_000_000 and g["total_label"] == "actual"
    lines = get(qs, "b3", view="lines")
    (lg,) = [x for x in lines["groups"] if x["code"] == "B-01"]
    assert lg["columns"] == "b3_lines" and lg["count"] == 3 and "b3_lines" in lines["columns"]
    only_k1 = get(qs, "b3", view="lines", date_from=(multi.p1).isoformat(), date_to=(multi.p1 + timedelta(days=13)).isoformat())
    assert only_k1["groups"][0]["count"] == 2 and only_k1["groups"][0]["total"] == 3_000_000     # tổng tính lại theo dòng còn sau lọc
    # Người chỉ có phạm vi phòng VT chỉ thấy dòng của mã 30 và KHÔNG có tổng toàn dự án
    tp = get(multi.as_("tp.vt"), "b3", view="lines")["groups"][0]
    assert [r["cells"]["code"].split()[0] for r in tp["rows"]] == ["30.01.01"]


def test_tc2_b1_total_hidden_for_department_scope(multi):
    (g,) = get(multi.as_("tp.vt"), "b1")["groups"]
    assert g["total"] is None and all(r["cells"]["total"] is None for r in g["rows"])


def test_tc2_b4_ncr_b5_b7(multi):
    # B4 chưa chốt kỳ: có dòng nói rõ "Chưa chốt kỳ"
    (g,) = [x for x in get(multi.as_("pm"), "b4")["groups"] if x["code"] == "B-01"]
    assert g["rows"][0]["cells"]["status"] == "Chưa chốt kỳ" and g["total"] is None
    overrun(multi)
    qs = multi.as_("qs")
    for k in (1, 2, 3):
        assert qs.post(multi.url(f"/periods/{k}/close"), headers=qs.csrf, json={"acknowledged": True}).status_code == 200
    (g,) = [x for x in get(multi.as_("pm"), "b4")["groups"] if x["code"] == "B-01"]
    cells = g["rows"][0]["cells"]
    assert cells["period"] == "Kỳ 3" and cells["status"] in ("Chú ý", "Vượt") and cells["ac"] == g["total"]
    # NCR do báo cáo kỳ sinh ra
    (n,) = [x for x in get(multi.as_("pm"), "ncr")["groups"] if x["code"] == "B-01"]
    assert n["count"] >= 1 and n["total"] == n["count"] and n["total_label"] == "ncr_open"
    assert get(multi.as_("pm"), "ncr", status="DONG")["groups"] == []
    # B5: phiếu đã duyệt cộng vào tổng chênh; người không có profit.view không thấy số
    with session_scope(multi.app.state.session_factory) as db:
        db.add(ChangeRequest(project_id=multi.pid, number=1, kind="VO", title="VO 1", reason="r", contract_delta=100_000_000, status="DA_DUYET"))
        db.add(ChangeRequest(project_id=multi.pid, number=2, kind="VO", title="VO 2", reason="r", contract_delta=50_000_000, status="NHAP"))
    (c,) = [x for x in get(multi.as_("pm"), "b5")["groups"] if x["code"] == "B-01"]
    assert c["total"] == 100_000_000 and c["count"] == 2 and {r["status"] for r in c["rows"]} == {"DA_DUYET", "NHAP"}
    cht = get(multi.as_("cht"), "b5")["groups"][0]
    assert cht["total"] is None and all(r["cells"]["delta"] is None for r in cht["rows"])
    # B7: chưa lập hồ sơ ở dự án đang thực hiện; B-02 (lập ngân sách) không có dòng
    b7 = {x["code"]: x for x in get(multi.as_("pm"), "b7")["groups"]}
    assert b7["B-01"]["rows"][0]["cells"]["status"] == "Chưa lập hồ sơ" and "B-02" not in b7
    with session_scope(multi.app.state.session_factory) as db:
        db.add(Settlement(project_id=multi.pid, status="NHAP", cycle=1, settle_value=900_000_000))
    b7 = {x["code"]: x for x in get(multi.as_("pm"), "b7")["groups"]}
    assert b7["B-01"]["rows"][0]["cells"]["status"] == "Nháp" and b7["B-01"]["rows"][0]["cells"]["settle"] == 900_000_000


# ---------- TC3: lọc và phân trang ----------

def test_tc3_filters(multi):
    admin = multi.as_("admin")
    assert codes(get(admin, "b0", q="b-02")) == ["B-02"]                                   # tìm không phân biệt hoa thường
    assert codes(get(admin, "b0", q="thu nghiem")) == ["B-01"]                            # theo tên
    assert codes(get(admin, "b0", projects=str(multi.other["B-02"]))) == ["B-02"]
    assert codes(get(admin, "b1", status="NHAP")) == ["B-02"]                              # lọc theo trạng thái của dòng
    assert codes(get(admin, "b1", status="DA_DUYET")) == ["B-01"]
    far = (clock.today() + timedelta(days=400)).isoformat()
    assert get(admin, "b0", date_from=far)["groups"] == []                                  # lọc ngày: không dòng nào khớp
    assert multi.as_("admin").get(f"{URL}/b0", params={"date_from": "abc"}).status_code == 422


def test_tc3_cursor_pagination_no_gap_no_repeat(multi, make_project, make_tree, grant, app):
    from tests.world import TREE
    for i in range(3, 9):
        pid = make_project(f"C-{i:02d}", f"Phu {i}")
        make_tree(pid, TREE)
        with session_scope(app.state.session_factory) as db:
            db.get(Project, pid).status = "THUC_HIEN"
            db.add(Contract(project_id=pid, number=f"HD{i}", name="HD", signed_date=clock.today(), investor="X", value=i))
    admin = multi.as_("admin")
    seen, after, pages = [], "", 0
    while True:
        d = get(admin, "b0", limit=2, after=after)
        seen += codes(d)
        pages += 1
        assert len(d["groups"]) <= 2
        if not d["next_after"]:
            break
        after = d["next_after"]
    assert seen == ["B-01", "B-02", "C-03", "C-04", "C-05", "C-06", "C-07", "C-08"] and pages == 4
    # Bộ lọc ở mức dòng không làm trang thưa: lọc Rev Nháp chỉ còn B-02, vẫn một trang đủ
    d = get(admin, "b1", status="NHAP", limit=2)
    assert codes(d) == ["B-02"] and d["next_after"] is None


def test_one_project_error_does_not_break_page(multi, monkeypatch):
    real = svc.PROVIDERS["b0"]

    def flaky(db, access, p, f):
        if p.code == "B-02":
            raise RuntimeError("hong")
        return real(db, access, p, f)

    monkeypatch.setitem(svc.PROVIDERS, "b0", flaky)
    d = get(multi.as_("admin"), "b0")
    assert codes(d) == ["B-01"] and d["skipped"] == 1
