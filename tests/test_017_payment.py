"""017: thanh toán (có hợp đồng, không hợp đồng, mua hàng tập trung, chi phí BCH), TC1–TC13 và TC15 (TC14 giao diện ở test_001_static_ui)."""
import io

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Payment, User
from backend.permissions import load_access
from backend.services import payment as svc
from backend.services import trash
from tests.test_016_subcontract import approve as approve_contract
from tests.test_016_subcontract import mk as mk_contract
from tests.test_016_subcontract import ready as ready_contract
from tests.world import pdf_bytes

NTP = "NTP-A"


@pytest.fixture()
def pay(biz, make_user, grant):
    """Dự án có CTDA, GS, TK, hai đối tác (A, B) trong KHKK đã duyệt với dự trù lớn, và một hợp đồng NTP-A đã duyệt (giá trị 26.750.000 chưa VAT, thuế 10%)."""
    for name, role in (("ctda", "CTDA"), ("gs", "GS"), ("tk", "TK")):
        grant(make_user(f"{name}@azb.test", full_name=name), role, biz.pid)
    admin = biz.as_("admin")
    biz.partners, biz.accounts = {}, {}
    for code in ("NTP-A", "NTP-B", "NTP-C"):
        biz.partners[code] = admin.post("/api/qltc/partners", headers=admin.csrf, json={"code": code, "name": "Thau phu " + code}).json()["partner"]["id"]
    qs = biz.as_("qs")
    plan = qs.post(biz.url("/khkk"), headers=qs.csrf, json={"package": "XD"}).json()["plan"]
    for seq, code in (("1", "NTP-A"), ("2", "NTP-B")):
        qs.post(biz.url(f"/khkk/{plan['id']}/lines"), headers=qs.csrf, json={"seq": seq, "partner_id": biz.partners[code], "work": "Cv", "sign_value": 50_000_000, "payment_value": 100_000_000})
    biz.as_("ctda").post(biz.url(f"/khkk/{plan['id']}/submit"), headers=biz.as_("ctda").csrf, json={})
    inst = admin.get(biz.url(f"/khkk/{plan['id']}")).json()["plan"]["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        biz.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=biz.as_(who).csrf, json={"decision": "DUYET"})
    biz.contract = ready_contract(qs, biz)
    approve_contract(biz, biz.contract)
    return biz


def mk(c, pay, expect=200, **over):
    body = {"kind": "NTP", "contract_id": pay.contract, **over}
    r = c.post(pay.url("/payments"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["item"] if expect == 200 else r.json()


def get(c, pay, pid):
    return c.get(pay.url(f"/payments/{pid}")).json()["item"]


def post(c, pay, pid, path, body=None, expect=200):
    r = c.post(pay.url(f"/payments/{pid}{path}"), headers=c.csrf, json=body or {})
    assert r.status_code == expect, r.text
    return r.json().get("item") if expect == 200 else r.json()


def set_work(c, pay, pid, qtys, expect=200):
    """Khối lượng thi công theo STT: {"1.1": "4", ...}."""
    item = get(c, pay, pid)
    last = None
    for seq, q in qtys.items():
        l = next(x for x in get(c, pay, pid)["lines"] if x["seq"] == seq)
        r = c.patch(pay.url(f"/payments/{pid}/lines/{l['id']}"), headers=c.csrf, json={"wqty": q, "version": l["version"]})
        assert r.status_code == expect, r.text
        last = r.json()
    return last


def submit(c, pay, pid, expect=200, assignees=None):
    r = c.post(pay.url(f"/payments/{pid}/submit"), headers=c.csrf, json={"assignees": assignees or {}})
    assert r.status_code == expect, r.text
    return r.json()


def notice(c, pay, pid, expect=200):
    r = c.post(pay.url(f"/payments/{pid}/docs"), headers=c.csrf, data={"kind": "THONG_BAO"}, files={"file": ("thong-bao.pdf", pdf_bytes("tb"), "application/pdf")})
    assert r.status_code == expect, r.text
    return r.json()


def approve(pay, pid, submitter="qs"):
    submit(pay.as_(submitter), pay, pid)
    inst = get(pay.as_("admin"), pay, pid)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        r = pay.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=pay.as_(who).csrf, json={"decision": "DUYET"})
        assert r.status_code == 200, r.text


def ready_ntp(pay, creator="qs", qtys=None, **over):
    """Thanh toán đợt 1 đủ điều kiện gửi: tải bill từ hợp đồng, nhập khối lượng thi công, đính kèm bản scan Thông báo."""
    c = pay.as_(creator)
    p = mk(c, pay, **over)
    post(c, pay, p["id"], "/load-bill")
    set_work(c, pay, p["id"], qtys or {"1.1": "4", "1.2": "1", "2": "1"})
    notice(pay.as_("qs"), pay, p["id"])
    return p["id"]


# ---------- TC1 ----------

def test_tc1_create_with_contract(pay):
    c = pay.as_("qs")
    p = mk(c, pay)
    assert p["number"] == "TT-B-01-001" and p["request_no"] == 1 and p["status"] == "NHAP" and p["package"] == "XD"
    assert p["contract"]["number"].startswith("HD-B-01-") and p["partner"]["code"] == "NTP-A" and p["contract"]["contract_type_name"] == "Hợp đồng nhà thầu phụ"
    assert p["pay_type"] == "01" and p["works_names"] == ["Nhân công", "Vật tư"] and p["process"]["code"] == "XD-TT"
    v = p["values"]
    assert v["contract_incl"] == 29_425_000 and v["adjust_incl"] == 0 and v["adjusted_incl"] == 29_425_000 and v["tax_rate_bp"] == 1000
    assert p["lines"] == [] and p["can_load"] is True


def test_tc1_contract_must_be_approved(pay):
    c = pay.as_("qs")
    draft = ready_contract(c, pay, partner="NTP-B")
    r = mk(c, pay, expect=409, contract_id=draft)
    assert r["code"] == "contract_not_approved"
    assert mk(c, pay, expect=404, contract_id=99999)["code"] == "not_found"


def test_tc1_adjustment_from_approved_appendix_only(pay):
    c = pay.as_("qs")
    pl = c.post(pay.url("/subcontracts"), headers=c.csrf, json={"parent_id": pay.contract, "content": "Them", "adjustment": 5_000_000}).json()["item"]
    p = mk(c, pay)
    assert p["values"]["adjust_incl"] == 0                                             # phụ lục nháp chưa tính
    approve_contract(pay, pl["id"])
    v = get(c, pay, p["id"])["values"]
    assert v["adjust_incl"] == 5_500_000 and v["adjusted_incl"] == 29_425_000 + 5_500_000        # 5.000.000 + VAT 10%


@pytest.mark.parametrize("over,code", [({"package": "ZZ"}, "package_bad"), ({"works": ["ZZ"]}, "works_bad"), ({"pay_type": "ZZ"}, "pay_type_bad"),
                                       ({"pay_type": "04"}, "pay_type_contract"), ({"process_id": 99999}, "process_bad"), ({"pay_date": "31/12/2026"}, "date_bad")])
def test_tc1_validation(pay, over, code):
    assert mk(pay.as_("qs"), pay, expect=422, **over)["code"] == code


# ---------- TC2 ----------

def test_tc2_next_payment_only_after_previous_approved(pay):
    pid = ready_ntp(pay)
    c = pay.as_("qs")
    r = mk(c, pay, expect=409)
    assert r["code"] == "payment_pending" and "TT-B-01-001" in r["message"]
    approve(pay, pid)
    p2 = mk(c, pay)
    assert p2["request_no"] == 2 and p2["number"] == "TT-B-01-002" and p2["prev"]["id"] == pid and p2["is_first"] is False
    assert mk(c, pay, expect=409)["code"] == "payment_pending"                            # đợt 2 chưa duyệt


def test_tc2_no_contract_pay_type_rules(pay):
    c = pay.as_("qs")
    r = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "package": "XD", "partner_id": pay.partners["NTP-C"], "pay_type": "01"})
    assert r.status_code == 422 and r.json()["code"] == "pay_type_no_contract"
    r = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "package": "XD"})
    assert r.status_code == 422 and r.json()["code"] == "partner_bad"
    ok = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "package": "XD", "partner_id": pay.partners["NTP-C"]})
    assert ok.status_code == 200 and ok.json()["item"]["pay_type"] == "04" and ok.json()["item"]["contract"] is None


