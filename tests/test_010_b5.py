"""B5 (spec 010): phiếu đổi ngân sách, duyệt 2 cấp, sinh Rev mới, hợp đồng theo VO, hiển thị theo quyền."""
import pytest
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, ChangeRequest, Rev, RevLine, VoFlag
from tests.test_005_b2 import plan, row  # noqa: F401
from tests.test_005_b2 import pl  # noqa: F401  (fixture dùng chung: Rev01 đã duyệt, hợp đồng 1 tỷ, ngân sách lá như LEAVES)
from tests.test_008_b6 import v1_running

REASON = "Chu dau tu bo sung hang muc chong tham mai"      # ≥ 20 ký tự


@pytest.fixture()
def run(pl):
    """Dự án ở bước Thực hiện với Rev01 hiệu lực (tổng 270.000.000, hợp đồng 1.000.000.000)."""
    pl.set_status("THUC_HIEN")
    return pl


def mk(c, biz, kind="VUOT", delta=0, **kw):
    body = {"kind": kind, "title": "Phieu thu nghiem", "reason": REASON, "contract_delta": delta, **kw}
    return c.post(biz.url("/change-requests"), headers=c.csrf, json=body)


def line(c, biz, cid, code, delta, note=None):
    return c.put(biz.url(f"/change-requests/{cid}/lines"), headers=c.csrf, json={"project_code_id": biz.node[code], "delta": delta, "note": note})


def act(c, biz, cid, what, **body):
    return c.post(biz.url(f"/change-requests/{cid}/{what}"), headers=c.csrf, json=body)


def get(c, biz, cid):
    return c.get(biz.url(f"/change-requests/{cid}")).json()["change"]


def new_change(biz, kind="VUOT", delta=0, lines=(("30.01.01", 50_000_000),)):
    qs = biz.as_("qs")
    r = mk(qs, biz, kind, delta)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    for code, d in lines:
        assert line(qs, biz, cid, code, d).status_code == 200
    return cid


def approve_all(biz, cid, loss=None):
    assert act(biz.as_("qs"), biz, cid, "submit").status_code == 200
    assert act(biz.as_("pm"), biz, cid, "approve-pm", loss_reason=loss).status_code == 200
    return act(biz.as_("tgd"), biz, cid, "approve-final", loss_reason=loss)


def revs(biz):
    with session_scope(biz.app.state.session_factory) as db:
        return [(r.id, r.number, r.contract_value, r.change_id, r.source) for r in db.scalars(select(Rev).where(Rev.project_id == biz.pid).order_by(Rev.number))]


def rev_amounts(biz, number):
    with session_scope(biz.app.state.session_factory) as db:
        rid = db.scalar(select(Rev.id).where(Rev.project_id == biz.pid, Rev.number == number))
        out = {}
        for l in db.scalars(select(RevLine).where(RevLine.rev_id == rid, RevLine.deleted_at.is_(None))):
            out[l.project_code_id] = l.amount
        return out


# ---------- TC1 ----------

def test_tc1_create_rules(pl):
    qs = pl.as_("qs")
    r = mk(qs, pl)                                                         # dự án còn LAP_KE_HOACH
    assert r.status_code == 409 and r.json()["code"] == "b5_state"
    pl.set_status("THUC_HIEN")
    assert mk(pl.as_("pm"), pl).status_code == 403                         # chỉ QS lập
    assert mk(qs, pl, reason="ngan").status_code == 422
    assert mk(qs, pl, title="  ").status_code == 422
    r = mk(qs, pl, "VUOT", 5_000_000)                                      # code vượt không đổi hợp đồng
    assert r.status_code == 422 and "contract_delta" in r.json()["fields"]
    assert mk(qs, pl, "VO", -1).status_code == 422                         # VO không âm
    assert mk(qs, pl, "XX").status_code == 422
    assert mk(qs, pl, "VO", 100_000_000).status_code == 200


# ---------- TC2 ----------

