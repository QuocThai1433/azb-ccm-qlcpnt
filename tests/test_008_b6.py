"""B6 tối giản (spec 008): phiên bản KH chi tiết mới, tuần khoá theo kỳ đã chốt, dồn phần chưa chi, so sánh, duyệt."""
from datetime import date

import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Period, PlanVersion
from tests.test_005_b2 import W, cell, create, even, fill_all, plan, pl, post, row  # noqa: F401  (fixture pl dùng chung)

REASON = "Tien do do thi cong cham do thoi tiet"      # ≥ 20 ký tự


def v1_running(pl):
    """KH v1 đã duyệt (dự án THUC_HIEN). Lá 30.01.01 dồn hết vào tuần cuối để còn chỗ chia lại."""
    qs, pm = pl.as_("qs"), pl.as_("pm")
    vid = create(qs, pl)
    fill_all(qs, pl, vid)
    for w in W[:3]:                                                       # đưa số của 30.01.01 vào tuần cuối
        qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", w, 0)]})
    qs.put(pl.url(f"/plan/{vid}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[3], 100_000_000)]})
    assert post(qs, pl, vid, "submit").status_code == 200
    assert post(pm, pl, vid, "approve").status_code == 200
    return vid


def close_period(pl, k=1):
    with session_scope(pl.app.state.session_factory) as db:
        db.add(Period(project_id=pl.pid, number=k, status="DA_CHOT"))


def nxt(c, pl, reason=REASON, link=None):
    return c.post(pl.url("/plan/next"), headers=c.csrf, json={"reason": reason, "link_note": link})


# ---------- TC1, TC2 ----------

def test_tc1_cannot_create_when_not_running_or_when_open_version(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)                                                   # dự án còn LAP_KE_HOACH
    r = nxt(qs, pl)
    assert r.status_code == 409 and r.json()["code"] == "b6_state" and "Thực hiện" in r.json()["message"]
    fill_all(qs, pl, vid)
    post(qs, pl, vid, "submit")
    post(pl.as_("pm"), pl, vid, "approve")
    assert nxt(qs, pl).status_code == 200
    r = nxt(qs, pl)                                                        # đang có v2 Nháp
    assert r.status_code == 409 and r.json()["code"] == "b6_open" and "v2" in r.json()["message"]


def test_tc2_reason_min_20_and_copy_is_exact(pl):
    v1 = v1_running(pl)
    qs = pl.as_("qs")
    for bad in (None, "", "ngan qua"):
        r = nxt(qs, pl, bad)
        assert r.status_code == 422 and "reason" in r.json()["fields"]
    assert nxt(qs, pl, "x" * 19).status_code == 422
    r = nxt(qs, pl, REASON, "Ky 1 / NCR-B-01-001")
    assert r.status_code == 200
    v2 = r.json()["id"]
    a, b = plan(qs, pl, vid=v1)["current"], plan(qs, pl, vid=v2)["current"]
    assert b["number"] == 2 and b["status"] == "NHAP" and b["reason"] == REASON and b["link_note"].startswith("Ky 1")
    assert {r["code"]: r["cells"] for r in a["rows"]} == {r["code"]: r["cells"] for r in b["rows"]}
    assert a["supply"] == [] and b["supply"] == []


def test_tc2_copy_includes_supply_lines(pl):
    qs = pl.as_("qs")
    vid = create(qs, pl)
    post(qs, pl, vid, "supply", kind="VAT_TU", project_code_id=pl.node["30.01.01"], description="Xi mang", unit="kg", qty=10)
    fill_all(qs, pl, vid)
    post(qs, pl, vid, "submit")
    post(pl.as_("pm"), pl, vid, "approve")
    v2 = nxt(qs, pl).json()["id"]
    assert [s["description"] for s in plan(qs, pl, vid=v2)["current"]["supply"]] == ["Xi mang"]


# ---------- TC3, TC4, TC5, TC6 ----------

def test_tc3_closed_period_weeks_are_locked(pl):
    v1_running(pl)
    close_period(pl, 1)                                                    # khoá W0, W1 (kỳ 1)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    d = plan(qs, pl, vid=v2)["current"]
    assert d["locked_weeks"] == [W[0], W[1]]
    put = lambda code, w, a: qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf, json={"cells": [cell(pl, code, w, a)]})
    r = put("40.01", W[0], 1)
    assert r.status_code == 422 and "khoá" in r.json()["errors"][0]["message"]
    admin = pl.as_("admin")
    assert admin.put(pl.url(f"/plan/{v2}/cells"), headers=admin.csrf, json={"cells": [cell(pl, "40.01", W[0], 1)]}).status_code == 422   # kể cả QT vẫn bị khoá
    assert put("40.01", W[2], 22_500_000).status_code == 200               # tuần của kỳ chưa chốt sửa được


def test_tc4_unallocated_and_submit_block(pl):
    v1_running(pl)
    close_period(pl, 1)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    assert qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "40.01", W[3], 22_499_999)]}).status_code == 200
    d = plan(qs, pl, vid=v2)["current"]
    assert row({"current": d}, "40.01")["unallocated"] == 1                # "Còn phân bổ được" hiện đúng
    r = post(qs, pl, v2, "submit")
    assert r.status_code == 422 and r.json()["unbalanced"] == [{"code": "40.01", "name": "Tho xay", "budget": 90_000_000, "allocated": 89_999_999, "diff": 1}]


