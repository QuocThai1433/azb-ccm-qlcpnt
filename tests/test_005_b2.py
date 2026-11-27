"""B2 (spec 005): lịch tuần, lưới lá × tuần, công cụ phân bổ, cung ứng, duyệt."""
from datetime import date

import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Contract, Project, Rev, RevLine
from backend.services import weeks
from tests.test_003_b0 import send, xlsx

W = ["2026-11-30", "2026-12-07", "2026-12-14", "2026-12-21"]       # 4 tuần: 30/11 đến 27/12/2026
LEAVES = {"10": 0, "20.01": 0, "30.01.01": 100_000_000, "30.01.02": 50_000_000, "30.02": 0, "40.01": 90_000_000, "50": 30_000_000, "60": 0, "70": 0}


@pytest.fixture()
def pl(biz):
    """Dự án ở bước Lập kế hoạch, Rev01 đã duyệt với ngân sách lá như LEAVES, lịch 4 tuần, kỳ 1 bắt đầu 30/11/2026."""
    with session_scope(biz.app.state.session_factory) as db:
        p = db.get(Project, biz.pid)
        p.status, p.start_date, p.end_date, p.period1_start = "LAP_KE_HOACH", date(2026, 11, 30), date(2026, 12, 27), date(2026, 11, 30)
        db.add(Contract(project_id=biz.pid, number="HD", name="HD", signed_date=date(2026, 11, 1), investor="A", value=1_000_000_000))
        rev = Rev(project_id=biz.pid, number=1, status="DA_DUYET", cycle=1, source="blank")
        db.add(rev)
        db.flush()
        for code, amount in LEAVES.items():
            db.add(RevLine(rev_id=rev.id, project_code_id=biz.node[code], amount=amount))
    return biz


def create(c, biz):
    r = c.post(biz.url("/plan"), headers=c.csrf)
    assert r.status_code == 200, r.text
    return r.json()["id"]


def plan(c, biz, mode="week", vid=None):
    q = f"?mode={mode}" + (f"&version_id={vid}" if vid else "")
    return c.get(biz.url("/plan") + q).json()


def row(data, code):
    return next(r for r in data["current"]["rows"] if r["code"] == code)


def post(c, biz, vid, path, **body):
    return c.post(biz.url(f"/plan/{vid}/{path}"), headers=c.csrf, json=body)


def even(c, biz, vid, code, a=0, b=3, amount=None):
    body = {"project_code_id": biz.node[code], "from_week": W[a], "to_week": W[b]}
    if amount is not None:
        body["amount"] = amount
    return post(c, biz, vid, "tools/even", **body)


def fill_all(c, biz, vid):
    for code, budget in LEAVES.items():
        if budget:
            assert even(c, biz, vid, code).status_code == 200


# ---------- TC1 ----------

def test_tc1_requires_plan_step_and_approved_rev(biz, pl):
    qs = pl.as_("qs")
    create(qs, pl)
    r = qs.post(pl.url("/plan"), headers=qs.csrf)                                      # đã có kế hoạch
    assert r.status_code == 409 and r.json()["code"] == "plan_exists"
    with session_scope(pl.app.state.session_factory) as db:                            # dự án lùi về bước trước (giả lập)
        db.get(Project, pl.pid).status = "LAP_NGAN_SACH"
    r = pl.as_("cht").post(pl.url("/plan"), headers=pl.as_("cht").csrf)
    assert r.status_code == 409 and r.json()["code"] == "b2_state"


def test_tc1_wrong_state_message(biz):
    qs = biz.as_("qs")
    r = qs.post(biz.url("/plan"), headers=qs.csrf)                                    # dự án còn BAN_GIAO, chưa có Rev
    assert r.status_code == 409 and r.json()["code"] == "b2_state" and "Rev" in r.json()["message"]


# ---------- TC2: lịch (hàm thuần) ----------