# ---------- TC3: bill ----------

def test_tc3_load_from_contract_locks_and_amounts(pay):
    c = pay.as_("qs")
    p = mk(c, pay)
    out = post(c, pay, p["id"], "/load-bill")
    amount = {l["seq"]: l["amount"] for l in out["lines"]}
    assert amount == {"1": 0, "1.1": 0, "1.2": 0, "2": 0, "A": 0} and all(l["locked"] for l in out["lines"])
    assert {l["seq"]: l["contract_qty"] for l in out["lines"]}["1.2"] == "2,5"
    assert post(c, pay, p["id"], "/load-bill", expect=409)["code"] == "bill_not_empty"
    out = set_work(c, pay, p["id"], {"1.1": "4", "1.2": "1", "2": "1"})["item"]
    amount = {l["seq"]: l["amount"] for l in out["lines"]}
    assert amount == {"1": 8_000_000, "1.1": 4_000_000, "1.2": 4_000_000, "2": 5_000_000, "A": 910_000}        # nhóm = tổng con; công thức tự áp
    assert {l["seq"] for l in out["lines"] if l["is_group"]} == {"1"}
    v = out["values"]
    assert v["done_ex"] == 13_910_000 and v["vat"] == 1_391_000 and v["done_incl"] == 15_301_000 and v["contract_total"] == 26_750_000
    first = next(l for l in out["lines"] if l["seq"] == "1.1")
    for body in ({"item": "doi"}, {"cqty": "9"}, {"price": 1}, {"seq": "9"}, {"formula": "=[1]"}):
        r = c.patch(pay.url(f"/payments/{p['id']}/lines/{first['id']}"), headers=c.csrf, json={**body, "version": first["version"]})
        assert r.status_code == 409 and r.json()["code"] == "line_locked", body                       # chỉ sửa khối lượng thi công


