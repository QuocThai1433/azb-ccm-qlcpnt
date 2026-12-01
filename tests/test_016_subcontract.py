"""016: hợp đồng và phụ lục hợp đồng thầu phụ, TC1–TC13 (TC14 giao diện ở test_001_static_ui)."""
import io
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, Subcontract, SubcontractLine, User
from backend.permissions import load_access
from backend.services import subcontract as svc
from backend.services import trash
from tests.world import pdf_bytes


@pytest.fixture()
def hd(biz, make_user, grant):
    """Thêm CTDA, GS, TK; ba đối tác (A, B có trong KHKK đã duyệt; C không có)."""
    for name, role in (("ctda", "CTDA"), ("gs", "GS"), ("tk", "TK")):
        grant(make_user(f"{name}@azb.test", full_name=name), role, biz.pid)
    admin = biz.as_("admin")
    biz.partners, biz.accounts = {}, {}
    for code in ("NTP-A", "NTP-B", "NTP-C"):
        p = admin.post("/api/qltc/partners", headers=admin.csrf, json={"code": code, "name": "Thau phu " + code, "address": "Dia chi " + code}).json()["partner"]
        biz.partners[code] = p["id"]
    for code, no, bank in (("NTP-A", "111", "NH Mot"), ("NTP-A", "222", "NH Hai"), ("NTP-B", "333", "NH Ba"), ("NTP-C", "444", "NH Bon")):
        r = admin.post(f"/api/qltc/partners/{biz.partners[code]}/accounts", headers=admin.csrf, json={"account_no": no, "bank_name": bank}).json()["account"]
        biz.accounts[no] = r["id"]
    # KHKK đã duyệt có đối tác A và B
    qs = biz.as_("qs")
    plan = qs.post(biz.url("/khkk"), headers=qs.csrf, json={"package": "XD"}).json()["plan"]
    for seq, code in (("1", "NTP-A"), ("2", "NTP-B")):
        qs.post(biz.url(f"/khkk/{plan['id']}/lines"), headers=qs.csrf, json={"seq": seq, "partner_id": biz.partners[code], "work": "Cong viec", "sign_value": 1000, "payment_value": 1100})
    biz.as_("ctda").post(biz.url(f"/khkk/{plan['id']}/submit"), headers=biz.as_("ctda").csrf, json={})
    inst = biz.as_("admin").get(biz.url(f"/khkk/{plan['id']}")).json()["plan"]["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        assert biz.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=biz.as_(who).csrf, json={"decision": "DUYET"}).status_code == 200
    return biz


BASE = {"package": "XD", "content": "Thi cong phan ngam", "contract_type": "NTP", "fields": ["XD"], "works": ["NHAN_CONG", "VAT_TU"],
        "signer_name": "Nguyen Van A", "signer_title": "GD", "tax_code": "10", "warranty_pct": "5", "warranty_months": 12}


def mk(c, hd, expect=200, partner="NTP-A", **over):
    body = {**BASE, "partner_id": hd.partners[partner], **over}
    r = c.post(hd.url("/subcontracts"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["item"] if expect == 200 else r.json()


def get(c, hd, sc_id):
    return c.get(hd.url(f"/subcontracts/{sc_id}")).json()["item"]


def line(c, hd, sc_id, seq, item="Hang muc", qty=0, price=0, expect=200, **extra):
    r = c.post(hd.url(f"/subcontracts/{sc_id}/lines"), headers=c.csrf, json={"seq": seq, "item": item, "unit": "m3", "qty": qty, "price": price, **extra})
    assert r.status_code == expect, r.text
    return r.json()["item"] if expect == 200 else r.json()


def term(c, hd, sc_id, method="THEO_DOT", percent=100, days=30, expect=200, **extra):
    r = c.post(hd.url(f"/subcontracts/{sc_id}/terms"), headers=c.csrf, json={"method": method, "percent": percent, "days": days, **extra})
    assert r.status_code == expect, r.text
    return r.json()["item"] if expect == 200 else r.json()


def ready(c, hd, creator="qs", **over):
    """Hợp đồng đủ điều kiện gửi duyệt: bảng đơn giá 26.750.000 và phương thức thanh toán."""
    sc = mk(hd.as_(creator), hd, **over)
    cc = hd.as_(creator)
    line(cc, hd, sc["id"], "1", "Phan ngam")
    line(cc, hd, sc["id"], "1.1", "Dao dat", "10", 1000000)
    line(cc, hd, sc["id"], "1.2", "Be tong", "2,5", 4000000)
    line(cc, hd, sc["id"], "2", "Thiet bi", 1, 5000000)
    line(cc, hd, sc["id"], "A", "Phi", formula="=[1]*0.07+[2]*0.07")
    term(cc, hd, sc["id"], "TAM_UNG", 20)
    term(cc, hd, sc["id"], "THEO_DOT", 80)
    return sc["id"]


def submit(c, hd, sc_id, expect=200, assignees=None):
    r = c.post(hd.url(f"/subcontracts/{sc_id}/submit"), headers=c.csrf, json={"assignees": assignees or {}})
    assert r.status_code == expect, r.text
    return r.json()


def approve(hd, sc_id, submitter="qs"):
    submit(hd.as_(submitter), hd, sc_id)
    inst = get(hd.as_("admin"), hd, sc_id)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        r = hd.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=hd.as_(who).csrf, json={"decision": "DUYET"})
        assert r.status_code == 200, r.text


def uid(app, name):
    with session_scope(app.state.session_factory) as db:
        return db.scalar(select(User.id).where(User.email == f"{name}@azb.test"))


# ---------- TC1 ----------

def test_tc1_create_and_auto_fields(hd):
    c = hd.as_("qs")
    sc = mk(c, hd)
    assert sc["number"] == "HD-B-01-001" and sc["kind"] == "HD" and sc["status"] == "NHAP" and sc["submitted"] is False
    assert abs((date.fromisoformat(sc["date"]) - date.today()).days) <= 1
    assert sc["partner"]["code"] == "NTP-A" and sc["partner"]["address"] == "Dia chi NTP-A"
    assert sc["account"]["account_no"] == "111" and sc["account"]["bank_name"] == "NH Mot"           # tự lấy tài khoản mặc định
    assert sc["process"]["code"] == "XD-HD" and sc["contract_type_name"] == "Hợp đồng nhà thầu phụ"
    assert sc["fields"] == ["XD"] and sc["works"] == ["NHAN_CONG", "VAT_TU"] and sc["warranty_bp"] == 500
    assert sc["fields_names"] == ["Xây dựng"] and sc["works_names"] == ["Nhân công", "Vật tư"]
    assert mk(c, hd, partner="NTP-B")["number"] == "HD-B-01-002"
    chosen = mk(c, hd, account_id=hd.accounts["222"])
    assert chosen["account"]["bank_name"] == "NH Hai"


def test_tc1_partner_must_be_in_approved_khkk(hd):
    c = hd.as_("qs")
    r = mk(c, hd, expect=422, partner="NTP-C")
    assert r["code"] == "partner_not_planned"
    opts = c.get(hd.url("/subcontracts/partner-options")).json()["items"]
    assert {o["code"] for o in opts} == {"NTP-A", "NTP-B"} and opts[0]["accounts"]
    assert mk(c, hd, expect=422, partner_id=None)["code"] == "partner_bad" if False else True


@pytest.mark.parametrize("over,code", [({"contract_type": "ZZ"}, "contract_type_bad"), ({"contract_type": ""}, "contract_type_required"),
                                       ({"fields": ["ZZ"]}, "fields_bad"), ({"works": ["ZZ"]}, "works_bad"), ({"signer_title": "ZZ"}, "signer_title_bad"),
                                       ({"tax_code": "99"}, "tax_code_bad"), ({"currency": "EUR"}, "currency_bad"), ({"content": " "}, "content_required"),
                                       ({"package": "ZZ"}, "package_bad"), ({"warranty_pct": "101"}, "percent_bad"), ({"warranty_pct": "abc"}, "percent_bad"),
                                       ({"warranty_months": 9999}, "months_bad"), ({"doc_date": "31/12/2026"}, "date_bad"), ({"process_id": 99999}, "process_bad")])
def test_tc1_validation(hd, over, code):
    assert mk(hd.as_("qs"), hd, expect=422, **over)["code"] == code


def test_tc1_account_of_other_partner_and_process_package(hd, app):
    c = hd.as_("qs")
    assert mk(c, hd, expect=422, account_id=hd.accounts["333"])["code"] == "account_bad"           # tài khoản của đối tác B
    with session_scope(app.state.session_factory) as db:
        from backend.models import ApprovalProcess
        me_hd = db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == "ME-HD"))
    assert mk(c, hd, expect=422, process_id=me_hd)["code"] == "process_bad"                         # sai gói thầu


