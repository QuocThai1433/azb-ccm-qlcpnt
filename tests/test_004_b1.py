"""B1 (spec 004): Rev, lấy ý kiến phòng, duyệt PM/SM và Tổng GĐ, baseline."""
import io
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, BidEstimate, Contract, Project
from tests.test_003_b0 import XLSX, send, xlsx

CONTRACT_VALUE = 10_000_000_000


@pytest.fixture()
def rv(biz):
    """Dự án ở bước Lập ngân sách, hợp đồng 10 tỷ, dự toán dự thầu 9,2 tỷ (30: 4,6 tỷ; 40: 4,6 tỷ)."""
    with session_scope(biz.app.state.session_factory) as db:
        p = db.get(Project, biz.pid)
        p.status = "LAP_NGAN_SACH"
        db.add(Contract(project_id=biz.pid, number="HD-1", name="HD", signed_date=date(2026, 11, 1), investor="A", value=CONTRACT_VALUE))
        db.add(BidEstimate(project_id=biz.pid, project_code_id=biz.node["30.01.01"], amount=4_600_000_000))
        db.add(BidEstimate(project_id=biz.pid, project_code_id=biz.node["40.01"], amount=4_600_000_000))
    return biz


def new_rev(c, biz, source="blank"):
    r = c.post(biz.url("/revs"), headers=c.csrf, json={"source": source})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def put(c, biz, rid, code, amount, **extra):
    return c.put(biz.url(f"/revs/{rid}/lines"), headers=c.csrf, json={"project_code_id": biz.node[code], "amount": amount, **extra})


def rev(c, biz, rid):
    return c.get(biz.url(f"/revs/{rid}")).json()["rev"]


def node(data, code):
    return next(n for n in data["nodes"] if n["code"] == code)


def act(c, biz, rid, what, **body):
    return c.post(biz.url(f"/revs/{rid}/{what}"), headers=c.csrf, json=body)


def to_confirm_stage(biz, vt_amount=4_000_000_000, ccm_amount=5_200_000_000):
    qs = biz.as_("qs")
    rid = new_rev(qs, biz)
    assert put(qs, biz, rid, "30.01.01", vt_amount).status_code == 200
    assert put(qs, biz, rid, "40.01", ccm_amount).status_code == 200
    assert act(qs, biz, rid, "submit").status_code == 200
    return rid


def confirm_all(biz, rid):
    dept = {d["code"]: d["id"] for d in rev(biz.as_("qs"), biz, rid)["departments"]}
    for who, code in (("tp.vt", "VT"), ("tp.ccm", "CCM")):
        c = biz.as_(who)
        assert act(c, biz, rid, "confirm", department_id=dept[code], decision="DONG_Y").status_code == 200
    return dept


# ---------- TC1 ----------

def test_tc1_from_bid_copies_by_code_and_later_bid_change_does_not_alter(rv, app):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv, "bid")
    d = rev(qs, rv, rid)
    assert node(d, "30.01.01")["amount"] == 4_600_000_000 and node(d, "40.01")["amount"] == 4_600_000_000
    assert node(d, "30")["amount"] == 4_600_000_000                         # nút cha = tổng lá con
    assert d["total"] == 9_200_000_000 and "warnings" not in d
    with session_scope(app.state.session_factory) as db:                     # đổi dự toán sau khi tạo Rev
        b = db.scalars(select(BidEstimate)).first()
        b.amount = 1
    d = rev(qs, rv, rid)
    assert d["total"] == 9_200_000_000                                        # Rev nháp không đổi số
    assert d["warnings"] == ["Dự toán dự thầu đã đổi sau khi tạo Rev"]
    assert node(d, "40.01")["bid"] in (4_600_000_000, 1) and "diff" in node(d, "40.01")   # cột dự toán và chênh lệch


def test_new_rev_adds_zero_leaf_under_each_level1(rv):
    qs = rv.as_("qs")
    d = rev(qs, rv, new_rev(qs, rv, "blank"))
    lvl1 = [n for n in d["nodes"] if n["level"] == 1]
    assert {n["code"] for n in lvl1} == {"10", "20", "30", "40", "50", "60", "70"}
    assert d["total"] == 0


# ---------- TC2, TC3 ----------

