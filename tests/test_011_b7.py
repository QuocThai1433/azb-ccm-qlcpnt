"""B7 (spec 011): hồ sơ quyết toán, điều kiện đóng, duyệt 2 cấp, đóng dự án."""
import io
from datetime import date

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, CostLine, Ncr, Period, PlanVersion, Rev
from tests.test_005_b2 import pl  # noqa: F401  (fixture dùng chung: Rev01 đã duyệt, hợp đồng 1 tỷ, kỳ 1 từ 30/11/2026)
from tests.test_010_b5 import act as change_act, approve_all as approve_change, new_change

LESSONS = "Can chot nghiem thu som hon de tranh don viec cuoi du an"       # ≥ 20 ký tự


@pytest.fixture()
def cl(pl):
    """Dự án Thực hiện, kỳ 1 đã chốt, chi phí thực tế 200.000.000 (80M mã 40.01 + 120M mã 30.01.01), ngân sách Rev01 270.000.000."""
    pl.set_status("THUC_HIEN")
    with session_scope(pl.app.state.session_factory) as db:
        db.add(Period(project_id=pl.pid, number=1, status="DA_CHOT"))
        for code, d, amount in (("40.01", date(2026, 12, 1), 80_000_000), ("30.01.01", date(2026, 12, 2), 120_000_000)):
            db.add(CostLine(project_id=pl.pid, date=d, project_code_id=pl.node[code], doc_type="KHAC", amount=amount, source="NHAP_TAY"))
    return pl


def S(c, biz, what="", method="get", **body):
    path = biz.url("/settlement" + (f"/{what}" if what else ""))
    if method == "get":
        return c.get(path)
    return getattr(c, method)(path, headers=c.csrf, json=body)


def fill(biz, value=950_000_000, lessons=LESSONS):
    r = S(biz.as_("qs"), biz, method="post", settle_value=value, lessons=lessons)
    assert r.status_code == 200, r.text
    return r


def view(c, biz):
    r = S(c, biz)
    assert r.status_code == 200, r.text
    return r.json()["settlement"]


def to_final(biz, loss=None):
    qs, pm, tgd = biz.as_("qs"), biz.as_("pm"), biz.as_("tgd")
    assert S(qs, biz, "submit", "post").status_code == 200
    assert S(pm, biz, "approve-pm", "post", loss_reason=loss).status_code == 200
    return S(tgd, biz, "approve-final", "post", loss_reason=loss)


# ---------- TC1 ----------

def test_tc1_create_rules(pl):
    r = S(pl.as_("qs"), pl, method="post")                                 # dự án còn LAP_KE_HOACH
    assert r.status_code == 409 and r.json()["code"] == "b7_state"
    pl.set_status("THUC_HIEN")
    assert S(pl.as_("pm"), pl, method="post").status_code == 403
    assert S(pl.as_("dt"), pl, method="post").status_code == 403
    assert S(pl.as_("kt"), pl, method="post", settle_value=100).status_code == 200      # kế toán được lập
    r = S(pl.as_("qs"), pl, method="post")
    assert r.status_code == 409 and r.json()["code"] == "settlement_exists"


# ---------- TC2 ----------

def test_tc2_blockers_listed(cl):
    fill(cl)
    qs = cl.as_("qs")
    change_id = new_change(cl)                                             # phiếu B5 chưa duyệt
    with session_scope(cl.app.state.session_factory) as db:
        rev = db.scalar(select(Rev.id).where(Rev.project_id == cl.pid))
        db.add(PlanVersion(project_id=cl.pid, number=1, status="NHAP", based_rev_id=rev))
        db.add(Ncr(project_id=cl.pid, seq=1, number="NCR-B-01-001", project_code_id=cl.node["30"], period_number=1, bac=1, ac=2, fc=3, ov_text="1%",
                   due_date=date(2026, 12, 20), status="MO"))
        db.add(CostLine(project_id=cl.pid, date=date(2026, 12, 20), project_code_id=cl.node["50"], doc_type="KHAC", amount=5, source="NHAP_TAY"))   # kỳ 2 chưa chốt
    r = S(qs, cl, "submit", "post")
    assert r.status_code == 409 and r.json()["code"] == "b7_blocked"
    keys = {b["key"] for b in r.json()["blockers"]}
    assert keys == {"change", "plan", "ncr", "period"}
    assert "PĐ-01" in r.json()["message"] and "NCR-B-01-001" in r.json()["message"] and "kỳ 2" in r.json()["message"]
    assert {b["key"] for b in view(qs, cl)["blockers"]} == keys             # giao diện thấy cùng danh sách
    assert change_id


# ---------- TC3 ----------