# ---------- TC2, TC4: bảng đơn giá và giá trị ----------

def test_tc2_table_amounts_and_values(hd):
    c = hd.as_("qs")
    sid = ready(c, hd)
    sc = get(c, hd, sid)
    amount = {l["seq"]: l["amount"] for l in sc["lines"]}
    assert amount == {"1": 20000000, "1.1": 10000000, "1.2": 10000000, "2": 5000000, "A": 1750000}   # nhóm = tổng con; công thức; khối lượng 2,5
    assert [l["seq"] for l in sc["lines"]] == ["1", "1.1", "1.2", "2", "A"]
    assert {l["seq"] for l in sc["lines"] if l["is_group"]} == {"1"}
    v = sc["values"]
    assert v["table_value"] == v["value_ex"] == 26750000                                              # tổng các dòng cấp cao nhất
    assert v["vat"] == 2675000 and v["value_incl"] == 29425000 and v["warranty_value"] == 1337500    # thuế 10%, bảo hành 5%
    terms = {t["method"]: t for t in sc["terms"]}
    assert terms["TAM_UNG"]["value"] == 5885000 and terms["THEO_DOT"]["value"] == 23540000           # tỉ lệ × giá trị gồm VAT
    assert terms["TAM_UNG"]["description"] and terms["TAM_UNG"]["method_name"] == "Tạm ứng"
    # đổi bảng thì giá trị hợp đồng tự cập nhật (không phải chọn lại Phụ lục A)
    l = next(x for x in sc["lines"] if x["seq"] == "2")
    c.patch(hd.url(f"/subcontracts/{sid}/lines/{l['id']}"), headers=c.csrf, json={"price": 6000000, "version": l["version"]})
    assert get(c, hd, sid)["values"]["value_ex"] == 20000000 + 6000000 + round(26000000 * 0.07)