def test_tc2_leaf_rule_and_rollup(rv):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    assert put(qs, rv, rid, "30.01.01", 100).status_code == 200              # nhập ở lá con thì dòng 0 của cha 30 tự bỏ
    r = put(qs, rv, rid, "30", 50)                                           # cha khi con đã có dòng
    assert r.status_code == 409 and r.json()["code"] == "rev_leaf_conflict"
    assert put(qs, rv, rid, "30.01.02", 7).status_code == 200
    assert put(qs, rv, rid, "30.02", 3).status_code == 200
    d = rev(qs, rv, rid)
    assert node(d, "30.01")["amount"] == 107 and node(d, "30")["amount"] == 110 and d["total"] == 110
    r = put(qs, rv, rid, "30.01", 5)                                         # cha khi con có số
    assert r.status_code == 409
    # Ba lá chia không đều vẫn cộng khớp tuyệt đối.
    assert put(qs, rv, rid, "40.01", 33_333_333).status_code == 200
    assert put(qs, rv, rid, "50", 33_333_333).status_code == 200
    assert put(qs, rv, rid, "60", 33_333_334).status_code == 200
    assert rev(qs, rv, rid)["total"] == 110 + 100_000_000


def test_tc3_negative_and_inactive_rejected(rv, app):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    assert put(qs, rv, rid, "50", -1).status_code == 422
    assert put(qs, rv, rid, "50", 1.5).status_code == 422
    from backend.models import ProjectCostCode
    with session_scope(app.state.session_factory) as db:
        db.get(ProjectCostCode, rv.node["60"]).is_active = False
    r = put(qs, rv, rid, "60", 100)
    assert r.status_code == 422 and "ngừng dùng" in r.json()["message"]


# ---------- TC4 ----------

def test_tc4_one_open_rev_only(rv):
    qs = rv.as_("qs")
    new_rev(qs, rv)
    r = qs.post(rv.url("/revs"), headers=qs.csrf, json={"source": "blank"})
    assert r.status_code == 409 and r.json()["code"] == "rev_open_exists"


def test_rev_only_when_project_is_in_budget_step(biz):
    qs = biz.as_("qs")
    r = qs.post(biz.url("/revs"), headers=qs.csrf, json={"source": "blank"})       # dự án còn ở BAN_GIAO
    assert r.status_code == 409 and r.json()["code"] == "b1_state"


def test_list_explains_why_rev_cannot_be_created(biz):
    """Chưa lập được Rev thì danh sách nói rõ lý do (để trang không im lặng, không thấy chỗ tải Excel)."""
    r = biz.as_("qs").get(biz.url("/revs")).json()                    # còn ở BAN_GIAO
    assert r["can_create"] is False and "Bàn giao" in r["create_hint"]


def test_list_has_no_hint_when_rev_can_be_created(rv):
    ok = rv.as_("qs").get(rv.url("/revs")).json()                     # đang Lập ngân sách, chưa có Rev
    assert ok["can_create"] is True and ok["create_hint"] is None


# ---------- TC5 ----------

def test_tc5_profit_numbers_and_negative_needs_reason(rv):
    qs, pm = rv.as_("qs"), rv.as_("pm")
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    p = rev(qs, rv, rid)["profit"]
    assert (p["profit"], p["profit_pct"], p["negative"]) == (800_000_000, "8,00", False)
    # Rev 10,3 tỷ: lãi −300 triệu, −3,00 %.
    rid2 = None
    d = rev(qs, rv, rid)
    assert d["status"] == "LAY_Y_KIEN"
    confirm_all(rv, rid)
    qs2 = rv.as_("qs")
    _ = qs2
    r = act(pm, rv, rid, "reject", reason="De sua lai cho am")
    assert r.status_code == 200
    assert put(qs, rv, rid, "40.01", 5_700_000_000).status_code == 200
    p = rev(qs, rv, rid)["profit"]
    assert (p["profit"], p["profit_pct"], p["negative"]) == (-300_000_000, "-3,00", True)
    act(qs, rv, rid, "submit")
    confirm_all(rv, rid)
    r = act(pm, rv, rid, "approve-pm")                                        # lãi âm: bắt buộc lý do
    assert r.status_code == 422 and "loss_reason" in r.json()["fields"]
    assert act(pm, rv, rid, "approve-pm", loss_reason="Chap nhan lo de giu khach hang").status_code == 200
    tgd = rv.as_("tgd")
    assert act(tgd, rv, rid, "approve-final").status_code == 422
    assert act(tgd, rv, rid, "approve-final", loss_reason="Dong y theo de xuat cua PM").status_code == 200
    assert rid2 is None


# ---------- TC6 ----------

