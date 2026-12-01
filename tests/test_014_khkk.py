"""014: kế hoạch ký kết hợp đồng, TC1–TC14 (TC13 giao diện nằm ở test_001_static_ui)."""
import io
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import ApprovalProcess, AuditLog, ContractPlan, ContractPlanLine, Project, User
from backend.permissions import load_access
from backend.services import khkk, trash
from tests.world import pdf_bytes


@pytest.fixture()
def kh(biz, make_user, grant):
    """Thêm CTDA (chủ trì dự án), GS, TK vào dự án và hai đối tác dùng chung."""
    for name, role in (("ctda", "CTDA"), ("gs", "GS"), ("tk", "TK")):
        grant(make_user(f"{name}@azb.test", full_name=name), role, biz.pid)
    with session_scope(biz.app.state.session_factory) as db:
        p = db.get(Project, biz.pid)
        p.investor, p.location = "Chu dau tu A", "Dia diem B"
    admin = biz.as_("admin")
    ids = {}
    for code, name in (("NTP-A", "Thau phu A"), ("NTP-B", "Thau phu B")):
        ids[code] = admin.post("/api/qltc/partners", headers=admin.csrf, json={"code": code, "name": name}).json()["partner"]["id"]
    biz.partners = ids
    return biz


def mk(c, biz, expect=200, **over):
    body = {"package": "XD", "stage": "CHUAN_BI", **over}
    r = c.post(biz.url("/khkk"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["plan"] if expect == 200 else r.json()


def line(c, biz, plan_id, seq="1", partner="NTP-A", work="Phan ngam", sign=1000000, pay=1100000, expect=200, **extra):
    body = {"seq": seq, "partner_id": biz.partners[partner] if isinstance(partner, str) else partner, "work": work,
            "sign_value": sign, "payment_value": pay, **extra}
    r = c.post(biz.url(f"/khkk/{plan_id}/lines"), headers=c.csrf, json=body)
    assert r.status_code == expect, r.text
    return r.json()["plan"] if expect == 200 else r.json()


def get(c, biz, plan_id):
    return c.get(biz.url(f"/khkk/{plan_id}")).json()["plan"]


def uid(app, name):
    with session_scope(app.state.session_factory) as db:
        return db.scalar(select(User.id).where(User.email == f"{name}@azb.test"))


def submit(c, biz, plan_id, expect=200, assignees=None):
    r = c.post(biz.url(f"/khkk/{plan_id}/submit"), headers=c.csrf, json={"assignees": assignees or {}})
    assert r.status_code == expect, r.text
    return r.json()


def decide(c, inst, decision="DUYET", comment=None, expect=200):
    r = c.post(f"/api/approval/instances/{inst}/decide", headers=c.csrf, json={"decision": decision, "comment": comment})
    assert r.status_code == expect, r.text


def full_plan(kh, creator="qs", lines=((("1", "NTP-A", 1000, 1100)),)):
    c = kh.as_(creator)
    p = mk(c, kh)
    for seq, partner, s, pay in lines:
        line(c, kh, p["id"], seq, partner, sign=s, pay=pay)
    return p["id"]


def approve_all(kh, plan_id, submitter="ctda"):
    submit(kh.as_(submitter), kh, plan_id)
    inst = get(kh.as_("admin"), kh, plan_id)["approval_id"]
    for who in ("cht", "tp.ccm", "tgd"):
        decide(kh.as_(who), inst)
    return inst


# ---------- TC1 ----------

def test_tc1_create_numbers_and_auto_fields(kh):
    c = kh.as_("qs")
    p = mk(c, kh)
    assert p["number"] == "KHKK-B-01-001" and p["revision"] == 1 and p["status"] == "NHAP" and p["submitted"] is False
    assert p["investor"] == "Chu dau tu A" and p["address"] == "Dia diem B"
    assert abs((date.fromisoformat(p["date"]) - date.today()).days) <= 1
    assert p["process"]["code"] == "XD-KHKK"                                # gói chỉ có một quy trình thì tự chọn
    assert p["package_name"] == "Xây dựng" and p["stage_name"] == "Chuẩn bị"
    assert p["sign_total"] == 0 and p["payment_total"] == 0
    assert mk(c, kh)["number"] == "KHKK-B-01-002"


@pytest.mark.parametrize("over,code", [({"package": "ZZ"}, "package_bad"), ({"package": ""}, "package_bad"),
                                       ({"stage": "ZZ"}, "stage_bad"), ({"plan_date": "31/12/2026"}, "date_bad")])
def test_tc1_bad_header(kh, over, code):
    assert mk(kh.as_("qs"), kh, expect=422, **over)["code"] == code


def test_tc1_process_must_match_type_and_package(kh, app):
    with session_scope(app.state.session_factory) as db:
        me_khkk = db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == "ME-KHKK"))
        xd_tt = db.scalar(select(ApprovalProcess.id).where(ApprovalProcess.code == "XD-TT"))
    c = kh.as_("qs")
    assert mk(c, kh, expect=422, process_id=me_khkk)["code"] == "process_bad"      # sai gói
    assert mk(c, kh, expect=422, process_id=xd_tt)["code"] == "process_bad"         # sai loại hồ sơ
    assert mk(c, kh, package="ME")["process"]["code"] == "ME-KHKK"
    plan = mk(c, kh)                                                                # đổi gói thì quy trình tự theo gói mới
    r = c.patch(kh.url(f"/khkk/{plan['id']}"), headers=c.csrf, json={"package": "TK", "version": plan["version"]})
    assert r.status_code == 200 and r.json()["plan"]["process"]["code"] == "TK-KHKK"


