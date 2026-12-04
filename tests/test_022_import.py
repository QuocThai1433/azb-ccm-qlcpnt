"""Spec 022 việc D: nhập Excel B1 (Rev nháp) và B2 (kế hoạch nháp) cho nhiều dự án (TC7)."""
import io

from openpyxl import Workbook
from sqlalchemy import func, select

from backend.db import session_scope
from backend.models import AuditLog, ImportBatch, ImportGroup, PlanCell, PlanVersion, Rev, RevLine
from tests.test_003_b0 import XLSX
from tests.world import bworld  # noqa: F401

REV_HEAD = ["Công trình", "Mã chi phí", "Số tiền", "Ghi chú"]
PLAN_HEAD = ["Công trình", "Mã chi phí", "Tuần", "Số tiền"]


def book(head, rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(head)
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def post(c, kind, data, mode="preview", sha=None, skip=""):
    form = {"mode": mode, "skip_projects": skip}
    if sha:
        form["expected_sha256"] = sha
    return c.post(f"/api/cross/{kind}/import", headers=c.csrf, data=form, files={"file": ("x.xlsx", data, XLSX)})


def rev_lines(b, code):
    with session_scope(b.app.state.session_factory) as db:
        return db.scalar(select(func.count()).select_from(RevLine).join(Rev, Rev.id == RevLine.rev_id)
                         .where(Rev.project_id == b.p[code], RevLine.deleted_at.is_(None)))


def plan_cells(b, code):
    with session_scope(b.app.state.session_factory) as db:
        return db.scalar(select(func.count()).select_from(PlanCell).join(PlanVersion, PlanVersion.id == PlanCell.version_id)
                         .where(PlanVersion.project_id == b.p[code]))


def test_tc7_rev_preview_writes_nothing_and_groups(bworld):
    qs = bworld.as_("qs")
    d = post(qs, "rev", book(REV_HEAD, [["B-01", "40.01", 5_000_000, ""], ["B-01", "50", 1_000_000, ""], ["B-02", "40.01", 2_000_000, ""]])).json()
    assert d["can_commit"] and d["errors"] == [] and d["rows_read"] == 3
    assert {g["code"]: (g["rows"], g["total"]) for g in d["groups"]} == {"B-01": (2, 6_000_000), "B-02": (1, 2_000_000)}
    assert rev_lines(bworld, "B-01") == 0 and rev_lines(bworld, "B-02") == 0


def test_tc7_rev_commit_one_group_and_audit(bworld):
    qs = bworld.as_("qs")
    data = book(REV_HEAD, [["B-01", "40.01", 5_000_000, ""], ["B-02", "50", 2_000_000, "ghi chu"]])
    sha = post(qs, "rev", data).json()["sha256"]
    r = post(qs, "rev", data, "commit", sha)
    assert r.status_code == 200, r.text
    assert r.json()["imported"] == 2 and r.json()["projects"] == 2
    assert rev_lines(bworld, "B-01") == 1 and rev_lines(bworld, "B-02") == 1
    with session_scope(bworld.app.state.session_factory) as db:
        group = db.scalars(select(ImportGroup)).one()
        assert group.kind == "rev" and group.project_count == 2
        assert sorted(b.project_id for b in db.scalars(select(ImportBatch).where(ImportBatch.group_id == group.id))) == sorted([bworld.p["B-01"], bworld.p["B-02"]])
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "import.rev")) == 2


def test_tc7_rev_only_into_draft_never_overwrites(bworld):
    qs = bworld.as_("qs")
    d = post(qs, "rev", book(REV_HEAD, [["B-03", "40.01", 1, ""], ["B-04", "40.01", 1, ""]])).json()    # B-03 chờ PM, B-04 chưa có Rev
    assert not d["can_commit"]
    msgs = " | ".join(e["message"] for e in d["errors"])
    assert "B-03" in msgs and "B-04" in msgs and "Rev nháp" in msgs
    assert rev_lines(bworld, "B-03") == 0