def test_tc6_zero_total_blocked_and_locked_after_submit(rv):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    r = act(qs, rv, rid, "submit")
    assert r.status_code == 422 and r.json()["code"] == "rev_zero"
    put(qs, rv, rid, "30.01.01", 100)
    assert act(qs, rv, rid, "submit").status_code == 200
    r = put(qs, rv, rid, "40.01", 5)
    assert r.status_code == 409 and r.json()["code"] == "rev_locked"
    assert qs.post(rv.url(f"/revs/{rid}/lines/1/remove"), headers=qs.csrf).status_code == 409


# ---------- TC7, TC8 ----------

def test_tc7_each_department_with_money_must_confirm(rv):
    rid = to_confirm_stage(rv)                                                # tiền ở code của VT (30.x) và CCM (40.x)
    d = rev(rv.as_("qs"), rv, rid)
    assert {x["code"] for x in d["departments"]} == {"VT", "CCM"}             # HSSE (code 10 là 0 đồng) không bắt buộc
    dept = {x["code"]: x["id"] for x in d["departments"]}
    vt = rv.as_("tp.vt")
    assert act(vt, rv, rid, "confirm", department_id=dept["VT"], decision="DONG_Y").status_code == 200
    assert rev(rv.as_("qs"), rv, rid)["status"] == "LAY_Y_KIEN"               # còn thiếu P.CCM
    pm = rv.as_("pm")
    assert act(pm, rv, rid, "approve-pm").status_code == 409                  # PM/SM không duyệt khi còn phòng chưa xác nhận
    ccm = rv.as_("tp.ccm")
    assert act(ccm, rv, rid, "confirm", department_id=dept["CCM"], decision="DONG_Y").status_code == 200
    assert rev(rv.as_("qs"), rv, rid)["status"] == "CHO_PM"


def test_tc8_tp_confirms_only_own_department_and_sees_only_own_codes(rv):
    rid = to_confirm_stage(rv)
    dept = {x["code"]: x["id"] for x in rev(rv.as_("qs"), rv, rid)["departments"]}
    vt = rv.as_("tp.vt")
    assert act(vt, rv, rid, "confirm", department_id=dept["CCM"], decision="DONG_Y").status_code == 403
    hsse = rv.as_("tp.hsse")
    assert act(hsse, rv, rid, "confirm", department_id=dept["VT"], decision="DONG_Y").status_code == 403
    d = rev(vt, rv, rid)
    codes = {n["code"] for n in d["nodes"]}
    assert "30.01.01" in codes and "40.01" not in codes and "10" not in codes
    assert "total" not in d and "profit" not in d                              # không thấy tổng hay lãi
    assert [x["code"] for x in d["departments"]] == ["VT"]
    assert rv.as_("nv.ccm").post(rv.url(f"/revs/{rid}/confirm"), headers=rv.as_("nv.ccm").csrf,
                                 json={"department_id": dept["CCM"], "decision": "DONG_Y"}).status_code == 403   # NV không xác nhận


# ---------- TC9, TC10, TC11, TC12 ----------

def test_tc9_department_requests_change_resets_everything(rv):
    rid = to_confirm_stage(rv)
    dept = {x["code"]: x["id"] for x in rev(rv.as_("qs"), rv, rid)["departments"]}
    vt, ccm = rv.as_("tp.vt"), rv.as_("tp.ccm")
    act(vt, rv, rid, "confirm", department_id=dept["VT"], decision="DONG_Y")
    r = act(ccm, rv, rid, "confirm", department_id=dept["CCM"], decision="YEU_CAU_SUA", comment="")
    assert r.status_code == 422                                                # ý kiến bắt buộc
    r = act(ccm, rv, rid, "confirm", department_id=dept["CCM"], decision="YEU_CAU_SUA", comment="Giam bot chi phi nhan cong")
    assert r.status_code == 200 and r.json()["status"] == "NHAP"
    d = rev(rv.as_("qs"), rv, rid)
    assert d["cycle"] == 2 and d["status"] == "NHAP"
    assert all(h["previous"] for h in d["history"] if h["department"] in ("VT", "CCM"))      # xác nhận cũ ở bản trước
    assert any(h["decision"] == "YEU_CAU_SUA" and "Giam bot" in h["comment"] for h in d["history"])
    act(rv.as_("qs"), rv, rid, "submit")
    d = rev(rv.as_("qs"), rv, rid)
    assert [x["confirmed"] for x in d["departments"]] == [False, False]        # phải xác nhận lại từ đầu