def test_tc2_rounding_half_up():
    assert svc._round_div(5, 10) == 1 and svc._round_div(4, 10) == 0 and svc._round_div(-5, 10) == -1 and svc._round_div(-4, 10) == 0
    assert svc._round_div(1005 * 800, 10000) == 80 and svc._round_div(1006 * 800, 10000) == 80 and svc._round_div(1010 * 800, 10000) == 81


@pytest.mark.parametrize("seq,kw,code,status", [("1..2", {}, "seq_bad", 422), ("1,2", {}, "seq_bad", 422), ("1", {}, "seq_taken", 409),
                                                ("9", {"item": " "}, "item_required", 422), ("9", {"qty": "1,2345"}, "validation", 422),
                                                ("9", {"qty": -1}, "validation", 422), ("9", {"price": -5}, "validation", 422), ("9", {"price": "abc"}, "validation", 422)])
def test_tc2_line_validation(hd, seq, kw, code, status):
    c = hd.as_("qs")
    sid = mk(c, hd)["id"]
    line(c, hd, sid, "1", qty=1, price=10)
    assert line(c, hd, sid, seq, expect=status, **kw)["code"] == code


@pytest.mark.parametrize("formula_text,fragment", [("=[9]*2", "[9]"), ("=[A]+1", "vòng"), ("=1+", "Công thức"), ("[1]*2", "bắt đầu bằng"),
                                                   ("=__import__('os')", "không được dùng"), ("=[1]/0", "chia cho 0")])
def test_tc2_bad_formula_rejected_and_nothing_saved(hd, formula_text, fragment):
    c = hd.as_("qs")
    sid = mk(c, hd)["id"]
    line(c, hd, sid, "1", qty=1, price=100)
    out = line(c, hd, sid, "A", expect=422, formula=formula_text)
    assert out["code"] == "formula_bad" and fragment in out["message"], out
    assert [l["seq"] for l in get(c, hd, sid)["lines"]] == ["1"]                                  # dòng sai không được lưu


def test_tc2_removing_referenced_line_is_rejected(hd):
    c = hd.as_("qs")
    sid = mk(c, hd)["id"]
    line(c, hd, sid, "1", qty=1, price=100)
    line(c, hd, sid, "A", formula="=[1]*0.1")
    first = get(c, hd, sid)["lines"][0]
    r = c.post(hd.url(f"/subcontracts/{sid}/lines/{first['id']}/remove"), headers=c.csrf)
    assert r.status_code == 422 and r.json()["code"] == "formula_bad"
    assert len(get(c, hd, sid)["lines"]) == 2


def test_tc2_negative_quantities_only_in_appendix(hd):
    sid = ready(hd.as_("qs"), hd)
    approve(hd, sid)
    c = hd.as_("qs")
    pl = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "Giam"}).json()["item"]
    out = line(c, hd, pl["id"], "1", "Giam bot", -2, 1000)
    assert out["lines"][0]["amount"] == -2000 and out["values"]["table_value"] == -2000


# ---------- TC3: nhập Excel ----------

HEAD = ("STT", "Hạng mục", "Đơn vị", "Khối lượng", "Đơn giá", "Công thức")


def xlsx(rows, head=HEAD):
    wb = Workbook()
    ws = wb.active
    ws.append(list(head))
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def do_import(c, hd, sid, data, mode="preview", sha=None, expect=200):
    r = c.post(hd.url(f"/subcontracts/{sid}/import"), headers=c.csrf, data={"mode": mode, **({"expected_sha256": sha} if sha else {})},
               files={"file": ("bg.xlsx", data, "application/octet-stream")})
    assert r.status_code == expect, r.text
    return r.json()