# ---------- TC2 ----------

def test_tc2_lines_crud_totals_order(kh):
    c = kh.as_("qs")
    p = mk(c, kh)
    for seq in ("1.10", "1.2", "1"):
        out = line(c, kh, p["id"], seq, sign=100, pay=150)
    assert [l["seq"] for l in out["lines"]] == ["1", "1.2", "1.10"]                 # sắp theo số, không theo chữ
    assert out["sign_total"] == 300 and out["payment_total"] == 450 and out["line_count"] == 3
    l = out["lines"][0]
    assert l["partner_code"] == "NTP-A" and l["partner_name"] == "Thau phu A"
    r = c.patch(kh.url(f"/khkk/{p['id']}/lines/{l['id']}"), headers=c.csrf, json={"payment_value": "2.000.000", "version": l["version"]})
    assert r.status_code == 200 and r.json()["plan"]["payment_total"] == 2000000 + 300
    stale = c.patch(kh.url(f"/khkk/{p['id']}/lines/{l['id']}"), headers=c.csrf, json={"work": "x", "version": l["version"]})
    assert stale.status_code == 409
    r = c.post(kh.url(f"/khkk/{p['id']}/lines/{l['id']}/remove"), headers=c.csrf)
    assert r.status_code == 200 and r.json()["plan"]["line_count"] == 2


@pytest.mark.parametrize("over,code", [({"seq": "1..2"}, "seq_bad"), ({"seq": "1,2"}, "seq_bad"), ({"seq": ""}, "seq_bad"),
                                       ({"seq": "1"}, "seq_taken"), ({"work": " "}, "work_bad"), ({"partner": 99999}, "partner_bad")])
def test_tc2_line_validation(kh, over, code):
    c = kh.as_("qs")
    p = mk(c, kh)
    line(c, kh, p["id"], "1")
    assert line(c, kh, p["id"], expect=409 if code == "seq_taken" else 422, **{"seq": "2", **over})["code"] == code


@pytest.mark.parametrize("value", [-5, "abc", "12,5", 10 ** 16])
def test_tc2_bad_money(kh, value):
    c = kh.as_("qs")
    p = mk(c, kh)
    assert line(c, kh, p["id"], expect=422, sign=value)["code"] == "validation"
    assert line(c, kh, p["id"], expect=422, pay=value)["code"] == "validation"