def test_tc10_tgd_reject_needs_reason_and_pm_must_redo(rv):
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    confirm_all(rv, rid)
    pm, tgd, qs = rv.as_("pm"), rv.as_("tgd"), rv.as_("qs")
    assert act(pm, rv, rid, "approve-pm").status_code == 200
    for bad in (None, "", "ngan"):
        r = act(tgd, rv, rid, "reject", reason=bad)
        assert r.status_code == 422 and "reason" in r.json()["fields"]
    assert act(tgd, rv, rid, "reject", reason="Can xem lai chi phi may").status_code == 200
    d = rev(qs, rv, rid)
    assert d["status"] == "NHAP" and d["cycle"] == 2
    assert any(h["step"] == "PM" and h["previous"] for h in d["history"])      # PM đã duyệt nhưng ở bản trước, phải duyệt lại
    act(qs, rv, rid, "submit")
    confirm_all(rv, rid)
    assert act(pm, rv, rid, "approve-pm").status_code == 200


def test_tc11_strict_order(rv):
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    tgd, pm = rv.as_("tgd"), rv.as_("pm")
    assert act(tgd, rv, rid, "approve-final").status_code == 409              # chưa qua PM/SM
    assert act(pm, rv, rid, "approve-pm").status_code == 409                  # còn phòng chưa xác nhận
    confirm_all(rv, rid)
    assert act(tgd, rv, rid, "approve-final").status_code == 409              # PM/SM chưa duyệt
    assert act(rv.as_("qs"), rv, rid, "approve-pm").status_code == 403
    assert act(pm, rv, rid, "approve-final").status_code == 403               # PM/SM không duyệt thay Tổng GĐ


def test_tc12_final_approval_locks_everything(rv, app):
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    confirm_all(rv, rid)
    pm, tgd, qs, admin = rv.as_("pm"), rv.as_("tgd"), rv.as_("qs"), rv.as_("admin")
    act(pm, rv, rid, "approve-pm")
    assert act(tgd, rv, rid, "approve-final").status_code == 200
    assert rv.project().status == "LAP_KE_HOACH"
    d = rev(qs, rv, rid)
    assert d["status"] == "DA_DUYET" and d["approved_at"]
    assert put(qs, rv, rid, "50", 5).status_code == 409
    assert put(admin, rv, rid, "50", 5).status_code in (403, 409)             # kể cả QT
    assert act(qs, rv, rid, "submit").status_code == 409
    assert act(tgd, rv, rid, "reject", reason="Muon sua lai du an").status_code == 409
    with session_scope(app.state.session_factory) as db:
        e = db.scalars(select(AuditLog).where(AuditLog.action == "rev.approve_final")).one()
        assert e.email_snapshot == "tgd@azb.test" and e.at
    r = qs.post(rv.url("/revs"), headers=qs.csrf, json={"source": "blank"})
    assert r.status_code == 409                                               # không lập Rev mới (B5 đợt sau)


# ---------- TC13 ----------

def test_tc13_visibility_of_profit_total_contract(rv):
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    for who, sees in (("qs", True), ("pm", True), ("tgd", True), ("tp.ccm", True), ("cht", False), ("tp.vt", False)):
        d = rev(rv.as_(who), rv, rid)
        assert ("total" in d) is sees and ("profit" in d) is sees, who
    assert rv.as_("dt").get(rv.url(f"/revs/{rid}")).status_code == 403          # DT không thấy Rev (spec 003 TC15)
    assert rv.as_("dt").get(rv.url("/revs")).status_code == 403
    assert rv.as_("kt").get(rv.url("/revs")).status_code == 403


# ---------- TC14 ----------

def test_tc14_export_contains_only_viewable_and_footer(rv):
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    def sheet(who):
        r = rv.as_(who).get(rv.url(f"/revs/{rid}/export"))
        assert r.status_code == 200
        return [[c for c in row] for row in load_workbook(io.BytesIO(r.content)).active.iter_rows(values_only=True)]
    qs_rows = sheet("qs")
    assert any(r[0] == "30.01.01" for r in qs_rows) and any(r[1] == "Tổng Rev" for r in qs_rows)
    assert str(qs_rows[-1][0]).startswith("Xuất bởi qs, lúc ")
    vt_rows = sheet("tp.vt")
    assert any(r[0] == "30.01.01" for r in vt_rows) and not any(r[0] == "40.01" for r in vt_rows)
    assert not any(r[1] == "Tổng Rev" for r in vt_rows)


# ---------- TC15 ----------

def test_tc15_concurrent_line_edit_conflict(rv):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    first = put(qs, rv, rid, "50", 10).json()
    assert put(qs, rv, rid, "50", 20, version=first["version"]).status_code == 200
    r = put(qs, rv, rid, "50", 30, version=first["version"])
    assert r.status_code == 409 and r.json()["code"] == "conflict"