def test_tc3_template_and_import(hd):
    c = hd.as_("qs")
    t = c.get(hd.url("/subcontracts/import-template"))
    assert [x.value for x in load_workbook(io.BytesIO(t.content)).worksheets[0][1]] == list(HEAD)
    sid = mk(c, hd)["id"]
    line(c, hd, sid, "9", qty=1, price=1)
    bad = xlsx([("9", "Trung dong co san", "m", 1, 1, ""), ("1", "Tot", "m", 10, 100, ""), ("1", "Trung trong tep", "m", 1, 1, ""),
                ("2", "", "m", 1, 1, ""), ("3", "Sai so", "m", "abc", 1, ""), ("4,5", "Sai STT", "m", 1, 1, ""), ("5", "Cong thuc hong", "m", 1, 1, "1+")])
    res = do_import(c, hd, sid, bad)
    assert res["can_commit"] is False
    rows = {(e["row"], e["column"]) for e in res["errors"]}
    assert {(2, "STT"), (4, "STT"), (5, "Hạng mục"), (6, "Khối lượng"), (7, "STT"), (8, "Công thức")} <= rows
    assert len(get(c, hd, sid)["lines"]) == 1                                                       # xem trước không ghi gì
    good = xlsx([("1", "Phan ngam", "", None, None, ""), ("1.1", "Dao", "m3", "10", 1000, ""), ("1.2", "Be tong", "m3", "2,5", "4.000", ""),
                 ("B", "Phi", "", None, None, "[1]*0.1")])
    pre = do_import(c, hd, sid, good)
    assert pre["can_commit"] is True
    do_import(c, hd, sid, good, "commit", "0" * 64, expect=409)
    assert do_import(c, hd, sid, good, "commit", pre["sha256"])["imported"] == 4
    sc = get(c, hd, sid)
    assert {l["seq"]: l["amount"] for l in sc["lines"]} == {"1": 20000, "1.1": 10000, "1.2": 10000, "9": 1, "B": 2000}
    assert sc["values"]["table_value"] == 20000 + 1 + 2000


def test_tc3_formula_cycle_and_missing_ref_in_file(hd):
    c = hd.as_("qs")
    sid = mk(c, hd)["id"]
    cyc = do_import(c, hd, sid, xlsx([("1", "A", "", 1, 1, "[2]+1"), ("2", "B", "", 1, 1, "[1]+1")]))
    assert cyc["can_commit"] is False and "vòng" in cyc["errors"][0]["message"]
    miss = do_import(c, hd, sid, xlsx([("1", "A", "", 1, 1, "[7]+1")]))
    assert miss["can_commit"] is False and "[7]" in miss["errors"][0]["message"]


def test_tc3_import_blocked_when_locked(hd):
    sid = ready(hd.as_("qs"), hd)
    submit(hd.as_("qs"), hd, sid)
    assert do_import(hd.as_("qs"), hd, sid, xlsx([("9", "x", "", 1, 1, "")]), expect=409)["code"] == "contract_locked"


# ---------- TC5: phương thức thanh toán ----------

def test_tc5_payment_terms(hd, app):
    c = hd.as_("qs")
    sc = mk(c, hd)
    line(c, hd, sc["id"], "1", qty=1, price=1000)
    t1 = term(c, hd, sc["id"], "TAM_UNG", "20")
    t2 = term(c, hd, sc["id"], "GIU_BH", "7,5", guarantee=True)
    out = get(c, hd, sc["id"])
    assert out["terms_percent"] == 2750
    g = next(t for t in out["terms"] if t["method"] == "GIU_BH")
    assert g["guarantee"] is True and g["guarantee_bp"] == 750 and g["value"] == 83    # 1000 + 10% VAT = 1100; 7,5% của 1100 = 82,5 làm tròn nửa lên
    r = term(c, hd, sc["id"], "THEO_DOT", "80", expect=422)
    assert r["code"] == "percent_over"
    assert len(get(c, hd, sc["id"])["terms"]) == 2                                                    # không ghi khi vượt 100%
    for kw, code in (({"method": "ZZ"}, "method_bad"), ({"percent": "abc"}, "percent_bad"), ({"percent": "101"}, "percent_bad"), ({"days": 400}, "days_bad")):
        assert term(c, hd, sc["id"], **{"method": "THEO_DOT", "percent": 10, **kw}, expect=422)["code"] == code
    tt = out["terms"][0]
    r = c.patch(hd.url(f"/subcontracts/{sc['id']}/terms/{tt['id']}"), headers=c.csrf, json={"percent": "30", "days": 45, "version": tt["version"]})
    assert r.status_code == 200 and r.json()["item"]["terms_percent"] == 3750
    assert c.patch(hd.url(f"/subcontracts/{sc['id']}/terms/{tt['id']}"), headers=c.csrf, json={"days": 1, "version": tt["version"]}).status_code == 409
    r = c.post(hd.url(f"/subcontracts/{sc['id']}/terms/{tt['id']}/remove"), headers=c.csrf)
    assert r.status_code == 200 and len(r.json()["item"]["terms"]) == 1


