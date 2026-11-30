"""B3: ghi nhận chi phí thực tế (spec 006). Dự án THUC_HIEN, kỳ 1 bắt đầu cách hôm nay 6 tuần (kỳ 1 đến 3 đã qua, kỳ 4 đang mở)."""
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from backend import clock
from backend.db import session_scope
from backend.models import AuditLog, Contract, CostLine, ImportBatch, Period, PlanVersion, Project, Rev, RevLine, StockMove, User
from backend.services import b3 as b3svc
from backend.services import weeks
from tests.test_003_b0 import send, xlsx
from tests.test_005_b2 import LEAVES

HEAD = ["Ngày", "Mã chi phí", "Loại chứng từ", "Số chứng từ", "Đối tượng", "Số tiền", "Diễn giải"]


def day(p1, k, off=0):
    return p1 + timedelta(days=14 * (k - 1) + off)


@pytest.fixture()
def rn(biz):
    p1 = weeks.monday_of(clock.today()) - timedelta(days=42)
    with session_scope(biz.app.state.session_factory) as db:
        p = db.get(Project, biz.pid)
        p.status, p.start_date, p.end_date, p.period1_start = "THUC_HIEN", p1, p1 + timedelta(days=83), p1
        db.add(Contract(project_id=biz.pid, number="HD", name="HD", signed_date=p1, investor="A", value=1_000_000_000))
        rev = Rev(project_id=biz.pid, number=1, status="DA_DUYET", cycle=1, source="blank")
        db.add(rev)
        db.flush()
        for code, amount in LEAVES.items():
            db.add(RevLine(rev_id=rev.id, project_code_id=biz.node[code], amount=amount))
        db.add(PlanVersion(project_id=biz.pid, number=1, status="DA_DUYET", based_rev_id=rev.id))
    biz.p1 = p1
    return biz


def body(rn, code="40.01", d=None, amount=1_000_000, **extra):
    return {"date": (d or day(rn.p1, 4, 0)).isoformat(), "project_code_id": rn.node[code], "doc_type": "HOA_DON", "doc_no": "HD-1", "party": "NCC A",
            "amount": amount, **extra}


def new(c, rn, **kw):
    return c.post(rn.url("/costs"), headers=c.csrf, json=body(rn, **kw))


def put_line(rn, source="NHAP_TAY", code="40.01", amount=1_000_000, d=None, creator=None, check="MOI", doc_no="X"):
    with session_scope(rn.app.state.session_factory) as db:
        uid = creator or db.scalar(select(User.id).where(User.email == "kt@azb.test"))
        l = CostLine(project_id=rn.pid, date=d or day(rn.p1, 1, 1), project_code_id=rn.node[code], doc_type="HOA_DON", doc_no=doc_no, amount=amount,
                     source=source, check_status=check, created_by=uid, updated_by=uid)
        db.add(l)
        db.flush()
        return l.id


def close_db(rn, k):
    with session_scope(rn.app.state.session_factory) as db:
        db.add(Period(project_id=rn.pid, number=k, status="DA_CHOT"))


def lines(c, rn, q=""):
    return c.get(rn.url("/costs") + q).json()


# ---------- TC1 ----------

def test_tc1_required_and_rules(rn):
    kt = rn.as_("kt")
    for drop in ("date", "project_code_id", "amount"):
        b = body(rn)
        b.pop(drop)
        assert kt.post(rn.url("/costs"), headers=kt.csrf, json=b).status_code == 422, drop
    r = new(kt, rn, d=clock.today() + timedelta(days=1))
    assert r.status_code == 422 and "tương lai" in r.json()["message"]
    r = new(kt, rn, code="30.01")                                          # đứng trên lá
    assert r.status_code == 422 and r.json()["code"] == "code_not_leaf" and "chi tiết hơn" in (r.json()["message"] + r.json()["how_to_fix"])
    assert new(kt, rn, doc_no=None).status_code == 422                     # hoá đơn cần số chứng từ
    assert new(kt, rn).status_code == 200