def test_tc2_lines_rules(run):
    qs = run.as_("qs")
    cid = mk(qs, run).json()["id"]
    assert line(qs, run, cid, "30.01.01", 0).status_code == 422            # chênh lệch phải khác 0
    r = qs.put(run.url(f"/change-requests/{cid}/lines"), headers=qs.csrf, json={"project_code_id": 999999, "delta": 5})
    assert r.status_code == 422
    r = line(qs, run, cid, "30.01", 5_000_000)                             # nút cha, con đang có số trong Rev
    assert r.status_code == 409 and r.json()["code"] == "change_leaf_conflict"
    first = line(qs, run, cid, "30.01.01", 10_000_000).json()
    again = line(qs, run, cid, "30.01.01", 20_000_000).json()              # cập nhật, không thêm dòng
    assert again["id"] == first["id"] and again["delta"] == 20_000_000
    assert line(qs, run, cid, "30.01.02", -5_000_000).status_code == 200   # nút anh em được
    assert len(get(qs, run, cid)["lines"]) == 2
    assert run.as_("pm").put(run.url(f"/change-requests/{cid}/lines"), headers=run.as_("pm").csrf, json={"project_code_id": run.node["50"], "delta": 1}).status_code == 403


# ---------- TC3 ----------

def test_tc3_submit_checks(run):
    qs = run.as_("qs")
    cid = mk(qs, run).json()["id"]
    r = act(qs, run, cid, "submit")
    assert r.status_code == 422 and r.json()["code"] == "change_empty"
    assert line(qs, run, cid, "30.01.01", -200_000_000).status_code == 200  # Rev chỉ có 100.000.000
    r = act(qs, run, cid, "submit")
    assert r.status_code == 422 and r.json()["code"] == "b5_invalid" and "30.01.01" in r.json()["message"]
    assert line(qs, run, cid, "30.01.01", -50_000_000).status_code == 200
    assert act(qs, run, cid, "submit").status_code == 200
    r = line(qs, run, cid, "50", 1_000_000)                                # đã gửi thì khoá
    assert r.status_code == 409 and r.json()["code"] == "change_locked"
    assert qs.patch(run.url(f"/change-requests/{cid}"), headers=qs.csrf, json={"title": "x"}).status_code == 409


# ---------- TC4, TC5 ----------

def test_tc4_tc5_order_and_reject(run):
    cid = new_change(run)
    qs, pm, tgd = run.as_("qs"), run.as_("pm"), run.as_("tgd")
    assert act(tgd, run, cid, "approve-pm").status_code in (403, 409)
    assert act(tgd, run, cid, "approve-final").status_code == 409          # chưa gửi
    act(qs, run, cid, "submit")
    r = act(tgd, run, cid, "approve-final")                                # chưa qua PM/SM
    assert r.status_code == 409 and r.json()["code"] == "change_state"
    assert act(qs, run, cid, "approve-pm").status_code == 403
    assert act(pm, run, cid, "approve-pm").status_code == 200
    assert act(pm, run, cid, "approve-pm").status_code == 409
    assert act(tgd, run, cid, "reject", reason="ngan").status_code == 422
    assert act(tgd, run, cid, "reject", reason="Can bo sung van ban chu dau tu").status_code == 200
    ch = get(qs, run, cid)
    assert ch["status"] == "NHAP" and ch["cycle"] == 2
    assert [h["decision"] for h in ch["history"]] == ["DUYET", "TU_CHOI"] and all(h["previous"] for h in ch["history"])
    assert line(qs, run, cid, "50", 1_000_000).status_code == 200          # sửa lại được


# ---------- TC6, TC7 ----------

def test_tc6_tc7_vo_creates_rev02(run):
    before = rev_amounts(run, 1)
    cid = new_change(run, "VO", 200_000_000, (("30.01.01", 50_000_000), ("40.01", -10_000_000)))
    r = approve_all(run, cid)
    assert r.status_code == 200 and r.json()["new_rev_id"]
    rv = revs(run)
    assert [x[1] for x in rv] == [1, 2] and rv[1][2] == 1_200_000_000 and rv[1][3] == cid and rv[1][4] == "change"
    assert rev_amounts(run, 1) == before                                    # Rev01 giữ nguyên (R4)
    new = rev_amounts(run, 2)
    assert new[run.node["30.01.01"]] == 150_000_000 and new[run.node["40.01"]] == 80_000_000 and new[run.node["50"]] == 30_000_000
    cur = run.as_("qs").get(run.url("/revs")).json()["current"]            # B1 hiện Rev hiệu lực
    assert cur["number"] == 2 and cur["profit"]["contract_value"] == 1_200_000_000 and cur["total"] == 310_000_000 and cur["profit"]["profit"] == 890_000_000
    assert run.project().status == "THUC_HIEN"
    qs = run.as_("qs")
    assert line(qs, run, cid, "50", 1).status_code == 409                   # phiếu đã duyệt khoá
    assert act(qs, run, cid, "discard").status_code == 409
    ch = get(qs, run, cid)
    assert ch["status"] == "DA_DUYET" and ch["preview"]["profit_after"] == 890_000_000 and ch["preview"]["profit_before"] == 730_000_000
    assert run.as_("admin").put(run.url(f"/change-requests/{cid}/lines"), headers=run.as_("admin").csrf,
                                json={"project_code_id": run.node["50"], "delta": 1}).status_code == 409   # kể cả QT