def test_tc2_inactive_partner_not_for_new_lines(kh):
    admin, c = kh.as_("admin"), kh.as_("qs")
    p = mk(c, kh)
    line(c, kh, p["id"], "1", "NTP-A")
    part = admin.get("/api/qltc/partners", params={"q": "NTP-A"}).json()["items"][0]
    admin.patch(f"/api/qltc/partners/{part['id']}", headers=admin.csrf, json={"active": False, "version": part["version"]})
    assert line(c, kh, p["id"], "2", "NTP-A", expect=422)["code"] == "partner_bad"        # đối tác ngừng dùng
    assert get(c, kh, p["id"])["lines"][0]["partner_code"] == "NTP-A"                     # dòng cũ vẫn giữ


# ---------- TC3: nhập Excel ----------

def xlsx(rows, header=("STT", "Mã đối tác", "Nội dung", "Giá trị ký kết dự kiến", "Giá trị dự trù thanh toán", "Ghi chú")):
    wb = Workbook()
    ws = wb.active
    ws.append(list(header))
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def do_import(c, kh, plan_id, data, mode="preview", sha=None, expect=200):
    r = c.post(kh.url(f"/khkk/{plan_id}/import"), headers=c.csrf, data={"mode": mode, **({"expected_sha256": sha} if sha else {})},
               files={"file": ("kh.xlsx", data, "application/octet-stream")})
    assert r.status_code == expect, r.text
    return r.json()


def test_tc3_template_download(kh):
    r = kh.as_("qs").get(kh.url("/khkk/import-template"))
    assert r.status_code == 200
    ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
    assert [c.value for c in ws[1]] == ["STT", "Mã đối tác", "Nội dung", "Giá trị ký kết dự kiến", "Giá trị dự trù thanh toán", "Ghi chú"]


def test_tc3_import_preview_commit_and_errors(kh):
    c = kh.as_("qs")
    p = mk(c, kh)
    line(c, kh, p["id"], "1")
    bad = xlsx([("1", "NTP-A", "Trung dong da co", 1, 1, ""), ("2", "NTP-A", "Tot", 5000, 6000, ""), ("2", "NTP-B", "Trung trong tep", 1, 1, ""),
                ("3", "KHONG-CO", "Sai ma", 1, 1, ""), ("4", "NTP-B", "Sai so", "abc", 1, ""), ("1,5", "NTP-B", "Sai STT", 1, 1, "")])
    res = do_import(c, kh, p["id"], bad)
    assert res["can_commit"] is False and res["rows_read"] == 6
    rows = {(e["row"], e["column"]) for e in res["errors"]}
    assert {(2, "STT"), (4, "STT"), (5, "Mã đối tác"), (6, "Giá trị ký kết dự kiến"), (7, "STT")} <= rows
    assert get(c, kh, p["id"])["line_count"] == 1                                        # xem trước không ghi gì
    good = xlsx([("2", "NTP-A", "Phan than", 5000, 6000, "ghi chu"), ("3", "NTP-B", "Hoan thien", "7.000", 8000, "")])
    pre = do_import(c, kh, p["id"], good)
    assert pre["can_commit"] is True
    do_import(c, kh, p["id"], good, "commit", "0" * 64, expect=409)                      # sai mã băm
    done = do_import(c, kh, p["id"], good, "commit", pre["sha256"])
    assert done["imported"] == 2
    plan = get(c, kh, p["id"])
    assert plan["line_count"] == 3 and plan["sign_total"] == 1000000 + 5000 + 7000       # cộng thêm vào dòng đang có
    again = do_import(c, kh, p["id"], good)                                              # nhập lại: trùng STT
    assert again["can_commit"] is False
    do_import(c, kh, p["id"], good, "commit", again["sha256"], expect=422)


def test_tc3_import_blocked_when_locked(kh):
    pid = full_plan(kh)
    submit(kh.as_("ctda"), kh, pid)
    c = kh.as_("qs")
    r = do_import(c, kh, pid, xlsx([("2", "NTP-A", "x", 1, 1, "")]), expect=409)
    assert r["code"] == "khkk_locked"


# ---------- TC4 ----------