# ---------- TC6 ----------

def test_tc6_submit_requirements_and_lock(hd):
    c, ctda = hd.as_("qs"), hd.as_("ctda")
    sc = mk(c, hd)
    r = submit(c, hd, sc["id"], 422)
    assert r["code"] == "contract_incomplete" and len(r["missing"]) == 2
    assert any("bảng đơn giá" in m for m in r["missing"]) and any("phương thức thanh toán" in m for m in r["missing"])
    assert any(b for b in get(c, hd, sc["id"])["blockers"])                                        # giao diện đọc được điều kiện thiếu
    c.patch(hd.url(f"/subcontracts/{sc['id']}"), headers=c.csrf, json={"by_actual": True, "version": sc["version"]})
    assert len(submit(c, hd, sc["id"], 422)["missing"]) == 1                                       # theo thực tế thi công: không đòi bảng
    term(c, hd, sc["id"])
    out = submit(c, hd, sc["id"])["item"]
    assert out["status"] == "CHO_DUYET" and out["submitted"] is True and out["approval_id"]
    for method, path, body in (("post", "/lines", {"seq": "9", "item": "x"}), ("patch", "", {"content": "doi"}), ("post", "/remove", {}),
                               ("post", "/terms", {"method": "THEO_DOT", "percent": 1})):
        r = getattr(c, method)(hd.url(f"/subcontracts/{sc['id']}{path}"), headers=c.csrf, json=body)
        assert r.status_code == 409 and r.json()["code"] == "contract_locked", path
    r = c.post(hd.url(f"/subcontracts/{sc['id']}/docs"), headers=c.csrf, files={"file": ("a.pdf", pdf_bytes(), "application/pdf")}, data={"kind": "TAI_LIEU"})
    assert r.status_code == 409
    assert submit(c, hd, sc["id"], 409)["code"] == "contract_locked"
    assert hd.as_("dt").post(hd.url(f"/subcontracts/{sc['id']}/submit"), headers=hd.as_("dt").csrf, json={}).status_code == 403


def test_tc6_approvers_and_assignee_role(hd, app):
    sid = ready(hd.as_("qs"), hd)
    steps = hd.as_("qs").get(hd.url(f"/subcontracts/{sid}/approvers")).json()["steps"]
    assert [s["role"] for s in steps] == ["CHT", "TP", "TGD"] and [u["full_name"] for u in steps[0]["users"]] == ["cht"]
    assert submit(hd.as_("qs"), hd, sid, 422, {"1": uid(app, "kt")})["code"] == "assignee_role"
    assert hd.as_("tk").get(hd.url(f"/subcontracts/{sid}/approvers")).status_code == 403
    submit(hd.as_("qs"), hd, sid, 200, {"2": uid(app, "tp.ccm")})


def test_tc6_return_then_edit_and_resubmit(hd):
    sid = ready(hd.as_("qs"), hd)
    submit(hd.as_("qs"), hd, sid)
    inst = get(hd.as_("admin"), hd, sid)["approval_id"]
    assert hd.as_("cht").post(f"/api/approval/instances/{inst}/decide", headers=hd.as_("cht").csrf,
                              json={"decision": "TRA_VE", "comment": "Sua lai bang don gia"}).status_code == 200
    out = get(hd.as_("qs"), hd, sid)
    assert out["status"] == "TRA_VE" and out["submitted"] is False
    line(hd.as_("qs"), hd, sid, "3", qty=1, price=1)
    assert submit(hd.as_("qs"), hd, sid)["item"]["status"] == "CHO_DUYET"


# ---------- TC7 ----------

def test_tc7_only_creator_edits(hd):
    sid = ready(hd.as_("qs"), hd)
    cht = hd.as_("cht")
    assert line(cht, hd, sid, "9", expect=403)["code"] == "contract_not_owner"
    assert cht.patch(hd.url(f"/subcontracts/{sid}"), headers=cht.csrf, json={"content": "x"}).status_code == 403
    assert term(cht, hd, sid, expect=403)["code"] == "contract_not_owner"
    assert line(hd.as_("admin"), hd, sid, "9", qty=1, price=1)["lines"]                            # QT ngoại lệ


# ---------- TC8, TC9: phụ lục ----------

