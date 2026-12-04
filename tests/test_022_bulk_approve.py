"""Spec 022 việc B: duyệt, trả lại hàng loạt trên nhiều dự án (TC1, TC2, TC3, TC4, TC6)."""
import pytest
from sqlalchemy import func, select

from backend.db import session_scope
from backend.models import AuditLog, BulkOperation, BulkOperationItem, Handover, PlanVersion, Project, Rev, User
from tests.world import bworld  # noqa: F401

URL = "/api/cross/bulk"


def rev_id(b, code):
    with session_scope(b.app.state.session_factory) as db:
        return db.scalar(select(Rev.id).where(Rev.project_id == b.p[code], Rev.deleted_at.is_(None)))


def plan_id(b, code):
    with session_scope(b.app.state.session_factory) as db:
        return db.scalar(select(PlanVersion.id).where(PlanVersion.project_id == b.p[code]))


def status_of(b, model, code):
    with session_scope(b.app.state.session_factory) as db:
        return db.scalar(select(model.status).where(model.project_id == b.p[code]))


def post(c, step, action, items, **body):
    return c.post(f"{URL}/{step}/{action}", headers=c.csrf, json={"items": items, **body})


def item(b, code, obj=None):
    return {"project_id": b.p[code], "object_id": obj}


def by_code(d):
    return {r["project_code"]: r for r in d["items"]}


def test_tc2_approve_pm_eligible_done_ineligible_skipped(bworld):
    pm = bworld.as_("pm")
    r = post(pm, "b1", "approve_pm", [item(bworld, "B-03", rev_id(bworld, "B-03")), item(bworld, "B-01", rev_id(bworld, "B-01"))])
    assert r.status_code == 200, r.text
    d = r.json()
    assert (d["total"], d["ok"], d["skipped"]) == (2, 1, 1)
    res = by_code(d)
    assert res["B-03"]["outcome"] == "ok" and res["B-01"]["outcome"] == "skipped" and res["B-01"]["code"] == "rev_state"
    assert status_of(bworld, Rev, "B-03") == "CHO_TGD" and status_of(bworld, Rev, "B-01") == "NHAP"
    with session_scope(bworld.app.state.session_factory) as db:                                           # nhật ký từng dự án + lô
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "rev.approve_pm", AuditLog.project_id == bworld.p["B-03"])) == 1
        bulk = db.get(BulkOperation, d["bulk_id"])
        assert (bulk.total, bulk.ok_count, bulk.skipped_count, bulk.step, bulk.action) == (2, 1, 1, "b1", "approve_pm")
        items = list(db.scalars(select(BulkOperationItem).where(BulkOperationItem.bulk_id == bulk.id)))
        ok_item = next(i for i in items if i.outcome == "ok")
        assert ok_item.project_id == bworld.p["B-03"] and ok_item.audit_id is not None


def test_tc1_wrong_role_is_skipped_not_error(bworld):
    qs = bworld.as_("qs")
    d = post(qs, "b1", "approve_pm", [item(bworld, "B-03", rev_id(bworld, "B-03"))]).json()
    assert d["ok"] == 0 and by_code(d)["B-03"]["code"] == "forbidden"
    assert status_of(bworld, Rev, "B-03") == "CHO_PM"


def test_tc1_unseen_project_same_as_nonexistent(bworld, make_user, grant):
    grant(make_user("solo@azb.test", full_name="solo"), "PM", bworld.p["B-02"])
    solo = bworld.as_("solo")
    seen = post(solo, "b1", "approve_pm", [item(bworld, "B-03", rev_id(bworld, "B-03"))]).json()["items"][0]
    ghost = post(solo, "b1", "approve_pm", [{"project_id": 99999, "object_id": 1}]).json()["items"][0]
    assert seen["message"] == ghost["message"] == "Không tìm thấy dự án." and seen["project_code"] is None
    assert status_of(bworld, Rev, "B-03") == "CHO_PM"


def test_tc3_reject_requires_reason_and_applies_to_all(bworld):
    pm = bworld.as_("pm")
    rows = [item(bworld, "B-03", rev_id(bworld, "B-03"))]
    for reason in (None, "ngan"):
        r = post(pm, "b1", "reject", rows, reason=reason)
        assert r.status_code == 422 and r.json()["code"] == "reason_required"
    assert status_of(bworld, Rev, "B-03") == "CHO_PM"
    d = post(pm, "b1", "reject", rows, reason="Số liệu mã 40.01 chưa khớp báo giá").json()
    assert d["ok"] == 1 and status_of(bworld, Rev, "B-03") == "NHAP"
    with session_scope(bworld.app.state.session_factory) as db:
        assert db.scalar(select(BulkOperation.reason)) == "Số liệu mã 40.01 chưa khớp báo giá"


def test_tc4_one_project_failure_does_not_break_others(bworld):
    pm = bworld.as_("pm")
    rows = [item(bworld, "B-03", rev_id(bworld, "B-03")), item(bworld, "B-04", 999999)]               # B-04 không có Rev này
    d = post(pm, "b1", "approve_pm", rows).json()
    res = by_code(d)
    assert res["B-03"]["outcome"] == "ok" and res["B-04"]["outcome"] == "skipped"
    assert status_of(bworld, Rev, "B-03") == "CHO_TGD"