def test_tc5_rebalance_splits_remaining_evenly(pl):
    v1_running(pl)
    close_period(pl, 1)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    assert post(qs, pl, v2, "add-weeks", count=1).status_code == 200      # thêm tuần 28/12 (tuần thứ 5)
    d = plan(qs, pl, vid=v2)["current"]
    assert len(d["weeks"]) == 5 and d["locked_weeks"] == [W[0], W[1]]     # 3 tuần còn sửa được: 14/12, 21/12, 28/12
    r = post(qs, pl, v2, "tools/rebalance", project_code_id=pl.node["30.01.01"])
    assert r.status_code == 200
    cells = row(plan(qs, pl, vid=v2), "30.01.01")["cells"]
    assert [cells["2026-12-14"], cells["2026-12-21"], cells["2026-12-28"]] == [33_333_333, 33_333_333, 33_333_334]
    assert sum(cells.values()) == 100_000_000                              # tổng bằng ngân sách lá
    assert row(plan(qs, pl, vid=v2), "30.01.01")["unallocated"] == 0


def test_tc6_cannot_change_leaf_budget(pl):
    v1_running(pl)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    r = qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[0], 5)]})   # 100M + 5 > ngân sách lá
    assert r.status_code == 422 and r.json()["code"] == "budget_change" and "B5" in r.json()["how_to_fix"]
    # Chia lại giữa các tuần (giảm tuần cuối rồi tăng tuần đầu trong cùng một lần lưu) thì được.
    ok = qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf,
                json={"cells": [cell(pl, "30.01.01", W[3], 60_000_000), cell(pl, "30.01.01", W[0], 40_000_000)]})
    assert ok.status_code == 200


# ---------- TC7 ----------

def test_tc7_compare_marks_changes_and_totals_equal(pl):
    v1 = v1_running(pl)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[3], 70_000_000), cell(pl, "30.01.01", W[2], 30_000_000)]})
    c = qs.get(pl.url(f"/plan/compare?old={v1}&new={v2}")).json()
    r = next(x for x in c["rows"] if x["code"] == "30.01.01")
    assert r["same_total"] is True and r["old_total"] == r["new_total"] == 100_000_000
    assert r["name"]   # hộp so sánh hiện tên hạng mục bên cạnh mã
    assert {(x["week"], x["diff"]) for x in r["changes"]} == {(W[2], 30_000_000), (W[3], -30_000_000)}
    assert all(x["same_total"] for x in c["rows"])
    assert [x["code"] for x in c["rows"] if x["changes"]] == ["30.01.01"]
    assert pl.as_("kt").get(pl.url(f"/plan/compare?old={v1}&new={v2}")).status_code == 403


# ---------- TC8, TC9, TC10 ----------

def test_tc8_approval_makes_v2_effective_v1_still_viewable(pl, app):
    v1 = v1_running(pl)
    qs, pm = pl.as_("qs"), pl.as_("pm")
    v2 = nxt(qs, pl).json()["id"]
    qs.put(pl.url(f"/plan/{v2}/cells"), headers=qs.csrf, json={"cells": [cell(pl, "30.01.01", W[3], 50_000_000), cell(pl, "30.01.01", W[2], 50_000_000)]})
    assert post(qs, pl, v2, "submit").status_code == 200
    # Người gửi (QS) không duyệt được; PM/SM khác hoặc Tổng GĐ duyệt thay.
    pm2 = pl.as_("pm2")
    assert post(qs, pl, v2, "approve").status_code == 403
    assert post(pm2, pl, v2, "approve").status_code == 200
    cur = plan(qs, pl)["current"]
    assert cur["number"] == 2 and cur["status"] == "DA_DUYET"               # hiệu lực từ lúc duyệt
    assert plan(qs, pl, vid=v1)["current"]["number"] == 1                  # v1 vẫn xem lại được
    with session_scope(app.state.session_factory) as db:
        e = db.scalars(select(AuditLog).where(AuditLog.action == "plan.approve").order_by(AuditLog.id.desc())).first()
        assert e.email_snapshot == "pm2@azb.test" and REASON in (e.after_json or "")     # ghi người duyệt và lý do chỉnh