def test_tc3_input_rules(cl):
    qs = cl.as_("qs")
    assert S(qs, cl, method="post", settle_value=-1).status_code == 422
    assert S(qs, cl, method="post", lessons="ngan").status_code == 422
    S(qs, cl, method="post")
    assert S(qs, cl, method="patch", settle_value="abc").status_code == 422
    r = S(qs, cl, "submit", "post")                                         # giá trị 0, chưa có bài học
    assert r.status_code == 409 and {b["key"] for b in r.json()["blockers"]} == {"value", "lessons"}
    assert S(qs, cl, method="patch", settle_value=950_000_000, lessons=LESSONS, settle_date="2026-12-31").status_code == 200
    assert view(qs, cl)["settle_date"] == "2026-12-31"


# ---------- TC4 ----------

def test_tc4_numbers_and_snapshot(cl):
    fill(cl)
    assert S(cl.as_("qs"), cl, "submit", "post").status_code == 200
    n = view(cl.as_("pm"), cl)["numbers"]
    assert (n["contract"], n["budget"], n["actual"]) == (1_000_000_000, 270_000_000, 200_000_000)
    assert n["plan"] == 730_000_000 and n["plan_pct"] == "73,00"
    assert n["real"] == 750_000_000 and n["real_pct"] == "78,95" and n["diff"] == 20_000_000 and n["negative"] is False
    with session_scope(cl.app.state.session_factory) as db:                 # dữ liệu đổi sau khi gửi: số đã chụp không đổi
        db.add(CostLine(project_id=cl.pid, date=date(2026, 12, 3), project_code_id=cl.node["50"], doc_type="KHAC", amount=30_000_000, source="NHAP_TAY"))
    again = view(cl.as_("pm"), cl)["numbers"]
    assert again["actual"] == 200_000_000
    rows = {r["code"]: (r["budget"], r["actual"]) for r in view(cl.as_("pm"), cl)["rows"]}
    assert rows["40"] == (90_000_000, 80_000_000) and rows["30"] == (150_000_000, 120_000_000)


def test_tc4_contract_includes_vo(cl):
    cid = new_change(cl, "VO", 100_000_000, (("50", 10_000_000),))
    assert approve_change(cl, cid).status_code == 200                       # Rev02: hợp đồng 1,1 tỷ, ngân sách 280M
    fill(cl)
    S(cl.as_("qs"), cl, "submit", "post")
    n = view(cl.as_("pm"), cl)["numbers"]
    assert n["contract"] == 1_100_000_000 and n["budget"] == 280_000_000 and n["plan"] == 820_000_000


# ---------- TC5, TC6 ----------

def test_tc5_order_and_reject(cl):
    fill(cl)
    qs, pm, tgd = cl.as_("qs"), cl.as_("pm"), cl.as_("tgd")
    S(qs, cl, "submit", "post")
    r = S(tgd, cl, "approve-final", "post")
    assert r.status_code == 409 and r.json()["code"] == "settlement_state"
    assert S(qs, cl, "approve-pm", "post").status_code == 403
    assert S(pm, cl, "approve-pm", "post").status_code == 200
    assert S(tgd, cl, "reject", "post", reason="ngan").status_code == 422
    assert S(tgd, cl, "reject", "post", reason="Thieu bien ban quyet toan").status_code == 200
    v = view(qs, cl)
    assert v["status"] == "NHAP" and v["cycle"] == 2 and all(h["previous"] for h in v["history"])
    assert S(qs, cl, method="patch", settle_value=960_000_000).status_code == 200


def test_tc6_negative_actual_profit_needs_reason(cl):
    fill(cl, value=150_000_000)                                             # thực tế 200M nên lỗ 50M
    S(cl.as_("qs"), cl, "submit", "post")
    r = S(cl.as_("pm"), cl, "approve-pm", "post")
    assert r.status_code == 422 and r.json()["code"] == "reason_required"
    assert S(cl.as_("pm"), cl, "approve-pm", "post", loss_reason="Chu dau tu giam gia tri quyet toan").status_code == 200
    assert S(cl.as_("tgd"), cl, "approve-final", "post").status_code == 422
    assert S(cl.as_("tgd"), cl, "approve-final", "post", loss_reason="Dong y quyet toan lo").status_code == 200


# ---------- TC7, TC8 ----------