def test_tc4_submit_requirements_and_lock(kh):
    c = kh.as_("qs")
    p = mk(c, kh)
    ctda = kh.as_("ctda")
    assert submit(ctda, kh, p["id"], 422)["code"] == "khkk_no_lines"
    line(c, kh, p["id"], "1")
    plan = mk(c, kh, package="XD")
    with session_scope(kh.app.state.session_factory) as db:                                # gỡ quy trình: không gửi được
        db.get(ContractPlan, plan["id"]).process_id = None
    line(c, kh, plan["id"], "1")
    assert submit(ctda, kh, plan["id"], 422)["code"] == "khkk_no_process"
    assert kh.as_("qs").post(kh.url(f"/khkk/{p['id']}/submit"), headers=c.csrf, json={}).status_code == 403   # QS không có quyền gửi
    out = submit(ctda, kh, p["id"])["plan"]
    assert out["status"] == "CHO_DUYET" and out["submitted"] is True and out["approval_id"]
    for path, method, body in (("/lines", "post", {"seq": "9", "partner_id": kh.partners["NTP-A"], "work": "x"}),
                               ("", "patch", {"note": "x"}), ("/remove", "post", {})):
        r = getattr(c, method)(kh.url(f"/khkk/{p['id']}{path}"), headers=c.csrf, json=body)
        assert r.status_code == 409 and r.json()["code"] == "khkk_locked", path
    lid = get(c, kh, p["id"])["lines"][0]["id"]
    assert c.post(kh.url(f"/khkk/{p['id']}/lines/{lid}/remove"), headers=c.csrf).status_code == 409
    assert kh.as_("admin").post(kh.url(f"/khkk/{p['id']}/lines"), headers=c.csrf, json={"seq": "9"}).status_code in (403, 409, 422)
    assert submit(ctda, kh, p["id"], 409)["code"] == "khkk_locked"                         # không gửi hai lần


# ---------- TC5 ----------

def test_tc5_approvers_and_full_approval(kh, app):
    pid = full_plan(kh)
    steps = kh.as_("ctda").get(kh.url(f"/khkk/{pid}/approvers")).json()["steps"]
    assert [s["role"] for s in steps] == ["CHT", "TP", "TGD"]
    assert [u["full_name"] for u in steps[0]["users"]] == ["cht"]
    assert {u["full_name"] for u in steps[1]["users"]} == {"tp.vt", "tp.ccm", "tp.hsse"}
    assert kh.as_("qs").get(kh.url(f"/khkk/{pid}/approvers")).status_code == 403
    bad = submit(kh.as_("ctda"), kh, pid, 422, {"1": uid(app, "kt")})                      # KT không có vai trò CHT
    assert bad["code"] == "assignee_role"
    submit(kh.as_("ctda"), kh, pid, 200, {"2": uid(app, "tp.ccm")})
    inst = get(kh.as_("admin"), kh, pid)["approval_id"]
    decide(kh.as_("cht"), inst)
    decide(kh.as_("tp.vt"), inst, expect=403)                                              # bước 2 đã chỉ định tp.ccm
    decide(kh.as_("tp.ccm"), inst)
    assert get(kh.as_("admin"), kh, pid)["status"] == "CHO_DUYET"
    decide(kh.as_("tgd"), inst)
    p = get(kh.as_("admin"), kh, pid)
    assert p["status"] == "DA_DUYET" and p["status_name"] == "Đã duyệt"


# ---------- TC6 ----------

def test_tc6_return_to_author_then_resubmit(kh):
    pid = full_plan(kh)
    submit(kh.as_("ctda"), kh, pid)
    inst = get(kh.as_("admin"), kh, pid)["approval_id"]
    decide(kh.as_("cht"), inst, "TRA_VE", "Sua lai gia tri du tru")                        # bước 1 trả về người lập
    p = get(kh.as_("qs"), kh, pid)
    assert p["status"] == "TRA_VE" and p["status_name"] == "Bị trả về" and p["submitted"] is False
    line(kh.as_("qs"), kh, pid, "2", "NTP-B")                                              # sửa được lại
    submit(kh.as_("ctda"), kh, pid)
    p = get(kh.as_("qs"), kh, pid)
    assert p["status"] == "CHO_DUYET" and p["approval_id"] != inst
    assert kh.as_("cht").get(f"/api/approval/instances/{p['approval_id']}").json()["instance"]["cycle"] == 2