# ---------- nhập Excel, nhật ký, việc chờ ----------

def test_rev_excel_import(rv):
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    head = ["Mã chi phí", "Số tiền", "Ghi chú"]
    url = rv.url(f"/revs/{rid}/import")
    bad = xlsx([("ZZ", 5, None), ("30.01.01", -5, None), ("30", 1, None), ("30.01", 2, None)], head)
    out = send(qs, url, bad, name="r.xlsx").json()
    assert out["can_commit"] is False and {e["row"] for e in out["errors"]} >= {2, 3}
    good = xlsx([("30.01.01", 100, "a"), ("30.01.02", 50, None), ("50", 7, None)], head)
    out = send(qs, url, good, name="r.xlsx").json()
    assert out["errors"] == []
    assert send(qs, url, good, "commit", out["sha256"], "r.xlsx").status_code == 200
    d = rev(qs, rv, rid)
    assert d["total"] == 157 and node(d, "30")["amount"] == 150


def test_every_b1_write_is_audited(rv, app):
    qs, pm, tgd = rv.as_("qs"), rv.as_("pm"), rv.as_("tgd")
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    dept = {x["code"]: x["id"] for x in rev(qs, rv, rid)["departments"]}
    act(rv.as_("tp.vt"), rv, rid, "confirm", department_id=dept["VT"], decision="YEU_CAU_SUA", comment="Sua lai cho dung")
    lid = put(qs, rv, rid, "50", 9).json()["id"]
    qs.post(rv.url(f"/revs/{rid}/lines/{lid}/remove"), headers=qs.csrf)
    send(qs, rv.url(f"/revs/{rid}/import"), xlsx([("60", 3, None)], ["Mã chi phí", "Số tiền", "Ghi chú"]), name="a.xlsx")
    data = xlsx([("60", 3, None)], ["Mã chi phí", "Số tiền", "Ghi chú"])
    sha = send(qs, rv.url(f"/revs/{rid}/import"), data, name="a.xlsx").json()["sha256"]
    send(qs, rv.url(f"/revs/{rid}/import"), data, "commit", sha, "a.xlsx")
    act(qs, rv, rid, "submit")
    confirm_all(rv, rid)
    act(pm, rv, rid, "reject", reason="Sua lai lan nua di")
    act(qs, rv, rid, "submit")
    confirm_all(rv, rid)
    act(pm, rv, rid, "approve-pm")
    act(tgd, rv, rid, "approve-final")
    with session_scope(app.state.session_factory) as db:
        got = {a.action for a in db.scalars(select(AuditLog))}
    want = {"rev.create", "rev.line_create", "rev.line_remove", "rev.submit", "rev.dept_confirm", "rev.dept_reject", "rev.reject",
            "rev.approve_pm", "rev.approve_final", "rev.import_lines", "import.rev"}
    assert want <= got, want - got


def test_inbox_items_for_b1(rv, inbox_providers):
    from backend.services import b1_extra
    inbox_providers.register_provider("b1", b1_extra._items_provider)
    rid = to_confirm_stage(rv, 4_600_000_000, 4_600_000_000)
    vt = rv.as_("tp.vt").get("/api/inbox").json()
    assert any(i["kind"] == "rev_confirm" for i in (vt["items"] if "items" in vt else vt))
    confirm_all(rv, rid)
    pm = rv.as_("pm").get("/api/inbox").json()
    assert any(i["kind"] == "rev_approve_pm" for i in (pm["items"] if "items" in pm else pm))


def test_tree_nodes_in_parent_child_order(rv):
    """Màn B1 hiện cha rồi tới các con (không xếp phẳng theo sort_order của từng cấp)."""
    from backend.services.budget_common import load_tree
    with session_scope(rv.app.state.session_factory) as db:
        codes = [n.code for n in load_tree(db, rv.pid).by_id.values()]
    assert codes.index("30.01") < codes.index("30.01.01") < codes.index("30.01.02") < codes.index("30.02") < codes.index("40")


def test_rev_from_change_request_lists_no_pending_departments(rv):
    """Rev sinh từ B5 không có bước phòng xác nhận nên B1 không hiện phòng "chờ xác nhận"."""
    qs = rv.as_("qs")
    rid = new_rev(qs, rv)
    assert put(qs, rv, rid, "30.01.01", 1_000_000_000).status_code == 200
    assert rev(qs, rv, rid)["departments"]
    with session_scope(rv.app.state.session_factory) as db:
        from backend.models import Rev
        db.get(Rev, rid).change_id = 1
    assert rev(qs, rv, rid)["departments"] == []