def test_tc3_no_delete_negative_line_and_manual_line(pay):
    c = pay.as_("qs")
    p = mk(c, pay)
    post(c, pay, p["id"], "/load-bill")
    set_work(c, pay, p["id"], {"2": "1"})
    some = get(c, pay, p["id"])["lines"][0]
    r = c.post(pay.url(f"/payments/{p['id']}/lines/{some['id']}/remove"), headers=c.csrf)
    assert r.status_code == 409 and r.json()["code"] == "bill_no_delete"                              # bill không xoá dòng
    out = post(c, pay, p["id"], "/lines", {"seq": "3", "item": "Phat sinh", "unit": "m2", "cqty": "10", "price": 100_000, "wqty": "-2"})
    new = next(l for l in out["lines"] if l["seq"] == "3")
    assert new["amount"] == -200_000 and new["locked"] is False                                       # dòng giá trị âm để giảm
    r = c.patch(pay.url(f"/payments/{p['id']}/lines/{new['id']}"), headers=c.csrf, json={"price": 200_000, "version": new["version"]})
    assert r.status_code == 200                                                                       # dòng thêm tay sửa được mọi cột
    assert post(c, pay, p["id"], "/lines", {"seq": "3", "item": "x"}, expect=409)["code"] == "seq_taken"
    assert post(c, pay, p["id"], "/lines", {"seq": "9", "item": "Cong thuc", "formula": "=[7]*2"}, expect=422)["code"] == "formula_bad"
    assert len(get(c, pay, p["id"])["lines"]) == 6                                                    # dòng sai không được lưu


def test_tc3_load_next_payment_carries_cumulative_quantities(pay):
    pid = ready_ntp(pay)
    approve(pay, pid)
    c = pay.as_("qs")
    p2 = mk(c, pay)
    out = post(c, pay, p2["id"], "/load-bill")
    w = {l["seq"]: l["work_qty"] for l in out["lines"]}
    assert w["1.1"] == "4" and w["1.2"] == "1" and w["2"] == "1"                                       # giữ khối lượng thi công lũy kế đợt trước
    assert all(l["locked"] for l in out["lines"]) and out["values"]["done_incl"] == 15_301_000


def test_tc3_load_needs_contract(pay):
    c = pay.as_("qs")
    p = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "package": "XD", "partner_id": pay.partners["NTP-C"]}).json()["item"]
    assert post(c, pay, p["id"], "/load-bill", expect=409)["code"] == "load_no_contract"


# ---------- TC4: nhập Excel ----------

BILL_HEAD = ("STT", "Hạng mục", "Đơn vị", "Khối lượng hợp đồng", "Đơn giá", "Khối lượng thi công", "Công thức")


def xlsx(rows, head=BILL_HEAD):
    wb = Workbook()
    ws = wb.active
    ws.append(list(head))
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def do_import(c, pay, pid, data, mode="preview", sha=None, expect=200):
    r = c.post(pay.url(f"/payments/{pid}/import"), headers=c.csrf, data={"mode": mode, **({"expected_sha256": sha} if sha else {})},
               files={"file": ("bill.xlsx", data, "application/octet-stream")})
    assert r.status_code == expect, r.text
    return r.json()