# ---------- TC7 ----------

def test_tc7_only_creator_edits(kh):
    pid = full_plan(kh, "qs")
    cht = kh.as_("cht")                                                                    # CHT có quyền sửa nhưng không phải người lập
    assert line(cht, kh, pid, "9", expect=403)["code"] == "khkk_not_owner"
    assert cht.patch(kh.url(f"/khkk/{pid}"), headers=cht.csrf, json={"note": "x"}).status_code == 403
    assert cht.post(kh.url(f"/khkk/{pid}/remove"), headers=cht.csrf, json={}).status_code == 403
    assert line(kh.as_("admin"), kh, pid, "9")["line_count"] == 2                          # QT ngoại lệ
    assert line(kh.as_("qs"), kh, pid, "8")["line_count"] == 3


# ---------- TC8 ----------

def test_tc8_revise_chain(kh):
    pid = full_plan(kh, lines=(("1", "NTP-A", 100, 110), ("2", "NTP-B", 200, 220)))
    c = kh.as_("qs")
    assert c.post(kh.url(f"/khkk/{pid}/revise"), headers=c.csrf).json()["code"] == "khkk_not_approved"
    approve_all(kh, pid)
    r = c.post(kh.url(f"/khkk/{pid}/revise"), headers=c.csrf)
    assert r.status_code == 200, r.text
    new = r.json()["plan"]
    assert new["revision"] == 2 and new["number"] == "KHKK-B-01-001" and new["status"] == "NHAP" and new["line_count"] == 2
    assert [l["seq"] for l in new["lines"]] == ["1", "2"] and new["sign_total"] == 300
    old = get(c, kh, pid)
    assert old["status"] == "DA_DUYET" and old["revision"] == 1 and old["is_latest"] is False and new["is_latest"] is True
    assert c.post(kh.url(f"/khkk/{pid}/revise"), headers=c.csrf).json()["code"] == "khkk_not_latest"       # chỉ cập nhật từ bản mới nhất
    assert c.post(kh.url(f"/khkk/{new['id']}/revise"), headers=c.csrf).json()["code"] == "khkk_not_approved"  # một chuỗi một nháp
    # sửa bản mới không đổi bản cũ; đổi giá trị dòng đã có và thêm dòng cuối (sổ tay 1.3)
    l1 = new["lines"][0]
    c.patch(kh.url(f"/khkk/{new['id']}/lines/{l1['id']}"), headers=c.csrf, json={"payment_value": 999, "version": l1["version"]})
    line(c, kh, new["id"], "3", "NTP-A", sign=50, pay=60)
    assert get(c, kh, pid)["payment_total"] == 330
    assert get(c, kh, new["id"])["line_count"] == 3


def test_tc14_approved_lines_effective_revision(kh, app):
    pid = full_plan(kh, lines=(("1", "NTP-A", 100, 110),))
    with session_scope(app.state.session_factory) as db:
        assert khkk.approved_lines(db, kh.pid) == []                                      # chưa duyệt thì không có dòng hiệu lực
    approve_all(kh, pid)
    with session_scope(app.state.session_factory) as db:
        got = khkk.approved_lines(db, kh.pid)
        assert [(g["seq"], g["plan_id"], g["payment_value"]) for g in got] == [("1", pid, 110)]
    c = kh.as_("qs")
    new = c.post(kh.url(f"/khkk/{pid}/revise"), headers=c.csrf).json()["plan"]
    l1 = new["lines"][0]
    c.patch(kh.url(f"/khkk/{new['id']}/lines/{l1['id']}"), headers=c.csrf, json={"payment_value": 500, "version": l1["version"]})
    with session_scope(app.state.session_factory) as db:                                  # bản nháp chưa có hiệu lực
        assert khkk.approved_lines(db, kh.pid)[0]["payment_value"] == 110
    approve_all(kh, new["id"])
    with session_scope(app.state.session_factory) as db:
        got = khkk.approved_lines(db, kh.pid)
        assert [(g["revision"], g["payment_value"]) for g in got] == [(2, 500)]           # bản 2 thay bản 1


