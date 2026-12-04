"""Spec 022 việc C: chốt kỳ nhiều dự án qua bảng kiểm từng dự án (TC5, TC6, TC1)."""
from datetime import timedelta

from sqlalchemy import func, select

from backend import clock
from backend.db import session_scope
from backend.models import CostLine, Period, PlanVersion, Project, Rev, RevLine, User
from backend.services import weeks
from tests.world import bworld  # noqa: F401

URL = "/api/cross/bulk/b3/close_period"


def start_running(b, codes, back_days=42):
    """Cho các dự án sang Thực hiện, kỳ 1 bắt đầu cách đây `back_days` ngày (kỳ 1..3 đã hết, kỳ 4 đang chạy)."""
    p1 = weeks.monday_of(clock.today()) - timedelta(days=back_days)
    with session_scope(b.app.state.session_factory) as db:
        for c in codes:
            p = db.get(Project, b.p[c])
            p.status, p.start_date, p.end_date, p.period1_start = "THUC_HIEN", p1, p1 + timedelta(days=83), p1
            rev = db.scalar(select(Rev).where(Rev.project_id == p.id, Rev.deleted_at.is_(None)))
            if rev is not None:                                            # báo cáo kỳ cần Rev và KH chi tiết đã duyệt
                rev.status = "DA_DUYET"
                node = b.nodes.get(c)
                if node and not db.scalar(select(RevLine.id).where(RevLine.rev_id == rev.id)):
                    db.add(RevLine(rev_id=rev.id, project_code_id=next(iter(node.values())), amount=1_000_000))
                if not db.scalar(select(PlanVersion.id).where(PlanVersion.project_id == p.id)):
                    db.add(PlanVersion(project_id=p.id, number=1, status="DA_DUYET", based_rev_id=rev.id))
    return p1


def item(b, code, k):
    return {"project_id": b.p[code], "object_id": k}


def by_code(d):
    return {r["project_code"]: r for r in d["items"]}


def closed(b, code):
    with session_scope(b.app.state.session_factory) as db:
        return sorted(db.scalars(select(Period.number).where(Period.project_id == b.p[code], Period.status == "DA_CHOT")))


def add_unchecked(b, code, p1):
    """Một dòng chi phí chưa kiểm trong kỳ 1: làm kỳ 1 có cảnh báo."""
    with session_scope(b.app.state.session_factory) as db:
        uid = db.scalar(select(User.id))
        node = b.nodes[code] if hasattr(b, "nodes") and code in b.nodes else None
        assert node is not None, "bworld phải có mã chi phí cho dự án"
        pid = b.p[code]
        db.add(CostLine(project_id=pid, date=p1 + timedelta(days=1), project_code_id=next(iter(node.values())) if isinstance(node, dict) else node,
                        doc_type="HOA_DON", doc_no="X", amount=1_000, source="NHAP_TAY", check_status="MOI", created_by=uid, updated_by=uid))


def test_tc5_precheck_per_project_blocks_and_warns(bworld):
    start_running(bworld, ["B-01", "B-02"])
    qs = bworld.as_("qs")
    r = qs.post(f"{URL}/precheck", headers=qs.csrf, json={"items": [item(bworld, "B-01", 1), item(bworld, "B-02", 2), item(bworld, "B-03", 1),
                                                                     item(bworld, "B-01", 4)]})
    assert r.status_code == 200, r.text
    res = [(i["project_code"], i["number"], i["blocked"], i["check"]) for i in r.json()["items"]]
    assert res[0][2] is None and res[0][3]["period"] == 1 and "has_warnings" in res[0][3]
    assert "Phải chốt kỳ 1" in res[1][2] and res[1][3] is None            # kỳ trước chưa chốt
    assert "Thực hiện" in res[2][2]                                        # dự án chưa chạy
    assert "chưa kết thúc" in res[3][2]                                    # kỳ đang chạy
    with session_scope(bworld.app.state.session_factory) as db:            # xem trước không ghi gì
        assert db.scalar(select(func.count()).select_from(Period)) == 0


def test_tc5_close_runs_per_project_and_reports(bworld):
    start_running(bworld, ["B-01", "B-02", "B-03"])
    qs = bworld.as_("qs")
    r = qs.post(URL, headers=qs.csrf, json={"items": [item(bworld, "B-01", 1), item(bworld, "B-02", 2), item(bworld, "B-04", 1)], "confirm_count": 3,
                                                    "acknowledged": [bworld.p["B-01"], bworld.p["B-02"]]})
    assert r.status_code == 200, r.text
    d = r.json()
    res = by_code(d)
    assert res["B-01"]["outcome"] == "ok", res["B-01"]["message"]
    assert res["B-02"]["outcome"] == "skipped" and res["B-02"]["code"] == "period_order"
    assert res["B-04"]["outcome"] == "skipped"                              # dự án chưa chạy
    assert closed(bworld, "B-01") == [1] and closed(bworld, "B-02") == []
    assert (d["total"], d["ok"], d["skipped"]) == (3, 1, 2)


def test_tc6_needs_typed_count(bworld):
    start_running(bworld, ["B-01"])
    qs = bworld.as_("qs")
    body = {"items": [item(bworld, "B-01", 1)]}
    r = qs.post(URL, headers=qs.csrf, json=body)
    assert r.status_code == 422 and r.json()["code"] == "bulk_confirm_count"
    r = qs.post(URL, headers=qs.csrf, json={**body, "confirm_count": 2})
    assert r.status_code == 422
    assert closed(bworld, "B-01") == []


def test_tc5_warning_needs_own_ack_per_project(bworld):
    p1 = start_running(bworld, ["B-01", "B-02"])
    for c in ("B-01", "B-02"):
        add_unchecked(bworld, c, p1)
    qs = bworld.as_("qs")
    items = [item(bworld, "B-01", 1), item(bworld, "B-02", 1)]
    pre = qs.post(f"{URL}/precheck", headers=qs.csrf, json={"items": items}).json()["items"]
    assert all(i["check"]["has_warnings"] for i in pre)
    r = qs.post(URL, headers=qs.csrf, json={"items": items, "confirm_count": 2, "acknowledged": [bworld.p["B-01"]]}).json()   # chỉ tick B-01
    res = by_code(r)
    assert res["B-01"]["outcome"] == "ok" and res["B-02"]["outcome"] == "skipped" and res["B-02"]["code"] == "ack_required"
    assert closed(bworld, "B-01") == [1] and closed(bworld, "B-02") == []


def test_tc1_non_qs_cannot_close_and_hidden_project(bworld):
    start_running(bworld, ["B-01"])
    pm = bworld.as_("pm")
    d = pm.post(URL, headers=pm.csrf, json={"items": [item(bworld, "B-01", 1)], "confirm_count": 1}).json()
    assert d["ok"] == 0 and by_code(d)["B-01"]["code"] == "forbidden"
    pre = pm.post(f"{URL}/precheck", headers=pm.csrf, json={"items": [item(bworld, "B-01", 1)]}).json()["items"][0]
    assert pre["blocked"] and pre["check"] is None
    assert closed(bworld, "B-01") == []