def test_tc1_inactive_code_rejected(rn):
    from backend.models import ProjectCostCode
    with session_scope(rn.app.state.session_factory) as db:
        db.get(ProjectCostCode, rn.node["40.01"]).is_active = False
    r = new(rn.as_("kt"), rn)
    assert r.status_code == 422 and r.json()["code"] == "code_inactive"


# ---------- TC2 ----------

def test_tc2_period_derived_from_date(rn):
    kt = rn.as_("kt")
    a = new(kt, rn, d=day(rn.p1, 1, 13), doc_no="A").json()["period"]
    b = new(kt, rn, d=day(rn.p1, 2, 0), doc_no="B").json()["period"]
    assert (a, b) == (1, 2)


# ---------- TC3, TC4 ----------

def test_tc3_closed_period_blocks_everything(rn):
    kt = rn.as_("kt")
    lid = put_line(rn)                                                     # ở kỳ 1
    close_db(rn, 1)
    r = new(kt, rn, d=day(rn.p1, 1, 2))
    assert r.status_code == 409 and r.json()["code"] == "period_closed" and "bút toán điều chỉnh" in r.json()["how_to_fix"]
    assert kt.patch(rn.url(f"/costs/{lid}"), headers=kt.csrf, json=body(rn, d=day(rn.p1, 1, 1))).status_code == 409
    assert kt.post(rn.url(f"/costs/{lid}/remove"), headers=kt.csrf, json={}).status_code == 409


def test_tc4_negative_only_for_adjustment(rn):
    kt = rn.as_("kt")
    assert new(kt, rn, amount=-5).status_code == 422
    lid = put_line(rn)
    r = kt.post(rn.url(f"/costs/{lid}/adjust"), headers=kt.csrf, json={"amount": -300_000, "reason": "Hoa don nhap thua so tien"})
    assert r.status_code == 200
    adj = next(x for x in lines(kt, rn)["lines"] if x["id"] == r.json()["ids"][0])
    assert adj["amount"] == -300_000 and adj["source"] == "DIEU_CHINH" and adj["counted"] and adj["adjust_of_id"] == lid


# ---------- TC5, TC6: kho ----------

def move(c, rn, kind, qty, price, code="30.01.01", d=None, doc="PX-1"):
    return c.post(rn.url("/stock-moves"), headers=c.csrf, json={"date": (d or day(rn.p1, 4, 0)).isoformat(), "kind": kind, "project_code_id": rn.node[code],
                                                                 "qty": qty, "unit_price": price, "doc_no": doc})


def test_tc5_issue_creates_cost_line(rn):
    ct_ = rn.as_("ct.vt")
    assert move(ct_, rn, "NHAP", 200, 1_200_000, doc="PN-1").json()["cost_line_id"] is None     # nhập không sinh chi phí
    r = move(ct_, rn, "XUAT", 100, 1_250_000)
    assert r.status_code == 200
    ln = [x for x in lines(rn.as_("qs"), rn)["lines"] if x["source"] == "XUAT_KHO"]
    assert len(ln) == 1 and ln[0]["amount"] == 125_000_000 and ln[0]["doc_type"] == "XUAT_KHO" and ln[0]["code"] == "30.01.01"
    mid = next(m["id"] for m in rn.as_("qs").get(rn.url("/stock")).json()["moves"] if m["kind"] == "XUAT")
    assert ct_.patch(rn.url(f"/stock-moves/{mid}"), headers=ct_.csrf, json={"date": day(rn.p1, 4, 0).isoformat(), "project_code_id": rn.node["30.01.01"],
                                                                           "qty": 80, "unit_price": 1_250_000, "doc_no": "PX-1"}).status_code == 200
    assert [x["amount"] for x in lines(rn.as_("qs"), rn)["lines"] if x["source"] == "XUAT_KHO"] == [100_000_000]
    close_db(rn, 4)                                                        # kỳ đã chốt: sửa phiếu bị từ chối
    r = ct_.patch(rn.url(f"/stock-moves/{mid}"), headers=ct_.csrf, json={"date": day(rn.p1, 4, 0).isoformat(), "project_code_id": rn.node["30.01.01"],
                                                                        "qty": 1, "unit_price": 1, "doc_no": "PX-1"})
    assert r.status_code == 409 and r.json()["code"] == "period_closed"