def test_tc4_import_bill(pay):
    c = pay.as_("qs")
    p = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "package": "XD", "partner_id": pay.partners["NTP-C"]}).json()["item"]
    t = c.get(pay.url("/payments/import-template"), params={"kind": "NTP"})
    assert [x.value for x in load_workbook(io.BytesIO(t.content)).worksheets[0][1]] == list(BILL_HEAD)
    assert c.get(pay.url("/payments/import-template"), params={"kind": "XX"}).status_code == 404
    bad = xlsx([("1", "Tot", "m3", 10, 1000, 4, ""), ("1", "Trung", "m3", 1, 1, 1, ""), ("2", "", "m3", 1, 1, 1, ""), ("3", "Sai so", "m3", "abc", 1, 1, ""),
                ("4,5", "Sai STT", "m3", 1, 1, 1, ""), ("5", "Cong thuc hong", "m3", 1, 1, 1, "1+")])
    res = do_import(c, pay, p["id"], bad)
    assert res["can_commit"] is False
    rows = {(e["row"], e["column"]) for e in res["errors"]}
    assert {(3, "STT"), (4, "Hạng mục"), (5, "Khối lượng hợp đồng"), (6, "STT"), (7, "Công thức")} <= rows
    assert get(c, pay, p["id"])["lines"] == []
    good = xlsx([("1", "Phan ngam", "", None, None, None, ""), ("1.1", "Dao dat", "m3", "10", 1000, "4", ""), ("1.2", "Be tong", "m3", "2,5", "4.000", "-1", ""), ("A", "Phi", "", None, None, None, "[1]*0.1")])
    pre = do_import(c, pay, p["id"], good)
    assert pre["can_commit"] is True
    do_import(c, pay, p["id"], good, "commit", "0" * 64, expect=409)
    assert do_import(c, pay, p["id"], good, "commit", pre["sha256"])["imported"] == 4
    out = get(c, pay, p["id"])
    assert {l["seq"]: l["amount"] for l in out["lines"]} == {"1": 4000 - 4000 + 0, "1.1": 4000, "1.2": -4000, "A": 0} and all(not l["locked"] for l in out["lines"])
    assert do_import(c, pay, p["id"], good)["can_commit"] is False                                    # nhập lại: trùng STT
    submit(pay.as_("qs"), pay, p["id"], 422)
    notice(pay.as_("qs"), pay, p["id"])
    assert do_import(pay.as_("cht"), pay, p["id"], good, expect=403)["code"] == "payment_not_owner"


# ---------- TC5: công thức qua nhiều đợt ----------

def test_tc5_values_over_two_payments(pay):
    pid = ready_ntp(pay)
    v = get(pay.as_("qs"), pay, pid)["values"]
    assert v["advance"] == 5_885_000 and v["advance_auto"] is True                                    # đợt 1: tạm ứng 20% × 29.425.000 theo hợp đồng
    assert v["recoup"] == 0 and v["prev_total"] == 0
    assert v["total_to_date"] == 15_301_000 + 5_885_000 == 21_186_000 and v["request"] == 21_186_000
    approve(pay, pid)
    c = pay.as_("qs")
    p2 = mk(c, pay)
    post(c, pay, p2["id"], "/load-bill")
    set_work(c, pay, p2["id"], {"1.1": "10", "1.2": "2,5", "2": "1"})
    v2 = get(c, pay, p2["id"])["values"]
    assert v2["done_ex"] == 26_750_000 and v2["done_incl"] == 29_425_000
    assert v2["advance"] == 0 and v2["recoup"] == 2_824_800 and v2["recoup_auto"] is True            # 20% × (29.425.000 − 15.301.000)
    assert v2["prev_total"] == 21_186_000                                                             # đến kỳ trước = đến kỳ này của đợt 1
    assert v2["total_to_date"] == 29_425_000 + 5_885_000 - 2_824_800 == 32_485_200
    assert v2["request"] == 32_485_200 - 21_186_000 == 11_299_200
    # nhập tay tạm ứng và hoàn ứng thay cho giá trị tự
    r = c.patch(pay.url(f"/payments/{p2['id']}"), headers=c.csrf, json={"advance": "1.000.000", "recoup": 500_000, "version": get(c, pay, p2["id"])["version"]})
    assert r.status_code == 200
    v3 = get(c, pay, p2["id"])["values"]
    assert v3["advance"] == 1_000_000 and v3["advance_auto"] is False and v3["recoup"] == 500_000 and v3["recoup_auto"] is False
    assert v3["total_to_date"] == 29_425_000 + (5_885_000 + 1_000_000) - 500_000 and v3["request"] == v3["total_to_date"] - 21_186_000


def test_tc5_recoup_never_exceeds_outstanding_advance(pay):
    pid = ready_ntp(pay, qtys={"1.1": "10", "1.2": "2,5", "2": "1"})                                   # đợt 1 đã thực hiện hết
    approve(pay, pid)
    c = pay.as_("qs")
    p2 = mk(c, pay)
    post(c, pay, p2["id"], "/load-bill")
    v = get(c, pay, p2["id"])["values"]
    assert v["recoup"] == 0                                                                            # không tăng thêm thì không hoàn thêm


