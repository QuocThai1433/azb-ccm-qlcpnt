"""018: quyết toán hợp đồng thầu phụ, TC1–TC10 (TC11 giao diện ở test_001_static_ui)."""
from datetime import date

import pytest

from backend.services.contract_settlement import add_months
from tests.test_017_payment import approve as approve_pay
from tests.test_017_payment import pay  # noqa: F401  (fixture: dự án có hợp đồng NTP-A đã duyệt)
from tests.test_017_payment import ready_ntp
from tests.world import pdf_bytes

FULL = {"1.1": "10", "1.2": "2,5", "2": "1"}   # khối lượng đủ theo bảng đơn giá hợp đồng (26.750.000 chưa VAT)


def mk(c, w, expect=200, **over):
    body = {"contract_id": w.contract, "warranty_start": "2026-12-01", **over}
    r = c.post(w.url("/settlements"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["item"] if expect == 200 else r.json()


def get(c, w, qid):
    return c.get(w.url(f"/settlements/{qid}")).json()["item"]


def post(c, w, qid, path, body=None, expect=200):
    r = c.post(w.url(f"/settlements/{qid}{path}"), headers=c.csrf, json=body or {})
    assert r.status_code == expect, r.text
    return r.json().get("item") if expect == 200 else r.json()


def set_work(c, w, qid, qtys):
    for seq, q in qtys.items():
        l = next(x for x in get(c, w, qid)["lines"] if x["seq"] == seq)
        r = c.patch(w.url(f"/settlements/{qid}/lines/{l['id']}"), headers=c.csrf, json={"wqty": q, "version": l["version"]})
        assert r.status_code == 200, r.text


def paid(w):
    """Hợp đồng có một đợt thanh toán đã duyệt (khối lượng 4 / 1 / 1, chưa hoàn hết tạm ứng); trả về mã đợt."""
    pid = ready_ntp(w)
    approve_pay(w, pid)
    return pid


def pay_total(w, pid):
    return w.as_("admin").get(w.url(f"/payments/{pid}")).json()["item"]["values"]["total_to_date"]


def ready(w, qtys=FULL):
    paid(w)
    c = w.as_("qs")
    q = mk(c, w)
    post(c, w, q["id"], "/load-bill")
    set_work(c, w, q["id"], qtys)
    return q["id"]


def submit(c, w, qid, expect=200):
    r = c.post(w.url(f"/settlements/{qid}/submit"), headers=c.csrf, json={"assignees": {}})
    assert r.status_code == expect, r.text
    return r.json()


def approve(w, qid, submitter="qs"):
    submit(w.as_(submitter), w, qid)
    inst = get(w.as_("admin"), w, qid)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        r = w.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=w.as_(who).csrf, json={"decision": "DUYET"})
        assert r.status_code == 200, r.text


# ---------- TC1: điều kiện lập ----------

def test_tc1_needs_approved_payments(pay):
    c = pay.as_("qs")
    r = mk(c, pay, expect=409)
    assert r["code"] == "settlement_blocked" and "chưa có đợt thanh toán" in r["message"]
    # đợt thanh toán còn nháp thì chưa lập được
    pid = ready_ntp(pay)
    assert "chưa duyệt xong" in mk(c, pay, expect=409)["message"]
    opt = c.get(pay.url("/settlements/options")).json()["contracts"][0]
    assert opt["blocked"] and "chưa duyệt xong" in opt["blocked"]
    approve_pay(pay, pid)
    assert c.get(pay.url("/settlements/options")).json()["contracts"][0]["blocked"] is None
    q = mk(c, pay)
    assert q["number"] == "QT-B-01-001" and q["status"] == "NHAP" and q["process"]["code"] == "XD-QT" and q["package"] == "XD"
    assert q["signer_name"] == "Nguyen Van A" and q["contract"]["number"].startswith("HD-B-01-") and q["partner"]["code"] == "NTP-A"


def test_tc1_contract_must_be_approved_and_exist(pay):
    c = pay.as_("qs")
    assert mk(c, pay, expect=404, contract_id=99999)["code"] == "not_found"
    assert mk(c, pay, expect=422, contract_id=None)["code"] == "contract_bad"


# ---------- TC2: mỗi hợp đồng một hồ sơ ----------

def test_tc2_one_per_contract(pay):
    paid(pay)
    c = pay.as_("qs")
    q = mk(c, pay)
    again = mk(c, pay, expect=409)
    assert "đã có hồ sơ quyết toán" in again["message"]
    # xoá (thùng rác) rồi lập lại được
    assert c.post(pay.url(f"/settlements/{q['id']}/remove"), headers=c.csrf, json={"reason": "lập nhầm"}).status_code == 200
    assert mk(c, pay)["id"] != q["id"]


# ---------- TC3: bill tải từ đợt cuối ----------

def test_tc3_bill_from_last_payment(pay):
    pid = paid(pay)
    c = pay.as_("qs")
    q = mk(c, pay)
    item = post(c, pay, q["id"], "/load-bill")
    assert [l["seq"] for l in item["lines"]] == ["1", "1.1", "1.2", "2", "A"] and all(l["locked"] for l in item["lines"])
    assert next(l for l in item["lines"] if l["seq"] == "1.1")["work_qty"] == "4"       # lấy khối lượng đợt thanh toán cuối
    assert post(c, pay, q["id"], "/load-bill", expect=409)["code"] == "bill_not_empty"
    line = next(l for l in item["lines"] if l["seq"] == "1.1")
    # dòng khoá: chỉ sửa khối lượng
    r = c.patch(pay.url(f"/settlements/{q['id']}/lines/{line['id']}"), headers=c.csrf, json={"price": 1, "version": line["version"]})
    assert r.status_code == 409 and r.json()["code"] == "line_locked"
    # không xoá dòng
    assert post(c, pay, q["id"], f"/lines/{line['id']}/remove", expect=409)["code"] == "bill_no_delete"
    # thêm dòng khối lượng âm để giảm, công thức sai bị chặn
    r = c.post(pay.url(f"/settlements/{q['id']}/lines"), headers=c.csrf, json={"seq": "3", "item": "Giam tru", "unit": "m3", "cqty": 0, "price": 1000000, "wqty": "-1"})
    assert r.status_code == 200
    r = c.post(pay.url(f"/settlements/{q['id']}/lines"), headers=c.csrf, json={"seq": "4", "item": "Sai", "formula": "=[99]*2"})
    assert r.status_code == 422 and r.json()["code"] == "formula_bad"
    assert pid  # đợt thanh toán gốc không đổi


# ---------- TC4: các giá trị tự tính ----------

def test_tc4_values(pay):
    pid = paid(pay)
    total_paid = pay_total(pay, pid)
    c = pay.as_("qs")
    q = mk(c, pay)
    post(c, pay, q["id"], "/load-bill")
    set_work(c, pay, q["id"], FULL)
    v = get(c, pay, q["id"])["values"]
    assert v["contract_ex"] == 26_750_000 and v["appendix_ex"] == 0 and v["change_ex"] == 0
    assert v["settled_ex"] == 26_750_000 and v["tax_rate_bp"] == 1000 and v["vat"] == 2_675_000 and v["settled_incl"] == 29_425_000
    assert v["paid_before"] == total_paid and total_paid > 0
    assert v["retention_bp"] == 500 and v["retention"] == 1_471_250 and v["guarantee_value"] == 0
    assert v["pay_now"] == 29_425_000 - total_paid - 1_471_250
    assert v["warranty_months"] == 12 and v["warranty_end"] == "2027-12-01"
    # tăng giảm so với giá trị hợp đồng
    set_work(c, pay, q["id"], {"1.1": "11"})
    v = get(c, pay, q["id"])["values"]
    assert v["change_ex"] > 0 and v["settled_ex"] == 26_750_000 + v["change_ex"]


def test_tc4_guarantee_replaces_retention(pay):
    paid(pay)
    c = pay.as_("qs")
    q = mk(c, pay)
    post(c, pay, q["id"], "/load-bill")
    set_work(c, pay, q["id"], FULL)
    r = c.patch(pay.url(f"/settlements/{q['id']}"), headers=c.csrf, json={"guarantee": True, "version": get(c, pay, q["id"])["version"]})
    assert r.status_code == 200
    v = get(c, pay, q["id"])["values"]
    assert v["retention"] == 0 and v["guarantee_value"] == 1_471_250


def test_tc4_add_months():
    assert add_months(date(2026, 12, 1), 12) == date(2027, 12, 1)
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2027, 11, 30), 3) == date(2028, 2, 29)