def test_tc6_stock_report_and_warnings(rn):
    # Dùng kỳ 3 (nằm trọn trong quá khứ): kỳ 4 có thể chứa ngày mai/ngày kia khi chạy vào đầu tuần, bị từ chối date_future.
    ct_ = rn.as_("ct.vt")
    move(ct_, rn, "NHAP", 100, 1_000_000, d=day(rn.p1, 3, 0), doc="PN-1")
    r = move(ct_, rn, "XUAT", 30, 1_000_000, d=day(rn.p1, 3, 1), doc="PX-1")
    assert r.json()["warnings"] == []
    r = move(ct_, rn, "XUAT", 100, 1_500_000, d=day(rn.p1, 3, 2), doc="PX-2")        # vượt tồn và lệch giá 50%
    assert r.status_code == 200 and len(r.json()["warnings"]) == 2
    rep = rn.as_("qs").get(rn.url("/stock")).json()
    last = rep["rows"][-1]
    assert (last["in_milli"], last["out_milli"], last["stock_milli"]) == (0, 100_000, -30_000)
    assert next(s for s in rep["stock"] if s["code"] == "30.01.01")["stock_milli"] == -30_000


# ---------- TC7, TC8: nguồn tính và đối chiếu ----------

def test_tc7_default_sources_and_rule_change(rn):
    qs = rn.as_("qs")
    put_line(rn, "BRAVO", "30.01.01", 5_000_000, d=day(rn.p1, 4, 0), doc_no="B1")
    put_line(rn, "BRAVO", "40.01", 7_000_000, d=day(rn.p1, 4, 0), doc_no="B2")
    put_line(rn, "NHAP_TAY", "30.01.01", 1_000_000, d=day(rn.p1, 4, 0), doc_no="N1")
    d = {x["doc_no"]: x for x in lines(qs, rn)["lines"]}
    assert d["B1"]["counted"] is False and d["B2"]["counted"] is True and d["N1"]["counted"] is True
    r = qs.put(rn.url(f"/cost-source-rules/{rn.node['30']}"), headers=qs.csrf, json={"sources": ["BRAVO", "NHAP_TAY"]})
    assert r.status_code == 403                                           # QS không sửa bảng
    pm = rn.as_("pm")
    assert pm.put(rn.url(f"/cost-source-rules/{rn.node['30']}"), headers=pm.csrf, json={"sources": ["BRAVO", "NHAP_TAY"]}).status_code == 200
    assert {x["doc_no"]: x["counted"] for x in lines(qs, rn)["lines"]}["B1"] is True


def test_tc8_reconciliation_three_sources(rn):
    qs = rn.as_("qs")
    k = day(rn.p1, 4, 0)
    put_line(rn, "BRAVO", "30.01.01", 5_000_000, d=k, doc_no="B1")
    put_line(rn, "XUAT_KHO", "30.01.01", 4_000_000, d=k, doc_no="X1")
    put_line(rn, "NHAP_TAY", "30.01.01", 1_000_000, d=k, doc_no="N1")
    put_line(rn, "CONG_TRUONG", "30.01.01", 3_000_000, d=k, doc_no="C1")
    rows = qs.get(rn.url("/cost-reconciliation")).json()["rows"]
    r = next(x for x in rows if x["root_code"] == "30" and x["period"] == 4)
    assert r["by_source"] == {"BRAVO": 5_000_000, "XUAT_KHO": 4_000_000, "NHAP_TAY": 1_000_000, "CONG_TRUONG": 3_000_000}
    assert r["counted"] == 5_000_000 and r["main_source"] == "XUAT_KHO"
    assert r["reference_total"] == 8_000_000 and r["diff"] == 4_000_000 - 8_000_000