def test_tc8_pm_submitter_blocked_tgd_ok(pl):
    v1_running(pl)
    pm = pl.as_("pm")
    v2 = nxt(pm, pl).json()["id"]
    assert post(pm, pl, v2, "submit").status_code == 200
    assert post(pm, pl, v2, "approve").status_code == 403
    assert post(pl.as_("tgd"), pl, v2, "approve").status_code == 200


def test_tc10_reject_needs_reason(pl):
    v1_running(pl)
    qs, pm = pl.as_("qs"), pl.as_("pm")
    v2 = nxt(qs, pl).json()["id"]
    post(qs, pl, v2, "submit")
    for bad in (None, "", "ngan"):
        assert post(pm, pl, v2, "reject", reason=bad).status_code == 422
    assert post(pm, pl, v2, "reject", reason="Chua hop ly voi tien do thuc te").status_code == 200
    assert plan(qs, pl, vid=v2)["current"]["status"] == "NHAP"


# ---------- TC11: nháp vào thùng rác, đã duyệt không xoá ----------

def test_tc11_discard_draft_to_trash_and_restore(pl):
    v1 = v1_running(pl)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    assert post(qs, pl, v1, "discard").status_code == 409                  # phiên bản đã duyệt không xoá được
    assert post(qs, pl, v2, "discard").status_code == 200
    assert qs.get(pl.url(f"/plan?version_id={v2}")).status_code == 404
    listed = qs.get(f"/api/trash?project_id={pl.pid}").json()["items"]
    item = next(i for i in listed if i["type"] == "plan_version")
    assert item["label"] == "KH chi tiết v2"
    v3 = nxt(qs, pl).json()["id"]                                          # tạo phiên bản khác thì chưa khôi phục được bản cũ
    assert v3 != v2
    r = qs.post(f"/api/trash/plan_version/{v2}/restore", headers=qs.csrf)
    assert r.status_code == 409 and r.json()["code"] == "plan_open_exists"
    post(qs, pl, v3, "discard")
    assert qs.post(f"/api/trash/plan_version/{v2}/restore", headers=qs.csrf).status_code == 200
    assert plan(qs, pl, vid=v2)["current"]["number"] == 2


def test_tc11b_number_reused_after_discard(pl):
    """Bỏ nháp v2 rồi tạo lại thì ra v2, không phải v3 (lão đại dặn 27/11/2026)."""
    v1_running(pl)
    qs = pl.as_("qs")
    a = nxt(qs, pl).json()
    assert a["number"] == 2
    assert post(qs, pl, a["id"], "discard").status_code == 200
    b = nxt(qs, pl).json()
    assert b["number"] == 2


# ---------- TC12: quyền ----------

def test_tc12_permissions(pl):
    v1_running(pl)
    for who in ("tp.vt", "tgd", "nv.ccm"):
        c = pl.as_(who)
        assert nxt(c, pl).status_code == 403, who
    for who in ("qs", "cht", "pm"):
        c = pl.as_(who)
        r = nxt(c, pl)
        assert r.status_code == 200, who
        post(c, pl, r.json()["id"], "discard")
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    post(qs, pl, v2, "submit")
    assert post(pl.as_("cht"), pl, v2, "approve").status_code == 403       # CHT lập được nhưng không duyệt
    assert post(pl.as_("kt"), pl, v2, "approve").status_code == 403


def test_every_b6_write_is_audited(pl, app):
    v1_running(pl)
    close_period(pl)
    qs = pl.as_("qs")
    v2 = nxt(qs, pl).json()["id"]
    post(qs, pl, v2, "tools/rebalance", project_code_id=pl.node["30.01.01"])
    with session_scope(app.state.session_factory) as db:
        got = {a.action for a in db.scalars(select(AuditLog))}
    assert {"plan.create_next", "plan.cells"} <= got
    _ = (date, PlanVersion)