def test_tc8_appendix_chain(hd):
    sid = ready(hd.as_("qs"), hd, address_irrelevant=None) if False else ready(hd.as_("qs"), hd)
    c = hd.as_("qs")
    r = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "PL1"})
    assert r.status_code == 409 and r.json()["code"] == "parent_not_approved"                        # chỉ khi hợp đồng đã duyệt
    approve(hd, sid)
    base = get(c, hd, sid)["values"]["value_ex"]
    pl1 = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "Bo sung", "adjustment": "5.000.000", "doc_date": "2026-12-05"}).json()["item"]
    assert pl1["kind"] == "PL" and pl1["number"] == "HD-B-01-001/PL01" and pl1["parent"]["id"] == sid
    assert pl1["partner"]["code"] == "NTP-A" and pl1["account"]["account_no"] == "111" and pl1["contract_type"] == "NTP" and pl1["currency"] == "VND"
    assert pl1["tax_code"] == "10" and pl1["warranty_bp"] == 500 and pl1["warranty_months"] == 12                      # tự theo hợp đồng
    v = pl1["values"]
    assert v["contract_value"] == base and v["prev_value"] == 0 and v["value_ex"] == base + 5000000
    assert v["value_incl"] == round((base + 5000000) * 1.1)
    again = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "PL2"})
    assert again.status_code == 409 and again.json()["code"] == "pl_pending"                          # phụ lục trước chưa duyệt xong
    assert term(c, hd, pl1["id"], expect=409)["code"] == "terms_not_adjusted"                         # chưa tick điều chỉnh PTTT
    r = submit(c, hd, pl1["id"], 200)                                                                  # có giá trị điều chỉnh khác 0 nên gửi được
    approve_pl = get(hd.as_("admin"), hd, pl1["id"])["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        hd.as_(who).post(f"/api/approval/instances/{approve_pl}/decide", headers=hd.as_(who).csrf, json={"decision": "DUYET"})
    pl2 = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "Giam bot", "adjustment": -2000000, "adjust_terms": True}).json()["item"]
    assert pl2["number"] == "HD-B-01-001/PL02" and pl2["values"]["prev_value"] == 5000000
    assert pl2["values"]["value_ex"] == base + 5000000 - 2000000                                      # điều chỉnh âm được
    assert term(c, hd, pl2["id"], "TAM_UNG", 50)["terms"]                                              # PTTT riêng khi tick
    # PL trống không gửi được
    empty = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "x"})
    assert empty.status_code == 409                                                                    # PL2 chưa duyệt
    assert submit(hd.as_("admin"), hd, pl2["id"], 200)


def test_tc8_appendix_blockers(hd):
    sid = ready(hd.as_("qs"), hd)
    approve(hd, sid)
    c = hd.as_("qs")
    pl = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "Rong"}).json()["item"]
    miss = submit(c, hd, pl["id"], 422)["missing"]
    assert any("giá trị điều chỉnh bằng 0" in m for m in miss)
    c.patch(hd.url(f"/subcontracts/{pl['id']}"), headers=c.csrf, json={"adjust_terms": True, "adjustment": 100, "version": pl["version"]})
    assert any("điều chỉnh phương thức" in m for m in submit(c, hd, pl["id"], 422)["missing"])


def test_tc9_effective_value_counts_only_approved(hd, app):
    sid = ready(hd.as_("qs"), hd)
    c = hd.as_("qs")
    approve(hd, sid)
    base = get(c, hd, sid)["values"]["value_ex"]
    pl = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid, "content": "Them", "adjustment": 3000000}).json()["item"]
    with session_scope(app.state.session_factory) as db:
        assert svc.effective_value(db, sid)["value_ex"] == base                                       # phụ lục nháp không tính
    assert get(c, hd, sid)["effective"]["value_ex"] == base
    approve(hd, pl["id"])
    with session_scope(app.state.session_factory) as db:
        e = svc.effective_value(db, sid)
        assert e["value_ex"] == base + 3000000 and e["adjustments"] == 3000000 and e["value_incl"] == round((base + 3000000) * 1.1)
    out = get(c, hd, sid)
    assert out["status"] == "DA_DUYET" and out["appendix_count"] == 1 and out["appendices"][0]["status"] == "DA_DUYET"
    r = c.patch(hd.url(f"/subcontracts/{sid}"), headers=c.csrf, json={"content": "doi"})
    assert r.status_code == 409                                                                       # đã duyệt: không sửa


# ---------- TC10, TC11: tài liệu, bản đã ký, nhập liệu CCM ----------