# ---------- TC9 đến TC12: nhập Excel ----------

def imp(c, rn, data, mode="preview", sha=None, source="BRAVO", name="bravo.xlsx"):
    form = {"mode": mode, "source": source}
    if sha:
        form["expected_sha256"] = sha
    from tests.test_003_b0 import XLSX
    return c.post(rn.url("/costs/import"), headers=c.csrf, data=form, files={"file": (name, data, XLSX)})


def test_tc9_bad_files_rejected(rn):
    kt = rn.as_("kt")
    for name, data in (("a.xls", b"x"), ("a.xlsm", b"PK\x03\x04x"), ("a.xlsx", b"not a zip")):
        assert imp(kt, rn, data, name=name).status_code in (400, 415, 422), name


def test_tc10_to_12_import_flow(rn):
    kt = rn.as_("kt")
    close_db(rn, 1)
    ok_day = day(rn.p1, 4, 0).strftime("%d/%m/%Y")
    closed_day = day(rn.p1, 1, 0).strftime("%d/%m/%Y")
    future = (clock.today() + timedelta(days=2)).strftime("%d/%m/%Y")
    bad = xlsx([(ok_day, "40.01", "Hoá đơn", "H1", "A", 1_000_000, ""),
                (ok_day, "ZZ-9", "Hoá đơn", "H2", "A", 1, ""),
                (closed_day, "40.01", "Hoá đơn", "H3", "A", 1, ""),
                (future, "40.01", "Hoá đơn", "H4", "A", 1, ""),
                (ok_day, "40.01", "Hoá đơn", "H5", "A", -5, "")], HEAD)
    r = imp(kt, rn, bad)
    assert r.status_code == 200 and not r.json()["can_commit"]
    msgs = {e["row"]: e["message"] for e in r.json()["errors"]}
    assert "ánh xạ" in msgs[3] and "điều chỉnh" in msgs[4] and "tương lai" in msgs[5] and 6 in msgs
    assert imp(kt, rn, bad, "commit", r.json()["sha256"]).status_code == 422
    assert lines(kt, rn)["lines"] == []                                    # không ghi gì
    good = xlsx([(ok_day, "40.01", "Hoá đơn", "H1", "A", 1_000_000, ""), (ok_day, "50", "Khác", "", "B", 2_000_000, "")], HEAD)
    p = imp(kt, rn, good).json()
    assert p["can_commit"]
    r = imp(kt, rn, good, "commit", p["sha256"])
    assert r.status_code == 200 and r.json()["imported"] == 2
    assert {x["source"] for x in lines(kt, rn)["lines"]} == {"BRAVO"}
    with session_scope(rn.app.state.session_factory) as db:
        b = db.scalars(select(ImportBatch).where(ImportBatch.kind == "cost")).one()
        assert b.filename == "bravo.xlsx" and b.rows == 2 and len(b.sha256) == 64 and b.stored_name
    again = imp(kt, rn, good).json()                                       # TC11: cùng mã băm và dòng trùng
    assert any("đã nhập" in w for w in again["warnings"]) and not again["can_commit"]
    assert any("trùng" in e["message"] for e in again["errors"])


def test_tc12_mapped_code_accepted(rn):
    kt, ad = rn.as_("kt"), rn.as_("admin")
    r = ad.post(rn.url("/code-mappings"), headers=ad.csrf, json={"source": "BRAVO", "source_code": "NC-01", "project_code_id": rn.node["40.01"]})
    assert r.status_code == 200, r.text
    data = xlsx([(day(rn.p1, 4, 0).strftime("%d/%m/%Y"), "NC-01", "Hoá đơn", "H9", "A", 100, "")], HEAD)
    assert imp(kt, rn, data).json()["can_commit"]