# ---------- TC6: hạn mức ----------

def test_tc6_tolerance_thresholds():
    assert svc._tolerance_bp("GK", 499_999_999) == 1000 and svc._tolerance_bp("GK", 500_000_000) == 500
    assert svc._tolerance_bp("NTP", 999_999_999) == 1000 and svc._tolerance_bp("NTP", 1_000_000_000) == 500
    assert svc._tolerance_bp("NCC", 600_000_000) == 1000 and svc._tolerance_bp(None, 2_000_000_000) == 500


def test_tc6_contract_cap_blocks_submit(pay):
    pid = ready_ntp(pay, qtys={"1.1": "10", "1.2": "2,5", "2": "1"})
    c = pay.as_("qs")
    assert get(c, pay, pid)["blockers"] == []                                                          # đúng bằng giá trị hợp đồng: được
    set_work(c, pay, pid, {"1.1": "13"})                                                               # thêm 3 m3 × 1.000.000: 29.425.000 → 32.4... gồm VAT
    v = get(c, pay, pid)["values"]
    assert v["done_incl"] > 29_425_000 * 1.10                                                          # vượt quá +10% (32.367.500)
    r = submit(c, pay, pid, 422)
    assert r["code"] == "payment_incomplete" and any("vượt giá trị hợp đồng" in m and "10%" in m for m in r["missing"])
    set_work(c, pay, pid, {"1.1": "11"})                                                               # trong hạn mức +10%: gửi được
    assert get(c, pay, pid)["blockers"] == [] and submit(c, pay, pid)["item"]["status"] == "CHO_DUYET"


def test_tc6_budget_cap_blocks_submit(pay):
    pid = ready_ntp(pay)
    c = pay.as_("qs")
    l = next(x for x in get(c, pay, pid)["lines"] if x["seq"] == "1.1")
    # thêm dòng tay giá trị rất lớn để vượt dự trù 100.000.000 của đối tác trong KHKK
    post(c, pay, pid, "/lines", {"seq": "9", "item": "Lon", "cqty": "1", "price": 200_000_000, "wqty": "1"})
    miss = submit(c, pay, pid, 422)["missing"]
    assert any("dự trù thanh toán" in m for m in miss)


def test_tc6_by_actual_contract_not_capped_by_contract_value(pay):
    c = pay.as_("qs")
    cid = ready_contract(c, pay, partner="NTP-B", by_actual=True)
    approve_contract(pay, cid)
    p = mk(c, pay, contract_id=cid)
    post(c, pay, p["id"], "/load-bill")
    set_work(c, pay, p["id"], {"1.1": "30", "1.2": "8", "2": "3"})                                     # vượt xa giá trị hợp đồng nhưng trong dự trù
    notice(pay.as_("qs"), pay, p["id"])
    v = get(c, pay, p["id"])
    assert v["values"]["done_incl"] > 2 * v["values"]["contract_incl"] and v["blockers"] == []        # theo thực tế thi công: không chặn


# ---------- TC7 ----------

def test_tc7_submit_requirements_and_lock(pay):
    c, ctda = pay.as_("qs"), pay.as_("ctda")
    p = mk(c, pay)
    miss = submit(c, pay, p["id"], 422)["missing"]
    assert any("bảng khối lượng" in m for m in miss) and any("Thông báo thanh toán" in m for m in miss)
    post(c, pay, p["id"], "/load-bill")
    set_work(c, pay, p["id"], {"2": "1"})
    assert len(submit(c, pay, p["id"], 422)["missing"]) == 1                                           # còn thiếu bản scan
    assert notice(ctda, pay, p["id"])["item"]["docs"][0]["kind"] == "THONG_BAO"
    out = submit(ctda, pay, p["id"])["item"]
    assert out["status"] == "CHO_DUYET" and out["submitted"] is True and out["approval_id"]
    for method, path, body in (("post", "/lines", {"seq": "9", "item": "x"}), ("patch", "", {"note": "x"}), ("post", "/remove", {}), ("post", "/load-bill", {})):
        r = getattr(c, method)(pay.url(f"/payments/{p['id']}{path}"), headers=c.csrf, json=body)
        assert r.status_code == 409 and r.json()["code"] == "payment_locked", path
    assert notice(c, pay, p["id"], 409)["code"] == "payment_locked"
    assert submit(c, pay, p["id"], 409)["code"] == "payment_locked"
    assert pay.as_("dt").post(pay.url(f"/payments/{p['id']}/submit"), headers=pay.as_("dt").csrf, json={}).status_code == 403