def test_tc7_rev_error_blocks_all_unless_skipped(bworld):
    qs = bworld.as_("qs")
    data = book(REV_HEAD, [["B-01", "40.01", 5_000_000, ""], ["B-02", "KHONG.CO", 1, ""]])
    d = post(qs, "rev", data).json()
    assert not d["can_commit"] and any(e["project"] == "B-02" for e in d["errors"])
    r = post(qs, "rev", data, "commit", d["sha256"])
    assert r.status_code == 422 and rev_lines(bworld, "B-01") == 0                                   # một giao dịch: không ghi gì
    skip = str(bworld.p["B-02"])
    d2 = post(qs, "rev", data, skip=skip).json()
    assert d2["can_commit"]
    assert post(qs, "rev", data, "commit", d2["sha256"], skip).status_code == 200
    assert rev_lines(bworld, "B-01") == 1 and rev_lines(bworld, "B-02") == 0


def test_tc7_hash_mismatch_and_unseen_project(bworld, make_user, grant):
    qs = bworld.as_("qs")
    data = book(REV_HEAD, [["B-01", "40.01", 1, ""]])
    assert post(qs, "rev", data, "commit", "0" * 64).status_code == 409
    grant(make_user("solo@azb.test", full_name="solo"), "QS", bworld.p["B-02"])                          # solo chỉ thấy B-02
    pm2 = bworld.as_("solo")
    d = post(pm2, "rev", book(REV_HEAD, [["B-01", "40.01", 1, ""]])).json()
    assert not d["can_commit"] and d["groups"] == []
    d2 = post(pm2, "rev", book(REV_HEAD, [["Khong co that", "40.01", 1, ""]])).json()
    assert d["errors"][0]["message"].replace("B-01", "X") == d2["errors"][0]["message"].replace("Khong co that", "X")


def test_tc7_rev_no_permission_in_one_project(bworld):
    dt = bworld.as_("dt")                                                                              # DT không phải QS: không sửa được Rev
    d = post(dt, "rev", book(REV_HEAD, [["B-01", "40.01", 1, ""]])).json()
    assert not d["can_commit"]


def test_tc7_plan_into_draft_only(bworld):
    qs = bworld.as_("qs")
    good = book(PLAN_HEAD, [["B-05", "30.01.01", "30/11/2026", 40_000_000], ["B-05", "30.01.01", "07/12/2026", 60_000_000]])
    d = post(qs, "plan", good).json()
    assert d["can_commit"] and d["groups"][0]["code"] == "B-05" and plan_cells(bworld, "B-05") == 0
    assert post(qs, "plan", good, "commit", d["sha256"]).status_code == 200
    assert plan_cells(bworld, "B-05") == 2
    bad = post(qs, "plan", book(PLAN_HEAD, [["B-06", "30.01.01", "30/11/2026", 1]])).json()           # kế hoạch chờ PM
    assert not bad["can_commit"] and plan_cells(bworld, "B-06") == 0


def test_tc7_plan_atomic_across_projects(bworld):
    qs = bworld.as_("qs")
    data = book(PLAN_HEAD, [["B-05", "30.01.01", "30/11/2026", 40_000_000], ["B-05", "30.01.01", "01/01/2027", 1]])   # tuần ngoài lịch
    d = post(qs, "plan", data).json()
    assert not d["can_commit"] and any("Tuần ngoài lịch" in e["message"] or "lịch" in e["message"] for e in d["errors"])
    assert post(qs, "plan", data, "commit", d["sha256"]).status_code == 422 and plan_cells(bworld, "B-05") == 0


def test_templates_have_project_column(bworld):
    from openpyxl import load_workbook
    qs = bworld.as_("qs")
    for kind in ("rev", "plan"):
        r = qs.get(f"/api/cross/{kind}/import-template")
        assert r.status_code == 200
        ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
        assert ws.cell(1, 1).value == "Công trình"
    assert qs.get("/api/cross/khac/import-template").status_code == 404