def test_tc2_calendar_rules():
    assert weeks.monday_of(date(2026, 12, 3)) == date(2026, 11, 30) and weeks.is_monday(date(2026, 11, 30))
    sched = weeks.schedule(date(2026, 12, 2), date(2026, 12, 27))
    assert sched[0] == date(2026, 11, 30) and sched[-1] == date(2026, 12, 21) and len(sched) == 4
    assert all(w.weekday() == 0 for w in sched)
    p1 = date(2026, 11, 30)
    assert [weeks.week_period(p1, w) for w in sched] == [1, 1, 2, 2]                  # kỳ gồm đúng 2 tuần
    assert weeks.period_bounds(p1, 2) == (date(2026, 12, 14), date(2026, 12, 27))
    assert weeks.month_key(date(2026, 11, 30)) == "2026-11"                           # tuần 30/11–06/12 tính vào tháng 11
    assert weeks.month_key(date(2026, 12, 7)) == "2026-12"
    assert len(weeks.schedule(date(2026, 12, 2), date(2026, 12, 27), 3)) == 7


# ---------- TC3, TC4: công cụ ----------

def test_tc3_even_split_remainder_to_last_week(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    r = even(qs, pl, vid, "30.01.01", 0, 2, amount=100_000_000)                       # chia đều qua 3 tuần
    assert r.status_code == 200
    cells = row(plan(qs, pl), "30.01.01")["cells"]
    assert [cells[W[i]] for i in range(3)] == [33_333_333, 33_333_333, 33_333_334]
    assert sum(cells.values()) == 100_000_000


def test_tc4_percent_must_total_100(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    node = pl.node["30.01.01"]
    bad = post(qs, pl, vid, "tools/percent", project_code_id=node, percents=[{"week_start": W[0], "percent": 50}, {"week_start": W[1], "percent": 40}])
    assert bad.status_code == 422 and bad.json()["code"] == "plan_percent"
    good = post(qs, pl, vid, "tools/percent", project_code_id=node,
                percents=[{"week_start": W[0], "percent": "33,33"}, {"week_start": W[1], "percent": "33,33"}, {"week_start": W[2], "percent": "33,34"}])
    assert good.status_code == 200
    cells = row(plan(qs, pl), "30.01.01")["cells"]
    assert sum(cells.values()) == 100_000_000                                          # không lệch đồng nào
    assert post(qs, pl, vid, "tools/percent", project_code_id=node, percents=[{"week_start": W[0], "percent": "100,001"}]).status_code == 422


def test_copy_row_and_add_weeks(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    even(qs, pl, vid, "30.01.01")
    r = post(qs, pl, vid, "tools/copy-row", from_code_id=pl.node["30.01.01"], to_code_id=pl.node["40.01"])
    assert r.status_code == 200 and row(plan(qs, pl), "40.01")["cells"][W[0]] == 25_000_000
    assert len(plan(qs, pl)["current"]["weeks"]) == 4
    assert post(qs, pl, vid, "add-weeks", count=11).status_code == 422
    assert post(qs, pl, vid, "add-weeks", count=3).status_code == 200
    assert len(plan(qs, pl)["current"]["weeks"]) == 7


def test_remove_week(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    assert post(qs, pl, vid, "remove-week").status_code == 422                 # chưa thêm tuần nào thì không bớt được
    post(qs, pl, vid, "add-weeks", count=2)
    assert len(plan(qs, pl)["current"]["weeks"]) == 6
    assert post(qs, pl, vid, "remove-week").status_code == 200
    assert len(plan(qs, pl)["current"]["weeks"]) == 5
    # tuần cuối còn tiền thì không bớt được
    last = plan(qs, pl)["current"]["weeks"][-1]
    assert qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "40.01", last, 1000)]}).status_code == 200
    assert post(qs, pl, vid, "remove-week").status_code == 409


# ---------- TC5, TC6, TC7 ----------

def cell(biz, code, week, amount, **extra):
    return {"project_code_id": biz.node[code], "week_start": week, "amount": amount, **extra}