# ---------- TC9 ----------

def test_tc9_permissions_and_project_scope(kh, make_user, make_project, grant, login_as):
    pid = full_plan(kh)
    for who in ("qs", "cht", "pm", "tgd", "gs", "tk", "ctda"):
        c = kh.as_(who)
        assert c.get(kh.url("/khkk")).status_code == 200, who
        assert c.get(kh.url(f"/khkk/{pid}")).status_code == 200, who
        assert c.get(kh.url(f"/khkk/{pid}/export")).status_code == 200, who
    for who in ("dt", "kt", "mh", "ct.vt", "tp.vt"):
        c = kh.as_(who)
        assert c.get(kh.url("/khkk")).status_code == 403, who
        assert c.get(kh.url(f"/khkk/{pid}")).status_code == 403, who
    for who in ("pm", "tgd", "gs", "tk", "dt"):
        c = kh.as_(who)
        assert c.post(kh.url("/khkk"), headers=c.csrf, json={"package": "XD"}).status_code == 403, who
    for who in ("qs", "cht", "ctda"):
        c = kh.as_(who)
        assert c.post(kh.url("/khkk"), headers=c.csrf, json={"package": "XD"}).status_code == 200, who
    other = make_project("O-14", "Du an khac")
    grant(make_user("out@azb.test", full_name="out"), "CHT", other)
    c = login_as("out@azb.test")                                                         # CHT dự án khác: không thấy gì (404)
    assert c.get(kh.url("/khkk")).status_code == 404
    assert c.get(kh.url(f"/khkk/{pid}")).status_code == 404
    assert c.get(kh.url(f"/khkk/{pid}/export")).status_code == 404
    other_plan = mk(c, type("B", (), {"url": staticmethod(lambda s: f"/api/projects/{other}{s}")}))
    assert kh.as_("qs").get(kh.url(f"/khkk/{other_plan['id']}")).status_code == 404       # id của dự án khác: 404


# ---------- TC10 ----------

def test_tc10_signed_copy_by_ccm_only(kh):
    pid = full_plan(kh)
    tp = kh.as_("tp.ccm")

    def up(c, name="khkk-da-ky.pdf", data=None, expect=200):
        r = c.post(kh.url(f"/khkk/{pid}/signed"), headers=c.csrf, files={"file": (name, data or pdf_bytes("da ky"), "application/pdf")})
        assert r.status_code == expect, r.text
        return r.json()

    assert up(tp, expect=409)["code"] == "khkk_not_approved"                              # chưa duyệt xong
    approve_all(kh, pid)
    for who in ("qs", "cht", "pm", "tp.vt", "ctda"):                                      # không thuộc phòng CCM
        up(kh.as_(who), expect=403)
    assert up(tp, "scan.exe", b"MZ\x90\x00", 422)["code"]
    plan = up(tp)["plan"]
    f = plan["signed_files"][0]
    assert f["name"] == "khkk-da-ky.pdf"
    dl = kh.as_("cht").get(kh.url(f"/khkk/{pid}/signed/{f['id']}/download"))
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF")
    assert kh.as_("dt").get(kh.url(f"/khkk/{pid}/signed/{f['id']}/download")).status_code == 403
    assert kh.as_("qs").post(kh.url(f"/khkk/{pid}/signed/{f['id']}/remove"), headers=kh.as_("qs").csrf).status_code == 403
    r = tp.post(kh.url(f"/khkk/{pid}/signed/{f['id']}/remove"), headers=tp.csrf)
    assert r.status_code == 200 and r.json()["plan"]["signed_files"] == []
    assert tp.get(kh.url(f"/khkk/{pid}/signed/{f['id']}/download")).status_code == 404
    assert up(kh.as_("admin"))["plan"]["signed_files"]                                    # QT làm được


# ---------- TC11 ----------