# ---------- TC5: chặn khi gửi duyệt ----------

def test_tc5_blockers(pay):
    paid(pay)
    c = pay.as_("qs")
    q = mk(c, pay, warranty_start=None)
    miss = " ".join(submit(c, pay, q["id"], expect=422)["missing"])
    assert "bảng khối lượng quyết toán" in miss and "ngày bắt đầu bảo hành" in miss
    post(c, pay, q["id"], "/load-bill")                  # khối lượng 4/1/1: nhỏ hơn đã thanh toán (có tạm ứng chưa hoàn)
    c.patch(pay.url(f"/settlements/{q['id']}"), headers=c.csrf, json={"warranty_start": "2026-12-01", "version": get(c, pay, q["id"])["version"]})
    miss = " ".join(submit(c, pay, q["id"], expect=422)["missing"])
    assert "đang âm" in miss
    set_work(c, pay, q["id"], FULL)
    assert get(c, pay, q["id"])["blockers"] == []


# ---------- TC6: gửi duyệt, khoá, đã ký ----------

def test_tc6_submit_lock_and_signed_copy(pay):
    qid = ready(pay)
    approve(pay, qid)
    q = get(pay.as_("admin"), pay, qid)
    assert q["status"] == "DA_DUYET"
    c = pay.as_("qs")
    assert c.post(pay.url(f"/settlements/{qid}/remove"), headers=c.csrf, json={}).status_code == 409           # đã duyệt: không xoá
    line = q["lines"][0]
    assert c.patch(pay.url(f"/settlements/{qid}/lines/{line['id']}"), headers=c.csrf, json={"wqty": "1", "version": line["version"]}).status_code == 409
    doc = lambda who, kind: pay.as_(who).post(pay.url(f"/settlements/{qid}/docs"), headers=pay.as_(who).csrf, data={"kind": kind},
                                              files={"file": ("qt.pdf", pdf_bytes("qt"), "application/pdf")})
    assert doc("qs", "DA_KY").status_code == 403                                  # chỉ phòng CCM
    r = doc("tp.ccm", "DA_KY")
    assert r.status_code == 200 and [d["kind"] for d in r.json()["item"]["docs"]] == ["DA_KY"]