def test_tc5_submit_blocked_lists_unbalanced_leaves(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    assert qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 99_999_999)]}).status_code == 200   # lưu nháp khi lệch vẫn được
    for code in ("30.01.02", "40.01", "50"):
        even(qs, pl, vid, code)
    r = post(qs, pl, vid, "submit")
    assert r.status_code == 422 and r.json()["code"] == "plan_unbalanced"
    bad = r.json()["unbalanced"]
    assert [(b["code"], b["diff"]) for b in bad] == [("30.01.01", 100_000_000 - 99_999_999)]        # lệch 1 đồng
    d = plan(qs, pl)
    assert row(d, "30.01.01")["unallocated"] == 1 and row(d, "30.01.02")["unallocated"] == 0


def test_tc6_negative_and_outside_schedule_rejected(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    put = lambda c: qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [c]})
    assert put(cell(pl, "30.01.01", W[0], -5)).status_code == 422
    assert put(cell(pl, "30.01.01", "2027-01-04", 5)).status_code == 422               # ngoài lịch
    assert put(cell(pl, "30.01.01", "2026-12-02", 5)).status_code == 422               # không phải thứ Hai
    assert put(cell(pl, "30", W[0], 5)).status_code == 422                              # nút cha, không phải lá
    assert row(plan(qs, pl), "30.01.01")["cells"] == {}