def test_tc11_export_excel(kh):
    pid = full_plan(kh, lines=(("1", "NTP-A", 1000, 1100), ("2", "NTP-B", 2000, 2200)))
    r = kh.as_("cht").get(kh.url(f"/khkk/{pid}/export"))
    assert r.status_code == 200 and "KHKK-B-01-001" in r.headers["content-disposition"]
    ws = load_workbook(io.BytesIO(r.content)).worksheets[0]
    cells = [[c.value for c in row] for row in ws.iter_rows()]
    flat = [str(v) for row in cells for v in row if v is not None]
    assert any(v.startswith("Xuất bởi cht, lúc ") for v in flat)
    assert "Thau phu A" in flat and "Thau phu B" in flat
    total = next(row for row in cells if row[3] == "Tổng cộng")
    assert total[4] == 3000 and total[5] == 3300
    assert kh.as_("dt").get(kh.url(f"/khkk/{pid}/export")).status_code == 403


# ---------- TC12 ----------

def test_tc12_closed_project_blocks_writes(kh):
    pid = full_plan(kh)
    kh.set_status("DONG")
    c = kh.as_("qs")
    assert mk(c, kh, expect=409)["code"] == "project_closed"
    assert line(c, kh, pid, "2", expect=409)["code"] == "project_closed"
    assert c.patch(kh.url(f"/khkk/{pid}"), headers=c.csrf, json={"note": "x"}).status_code == 409
    assert submit(kh.as_("ctda"), kh, pid, 409)["code"] == "project_closed"
    assert c.get(kh.url(f"/khkk/{pid}")).status_code == 200                                # vẫn xem được


def test_tc12_delete_draft_to_trash_and_restore_guard(kh, app):
    pid = full_plan(kh)
    c = kh.as_("qs")
    assert c.post(kh.url(f"/khkk/{pid}/remove"), headers=c.csrf, json={"reason": "nhap sai"}).status_code == 200
    assert c.get(kh.url(f"/khkk/{pid}")).status_code == 404
    assert c.get(kh.url("/khkk")).json()["items"] == []
    with session_scope(app.state.session_factory) as db:
        row = db.get(ContractPlan, pid)
        assert row.deleted_at is not None and row.delete_reason == "nhap sai"                 # xoá mềm
        admin = db.scalar(select(User).where(User.email == "admin@azb.test"))
        trash.restore(db, admin, load_access(db, admin), "khkk", pid)
    assert c.get(kh.url(f"/khkk/{pid}")).status_code == 200
    approve_all(kh, pid)
    r = c.post(kh.url(f"/khkk/{pid}/remove"), headers=c.csrf, json={})
    assert r.status_code == 409 and r.json()["code"] == "khkk_approved"                    # bản đã duyệt không xoá


# ---------- nhật ký ----------

def test_tc13_audit_of_flow(kh, app):
    pid = full_plan(kh)
    c = kh.as_("qs")
    lid = get(c, kh, pid)["lines"][0]
    c.patch(kh.url(f"/khkk/{pid}/lines/{lid['id']}"), headers=c.csrf, json={"work": "Moi", "version": lid["version"]})
    c.patch(kh.url(f"/khkk/{pid}"), headers=c.csrf, json={"note": "n", "version": get(c, kh, pid)["version"]})
    do_import(c, kh, pid, xlsx([("5", "NTP-B", "Nhap", 1, 1, "")]), "commit", do_import(c, kh, pid, xlsx([("5", "NTP-B", "Nhap", 1, 1, "")]))["sha256"])
    c.post(kh.url(f"/khkk/{pid}/lines/{lid['id']}/remove"), headers=c.csrf)
    approve_all(kh, pid)
    c.post(kh.url(f"/khkk/{pid}/revise"), headers=c.csrf)
    kh.as_("tp.ccm").post(kh.url(f"/khkk/{pid}/signed"), headers=kh.as_("tp.ccm").csrf,
                         files={"file": ("a.pdf", pdf_bytes(), "application/pdf")})
    with session_scope(app.state.session_factory) as db:
        actions = set(db.scalars(select(AuditLog.action)))
    assert {"khkk.create", "khkk.update", "khkk.line_create", "khkk.line_update", "khkk.line_remove", "import.khkk_lines",
            "approval.start", "approval.approve", "khkk.revise", "khkk.signed_add"} <= actions