def test_tc7_close_project_and_lock(cl):
    fill(cl)
    r = to_final(cl)
    assert r.status_code == 200 and r.json()["project_status"] == "DONG"
    assert cl.project().status == "DONG"
    v = view(cl.as_("qs"), cl)
    assert v["status"] == "DA_DUYET" and v["closed"] is True
    for who in ("qs", "admin"):
        r = S(cl.as_(who), cl, method="patch", settle_value=1)
        assert r.status_code == 409 and r.json()["code"] == "settlement_locked"
    with session_scope(cl.app.state.session_factory) as db:
        actions = {a for a in db.scalars(select(AuditLog.action).where(AuditLog.project_id == cl.pid))}
    assert {"settlement.create", "settlement.submit", "settlement.approve_pm", "settlement.approve_final", "project.transition"} <= actions


def test_tc8_everything_blocked_after_close(cl):
    fill(cl)
    to_final(cl)
    qs = cl.as_("qs")
    r = qs.post(cl.url("/costs"), headers=qs.csrf, json={"date": "2026-12-05", "project_code_id": cl.node["50"], "doc_type": "KHAC", "amount": 1000})
    assert r.status_code == 409 and r.json()["code"] == "b3_state"
    assert qs.post(cl.url("/periods/2/close"), headers=qs.csrf, json={"acknowledged": True}).status_code == 409
    r = qs.post(cl.url("/change-requests"), headers=qs.csrf, json={"kind": "VUOT", "title": "x", "reason": "Ly do du dai hon hai muoi ky tu", "contract_delta": 0})
    assert r.status_code == 409 and r.json()["code"] == "project_closed"
    assert qs.post(cl.url("/plan/next"), headers=qs.csrf, json={"reason": "Ly do du dai hon hai muoi ky tu"}).status_code == 409
    assert S(qs, cl, "submit", "post").status_code == 409


# ---------- TC9 ----------

def test_tc9_visibility(cl):
    fill(cl)
    S(cl.as_("qs"), cl, "submit", "post")
    kt = view(cl.as_("kt"), cl)                                             # kế toán thấy giá trị mình nhập, không thấy lãi
    assert kt["settle_value"] == 950_000_000 and "numbers" not in kt and "rows" not in kt
    tp = view(cl.as_("tp.vt"), cl)                                          # TP phòng VT: chỉ code của phòng, không tiền hợp đồng
    assert "numbers" not in tp and "settle_value" not in tp and [r["code"] for r in tp["rows"]] == ["30"]
    assert S(cl.as_("dt"), cl).status_code == 403
    assert "numbers" in view(cl.as_("tgd"), cl) and "numbers" in view(cl.as_("tp.ccm"), cl)


# ---------- TC10 ----------

def test_tc10_recheck_at_final(cl):
    fill(cl)
    qs, pm, tgd = cl.as_("qs"), cl.as_("pm"), cl.as_("tgd")
    S(qs, cl, "submit", "post")
    S(pm, cl, "approve-pm", "post")
    with session_scope(cl.app.state.session_factory) as db:                 # giữa chừng phát sinh NCR mới
        db.add(Ncr(project_id=cl.pid, seq=1, number="NCR-B-01-001", project_code_id=cl.node["30"], period_number=1, bac=1, ac=2, fc=3, ov_text="1%",
                   due_date=date(2026, 12, 20), status="MO"))
    r = S(tgd, cl, "approve-final", "post")
    assert r.status_code == 409 and r.json()["code"] == "b7_blocked"
    assert cl.project().status == "THUC_HIEN"
    assert change_act                                                      # nhập khẩu dùng chung, tránh cảnh báo


# ---------- TC11 ----------

def test_tc11_export(cl):
    fill(cl)
    S(cl.as_("qs"), cl, "submit", "post")

    def cells(who):
        r = cl.as_(who).get(cl.url("/settlement/export"))
        assert r.status_code == 200
        ws = load_workbook(io.BytesIO(r.content)).active
        return [str(c.value) for row in ws.iter_rows() for c in row if c.value is not None]

    full = cells("qs")
    assert any("Xuất bởi" in c for c in full) and "Lãi thực tế (VND)" in full and "750000000" in full
    tp = cells("tp.vt")
    assert any("Xuất bởi" in c for c in tp) and not any("Lãi" in c or "750000000" in c or "1000000000" in c for c in tp)
    assert cl.as_("dt").get(cl.url("/settlement/export")).status_code == 403


# ---------- TC12 ----------

def test_tc12_permissions(cl):
    fill(cl)
    for who in ("pm", "tgd", "cht", "tp.ccm"):
        assert S(cl.as_(who), cl, "submit", "post").status_code == 403
    S(cl.as_("qs"), cl, "submit", "post")
    for who in ("qs", "kt", "tp.ccm"):
        assert S(cl.as_(who), cl, "approve-pm", "post").status_code == 403
        assert S(cl.as_(who), cl, "approve-final", "post").status_code == 403