def test_tc7_approvers_assignee_and_owner(pay, app):
    pid = ready_ntp(pay, creator="cht")                                                                # CHT lập, QS đính kèm bản scan và gửi
    steps = pay.as_("qs").get(pay.url(f"/payments/{pid}/approvers")).json()["steps"]
    assert [s["role"] for s in steps] == ["CHT", "TP", "TGD"]
    with session_scope(app.state.session_factory) as db:
        kt = db.scalar(select(User.id).where(User.email == "kt@azb.test"))
    assert submit(pay.as_("qs"), pay, pid, 422, {"1": kt})["code"] == "assignee_role"
    assert pay.as_("cht").get(pay.url(f"/payments/{pid}/approvers")).status_code == 403                # CHT không có quyền gửi duyệt
    other = pay.as_("tk")                                                                              # TK có quyền sửa nhưng không phải người lập
    assert other.patch(pay.url(f"/payments/{pid}"), headers=other.csrf, json={"note": "x"}).status_code == 403
    assert pay.as_("admin").patch(pay.url(f"/payments/{pid}"), headers=pay.as_("admin").csrf, json={"note": "QT"}).status_code == 200


# ---------- TC8 ----------

def test_tc8_approved_returned_and_resubmit(pay):
    pid = ready_ntp(pay)
    c = pay.as_("qs")
    submit(c, pay, pid)
    inst = get(c, pay, pid)["approval_id"]
    assert pay.as_("cht").post(f"/api/approval/instances/{inst}/decide", headers=pay.as_("cht").csrf, json={"decision": "TRA_VE", "comment": "Sua khoi luong thi cong"}).status_code == 200
    out = get(c, pay, pid)
    assert out["status"] == "TRA_VE" and out["submitted"] is False
    set_work(c, pay, pid, {"2": "0"})                                                                  # sửa lại được
    assert submit(c, pay, pid)["item"]["status"] == "CHO_DUYET"
    inst2 = get(c, pay, pid)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        pay.as_(who).post(f"/api/approval/instances/{inst2}/decide", headers=pay.as_(who).csrf, json={"decision": "DUYET"})
    done = get(c, pay, pid)
    assert done["status"] == "DA_DUYET"
    assert c.post(pay.url(f"/payments/{pid}/remove"), headers=c.csrf, json={}).json()["code"] == "payment_approved"
    assert c.patch(pay.url(f"/payments/{pid}"), headers=c.csrf, json={"note": "x"}).status_code == 409


# ---------- TC9 ----------

def test_tc9_no_contract_payment(pay):
    c = pay.as_("qs")
    body = {"kind": "NTP", "package": "XD", "partner_id": pay.partners["NTP-C"], "works": ["VAT_TU"]}
    p = c.post(pay.url("/payments"), headers=c.csrf, json=body).json()["item"]
    assert p["pay_type"] == "04" and p["partner"]["code"] == "NTP-C"
    out = post(c, pay, p["id"], "/lines", {"seq": "1", "item": "Mua thep", "unit": "kg", "cqty": "100", "price": 20_000, "wqty": "100"})
    assert out["values"]["done_incl"] == 2_000_000 and out["values"]["total_to_date"] == 2_000_000 and out["values"]["advance"] == 0   # không hợp đồng: không thuế, không tạm ứng
    assert "contract_incl" not in out["values"]
    notice(c, pay, p["id"])
    assert get(c, pay, p["id"])["blockers"] == []                                                      # không hạn mức hợp đồng
    approve(pay, p["id"])
    p2 = c.post(pay.url("/payments"), headers=c.csrf, json=body).json()["item"]                        # đợt sau cùng đối tác
    assert p2["request_no"] == 2 and p2["prev"]["id"] == p["id"]
    other = c.post(pay.url("/payments"), headers=c.csrf, json={**body, "partner_id": pay.partners["NTP-B"]})
    assert other.status_code == 200 and other.json()["item"]["request_no"] == 1                        # chuỗi riêng theo đối tác


# ---------- TC10: mua hàng tập trung ----------

DETAIL_HEAD = ("STT", "Nội dung", "Số tiền (gồm VAT)", "Ghi chú")