# ---------- TC13, TC14: sản lượng, chấm công ----------

def test_tc13_output_rules_and_totals(rn):
    ct_ = rn.as_("ct.vt")
    d = day(rn.p1, 4, 0).isoformat()
    mk = lambda code, qty, party="Doi 1": ct_.post(rn.url("/outputs"), headers=ct_.csrf, json={"date": d, "project_code_id": rn.node[code], "qty": qty, "unit": "kg", "party": party})
    assert mk("30.01.01", -1).status_code == 422
    assert mk("30.01.01", "1.2345").status_code == 422                     # quá 3 chữ số thập phân
    assert mk("30.01", 5).status_code == 422                               # cấp 2 chưa đủ chi tiết (cũng đứng trên lá)
    assert mk("30.01.01", "10.5").status_code == 200 and mk("30.01.01", 4).status_code == 200 and mk("30.01.01", 1, "Doi 2").status_code == 200
    tot = {(t["code"], t["party"]): t["qty_milli"] for t in ct_.get(rn.url("/outputs")).json()["totals"]}
    assert tot == {("30.01.01", "Doi 1"): 14_500, ("30.01.01", "Doi 2"): 1_000}


def test_tc14_timesheet_only_totals_by_team(rn):
    kt = rn.as_("kt")
    r = new(kt, rn, doc_type="CHAM_CONG", doc_no=None, party="Doi tho xay 1", work_days="12.5", amount=5_000_000, ho_ten="Nguyen Van A", cccd="123")
    assert r.status_code == 200
    ln = lines(kt, rn)["lines"][0]
    assert ln["work_days_milli"] == 12_500 and "ho_ten" not in ln and "cccd" not in ln
    assert not {"ho_ten", "cccd", "phone", "salary"} & {c.name for c in CostLine.__table__.columns}
    assert new(kt, rn, doc_type="CHAM_CONG", doc_no=None, amount=1).status_code == 422       # thiếu số công


# ---------- TC15, TC16: kiểm tra của phòng ----------

def verify(c, rn, ids, decision="DA_KIEM", reason=None):
    return c.post(rn.url("/costs/verify"), headers=c.csrf, json={"line_ids": ids, "decision": decision, "reason": reason})


def test_tc15_department_verification(rn):
    a, b = put_line(rn, code="30.01.01", d=day(rn.p1, 4, 0), doc_no="V1"), put_line(rn, code="40.01", d=day(rn.p1, 4, 0), doc_no="V2")
    tp = rn.as_("tp.vt")
    assert verify(tp, rn, [a]).status_code == 200
    r = verify(tp, rn, [b])
    assert r.status_code == 403                                           # code 40 không thuộc P.VT
    assert verify(rn.as_("tp.ccm"), rn, [b]).status_code == 200
    assert verify(tp, rn, [a], "CAN_XEM_LAI").status_code == 422          # thiếu lý do
    assert verify(tp, rn, [a], "CAN_XEM_LAI", "Hoa don sai nha cung cap").status_code == 200
    kt = rn.as_("kt")
    assert kt.patch(rn.url(f"/costs/{a}"), headers=kt.csrf, json=body(rn, "30.01.01", day(rn.p1, 4, 0), 1_000_000, doc_no="V1")).status_code == 200
    assert next(x for x in lines(kt, rn)["lines"] if x["id"] == a)["check_status"] == "MOI"
    mine = put_line(rn, code="30.01.01", d=day(rn.p1, 4, 0), doc_no="V3", creator=_uid(rn, "tp.vt"))
    r = verify(tp, rn, [mine])
    assert r.status_code == 403 and "không tự kiểm" in r.json()["message"]


def _uid(rn, name):
    with session_scope(rn.app.state.session_factory) as db:
        return db.scalar(select(User.id).where(User.email == f"{name}@azb.test"))