def test_tc7_vuot_keeps_contract(run):
    cid = new_change(run, "VUOT", 0, (("50", 20_000_000), ("40.01", -20_000_000)))
    assert approve_all(run, cid).status_code == 200
    rv = revs(run)
    assert rv[1][2] == 1_000_000_000
    cur = run.as_("qs").get(run.url("/revs")).json()["current"]
    assert cur["total"] == 270_000_000 and cur["profit"]["contract_value"] == 1_000_000_000


# ---------- TC8 ----------

def test_tc8_negative_profit_needs_reason(run):
    cid = new_change(run, "VUOT", 0, (("50", 800_000_000),))               # tổng Rev 1,07 tỷ > hợp đồng 1 tỷ
    ch = get(run.as_("qs"), run, cid)
    assert ch["preview"]["negative"] is True
    act(run.as_("qs"), run, cid, "submit")
    r = act(run.as_("pm"), run, cid, "approve-pm")
    assert r.status_code == 422 and r.json()["code"] == "reason_required"
    assert act(run.as_("pm"), run, cid, "approve-pm", loss_reason="Chap nhan lo de giu tien do").status_code == 200
    assert act(run.as_("tgd"), run, cid, "approve-final").status_code == 422
    assert act(run.as_("tgd"), run, cid, "approve-final", loss_reason="Dong y chap nhan lo").status_code == 200
    with session_scope(run.app.state.session_factory) as db:
        assert "Dong y chap nhan lo" in db.scalar(select(Rev.loss_reason).where(Rev.project_id == run.pid, Rev.number == 2))


# ---------- TC9 ----------

def test_tc9_downstream_uses_new_rev(pl):
    v1_running(pl)                                                         # KH chi tiết v1 đã duyệt, dự án THUC_HIEN
    cid = new_change(pl, "VUOT", 0, (("30.01.01", 50_000_000), ("50", -10_000_000)))
    assert approve_all(pl, cid).status_code == 200
    qs = pl.as_("qs")
    cur = plan(qs, pl)
    assert row(cur, "30.01.01")["budget"] == 150_000_000 and row(cur, "50")["budget"] == 20_000_000
    r = qs.post(pl.url("/plan/next"), headers=qs.csrf, json={"reason": "Chia lai ke hoach theo ngan sach moi sau B5"})
    assert r.status_code == 200, r.text
    with session_scope(pl.app.state.session_factory) as db:
        from backend.models import PlanVersion
        v2 = db.scalar(select(PlanVersion).where(PlanVersion.project_id == pl.pid, PlanVersion.number == 2))
        rev2 = db.scalar(select(Rev.id).where(Rev.project_id == pl.pid, Rev.number == 2))
        assert v2.based_rev_id == rev2
    # v2 là bản sao của v1 nên chưa khớp ngân sách mới: gửi duyệt bị chặn (tổng tuần ≠ ngân sách lá)
    vid = r.json()["id"]
    assert qs.post(pl.url(f"/plan/{vid}/submit"), headers=qs.csrf).status_code in (409, 422)


# ---------- TC10 ----------

def test_tc10_second_change_rechecked(run):
    a = new_change(run, "VUOT", 0, (("30.01.01", -80_000_000),))           # 100 → 20
    b = new_change(run, "VUOT", 0, (("30.01.01", -50_000_000),))           # hợp lệ trên Rev01 (100 → 50)
    qs, pm, tgd = run.as_("qs"), run.as_("pm"), run.as_("tgd")
    for cid in (a, b):
        assert act(qs, run, cid, "submit").status_code == 200
        assert act(pm, run, cid, "approve-pm").status_code == 200
    assert act(tgd, run, a, "approve-final").status_code == 200
    r = act(tgd, run, b, "approve-final")
    assert r.status_code == 422 and r.json()["code"] == "b5_invalid"
    assert get(qs, run, b)["status"] == "CHO_TGD"                          # chưa đổi, còn nguyên để xử lý
    assert [x[1] for x in revs(run)] == [1, 2]