def test_tc10_purchasing_payment(pay):
    mh = pay.as_("mh")
    for who in ("qs", "cht", "ctda", "tk"):
        c = pay.as_(who)
        assert c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "MH", "package": "XD"}).status_code == 403, who
    p = mh.post(pay.url("/payments"), headers=mh.csrf, json={"kind": "MH", "package": "XD", "request_no": 5, "prev_total": "100.000.000"}).json()["item"]
    assert p["pay_type"] == "01" and p["request_no"] == 5 and p["values"]["prev_total"] == 100_000_000 and p["contract"] is None
    out = post(mh, pay, p["id"], "/lines", {"seq": "1", "item": "Thep", "amount": 30_000_000})
    out = post(mh, pay, p["id"], "/lines", {"seq": "2", "item": "Xi mang", "amount": "20.000.000"})
    assert out["values"]["this"] == 50_000_000 and out["values"]["total_to_date"] == 150_000_000 and out["values"]["request"] == 50_000_000
    # Excel chi tiết
    t = mh.get(pay.url("/payments/import-template"), params={"kind": "MH"})
    assert [x.value for x in load_workbook(io.BytesIO(t.content)).worksheets[0][1]] == list(DETAIL_HEAD)
    good = xlsx([("3", "Cat", 10_000_000, "ghi chu"), ("4", "Da", "5.000.000", "")], DETAIL_HEAD)
    pre = do_import(mh, pay, p["id"], good)
    assert pre["can_commit"] and do_import(mh, pay, p["id"], good, "commit", pre["sha256"])["imported"] == 2
    bad = do_import(mh, pay, p["id"], xlsx([("1", "Trung", 1, ""), ("9", "Sai so", "abc", "")], DETAIL_HEAD))
    assert bad["can_commit"] is False and {(e["row"], e["column"]) for e in bad["errors"]} >= {(2, "STT"), (3, "Số tiền")}
    assert get(mh, pay, p["id"])["values"]["total_to_date"] == 165_000_000
    # xoá dòng được (khác bill) và gửi duyệt
    some = get(mh, pay, p["id"])["lines"][-1]
    assert mh.post(pay.url(f"/payments/{p['id']}/lines/{some['id']}/remove"), headers=mh.csrf).status_code == 200
    assert get(mh, pay, p["id"])["blockers"] == []                                                     # mua hàng không đòi bản scan Thông báo
    approve(pay, p["id"], submitter="mh")
    p2 = mh.post(pay.url("/payments"), headers=mh.csrf, json={"kind": "MH", "package": "XD", "request_no": 99}).json()["item"]
    assert p2["request_no"] == 6 and p2["values"]["prev_total"] == get(mh, pay, p["id"])["values"]["total_to_date"] == 160_000_000   # đợt sau tự động
    assert pay.as_("qs").get(pay.url(f"/payments/{p['id']}")).status_code == 200                       # người khác xem được


def test_tc10_mh_needs_mh_role_for_lines(pay):
    mh = pay.as_("mh")
    p = mh.post(pay.url("/payments"), headers=mh.csrf, json={"kind": "MH", "package": "XD"}).json()["item"]
    qs = pay.as_("qs")
    r = qs.post(pay.url(f"/payments/{p['id']}/lines"), headers=qs.csrf, json={"seq": "1", "item": "x", "amount": 1})
    assert r.status_code == 403
    assert pay.as_("admin").post(pay.url(f"/payments/{p['id']}/lines"), headers=pay.as_("admin").csrf, json={"seq": "1", "item": "x", "amount": 1}).status_code == 200


# ---------- TC11: chi phí BCH ----------

def test_tc11_bch_payment(pay, app):
    c = pay.as_("qs")
    r = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "BCH", "package": "XD"})
    assert r.status_code == 422 and r.json()["code"] == "custodian_bad"
    users = c.get(pay.url("/payments/options")).json()["users"]
    keeper = next(u for u in users if u["full_name"] == "kt")
    p = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "BCH", "package": "XD", "custodian_user_id": keeper["id"], "prev_total": 2_000_000}).json()["item"]
    assert p["custodian"]["full_name"] == "kt" and p["request_no"] == 1 and p["values"]["prev_total"] == 2_000_000
    out = post(c, pay, p["id"], "/lines", {"seq": "1", "item": "Van phong pham", "amount": 1_500_000})
    assert out["values"]["total_to_date"] == 3_500_000
    ctda = pay.as_("ctda")
    assert submit(ctda, pay, p["id"])["item"]["status"] == "CHO_DUYET"                                 # CTDA gửi duyệt (QS lập)
    other = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "BCH", "package": "XD", "custodian_user_id": keeper["id"]})
    assert other.status_code == 409 and other.json()["code"] == "payment_pending"                      # cùng người giữ quỹ: chờ đợt trước


# ---------- TC12 ----------