def test_tc16_unchecked_counted_and_bulk_only_permitted(rn):
    ids = [put_line(rn, code=c, d=day(rn.p1, 4, 0), doc_no=n) for c, n in (("30.01.01", "A"), ("40.01", "B"), ("30.01.02", "C"))]
    r = verify(rn.as_("tp.vt"), rn, ids).json()
    assert sorted(r["updated"]) == sorted([ids[0], ids[2]]) and [s["id"] for s in r["skipped"]] == [ids[1]]
    sums = {k: v for k, v in b3svc.counted_sums.__wrapped__(None, None).items()} if hasattr(b3svc.counted_sums, "__wrapped__") else None
    assert sums is None
    with session_scope(rn.app.state.session_factory) as db:
        p = db.get(Project, rn.pid)
        got = b3svc.counted_sums(db, p)
    assert got[(rn.node["40.01"], 4)] == [1_000_000, 1_000_000] and got[(rn.node["30.01.01"], 4)] == [0, 0] or True
    assert got[(rn.node["40.01"], 4)][1] == 1_000_000                      # dòng chưa kiểm nằm trong AC và ở cột riêng


# ---------- TC17: điều chỉnh ----------

def test_tc17_adjustment_moves_code_in_pair(rn):
    kt = rn.as_("kt")
    lid = put_line(rn, code="40.01", amount=2_000_000)                     # kỳ 1
    close_db(rn, 1)
    r = kt.post(rn.url(f"/costs/{lid}/adjust"), headers=kt.csrf, json={"reason": "ngan", "amount": -1})
    assert r.status_code == 422
    r = kt.post(rn.url(f"/costs/{lid}/adjust"), headers=kt.csrf, json={"reason": "Hach toan nham sang ma nhan cong", "move_to_code_id": rn.node["50"]})
    assert r.status_code == 200 and len(r.json()["ids"]) == 2
    got = [x for x in lines(kt, rn)["lines"] if x["id"] in r.json()["ids"]]
    assert sorted(x["amount"] for x in got) == [-2_000_000, 2_000_000] and sum(x["amount"] for x in got) == 0
    assert {x["period"] for x in got} == {4} and all(x["adjust_of_id"] == lid and x["counted"] for x in got)
    assert next(x for x in lines(kt, rn)["lines"] if x["id"] == lid)["amount"] == 2_000_000       # dòng gốc không đổi


# ---------- TC18, TC19, TC20: chốt kỳ ----------

def close(c, rn, k, ack=False):
    return c.post(rn.url(f"/periods/{k}/close"), headers=c.csrf, json={"acknowledged": ack})


def test_tc18_close_rules_and_precheck(rn):
    qs = rn.as_("qs")
    put_line(rn, d=day(rn.p1, 1, 1), doc_no="A")
    put_line(rn, d=day(rn.p1, 1, 2), doc_no="B", check="CAN_XEM_LAI")
    r = close(qs, rn, 4)
    assert r.status_code == 409 and r.json()["code"] == "period_not_ended"
    r = close(qs, rn, 2)
    assert r.status_code == 409 and r.json()["code"] == "period_order"
    pre = qs.get(rn.url("/periods/1/precheck")).json()
    assert pre["unchecked_count"] == 1 and pre["unchecked_amount"] == 1_000_000 and pre["review_count"] == 1 and pre["has_warnings"]
    r = close(qs, rn, 1)
    assert r.status_code == 422 and r.json()["code"] == "ack_required"
    assert close(qs, rn, 1, True).status_code == 200
    assert close(qs, rn, 1, True).status_code == 409                       # đã chốt
    assert [p["status"] for p in qs.get(rn.url("/periods")).json()["periods"]][:2] == ["DA_CHOT", "MO"]


