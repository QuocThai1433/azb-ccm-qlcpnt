"""015: kế hoạch doanh thu chi phí (BCTC), TC1–TC10 (TC11 giao diện ở test_001_static_ui)."""
import io

from openpyxl import Workbook, load_workbook

from backend.db import session_scope
from backend.services import profit_plan as svc
from tests.test_017_payment import pay  # noqa: F401  (fixture: dự án có CTDA, GS, TK, đối tác NTP-A/B/C)
from tests.test_010_b5 import pl, run  # noqa: F401  (fixtures: dự án đang thực hiện có Rev đã duyệt)
from tests.world import pdf_bytes

HEAD = ("STT", "Loại (DT hoặc CP)", "Mã đối tác", "Nội dung", "Giá trị", "Ghi chú")


def mk(c, w, expect=200, **over):
    r = c.post(w.url("/profit-plans"), headers=c.csrf, json={"package": "XD", "item": "Phần ngầm", **over})
    assert r.status_code == expect, r.text
    return r.json()["plan"] if expect == 200 else r.json()


def line(c, w, pid, seq, kind, value, expect=200, **extra):
    body = {"seq": seq, "kind": kind, "content": "Noi dung " + seq, "value": value, **extra}
    r = c.post(w.url(f"/profit-plans/{pid}/lines"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["plan"] if expect == 200 else r.json()


def get(c, w, pid):
    return c.get(w.url(f"/profit-plans/{pid}")).json()["plan"]


def submit(c, w, pid, expect=200):
    r = c.post(w.url(f"/profit-plans/{pid}/submit"), headers=c.csrf, json={"assignees": {}})
    assert r.status_code == expect, r.text
    return r.json()


def ready(w, creator="qs"):
    c = w.as_(creator)
    p = mk(c, w)
    line(c, w, p["id"], "1", "DT", 1_000_000_000)
    line(c, w, p["id"], "2", "CP", 600_000_000, partner_id=w.partners["NTP-A"])
    line(c, w, p["id"], "3", "CP", 250_000_000)
    return p["id"]


def approve(w, pid, submitter="ctda"):
    submit(w.as_(submitter), w, pid)
    inst = get(w.as_("admin"), w, pid)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        r = w.as_(who).post(f"/api/approval/instances/{inst}/decide", headers=w.as_(who).csrf, json={"decision": "DUYET"})
        assert r.status_code == 200, r.text


# ---------- TC1: hồ sơ và giá trị tự tính ----------

def test_tc1_create_and_totals(pay):
    c = pay.as_("qs")
    p = mk(c, pay)
    assert p["number"] == "BCTC-B-01-001" and p["revision"] == 1 and p["status"] == "NHAP" and p["item"] == "Phần ngầm" and p["process"]["code"] == "XD-BCTC"
    assert (p["revenue"], p["cost"], p["profit"], p["margin_bp"]) == (0, 0, 0, None)         # chưa có doanh thu: tỉ suất để trống, không chia 0
    pid = ready(pay)
    p = get(c, pay, pid)
    assert (p["revenue"], p["cost"], p["profit"], p["margin_bp"]) == (1_000_000_000, 850_000_000, 150_000_000, 1500)
    assert mk(c, pay, expect=422, item="")["code"] == "item_bad"
    assert mk(c, pay, expect=422, package="ZZ")["code"] == "package_bad"


def test_tc1_loss_margin_negative(pay):
    c = pay.as_("qs")
    p = mk(c, pay)
    line(c, pay, p["id"], "1", "DT", 3)
    p = line(c, pay, p["id"], "2", "CP", 5)
    assert p["profit"] == -2 and p["margin_bp"] == -6667                                      # -66,67%


# ---------- TC2: dòng ----------

def test_tc2_lines(pay):
    c = pay.as_("qs")
    pid = mk(c, pay)["id"]
    line(c, pay, pid, "1", "DT", 100, partner_id=pay.partners["NTP-A"])
    got = get(c, pay, pid)["lines"][0]
    assert got["partner_id"] is None                                                         # doanh thu không gắn đối tác
    assert line(c, pay, pid, "1", "CP", 1, expect=409)["code"] == "seq_taken"
    assert line(c, pay, pid, "x.", "CP", 1, expect=422)["code"] == "seq_bad"
    assert line(c, pay, pid, "2", "XX", 1, expect=422)["code"] == "kind_bad"
    assert line(c, pay, pid, "2", "CP", -5, expect=422)                                       # giá trị âm bị chặn
    assert line(c, pay, pid, "3", "CP", 1, expect=422, partner_id=999999)["code"] == "partner_bad"
    p = line(c, pay, pid, "10", "CP", 7, partner_id=pay.partners["NTP-B"])
    p = line(c, pay, pid, "2", "CP", 9)
    assert [l["seq"] for l in p["lines"]] == ["1", "2", "10"]                                # xếp theo STT, không theo chữ
    l = p["lines"][1]
    r = c.patch(pay.url(f"/profit-plans/{pid}/lines/{l['id']}"), headers=c.csrf, json={"value": 20, "version": l["version"]})
    assert r.status_code == 200 and r.json()["plan"]["cost"] == 27
    stale = c.patch(pay.url(f"/profit-plans/{pid}/lines/{l['id']}"), headers=c.csrf, json={"value": 1, "version": l["version"]})
    assert stale.status_code == 409
    assert c.post(pay.url(f"/profit-plans/{pid}/lines/{l['id']}/remove"), headers=c.csrf, json={}).status_code == 200
    assert get(c, pay, pid)["cost"] == 7


# ---------- TC3: nhập Excel ----------

def xlsx(rows):
    wb = Workbook()
    ws = wb.active
    ws.append(list(HEAD))
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def do_import(c, w, pid, data, mode="preview", sha=None, expect=200):
    r = c.post(w.url(f"/profit-plans/{pid}/import"), headers=c.csrf, data={"mode": mode, **({"expected_sha256": sha} if sha else {})},
               files={"file": ("bctc.xlsx", data, "application/octet-stream")})
    assert r.status_code == expect, r.text
    return r.json()


def test_tc3_template_and_import(pay):
    c = pay.as_("qs")
    t = c.get(pay.url("/profit-plans/import-template"))
    assert [x.value for x in load_workbook(io.BytesIO(t.content)).worksheets[0][1]] == list(HEAD)
    pid = mk(c, pay)["id"]
    line(c, pay, pid, "9", "DT", 1)
    bad = xlsx([("9", "DT", "", "Trung", 1, ""), ("1", "ZZ", "", "Sai loai", 1, ""), ("2", "CP", "KHONG-CO", "Sai doi tac", 1, ""), ("3", "CP", "", "", 1, ""), ("4", "CP", "", "Sai so", "abc", "")])
    res = do_import(c, pay, pid, bad)
    assert res["can_commit"] is False
    assert {(e["row"], e["column"]) for e in res["errors"]} >= {(2, "STT"), (3, "Loại"), (4, "Mã đối tác"), (5, "Nội dung"), (6, "Giá trị")}
    good = xlsx([("1", "DT", "", "Doanh thu A", "1.000", ""), ("2", "CP", "NTP-A", "Thi cong", "400", "ghi chu"), ("3", "CP", "", "Chi phi chung", "100", "")])
    pre = do_import(c, pay, pid, good)
    assert pre["can_commit"] is True
    assert do_import(c, pay, pid, good, "commit", pre["sha256"])["imported"] == 3
    p = get(c, pay, pid)
    assert p["revenue"] == 1001 and p["cost"] == 500 and {l["seq"]: l["partner_code"] for l in p["lines"]}["2"] == "NTP-A"


# ---------- TC4: gửi duyệt ----------

def test_tc4_submit_rules(pay):
    c = pay.as_("qs")
    pid = mk(c, pay)["id"]
    cht = pay.as_("cht")
    assert submit(cht, pay, pid, expect=422)["code"] == "bctc_no_lines"
    line(c, pay, pid, "1", "CP", 10)
    assert submit(cht, pay, pid, expect=422)["code"] == "bctc_no_revenue"
    line(c, pay, pid, "2", "DT", 50)
    assert submit(c, pay, pid, expect=403)["code"] == "forbidden"                             # QS không gửi duyệt BCTC, CHT gửi
    p = submit(cht, pay, pid)["plan"]
    assert p["status"] == "CHO_DUYET" and p["submitted"] is True


def test_tc4_locked_and_owner(pay):
    pid = ready(pay)
    other = pay.as_("tk")
    r = other.patch(pay.url(f"/profit-plans/{pid}"), headers=other.csrf, json={"note": "x", "version": get(other, pay, pid)["version"]})
    assert r.status_code == 403 and r.json()["code"] == "forbidden"                                 # TK không có quyền sửa
    c = pay.as_("qs")
    submit(pay.as_("cht"), pay, pid)
    r = c.patch(pay.url(f"/profit-plans/{pid}"), headers=c.csrf, json={"note": "x", "version": get(c, pay, pid)["version"]})
    assert r.status_code == 409 and r.json()["code"] == "bctc_locked"
    assert line(c, pay, pid, "9", "CP", 1, expect=409)["code"] == "bctc_locked"
    assert c.post(pay.url(f"/profit-plans/{pid}/remove"), headers=c.csrf, json={}).status_code == 409


def test_tc4_only_own_draft(pay):
    pid = ready(pay, creator="qs")
    cht = pay.as_("cht")                      # CHT có quyền sửa nhưng hồ sơ do QS lập
    r = cht.patch(pay.url(f"/profit-plans/{pid}"), headers=cht.csrf, json={"note": "x", "version": get(cht, pay, pid)["version"]})
    assert r.status_code == 403 and r.json()["code"] == "bctc_not_owner"


# ---------- TC5: duyệt, cập nhật bản ----------

def test_tc5_approve_and_revise(pay):
    pid = ready(pay)
    c = pay.as_("qs")
    assert c.post(pay.url(f"/profit-plans/{pid}/revise"), headers=c.csrf, json={}).status_code == 409      # chưa duyệt
    approve(pay, pid)
    assert get(pay.as_("admin"), pay, pid)["status"] == "DA_DUYET"
    new = c.post(pay.url(f"/profit-plans/{pid}/revise"), headers=c.csrf, json={}).json()["plan"]
    assert new["revision"] == 2 and new["number"] == "BCTC-B-01-001" and new["status"] == "NHAP" and new["line_count"] == 3 and new["revenue"] == 1_000_000_000
    again = c.post(pay.url(f"/profit-plans/{pid}/revise"), headers=c.csrf, json={})
    assert again.status_code == 409 and again.json()["code"] == "bctc_not_latest"                          # bản 1 không còn là bản mới nhất
    # sửa bản 2 không làm đổi bản 1
    line(c, pay, new["id"], "4", "DT", 5)
    assert get(c, pay, pid)["revenue"] == 1_000_000_000 and get(c, pay, new["id"])["revenue"] == 1_000_000_005


# ---------- TC6: bản đã ký ----------

def test_tc6_signed_copy(pay):
    pid = ready(pay)
    up = lambda who: pay.as_(who).post(pay.url(f"/profit-plans/{pid}/signed"), headers=pay.as_(who).csrf, files={"file": ("bctc.pdf", pdf_bytes("x"), "application/pdf")})
    assert up("tp.ccm").status_code == 409                                                                  # chưa duyệt
    approve(pay, pid)
    assert up("qs").status_code == 403
    r = up("tp.ccm")
    assert r.status_code == 200 and len(r.json()["plan"]["signed_files"]) == 1
    fid = r.json()["plan"]["signed_files"][0]["id"]
    assert pay.as_("qs").get(pay.url(f"/profit-plans/{pid}/signed/{fid}/download")).status_code == 200
    assert pay.as_("tp.ccm").post(pay.url(f"/profit-plans/{pid}/signed/{fid}/remove"), headers=pay.as_("tp.ccm").csrf, json={}).json()["plan"]["signed_files"] == []


# ---------- TC7: nối với B1 và thanh toán ----------

def test_tc7_summary_and_budget(pay):
    admin = pay.as_("admin")
    s = admin.get(pay.url("/profit-plans/summary")).json()
    assert s["plans"] == [] and s["total"]["revenue"] == 0 and s["rev"] is None                           # chưa có BCTC duyệt, chưa có Rev
    pid = ready(pay)
    assert admin.get(pay.url("/profit-plans/summary")).json()["plans"] == []                                 # nháp không tính
    approve(pay, pid)
    s = admin.get(pay.url("/profit-plans/summary")).json()
    assert len(s["plans"]) == 1 and s["total"]["revenue"] == 1_000_000_000 and s["total"]["cost"] == 850_000_000 and s["total"]["margin_bp"] == 1500
    with session_scope(pay.app.state.session_factory) as db:
        budget = svc.approved_partner_budget(db, pay.pid)
    assert budget == {pay.partners["NTP-A"]: 600_000_000}                                                    # dòng chi phí không đối tác không vào dự trù


def test_tc7_effective_is_latest_approved_only(pay):
    pid = ready(pay)
    approve(pay, pid)
    c = pay.as_("qs")
    new = c.post(pay.url(f"/profit-plans/{pid}/revise"), headers=c.csrf, json={}).json()["plan"]
    line(c, pay, new["id"], "4", "DT", 5)
    admin = pay.as_("admin")
    assert admin.get(pay.url("/profit-plans/summary")).json()["total"]["revenue"] == 1_000_000_000          # bản 2 nháp chưa có hiệu lực
    approve(pay, new["id"])
    assert admin.get(pay.url("/profit-plans/summary")).json()["total"]["revenue"] == 1_000_000_005          # bản 2 thay bản 1, không cộng dồn


# ---------- TC8: xuất Excel, thùng rác ----------

def test_tc8_export_and_trash(pay):
    pid = ready(pay)
    c = pay.as_("qs")
    r = c.get(pay.url(f"/profit-plans/{pid}/export"))
    rows = [list(x) for x in load_workbook(io.BytesIO(r.content)).active.iter_rows(values_only=True)]
    flat = [v for x in rows for v in x]
    assert "Doanh thu" in flat and 1_000_000_000 in flat and "15.00%" in flat
    assert c.post(pay.url(f"/profit-plans/{pid}/remove"), headers=c.csrf, json={"reason": "thử"}).status_code == 200
    assert c.get(pay.url("/profit-plans")).json()["items"] == []
    items = pay.as_("admin").get("/api/trash", params={"project_id": pay.pid}).json()["items"]
    assert any(i["type"] == "profit_plan" for i in items)


# ---------- TC9: quyền xem ----------

def test_tc9_view_permission(pay):
    pid = ready(pay)
    for who, code in (("qs", 200), ("cht", 200), ("pm", 200), ("tgd", 200), ("mh", 403), ("kt", 403)):
        assert pay.as_(who).get(pay.url(f"/profit-plans/{pid}")).status_code == code, who


# ---------- TC7b: đối chiếu với Rev của B1 ----------

def test_tc7_summary_against_rev(run, make_user, grant):
    """Dự án có Rev đã duyệt: tóm tắt đặt BCTC cạnh giá trị hợp đồng và tổng ngân sách Rev."""
    from tests.test_010_b5 import revs as _revs  # noqa: F401
    grant(make_user("ctda@azb.test", full_name="ctda"), "CTDA", run.pid)
    c = run.as_("qs")
    p = c.post(run.url("/profit-plans"), headers=c.csrf, json={"package": "XD", "item": "Toan cong trinh"}).json()["plan"]
    for seq, kind, v in (("1", "DT", 5_000_000_000), ("2", "CP", 4_000_000_000)):
        assert c.post(run.url(f"/profit-plans/{p['id']}/lines"), headers=c.csrf, json={"seq": seq, "kind": kind, "content": "x", "value": v}).status_code == 200
    approve(run, p["id"])
    s = run.as_("admin").get(run.url("/profit-plans/summary")).json()
    assert s["total"]["revenue"] == 5_000_000_000 and s["total"]["cost"] == 4_000_000_000
    rev = s["rev"]
    assert rev is not None and rev["total"] > 0 and rev["contract_value"] > 0
    assert rev["cost_diff"] == 4_000_000_000 - rev["total"] and rev["revenue_diff"] == 5_000_000_000 - rev["contract_value"]
    assert rev["profit"] == rev["contract_value"] - rev["total"]