# ---------- TC11 ----------

def test_tc11_vo_flag_cleared(run):
    with session_scope(run.app.state.session_factory) as db:
        db.add(VoFlag(project_id=run.pid, project_code_id=run.node["30"], active=True))
        db.add(VoFlag(project_id=run.pid, project_code_id=run.node["40"], active=True))
    cid = new_change(run, "VO", 10_000_000, (("30.01.01", 10_000_000),))
    assert approve_all(run, cid).status_code == 200
    with session_scope(run.app.state.session_factory) as db:
        flags = {f.project_code_id: f.active for f in db.scalars(select(VoFlag).where(VoFlag.project_id == run.pid))}
    assert flags[run.node["30"]] is False and flags[run.node["40"]] is True


# ---------- TC12, TC14 ----------

def test_tc12_visibility_by_scope_and_profit(run):
    cid = new_change(run, "VO", 100_000_000, (("30.01.01", 10_000_000), ("40.01", 5_000_000)))
    tp = get(run.as_("tp.vt"), run, cid)                                   # TP phòng VT: chỉ code của phòng, không có tiền hợp đồng
    assert [l["code"] for l in tp["lines"]] == ["30.01.01"] and tp["partial"] is True
    assert "preview" not in tp and "contract_delta" not in tp
    items = run.as_("tp.vt").get(run.url("/change-requests")).json()["items"]
    assert "contract_delta" not in items[0]
    full = get(run.as_("qs"), run, cid)
    assert {l["code"] for l in full["lines"]} == {"30.01.01", "40.01"} and full["contract_delta"] == 100_000_000 and "preview" in full
    assert run.as_("dt").get(run.url(f"/change-requests/{cid}")).status_code == 403     # DT không xem được


def test_tc14_compare_revs(run):
    cid = new_change(run, "VO", 100_000_000, (("30.01.01", 50_000_000), ("40.01", 7_000_000)))
    approve_all(run, cid)
    ids = {n: i for i, n, *_ in revs(run)}
    r = run.as_("qs").get(run.url(f"/rev-compare?a={ids[1]}&b={ids[2]}")).json()
    diff = {x["code"]: x["diff"] for x in r["rows"]}
    assert diff["30.01.01"] == 50_000_000 and diff["30"] == 50_000_000 and diff["40.01"] == 7_000_000
    assert r["totals"]["diff"] == 57_000_000 and r["totals"]["contract_b"] == 1_100_000_000
    tp = run.as_("tp.vt").get(run.url(f"/rev-compare?a={ids[1]}&b={ids[2]}")).json()
    assert {x["code"] for x in tp["rows"]} <= {"30", "30.01", "30.01.01", "30.01.02", "30.02"} and "totals" not in tp
    assert run.as_("qs").get(run.url(f"/rev-compare?a={ids[1]}&b=999999")).status_code == 404


# ---------- TC13 ----------

def test_tc13_audit_trail(run):
    cid = new_change(run, "VO", 10_000_000, (("30.01.01", 10_000_000),))
    qs = run.as_("qs")
    qs.patch(run.url(f"/change-requests/{cid}"), headers=qs.csrf, json={"title": "Doi tieu de"})
    approve_all(run, cid)
    with session_scope(run.app.state.session_factory) as db:
        actions = {a for a in db.scalars(select(AuditLog.action).where(AuditLog.project_id == run.pid))}
    assert {"change.create", "change.update", "change.line_create", "change.submit", "change.approve_pm", "change.approve_final", "rev.create_from_change"} <= actions


# ---------- TC15 ----------

def test_tc15_discard_draft(run):
    cid = new_change(run)
    qs = run.as_("qs")
    assert act(qs, run, cid, "discard").status_code == 200
    assert qs.get(run.url(f"/change-requests/{cid}")).status_code == 404
    cid2 = new_change(run)
    act(qs, run, cid2, "submit")
    r = act(qs, run, cid2, "discard")
    assert r.status_code == 409 and r.json()["code"] == "change_locked"


def test_closed_project_blocks_change(run):
    run.set_status("DONG")
    r = mk(run.as_("qs"), run)
    assert r.status_code == 409 and r.json()["code"] == "project_closed"
    with session_scope(run.app.state.session_factory) as db:
        assert db.scalar(select(ChangeRequest.id)) is None