def test_tc7_paste_block_all_or_nothing(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    block = [cell(pl, code, w, 1000) for code in ("30.01.01", "30.01.02", "40.01", "50", "70") for w in W[:4]]   # 5 × 4 ô
    block[7] = cell(pl, "30.01.02", W[3], "abc")                                        # một ô chữ
    r = qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": block, "dry_run": True})
    assert r.status_code == 422 and [e["index"] for e in r.json()["errors"]] == [7]
    assert qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": block}).status_code == 422
    assert plan(qs, pl)["current"]["column_totals"][W[0]] == 0                            # không ghi ô nào
    block[7] = cell(pl, "30.01.02", W[3], 1000)
    assert qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": block}).status_code == 200
    assert plan(qs, pl)["current"]["column_totals"][W[0]] == 5000                          # 5 lá × 1.000 đồng


# ---------- TC8 ----------

def test_tc8_week_period_month_totals_agree(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    totals = {}
    for mode in ("week", "period", "month"):
        d = plan(qs, pl, mode)["current"]
        totals[mode] = sum(d["column_totals"].values())
        assert all(sum(r["cells"].values()) == r["allocated"] for r in d["rows"])
    assert totals["week"] == totals["period"] == totals["month"] == 270_000_000
    m = plan(qs, pl, "month")["current"]["column_totals"]
    assert m == {"2026-11": 270_000_000 // 4, "2026-12": 270_000_000 * 3 // 4}                  # tuần 30/11 tính vào tháng 11
    p = plan(qs, pl, "period")["current"]["column_totals"]
    assert p == {"K1": 135_000_000, "K2": 135_000_000}


# ---------- TC9 ----------

def test_tc9_supply_warning_does_not_block(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    r = post(qs, pl, vid, "submit")
    assert r.status_code == 200
    w = r.json()["warnings"]
    assert "Chưa có dòng cung ứng cho code 30" in w and "Chưa có dòng cung ứng cho code 50" in w
    assert not any("code 20" in x or "code 60" in x for x in w)                          # ngân sách 0 thì không cảnh báo


def test_supply_lines_crud_and_rules(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    body = dict(kind="VAT_TU", project_code_id=pl.node["30.01.01"], description="Xi mang PC40", unit="kg", qty="1500,5", week_start=W[1], supplier="NCC A")
    r = post(qs, pl, vid, "supply", **body)
    assert r.status_code == 200
    assert post(qs, pl, vid, "supply", **{**body, "project_code_id": pl.node["40.01"]}).status_code == 422       # code 40 không có cung ứng
    assert post(qs, pl, vid, "supply", **{**body, "kind": "XX"}).status_code == 422
    assert post(qs, pl, vid, "supply", **{**body, "description": " "}).status_code == 422
    sup = plan(qs, pl)["current"]["supply"]
    assert len(sup) == 1 and sup[0]["qty_milli"] == 1_500_500
    assert qs.put(pl.url(f"/plan/{vid}/supply/{sup[0]['id']}"), headers=qs.csrf, json={**body, "description": "Xi mang PCB40"}).status_code == 200
    assert post(qs, pl, vid, f"supply/{sup[0]['id']}/remove").status_code == 200
    # Có dòng cung ứng thì cảnh báo của lá đó biến mất.
    post(qs, pl, vid, "supply", **body)
    fill_all(qs, pl, vid)
    w = post(qs, pl, vid, "submit").json()["warnings"]
    assert "Chưa có dòng cung ứng cho code 30" not in w                                   # code 30 đã có cung ứng thì hết cảnh báo
    assert "Chưa có dòng cung ứng cho code 50" in w                                       # code 50 chưa có thì còn


# ---------- TC10 ----------

def test_tc10_department_sees_only_own_leaves_and_supply(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    post(qs, pl, vid, "supply", kind="VAT_TU", project_code_id=pl.node["30.01.01"], description="VT", qty=1)
    post(qs, pl, vid, "supply", kind="CO_GIOI", project_code_id=pl.node["50"], description="May", qty=1)
    d = plan(pl.as_("tp.vt"), pl)["current"]
    assert {r["code"] for r in d["rows"]} <= {"30.01.01", "30.01.02", "30.02"} and "40.01" not in {r["code"] for r in d["rows"]}
    assert {s["code"] for s in d["supply"]} == {"30.01.01"}
    assert not d["permissions"]["edit"]
    assert {r["code"] for r in plan(pl.as_("tp.ccm"), pl)["current"]["rows"]} >= {"40.01", "50", "30.01.01"}


# ---------- TC11, TC12, TC13 ----------

def submit_ready(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    assert post(qs, pl, vid, "submit").status_code == 200
    return vid


def test_tc11_approval_locks_version_and_opens_b3(pl, app):
    vid = submit_ready(pl)
    pm = pl.as_("pm")
    assert post(pm, pl, vid, "approve").status_code == 200
    assert pl.project().status == "THUC_HIEN"
    for who in ("qs", "admin"):
        c = pl.as_(who)
        r = c.put(pl.url(f"/plan/{vid}/cells"), headers=c.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 1)]})
        assert r.status_code in (403, 409)
    qs = pl.as_("qs")
    r = qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 1)]})
    assert r.status_code == 409 and r.json()["code"] == "plan_locked"
    assert post(qs, pl, vid, "discard").status_code == 409                               # đã duyệt: không xoá
    with session_scope(app.state.session_factory) as db:
        e = db.scalars(select(AuditLog).where(AuditLog.action == "plan.approve")).one()
        assert e.email_snapshot == "pm@azb.test"


def test_tc12_submitter_cannot_approve_own(pl):
    """PM/SM gửi thì chính mình không duyệt; PM/SM khác hoặc Tổng GĐ duyệt thay."""
    pm = pl.as_("pm")
    vid = create(pm, pl)
    fill_all(pm, pl, vid)
    assert post(pm, pl, vid, "submit").status_code == 200
    r = post(pm, pl, vid, "approve")
    assert r.status_code == 403 and r.json()["code"] == "self_approve"
    assert post(pm, pl, vid, "reject", reason="Tu y tu choi cua minh").status_code == 403
    assert post(pl.as_("qs"), pl, vid, "approve").status_code == 403
    assert post(pl.as_("pm2"), pl, vid, "approve").status_code == 200
    assert pl.project().status == "THUC_HIEN"


def test_tc12_tgd_can_approve_instead(pl):
    pm = pl.as_("pm")
    vid = create(pm, pl)
    fill_all(pm, pl, vid)
    post(pm, pl, vid, "submit")
    assert post(pl.as_("tgd"), pl, vid, "approve").status_code == 200