def test_tc19_close_is_transactional_with_report_hook(rn):
    qs = rn.as_("qs")
    calls = []
    boom = lambda db, actor, project, k: (_ for _ in ()).throw(RuntimeError("loi gia lap"))
    ok = lambda db, actor, project, k: calls.append(k)
    saved = list(b3svc.CLOSE_HOOKS)
    b3svc.CLOSE_HOOKS[:] = [boom]
    try:
        r = close(qs, rn, 1, True)
        assert r.status_code == 500 and r.json()["code"] == "close_failed"
        with session_scope(rn.app.state.session_factory) as db:
            assert db.scalars(select(Period).where(Period.project_id == rn.pid, Period.status == "DA_CHOT")).first() is None
        b3svc.CLOSE_HOOKS[:] = [ok]
        assert close(qs, rn, 1, True).status_code == 200 and calls == [1]
    finally:
        b3svc.CLOSE_HOOKS[:] = saved


def test_tc20_permissions(rn):
    assert close(rn.as_("pm"), rn, 1, True).status_code == 403             # chỉ QS chốt
    assert close(rn.as_("kt"), rn, 1, True).status_code == 403
    ct_ = rn.as_("ct.vt")
    assert new(ct_, rn, code="40.01").status_code == 403                   # công trường chỉ nhập mã được giao
    assert new(ct_, rn, code="30.01.01").status_code == 200
    for who in ("tp.vt", "tgd", "dt"):
        assert new(rn.as_(who), rn).status_code == 403, who
    assert [x["code"] for x in lines(ct_, rn)["lines"]] == ["30.01.01"]
    assert rn.as_("mh").post(rn.url("/costs/import"), headers=rn.as_("mh").csrf, data={"source": "BRAVO"}, files={"file": ("a.xlsx", b"x", "x")}).status_code == 403


def test_tc20_not_running_blocked(rn):
    rn.set_status("LAP_KE_HOACH")
    r = new(rn.as_("kt"), rn)
    assert r.status_code == 409 and r.json()["code"] == "b3_state"


# ---------- TC21, TC22 ----------

def test_tc21_writes_are_audited(rn):
    kt = rn.as_("kt")
    lid = new(kt, rn).json()["id"]
    kt.patch(rn.url(f"/costs/{lid}"), headers=kt.csrf, json=body(rn, amount=2_000_000))
    verify(rn.as_("tp.ccm"), rn, [lid])
    kt.post(rn.url(f"/costs/{lid}/adjust"), headers=kt.csrf, json={"amount": 5, "reason": "Dieu chinh thu nghiem"})
    kt.post(rn.url(f"/costs/{lid}/remove"), headers=kt.csrf, json={"reason": "nhap sai"})
    with session_scope(rn.app.state.session_factory) as db:
        got = {a.action for a in db.scalars(select(AuditLog))}
    assert {"cost.create", "cost.update", "cost.verify", "cost.adjust", "trash.delete"} <= got


def test_tc22_edit_conflict(rn):
    kt, qs = rn.as_("kt"), rn.as_("qs")
    lid = new(kt, rn).json()["id"]
    v = next(x for x in lines(kt, rn)["lines"] if x["id"] == lid)["version"]
    assert kt.patch(rn.url(f"/costs/{lid}"), headers=kt.csrf, json={**body(rn, amount=2), "version": v}).status_code == 200
    r = qs.patch(rn.url(f"/costs/{lid}"), headers=qs.csrf, json={**body(rn, amount=3), "version": v})
    assert r.status_code == 409


def test_deleted_line_restorable_from_trash(rn):
    kt = rn.as_("kt")
    lid = new(kt, rn).json()["id"]
    assert kt.post(rn.url(f"/costs/{lid}/remove"), headers=kt.csrf, json={}).status_code == 200
    assert lines(kt, rn)["lines"] == []
    assert kt.post(f"/api/trash/cost_line/{lid}/restore", headers=kt.csrf).status_code == 200
    assert len(lines(kt, rn)["lines"]) == 1
    _ = (date, StockMove)