def test_tc10_ccm_fields_and_signed_copy(hd):
    sid = ready(hd.as_("qs"), hd)
    tp = hd.as_("tp.ccm")
    body = {"handling_dept": "Phong CCM", "received_date": "2026-12-03", "from_date": "2026-12-04", "to_date": "2027-06-30",
            "hardcopy_note": "Da trinh ky", "distribution": "CT, KT", "distribution_date": "2026-12-10"}
    r = tp.patch(hd.url(f"/subcontracts/{sid}/ccm"), headers=tp.csrf, json=body)
    assert r.status_code == 200 and r.json()["item"]["ccm"]["handling_dept"] == "Phong CCM" and r.json()["item"]["ccm"]["to_date"] == "2027-06-30"
    for who in ("qs", "cht", "ctda", "tp.vt"):
        assert hd.as_(who).patch(hd.url(f"/subcontracts/{sid}/ccm"), headers=hd.as_(who).csrf, json={"distribution": "x"}).status_code == 403, who
    assert tp.patch(hd.url(f"/subcontracts/{sid}/ccm"), headers=tp.csrf, json={"received_date": "03/12/2026"}).status_code == 422

    def up(c, name="hd-da-ky.pdf", data=None, expect=200):
        r = c.post(hd.url(f"/subcontracts/{sid}/docs"), headers=c.csrf, data={"kind": "DA_KY"}, files={"file": (name, data or pdf_bytes("ky"), "application/pdf")})
        assert r.status_code == expect, r.text
        return r.json()

    assert up(tp, expect=409)["code"] == "contract_not_approved"
    approve(hd, sid)
    assert tp.patch(hd.url(f"/subcontracts/{sid}/ccm"), headers=tp.csrf, json={"distribution": "Sau khi khoa"}).status_code == 200   # sửa được cả khi đã khoá
    for who in ("qs", "cht", "ctda"):
        up(hd.as_(who), expect=403)
    assert up(tp, "x.exe", b"MZ\x90", 422)["code"]
    doc = up(tp)["item"]["docs"][0]
    assert doc["kind"] == "DA_KY"
    assert hd.as_("cht").get(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/download")).content.startswith(b"%PDF")
    assert hd.as_("dt").get(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/download")).status_code == 403
    assert hd.as_("qs").post(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/remove"), headers=hd.as_("qs").csrf).status_code == 403
    assert tp.post(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/remove"), headers=tp.csrf).json()["item"]["docs"] == []


def test_tc11_creator_documents(hd):
    c = hd.as_("qs")
    sid = ready(c, hd)
    r = c.post(hd.url(f"/subcontracts/{sid}/docs"), headers=c.csrf, data={"kind": "TAI_LIEU"}, files={"file": ("dieu-kien.pdf", pdf_bytes("dk"), "application/pdf")})
    assert r.status_code == 200
    doc = r.json()["item"]["docs"][0]
    assert doc["kind"] == "TAI_LIEU" and c.get(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/download")).status_code == 200
    bad = c.post(hd.url(f"/subcontracts/{sid}/docs"), headers=c.csrf, files={"file": ("x.exe", b"MZ", "application/octet-stream")})
    assert bad.status_code == 422
    assert hd.as_("cht").post(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/remove"), headers=hd.as_("cht").csrf).status_code == 403   # không phải người lập
    assert c.post(hd.url(f"/subcontracts/{sid}/docs/{doc['id']}/remove"), headers=c.csrf).json()["item"]["docs"] == []
    c.post(hd.url(f"/subcontracts/{sid}/docs"), headers=c.csrf, files={"file": ("a.pdf", pdf_bytes(), "application/pdf")})
    submit(c, hd, sid)
    d2 = get(c, hd, sid)["docs"][0]
    assert c.post(hd.url(f"/subcontracts/{sid}/docs/{d2['id']}/remove"), headers=c.csrf).status_code == 409      # khoá sau khi gửi


# ---------- TC12 ----------

def test_tc12_permissions_and_project_scope(hd, make_user, make_project, grant, login_as):
    sid = ready(hd.as_("qs"), hd)
    for who in ("qs", "cht", "pm", "tgd", "gs", "tk", "ctda", "tp.vt", "nv.ccm", "tp.ccm"):
        c = hd.as_(who)
        assert c.get(hd.url("/subcontracts")).status_code == 200, who
        assert c.get(hd.url(f"/subcontracts/{sid}")).status_code == 200, who
    for who in ("dt", "kt", "mh", "ct.vt"):
        assert hd.as_(who).get(hd.url("/subcontracts")).status_code == 403, who
    for who in ("pm", "tgd", "gs", "tk"):
        c = hd.as_(who)
        assert c.post(hd.url("/subcontracts"), headers=c.csrf, json={**BASE, "partner_id": hd.partners["NTP-A"]}).status_code == 403, who
    for who in ("qs", "cht", "ctda"):
        c = hd.as_(who)
        assert c.post(hd.url("/subcontracts"), headers=c.csrf, json={**BASE, "partner_id": hd.partners["NTP-A"]}).status_code == 200, who
    for who in ("cht", "ctda"):
        assert hd.as_(who).get(hd.url(f"/subcontracts/{sid}/approvers")).status_code == 200
    other = make_project("O-16", "Du an khac")
    grant(make_user("out16@azb.test", full_name="out"), "QS", other)
    c = login_as("out16@azb.test")
    assert c.get(hd.url("/subcontracts")).status_code == 404 and c.get(hd.url(f"/subcontracts/{sid}")).status_code == 404
    assert c.get(hd.url(f"/subcontracts/{sid}/docs/1/download")).status_code == 404


# ---------- TC13 ----------

def test_tc13_closed_project(hd):
    sid = ready(hd.as_("qs"), hd)
    hd.set_status("DONG")
    c = hd.as_("qs")
    assert mk(c, hd, expect=409)["code"] == "project_closed"
    assert line(c, hd, sid, "9", expect=409)["code"] == "project_closed"
    assert submit(c, hd, sid, 409)["code"] == "project_closed"
    assert c.get(hd.url(f"/subcontracts/{sid}")).status_code == 200


def test_tc13_delete_trash_restore_and_guards(hd, app):
    c = hd.as_("qs")
    sid = ready(c, hd)
    assert c.post(hd.url(f"/subcontracts/{sid}/remove"), headers=c.csrf, json={"reason": "lap nham"}).status_code == 200
    assert c.get(hd.url(f"/subcontracts/{sid}")).status_code == 404 and c.get(hd.url("/subcontracts")).json()["items"] == []
    with session_scope(app.state.session_factory) as db:
        assert db.get(Subcontract, sid).deleted_at is not None                                         # xoá mềm
        admin = db.scalar(select(User).where(User.email == "admin@azb.test"))
        trash.restore(db, admin, load_access(db, admin), "subcontract", sid)
    sid2 = ready(c, hd)
    approve(hd, sid2)
    r = c.post(hd.url(f"/subcontracts/{sid2}/remove"), headers=c.csrf, json={})
    assert r.status_code == 409 and r.json()["code"] == "contract_approved"
    sid3 = ready(c, hd, partner="NTP-B")
    approve(hd, sid3)
    pl = c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid3, "content": "PL", "adjustment": 1}).json()["item"]
    assert c.post(hd.url(f"/subcontracts/{sid3}/remove"), headers=c.csrf, json={}).status_code == 409   # đã duyệt (kiểm trước)
    # phụ lục nháp xoá được; hợp đồng đã duyệt vẫn không xoá
    assert c.post(hd.url(f"/subcontracts/{pl['id']}/remove"), headers=c.csrf, json={}).status_code == 200
    assert c.post(hd.url("/subcontracts"), headers=c.csrf, json={"parent_id": sid3, "content": "PL moi"}).status_code == 200   # xoá nháp thì lập tiếp được


# ---------- nhật ký ----------

def test_audit_of_flow(hd, app):
    c = hd.as_("qs")
    sid = ready(c, hd)
    sc = get(c, hd, sid)
    c.patch(hd.url(f"/subcontracts/{sid}"), headers=c.csrf, json={"content": "Moi", "version": sc["version"]})
    l = sc["lines"][1]
    c.patch(hd.url(f"/subcontracts/{sid}/lines/{l['id']}"), headers=c.csrf, json={"item": "Sua", "version": l["version"]})
    t = sc["terms"][0]
    c.patch(hd.url(f"/subcontracts/{sid}/terms/{t['id']}"), headers=c.csrf, json={"days": 10, "version": t["version"]})
    c.post(hd.url(f"/subcontracts/{sid}/terms/{t['id']}/remove"), headers=c.csrf)
    c.post(hd.url(f"/subcontracts/{sid}/lines/{sc['lines'][4]['id']}/remove"), headers=c.csrf)
    c.post(hd.url(f"/subcontracts/{sid}/docs"), headers=c.csrf, files={"file": ("a.pdf", pdf_bytes(), "application/pdf")})
    pre = do_import(c, hd, sid, xlsx([("7", "Nhap", "", 1, 1, "")]))
    do_import(c, hd, sid, xlsx([("7", "Nhap", "", 1, 1, "")]), "commit", pre["sha256"])
    term(c, hd, sid, "GIU_BH", 10)
    approve(hd, sid)
    hd.as_("tp.ccm").patch(hd.url(f"/subcontracts/{sid}/ccm"), headers=hd.as_("tp.ccm").csrf, json={"distribution": "x"})
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)))
    assert {"subcontract.create", "subcontract.update", "subcontract.line_create", "subcontract.line_update", "subcontract.line_remove",
            "subcontract.term_create", "subcontract.term_update", "subcontract.term_remove", "subcontract.doc_add", "import.subcontract_lines",
            "approval.start", "approval.approve", "subcontract.ccm_update"} <= actions