def test_tc13_reject_needs_reason(pl):
    vid = submit_ready(pl)
    pm = pl.as_("pm")
    for bad in (None, "", "ngan"):
        r = post(pm, pl, vid, "reject", reason=bad)
        assert r.status_code == 422 and "reason" in r.json()["fields"]
    assert post(pm, pl, vid, "reject", reason="Phan bo tuan 3 chua hop ly").status_code == 200
    d = plan(pl.as_("qs"), pl)["current"]
    assert d["status"] == "NHAP" and "tuan 3" in d["reject_reason"]
    assert any(h["decision"] == "TU_CHOI" and "tuan 3" in h["comment"] for h in d["history"])


# ---------- TC14 ----------

def test_tc14_cell_conflict(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 10)]})
    v1 = plan(qs, pl)["current"]["rows"][0]
    ver = next(r for r in plan(qs, pl)["current"]["rows"] if r["code"] == "30.01.01")["versions"][W[0]]
    ok = qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 20, version=ver)]})
    assert ok.status_code == 200
    stale = qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 30, version=ver)]})
    assert stale.status_code == 409 and stale.json()["code"] == "conflict"
    assert row(plan(qs, pl), "30.01.01")["cells"][W[0]] == 20
    _ = v1


# ---------- quyền, nhập Excel, nhật ký ----------

def test_permissions(pl):
    for who in ("kt", "dt", "mh"):
        assert pl.as_(who).get(pl.url("/plan")).status_code == 403
    for who in ("tp.vt", "tgd"):
        c = pl.as_(who)
        assert c.post(pl.url("/plan"), headers=c.csrf).status_code == 403
    cht = pl.as_("cht")
    assert cht.post(pl.url("/plan"), headers=cht.csrf).status_code == 200


def test_excel_import_cells(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    head = ["Mã chi phí", "Tuần", "Số tiền"]
    url = pl.url(f"/plan/{vid}/import")
    bad = xlsx([("30.01.01", "30/11/2026", 10), ("ZZ", "07/12/2026", 5), ("30.01.01", "01/12/2026", 5), ("30.01.01", "14/12/2026", "abc")], head)
    out = send(qs, url, bad, name="p.xlsx").json()
    assert out["can_commit"] is False and {e["row"] for e in out["errors"]} >= {3, 4, 5}
    good = xlsx([("30.01.01", "30/11/2026", 10), ("30.01.01", "07/12/2026", 20)], head)
    out = send(qs, url, good, name="p.xlsx").json()
    assert out["errors"] == []
    assert send(qs, url, good, "commit", out["sha256"], "p.xlsx").status_code == 200
    assert row(plan(qs, pl), "30.01.01")["cells"] == {"2026-11-30": 10, "2026-12-07": 20}


def test_every_b2_write_is_audited(pl, app):
    qs, pm = pl.as_("qs"), pl.as_("pm2")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    post(qs, pl, vid, "tools/copy-row", from_code_id=pl.node["30.01.01"], to_code_id=pl.node["30.01.02"])
    post(qs, pl, vid, "tools/percent", project_code_id=pl.node["30.01.02"], percents=[{"week_start": W[0], "percent": 100}])
    post(qs, pl, vid, "add-weeks", count=1)
    s = post(qs, pl, vid, "supply", kind="VAT_TU", project_code_id=pl.node["30.01.01"], description="a", qty=1).json()["id"]
    post(qs, pl, vid, f"supply/{s}/remove")
    fill_all(qs, pl, vid)
    post(qs, pl, vid, "submit")
    post(pm, pl, vid, "reject", reason="Chua dat yeu cau phan bo")
    post(qs, pl, vid, "discard")
    with session_scope(app.state.session_factory) as db:
        got = {a.action for a in db.scalars(select(AuditLog))}
    assert {"plan.create", "plan.cells", "plan.add_weeks", "plan.supply", "plan.supply_remove", "plan.submit", "plan.reject", "plan.discard"} <= got