def test_tc6_signed_copy_only_after_approved(pay):
    qid = ready(pay)
    r = pay.as_("tp.ccm").post(pay.url(f"/settlements/{qid}/docs"), headers=pay.as_("tp.ccm").csrf, data={"kind": "DA_KY"},
                               files={"file": ("qt.pdf", pdf_bytes("qt"), "application/pdf")})
    assert r.status_code == 409 and r.json()["code"] == "settlement_not_approved"


def test_tc6_only_own_and_locked_after_submit(pay):
    qid = ready(pay)
    other = pay.as_("tk")
    r = other.patch(pay.url(f"/settlements/{qid}"), headers=other.csrf, json={"note": "x", "version": get(other, pay, qid)["version"]})
    assert r.status_code == 403 and r.json()["code"] == "settlement_not_owner"
    submit(pay.as_("qs"), pay, qid)
    c = pay.as_("qs")
    r = c.patch(pay.url(f"/settlements/{qid}"), headers=c.csrf, json={"note": "x", "version": get(c, pay, qid)["version"]})
    assert r.status_code == 409 and r.json()["code"] == "settlement_locked"


# ---------- TC7: quyền ----------

def test_tc7_permissions(pay):
    paid(pay)
    mh = pay.as_("mh")
    assert mh.post(pay.url("/settlements"), headers=mh.csrf, json={"contract_id": pay.contract, "doc_date": "2026-12-01"}).status_code == 403
    assert mh.get(pay.url("/settlements")).status_code == 200            # mua hàng xem được
    q = mk(pay.as_("qs"), pay)
    # GS lập được nhưng không gửi duyệt
    assert pay.as_("gs").post(pay.url(f"/settlements/{q['id']}/submit"), headers=pay.as_("gs").csrf, json={}).status_code == 403


# ---------- TC8: thùng rác ----------

def test_tc8_trash_restore(pay):
    paid(pay)
    c = pay.as_("qs")
    q = mk(c, pay)
    assert c.post(pay.url(f"/settlements/{q['id']}/remove"), headers=c.csrf, json={"reason": "thử"}).status_code == 200
    assert c.get(pay.url("/settlements")).json()["items"] == []
    items = pay.as_("admin").get("/api/trash", params={"project_id": pay.pid}).json()["items"]
    assert any(i["type"] == "contract_settlement" for i in items)