def test_limits_and_dedup(bworld):
    pm = bworld.as_("pm")
    assert post(pm, "b1", "approve_pm", []).status_code == 422
    many = [{"project_id": bworld.p["B-03"], "object_id": i} for i in range(101)]
    r = post(pm, "b1", "approve_pm", many)
    assert r.status_code == 422 and r.json()["code"] == "bulk_too_many"
    rid = rev_id(bworld, "B-03")
    d = post(pm, "b1", "approve_pm", [item(bworld, "B-03", rid)] * 3).json()
    assert d["total"] == 1 and d["ok"] == 1
    assert post(pm, "b1", "khong_co", [item(bworld, "B-03", rid)]).status_code == 404
    assert post(pm, "b9", "approve_pm", [item(bworld, "B-03", rid)]).status_code == 404


def test_b2_submitter_cannot_self_approve(bworld):
    pm = bworld.as_("pm")
    with session_scope(bworld.app.state.session_factory) as db:
        uid = db.scalar(select(User.id).where(User.email == "pm@azb.test"))
        db.get(PlanVersion, plan_id(bworld, "B-06")).submitted_by = uid
    d = post(pm, "b2", "approve", [item(bworld, "B-06", plan_id(bworld, "B-06"))]).json()
    assert d["ok"] == 0 and by_code(d)["B-06"]["code"] == "self_approve"
    assert status_of(bworld, PlanVersion, "B-06") == "CHO_PM"
    rows = pm.get("/api/cross/b2").json()["groups"]
    row = next(r for g in rows if g["code"] == "B-06" for r in g["rows"])
    assert row["actions"][0]["ok"] is False and "người gửi" in row["actions"][0]["why"]


def test_b0_accept_and_return_in_bulk(bworld):
    pm = bworld.as_("pm")
    d = post(pm, "b0", "return", [item(bworld, "B-07")], reason="Thiếu lưu ý về mặt bằng").json()
    assert d["ok"] == 1 and status_of(bworld, Handover, "B-07") == "NHAP"
    with session_scope(bworld.app.state.session_factory) as db:
        h = db.scalar(select(Handover).where(Handover.project_id == bworld.p["B-07"]))
        h.status = "DA_GUI"
    d2 = post(pm, "b0", "accept", [item(bworld, "B-07")]).json()
    assert d2["ok"] == 1 and status_of(bworld, Handover, "B-07") == "DA_NHAN"
    with session_scope(bworld.app.state.session_factory) as db:
        assert db.get(Project, bworld.p["B-07"]).status == "LAP_NGAN_SACH"


def test_tc6_typed_count_required_for_final_close(bworld):
    tgd = bworld.as_("tgd")
    rows = [item(bworld, "B-01")]
    for wrong in (None, 5):
        r = post(tgd, "b7", "approve_final", rows, confirm_count=wrong)
        assert r.status_code == 422 and r.json()["code"] == "bulk_confirm_count"
    d = post(tgd, "b7", "approve_final", rows, confirm_count=1).json()                                     # đúng số: chạy, nhưng dự án chưa có hồ sơ
    assert d["ok"] == 0 and by_code(d)["B-01"]["code"] == "settlement_state"


def test_actions_listed_per_row_and_dimmed_when_not_my_turn(bworld):
    def row_of(client, step, code):
        groups = client.get(f"/api/cross/{step}").json()["groups"]
        return [r for g in groups if g["code"] == code for r in g["rows"]]

    pm, tgd, qs = bworld.as_("pm"), bworld.as_("tgd"), bworld.as_("qs")
    mine = row_of(pm, "b1", "B-03")[0]
    assert mine["status"] == "CHO_PM" and [(a["key"], a["ok"]) for a in mine["actions"]] == [("approve_pm", True), ("reject", True)]
    assert mine["obj"] == rev_id(bworld, "B-03")
    qs_view = row_of(qs, "b1", "B-03")[0]
    assert all(not a["ok"] and "Đang chờ" in a["why"] for a in qs_view["actions"])                         # đang chờ PM, QS không phải
    assert row_of(pm, "b1", "B-01")[0]["actions"] == []                                                    # Nháp: không có hành động duyệt
    assert [(a["key"], a["ok"]) for a in row_of(pm, "b0", "B-07")[0]["actions"]] == [("accept", True), ("return", True)]
    assert all(a["ok"] is False for a in row_of(tgd, "b0", "B-07")[0]["actions"])                          # TGĐ không nhận bàn giao


def test_get_bulk_result_only_creator_or_admin(bworld):
    pm = bworld.as_("pm")
    bid = post(pm, "b1", "approve_pm", [item(bworld, "B-03", rev_id(bworld, "B-03"))]).json()["bulk_id"]
    assert bid
    assert pm.get(f"{URL}/{bid}").json()["items"][0]["project_code"] == "B-03"
    assert bworld.as_("admin").get(f"{URL}/{bid}").status_code == 200
    assert bworld.as_("qs").get(f"{URL}/{bid}").status_code == 404
