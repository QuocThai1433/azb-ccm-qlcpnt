"""Spec 021 việc C: ghi nhận thủ công chi phí cho nhiều dự án một lượt (TC9, TC10)."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from backend import clock
from backend.db import session_scope
from backend.models import AuditLog, Contract, CostLine, PlanVersion, Project, Rev, RevLine, RoleAssignment, User
from backend.services import weeks
from tests.test_005_b2 import LEAVES
from tests.test_006_b3 import rn  # noqa: F401  (fixture rn dùng chung)
from tests.world import TREE

URL = "/api/cross/costs"


@pytest.fixture()
def two(rn, make_project, make_tree, grant, app):
    """Hai dự án đang Thực hiện: B-01 (rn) và B-04, cả hai kế toán `kt` được ghi. B-05 cũng chạy nhưng `kt` không có vai."""
    p1 = rn.p1
    for code in ("B-04", "B-05"):
        pid = make_project(code, f"Du an {code}")
        node = make_tree(pid, TREE)
        with session_scope(app.state.session_factory) as db:
            p = db.get(Project, pid)
            p.status, p.start_date, p.end_date, p.period1_start = "THUC_HIEN", p1, p1 + timedelta(days=83), p1
            db.add(Contract(project_id=pid, number=f"HD-{code}", name="HD", signed_date=p1, investor="A", value=1_000_000_000))
            rev = Rev(project_id=pid, number=1, status="DA_DUYET", cycle=1, source="blank")
            db.add(rev)
            db.flush()
            for c, amount in LEAVES.items():
                db.add(RevLine(rev_id=rev.id, project_code_id=node[c], amount=amount))
            db.add(PlanVersion(project_id=pid, number=1, status="DA_DUYET", based_rev_id=rev.id))
        setattr(rn, "pid_" + code[-1], pid)
        setattr(rn, "node_" + code[-1], node)
    with session_scope(app.state.session_factory) as db:
        kt_id = db.scalar(select(User.id).where(User.email == "kt@azb.test"))
        role_name = db.scalar(select(RoleAssignment.role).where(RoleAssignment.user_id == kt_id, RoleAssignment.project_id == rn.pid))
    grant(kt_id, role_name, rn.pid_4)
    return rn


def row(two, pid, node, code="40.01", amount=1_000_000, doc_no="HD-1", d=None):
    return {"project_id": pid, "date": (d or two.p1 + timedelta(days=4)).isoformat(), "project_code_id": node[code], "doc_type": "HOA_DON",
            "doc_no": doc_no, "party": "NCC A", "amount": amount}


def count(two, pid):
    with session_scope(two.app.state.session_factory) as db:
        return db.scalar(select(func.count()).select_from(CostLine).where(CostLine.project_id == pid, CostLine.deleted_at.is_(None)))


def test_tc9_lines_go_to_right_project_with_audit(two):
    kt = two.as_("kt")
    r = kt.post(URL, headers=kt.csrf, json={"lines": [row(two, two.pid, two.node, doc_no="A1"), row(two, two.pid_4, two.node_4, doc_no="B1", amount=2_000_000),
                                                      row(two, two.pid_4, two.node_4, code="30.01.01", doc_no="B2", amount=3_000_000)]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 3 and {p["code"]: p["count"] for p in body["projects"]} == {"B-01": 1, "B-04": 2}
    assert count(two, two.pid) == 1 and count(two, two.pid_4) == 2
    with session_scope(two.app.state.session_factory) as db:
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "cost.create")) == 3
        assert db.scalar(select(func.count()).select_from(CostLine).where(CostLine.source == "NHAP_TAY", CostLine.created_by.is_not(None))) == 3


def test_tc9_one_bad_row_saves_nothing(two):
    kt = two.as_("kt")
    rows = [row(two, two.pid, two.node, doc_no="A1"), row(two, two.pid_4, two.node_4, doc_no="B1"),
            row(two, two.pid_4, two.node, doc_no="B2")]                 # mã của dự án khác: sai
    r = kt.post(URL, headers=kt.csrf, json={"lines": rows})
    assert r.status_code == 422, r.text
    errs = r.json()["errors"]
    assert [e["index"] for e in errs] == [2]
    assert count(two, two.pid) == 0 and count(two, two.pid_4) == 0


def test_tc9_future_date_and_missing_project(two):
    kt = two.as_("kt")
    future = (clock.today() + timedelta(days=3))
    bad = [row(two, two.pid, two.node, d=future), {**row(two, two.pid, two.node), "project_id": None}]
    r = kt.post(URL, headers=kt.csrf, json={"lines": bad})
    assert r.status_code == 422
    assert sorted(e["index"] for e in r.json()["errors"]) == [0, 1]
    assert count(two, two.pid) == 0


def test_dry_run_writes_nothing(two):
    kt = two.as_("kt")
    r = kt.post(URL, headers=kt.csrf, json={"dry_run": True, "lines": [row(two, two.pid, two.node), row(two, two.pid_4, two.node_4)]})
    assert r.status_code == 200 and r.json()["would_create"] == 2 and r.json()["created"] == 0
    assert count(two, two.pid) == 0 and count(two, two.pid_4) == 0
    r = kt.post(URL, headers=kt.csrf, json={"dry_run": True, "lines": [row(two, two.pid, two.node, d=clock.today() + timedelta(days=2))]})
    assert r.status_code == 200 and r.json()["ok"] is False and r.json()["errors"][0]["index"] == 0


def test_duplicates_need_confirmation(two):
    kt = two.as_("kt")
    one = row(two, two.pid, two.node, doc_no="DUP")
    assert kt.post(URL, headers=kt.csrf, json={"lines": [one]}).status_code == 200
    r = kt.post(URL, headers=kt.csrf, json={"lines": [one]})
    assert r.status_code == 409 and r.json()["warnings"][0]["code"] == "duplicate"
    assert count(two, two.pid) == 1
    assert kt.post(URL, headers=kt.csrf, json={"lines": [one], "allow_duplicates": True}).status_code == 200
    assert count(two, two.pid) == 2
    r = kt.post(URL, headers=kt.csrf, json={"lines": [row(two, two.pid_4, two.node_4, doc_no="IN"), row(two, two.pid_4, two.node_4, doc_no="IN")]})
    assert r.status_code == 409                                         # trùng ngay trong lượt


def test_limits(two):
    kt = two.as_("kt")
    assert kt.post(URL, headers=kt.csrf, json={"lines": []}).status_code == 422
    many = [row(two, two.pid, two.node, doc_no=f"N{i}") for i in range(201)]
    assert kt.post(URL, headers=kt.csrf, json={"lines": many}).status_code == 422


def test_tc10_permission_checked_per_project_on_server(two):
    kt = two.as_("kt")
    # B-05: kt không có vai, coi như không tồn tại; không lộ khác với id không có thật
    r1 = kt.post(URL, headers=kt.csrf, json={"lines": [row(two, two.pid_5, two.node_5)]})
    r2 = kt.post(URL, headers=kt.csrf, json={"lines": [row(two, 999999, two.node_5)]})
    assert r1.status_code == r2.status_code == 422
    assert r1.json()["errors"][0]["message"] == r2.json()["errors"][0]["message"]
    assert count(two, two.pid_5) == 0
    # Người xem được dự án nhưng vai không được nhập chi phí (trưởng phòng vật tư): bị từ chối từng dòng
    tp = two.as_("tp.vt")
    r = tp.post(URL, headers=tp.csrf, json={"lines": [row(two, two.pid, two.node, code="30.01.01")]})
    assert r.status_code == 422 and r.json()["errors"][0]["index"] == 0
    assert count(two, two.pid) == 0


def test_tc10_closed_project_rejected(two):
    with session_scope(two.app.state.session_factory) as db:
        db.get(Project, two.pid_4).status = "DONG"
    kt = two.as_("kt")
    r = kt.post(URL, headers=kt.csrf, json={"lines": [row(two, two.pid_4, two.node_4)]})
    assert r.status_code == 422 and "Thực hiện" in r.json()["errors"][0]["message"]
    assert count(two, two.pid_4) == 0


def test_requires_login(client):
    assert client.post(URL, json={"lines": []}).status_code in (401, 403)
