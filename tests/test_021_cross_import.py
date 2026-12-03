"""Spec 021 việc B: nhập một tệp Excel chi phí cho nhiều dự án (TC5, TC6, TC7, TC8)."""
import io
from datetime import timedelta

from openpyxl import Workbook
from sqlalchemy import func, select

from backend.db import session_scope
from backend.models import AuditLog, CostLine, ImportBatch, ImportGroup, Project
from tests.test_003_b0 import XLSX
from tests.test_006_b3 import close_db, rn  # noqa: F401
from tests.test_021_cross_manual import two  # noqa: F401  (fixture hai dự án đang Thực hiện)

URL = "/api/cross/costs/import"
HEAD = ["Công trình", "Ngày", "Mã chi phí", "Loại chứng từ", "Số chứng từ", "Đối tượng", "Số tiền", "Diễn giải"]


def book(rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(HEAD)
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def line(two, project, code="40.01", amount=1_000_000, doc="HD-1", day=4):
    return [project, (two.p1 + timedelta(days=day)).strftime("%d/%m/%Y"), code, "Hoá đơn", doc, "NCC A", amount, ""]


def post(c, data, mode="preview", sha=None, skip="", source="BRAVO", name="bravo.xlsx"):
    form = {"mode": mode, "source": source, "skip_projects": skip}
    if sha:
        form["expected_sha256"] = sha
    return c.post(URL, headers=c.csrf, data=form, files={"file": (name, data, XLSX)})


def count(two, pid=None):
    with session_scope(two.app.state.session_factory) as db:
        q = select(func.count()).select_from(CostLine).where(CostLine.deleted_at.is_(None))
        if pid:
            q = q.where(CostLine.project_id == pid)
        return db.scalar(q)


def test_tc5_preview_groups_and_writes_nothing(two):
    kt = two.as_("kt")
    before = count(two)
    r = post(kt, book([line(two, "B-01", doc="A"), line(two, "B-01", doc="B", amount=2_000_000), line(two, "B-04", doc="C", amount=500_000)]))
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["can_commit"] and d["errors"] == [] and d["rows_read"] == 3
    assert {g["code"]: (g["rows"], g["total"]) for g in d["groups"]} == {"B-01": (2, 3_000_000), "B-04": (1, 500_000)}
    assert count(two) == before


def test_tc5_match_by_code_case_and_by_name(two):
    kt = two.as_("kt")
    d = post(kt, book([line(two, "b-01", doc="A"), line(two, "Du an B-04", doc="B")])).json()
    assert d["can_commit"] and sorted(g["code"] for g in d["groups"]) == ["B-01", "B-04"]


def test_tc5_unmatched_invisible_and_nonexistent_same_message(two):
    kt = two.as_("kt")
    d1 = post(kt, book([line(two, "B-05", doc="A")])).json()          # dự án có thật nhưng kt không thấy
    d2 = post(kt, book([line(two, "Khong co that", doc="A")])).json()
    assert not d1["can_commit"] and d1["groups"] == []
    assert d1["errors"][0]["column"] == "Công trình"
    assert d1["errors"][0]["message"].replace("B-05", "X") == d2["errors"][0]["message"].replace("Khong co that", "X")
    d3 = post(kt, book([line(two, "", doc="A")])).json()
    assert "Chưa ghi công trình" in d3["errors"][0]["message"]


def test_tc5_duplicate_name_lists_codes(two):
    with session_scope(two.app.state.session_factory) as db:
        db.get(Project, two.pid_4).name = db.get(Project, two.pid).name
    ad = two.as_("admin")
    d = post(ad, book([line(two, db_name(two), doc="A")])).json()
    assert "trùng nhiều dự án" in d["errors"][0]["message"] and "B-01" in d["errors"][0]["message"] and "B-04" in d["errors"][0]["message"]


def db_name(two):
    with session_scope(two.app.state.session_factory) as db:
        return db.get(Project, two.pid).name


def test_tc6_error_in_one_project_blocks_all_and_skip_works(two):
    kt = two.as_("kt")
    data = book([line(two, "B-01", doc="A"), line(two, "B-04", code="99.99", doc="B")])
    d = post(kt, data).json()
    assert not d["can_commit"] and [e["project"] for e in d["errors"]] == ["B-04"] and d["errors"][0]["row"] == 3
    assert {g["code"]: g["error_count"] for g in d["groups"]} == {"B-01": 0, "B-04": 1}
    r = post(kt, data, mode="commit", sha=d["sha256"])
    assert r.status_code == 422 and r.json()["code"] == "import_has_errors" and count(two) == 0
    ok = post(kt, data, skip=str(two.pid_4)).json()
    assert ok["can_commit"] and [g["skipped"] for g in ok["groups"]] == [False, True]
    done = post(kt, data, mode="commit", sha=d["sha256"], skip=str(two.pid_4))
    assert done.status_code == 200 and done.json()["imported"] == 1 and count(two, two.pid) == 1 and count(two, two.pid_4) == 0


def test_tc6_unmatched_row_cannot_be_skipped(two):
    kt = two.as_("kt")
    d = post(kt, book([line(two, "B-01", doc="A"), line(two, "Nowhere", doc="B")]), skip=str(two.pid)).json()
    assert not d["can_commit"] and d["errors"][0]["project"] is None


def test_tc6_period_closed_in_x_does_not_block_y(two):
    close_db(two, 1)                                                  # kỳ 1 của B-01 đã chốt
    kt = two.as_("kt")
    d = post(kt, book([line(two, "B-01", doc="A"), line(two, "B-04", doc="B")])).json()
    assert [e["project"] for e in d["errors"]] == ["B-01"] and "đã chốt" in d["errors"][0]["message"]
    only4 = post(kt, book([line(two, "B-04", doc="B")])).json()
    assert only4["can_commit"]


def test_tc7_no_right_closed_project_and_not_running(two):
    tp = two.as_("tp.vt")                                             # thấy B-01 nhưng không có b3.import
    d = post(tp, book([line(two, "B-01", doc="A")])).json()
    assert not d["can_commit"] and "quyền" in d["errors"][0]["message"]
    with session_scope(two.app.state.session_factory) as db:
        db.get(Project, two.pid_4).status = "DONG"
    d = post(two.as_("admin"), book([line(two, "B-04", doc="A")])).json()
    assert not d["can_commit"] and "B-04" in d["errors"][0]["message"] and "Thực hiện" in d["errors"][0]["message"]


def test_tc8_commit_group_batches_audit_and_file_once(two):
    kt = two.as_("kt")
    data = book([line(two, "B-01", doc="A"), line(two, "B-04", doc="B"), line(two, "B-04", doc="C", amount=7)])
    sha = post(kt, data).json()["sha256"]
    assert post(kt, data, mode="commit").status_code == 409            # thiếu mã băm
    assert post(kt, data, mode="commit", sha="0" * 64).status_code == 409
    r = post(kt, data, mode="commit", sha=sha)
    assert r.status_code == 200 and r.json()["imported"] == 3 and r.json()["projects"] == 2
    with session_scope(two.app.state.session_factory) as db:
        (g,) = db.scalars(select(ImportGroup)).all()
        batches = db.scalars(select(ImportBatch).where(ImportBatch.group_id == g.id)).all()
        assert g.rows == 3 and g.project_count == 2 and g.stored_name and len(batches) == 2
        assert {b.stored_name for b in batches} == {g.stored_name} and sorted(b.rows for b in batches) == [1, 2]
        lines_ = db.scalars(select(CostLine).where(CostLine.batch_id.in_([b.id for b in batches]))).all()
        assert len(lines_) == 3 and {l.source for l in lines_} == {"BRAVO"}
        audits = db.scalars(select(AuditLog).where(AuditLog.action == "import.cost")).all()
        assert sorted(a.project_id for a in audits) == sorted([two.pid, two.pid_4])
    again = post(kt, data).json()                                      # nhập lại cùng tệp: cảnh báo nói rõ dự án
    assert any("B-01" in w and "đã nhập" in w for w in again["warnings"]) and any("B-04" in w for w in again["warnings"])


def test_tc8_rollback_if_write_fails_midway(two, monkeypatch):
    kt = two.as_("kt")
    data = book([line(two, "B-01", doc="A"), line(two, "B-04", doc="B")])
    sha = post(kt, data).json()["sha256"]
    from backend.services import audit
    real, calls = audit.record, {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("hỏng giữa chừng")
        return real(*a, **k)

    monkeypatch.setattr(audit, "record", flaky)
    try:
        post(kt, data, mode="commit", sha=sha)
    except Exception:  # noqa: BLE001
        pass
    with session_scope(two.app.state.session_factory) as db:
        assert db.scalar(select(func.count()).select_from(ImportGroup)) == 0
    assert count(two) == 0


def test_template_has_project_column_and_login_required(two, client):
    kt = two.as_("kt")
    r = kt.get("/api/cross/costs/import-template")
    assert r.status_code == 200 and r.content[:2] == b"PK"
    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
    assert [c.value for c in ws[1]][0] == "Công trình"
    assert client.post(URL, data={"source": "BRAVO"}, files={"file": ("a.xlsx", b"x", XLSX)}).status_code in (401, 403)


def test_bad_source_and_missing_column(two):
    kt = two.as_("kt")
    assert post(kt, book([]), source="KHAC").status_code == 422
    wb = Workbook()
    wb.active.append(["Ngày", "Mã chi phí", "Số tiền"])
    buf = io.BytesIO()
    wb.save(buf)
    assert post(kt, buf.getvalue()).status_code == 422                 # thiếu cột Công trình