def test_tc12_permissions_and_project_scope(pay, make_user, make_project, grant, login_as):
    pid = ready_ntp(pay)
    for who in ("qs", "cht", "pm", "tgd", "gs", "tk", "ctda", "tp.vt", "nv.ccm", "kt", "mh"):
        c = pay.as_(who)
        assert c.get(pay.url("/payments")).status_code == 200, who
        assert c.get(pay.url(f"/payments/{pid}")).status_code == 200, who
    for who in ("dt", "ct.vt"):
        assert pay.as_(who).get(pay.url("/payments")).status_code == 403, who
    for who in ("pm", "tgd", "kt", "mh"):
        c = pay.as_(who)
        assert c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "NTP", "contract_id": pay.contract}).status_code == 403, who
    flags = pay.as_("qs").get(pay.url("/payments")).json()["can_create"]
    assert flags == {"NTP": True, "BCH": True, "MH": False}
    assert pay.as_("mh").get(pay.url("/payments")).json()["can_create"] == {"NTP": False, "BCH": False, "MH": True}
    other = make_project("O-17", "Du an khac")
    grant(make_user("out17@azb.test", full_name="out"), "QS", other)
    c = login_as("out17@azb.test")
    assert c.get(pay.url("/payments")).status_code == 404 and c.get(pay.url(f"/payments/{pid}")).status_code == 404
    assert c.get(pay.url(f"/payments/{pid}/docs/1/download")).status_code == 404


# ---------- TC13 ----------

def test_tc13_closed_project_and_trash(pay, app):
    c = pay.as_("qs")
    p = mk(c, pay)
    assert c.post(pay.url(f"/payments/{p['id']}/remove"), headers=c.csrf, json={"reason": "lap nham"}).status_code == 200
    assert c.get(pay.url(f"/payments/{p['id']}")).status_code == 404 and c.get(pay.url("/payments")).json()["items"] == []
    with session_scope(app.state.session_factory) as db:
        assert db.get(Payment, p["id"]).deleted_at is not None
        admin = db.scalar(select(User).where(User.email == "admin@azb.test"))
        trash.restore(db, admin, load_access(db, admin), "payment", p["id"])
    again = mk(c, pay, expect=409)
    assert again["code"] == "payment_pending"                                                          # bản khôi phục là nháp, chặn đợt mới
    pay.set_status("DONG")
    assert mk(c, pay, expect=409)["code"] == "project_closed"
    assert c.patch(pay.url(f"/payments/{p['id']}"), headers=c.csrf, json={"note": "x"}).status_code == 409
    assert c.get(pay.url(f"/payments/{p['id']}")).status_code == 200


# ---------- TC15 ----------

def test_tc15_last_approved_total(pay, app):
    with session_scope(app.state.session_factory) as db:
        assert svc.last_approved_total(db, pay.contract) == 0
    pid = ready_ntp(pay)
    with session_scope(app.state.session_factory) as db:
        assert svc.last_approved_total(db, pay.contract) == 0                                          # chưa duyệt thì không tính
    approve(pay, pid)
    with session_scope(app.state.session_factory) as db:
        assert svc.last_approved_total(db, pay.contract) == 21_186_000


# ---------- nhật ký ----------

def test_audit_of_payment_flow(pay, app):
    c = pay.as_("qs")
    p = mk(c, pay)
    post(c, pay, p["id"], "/load-bill")
    l = get(c, pay, p["id"])["lines"][3]
    c.patch(pay.url(f"/payments/{p['id']}/lines/{l['id']}"), headers=c.csrf, json={"wqty": "1", "version": l["version"]})
    post(c, pay, p["id"], "/lines", {"seq": "7", "item": "x", "cqty": "1", "price": 1, "wqty": "1"})
    c.patch(pay.url(f"/payments/{p['id']}"), headers=c.csrf, json={"note": "n", "version": get(c, pay, p["id"])["version"]})
    c.post(pay.url(f"/payments/{p['id']}/docs"), headers=c.csrf, data={"kind": "TAI_LIEU"}, files={"file": ("a.pdf", pdf_bytes(), "application/pdf")})
    notice(c, pay, p["id"])
    approve(pay, p["id"])
    mh = pay.as_("mh")
    q = mh.post(pay.url("/payments"), headers=mh.csrf, json={"kind": "MH", "package": "XD"}).json()["item"]
    line = post(mh, pay, q["id"], "/lines", {"seq": "1", "item": "x", "amount": 1})["lines"][0]
    mh.post(pay.url(f"/payments/{q['id']}/lines/{line['id']}/remove"), headers=mh.csrf)
    pre = do_import(mh, pay, q["id"], xlsx([("2", "Nhap", 5, "")], DETAIL_HEAD))
    do_import(mh, pay, q["id"], xlsx([("2", "Nhap", 5, "")], DETAIL_HEAD), "commit", pre["sha256"])
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)))
    assert {"payment.create", "payment.bill_load", "payment.line_update", "payment.line_create", "payment.update", "payment.doc_add", "approval.start", "approval.approve",
            "payment.line_remove", "import.payment_lines"} <= actions
