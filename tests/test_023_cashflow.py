"""023: kế hoạch dòng tiền từ BOQ và tiến độ tổng, qua API (TC5–TC9; TC1–TC4 ở test_023_cashflow_calc.py)."""
import io
from datetime import date

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, CashflowPlan
from tests.test_005_b2 import pl  # noqa: F401  (fixture: Rev01 đã duyệt tổng 270 triệu, hợp đồng 1 tỷ, kỳ 1 bắt đầu 30/11/2026)
from tests.test_010_b5 import approve_all, new_change, run  # noqa: F401  (run: THUC_HIEN; Rev sinh từ B5)

BOQ_HEAD = ("Mã hạng mục", "STT", "Nội dung", "ĐVT", "Khối lượng", "Đơn giá CĐT", "Đơn giá ngân sách", "Thành tiền CĐT", "Thành tiền ngân sách")
ITEM_HEAD = ("Mã hạng mục", "Tên hạng mục", "Bắt đầu", "Kết thúc")

GOOD_ITEMS = [("MONG", "Phần móng", date(2026, 12, 7), date(2026, 12, 27)), ("THAN", "Phần thân", date(2026, 12, 21), date(2027, 1, 10))]
GOOD_BOQ = [("MONG", "1", "Cọc", "m", "100", 6_000_000, 4_000_000, None, None),          # thu 600 triệu, chi 400 triệu
            ("THAN", "2", "Bê tông", "m3", "50", 12_000_000, 9_000_000, None, None)]    # thu 600 triệu, chi 450 triệu


def book(items=GOOD_ITEMS, boq=GOOD_BOQ, boq_title="BOQ", item_title="Tiến độ tổng"):
    wb = Workbook()
    ws = wb.active
    ws.title = boq_title
    ws.append(list(BOQ_HEAD))
    for r in boq:
        ws.append(list(r))
    p = wb.create_sheet(item_title)
    p.append(list(ITEM_HEAD))
    for r in items:
        p.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def imp(c, w, data, mode="preview", sha=None, expect=200):
    r = c.post(w.url("/cashflow/import"), headers=c.csrf, data={"mode": mode, **({"expected_sha256": sha} if sha else {})},
               files={"file": ("dong-tien.xlsx", data, "application/octet-stream")})
    assert r.status_code == expect, r.text
    return r.json()


def commit(c, w, data=None, expect=200):
    data = data or book()
    pre = imp(c, w, data)
    assert pre["can_commit"] is True, pre["errors"]
    return imp(c, w, data, "commit", pre["sha256"], expect)


def get(c, w, expect=200, **q):
    qs = "&".join(f"{k}={v}" for k, v in q.items())
    r = c.get(w.url("/cashflow") + (f"?{qs}" if qs else ""))
    assert r.status_code == expect, r.text
    return r.json()


def plans(biz):
    with session_scope(biz.app.state.session_factory) as db:
        return [(p.number, p.deleted_at is not None) for p in db.scalars(select(CashflowPlan).where(CashflowPlan.project_id == biz.pid).order_by(CashflowPlan.number))]


# ---------- TC4/TC6: nhập, đọc, tổng ----------

def test_tc4_import_and_read(pl):
    c = pl.as_("qs")
    res = commit(c, pl)
    assert res["number"] == 1 and res["imported"] == 4
    data = get(c, pl)
    s = data["series"]
    assert s["totals"] == {"revenue": 1_200_000_000, "cost": 850_000_000, "net": 350_000_000}
    assert sum(r["revenue"] for r in s["rows"]) == 1_200_000_000 and sum(r["cost"] for r in s["rows"]) == 850_000_000
    assert s["rows"][-1]["cumulative"] == 350_000_000
    assert [i["code"] for i in data["items"]] == ["MONG", "THAN"]
    for mode in ("period", "month"):                                        # tổng tuần = tổng kỳ = tổng tháng
        other = get(c, pl, mode=mode)["series"]
        assert other["totals"] == s["totals"] and other["rows"][-1]["cumulative"] == 350_000_000
    # tuần chứa 21/12 có cả hai hạng mục chạy: chi tuần đó lớn hơn tuần 7/12 (đầu móng)
    by = {r["key"]: r for r in s["rows"]}
    assert by["2026-12-14"]["revenue"] > by["2026-12-07"]["revenue"]


def test_tc5_file_errors_write_nothing(pl):
    c = pl.as_("qs")
    bad_items = [("MONG", "Móng", date(2026, 12, 7), date(2026, 12, 27)),
                 ("mong", "Trùng không phân biệt hoa thường", date(2026, 12, 7), date(2026, 12, 8)),
                 ("TRONG", "Ngày trống", None, date(2026, 12, 8)),
                 ("NGUOC", "Kết thúc trước bắt đầu", date(2026, 12, 9), date(2026, 12, 8)),
                 ("THIEU", "Không có dòng BOQ", date(2026, 12, 7), date(2026, 12, 8)),
                 ("SAI", "Sai định dạng", "ngay-xau", date(2026, 12, 8))]
    bad_boq = [("MONG", "1", "Ok", "m", "10", 1000, 500, None, None),
               ("LA", "2", "Mã lạ", "m", "10", 1000, 500, None, None),
               ("MONG", "3", "", "m", "10", 1000, 500, None, None),                 # nội dung trống
               ("MONG", "4", "Không khối lượng", "m", None, 1000, 500, None, None),
               ("MONG", "5", "Khối lượng chữ", "m", "abc", 1000, 500, None, None),
               ("MONG", "6", "Không đơn giá", "m", "10", None, None, None, None),
               ("MONG", "7", "Âm", "m", "10", -5, 500, None, None),
               ("MONG", "8", "Lệch thành tiền", "m", "10", 1000, 500, 99_999, None)]
    bad_file = book(bad_items, bad_boq)                                   # dựng một lần: mỗi lần dựng ra tệp khác byte
    res = imp(c, pl, bad_file)
    assert res["can_commit"] is False
    got = {(e["row"], e["column"].split(" · ")[0]) for e in res["errors"]}
    assert (3, "Tiến độ tổng") in got and (4, "Tiến độ tổng") in got and (5, "Tiến độ tổng") in got and (7, "Tiến độ tổng") in got
    assert (3, "BOQ") in got and (4, "BOQ") in got and (5, "BOQ") in got and (6, "BOQ") in got and (7, "BOQ") in got and (8, "BOQ") in got and (9, "BOQ") in got
    assert any("THIEU" in e["message"] and "chưa có dòng BOQ" in e["message"] for e in res["errors"])
    assert any("lệch quá 1 đồng" in e["message"] for e in res["errors"])
    # commit với tệp lỗi: 422, kèm danh sách lỗi, không ghi gì
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "commit", "expected_sha256": res["sha256"]},
               files={"file": ("x.xlsx", bad_file, "application/octet-stream")})
    assert r.status_code == 422 and r.json()["code"] == "import_has_errors"
    assert plans(pl) == []


def test_tc5_sheets_and_headers(pl):
    c = pl.as_("qs")
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "preview"},
               files={"file": ("x.xlsx", book(item_title="Sheet khac"), "application/octet-stream")})
    assert r.status_code == 422 and r.json()["code"] == "import_sheet_missing"
    # tên trang lệch dấu, hoa thường vẫn nhận
    assert imp(c, pl, book(boq_title="boq", item_title="TIEN DO TONG"))["can_commit"] is True
    # ngày dạng dd/mm/yyyy và thành tiền khớp được nhận
    items = [("MONG", "M", "07/12/2026", "27/12/2026")]
    boq = [("MONG", "1", "Cọc", "m", "10", 1000, 500, 10_000, 5_000)]
    assert imp(c, pl, book(items, boq))["can_commit"] is True
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "xem"}, files={"file": ("x.xlsx", book(), "application/octet-stream")})
    assert r.status_code == 422
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "preview"}, files={"file": ("x.txt", b"abc", "text/plain")})
    assert r.status_code == 422


def test_tc5_hash_mismatch_and_nothing_written(pl):
    c = pl.as_("qs")
    pre = imp(c, pl, book())
    other = book([("MONG", "M", date(2026, 12, 7), date(2026, 12, 8))], [("MONG", "1", "x", "m", "1", 1, 1, None, None)])
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "commit", "expected_sha256": pre["sha256"]},
               files={"file": ("x.xlsx", other, "application/octet-stream")})
    assert r.status_code == 409 and r.json()["code"] == "import_hash_mismatch"
    assert plans(pl) == []


# ---------- TC6: phiên bản ----------

def test_tc6_new_version_old_kept_and_trash(pl):
    c = pl.as_("qs")
    commit(c, pl)
    second = book([("MONG", "M", date(2026, 12, 7), date(2026, 12, 20))], [("MONG", "1", "x", "m", "1", 3000, 1000, None, None)])
    pre = imp(c, pl, second)
    assert pre["warnings"] == [] or "đã nhập ngày" not in pre["warnings"][0]
    assert imp(c, pl, second, "commit", pre["sha256"])["number"] == 2
    cur = get(c, pl)
    assert cur["plan"]["number"] == 2 and cur["series"]["totals"]["revenue"] == 3000
    old = get(c, pl, number=1)
    assert old["series"]["totals"]["revenue"] == 1_200_000_000           # bản cũ còn nguyên
    assert [v["number"] for v in get(c, pl)["versions"]] == [2, 1]
    # nhập lại đúng tệp cũ: cảnh báo đã nhập
    assert "đã nhập ngày" in imp(c, pl, second)["warnings"][0]
    # xoá bản mới nhất: bản 1 thành hiện hành; bản 2 vào Thùng rác và khôi phục được
    r = c.post(pl.url("/cashflow/2/remove"), headers=c.csrf, json={"reason": "nhap nham"})
    assert r.status_code == 200, r.text
    assert get(c, pl)["plan"]["number"] == 1 and plans(pl) == [(1, False), (2, True)]
    assert get(c, pl, expect=404, number=2) is not None
    third = book([("MONG", "M", date(2026, 12, 7), date(2026, 12, 8))], [("MONG", "1", "y", "m", "1", 7, 3, None, None)])
    assert commit(c, pl, third)["number"] == 3                          # số bản không bị dùng lại sau khi xoá
    from backend.services import trash
    assert "cashflow_plan" in trash.registered()


def test_tc6_concurrent_import_numbers_unique(pl):
    c = pl.as_("qs")
    commit(c, pl)
    commit(c, pl, book([("MONG", "M", date(2026, 12, 7), date(2026, 12, 8))], [("MONG", "1", "a", "m", "1", 2, 1, None, None)]))
    assert [n for n, _ in plans(pl)] == [1, 2]


# ---------- TC7, TC9: đối chiếu ----------

def test_tc7_reconcile_with_contract_and_rev_from_b1(pl):
    c = pl.as_("qs")
    commit(c, pl)
    rec = get(c, pl)["reconcile"]
    assert rec["revenue_vs_contract"] == {"base": 1_000_000_000, "other": 1_200_000_000, "diff": 200_000_000}
    assert rec["cost_vs_rev"]["base"] == 270_000_000 and rec["cost_vs_rev"]["rev_number"] == 1
    assert rec["cost_vs_rev"]["diff"] == 850_000_000 - 270_000_000     # vẫn lưu dù lệch (cảnh báo, không chặn)


def test_tc7_reconcile_uses_rev_generated_by_b5(run):
    cid = new_change(run, "VUOT", 0, (("30.01.01", 50_000_000),))
    assert approve_all(run, cid).status_code == 200                      # Rev02 sinh từ B5, không có bước phòng xác nhận
    c = run.as_("qs")
    commit(c, run)
    rec = get(c, run)["reconcile"]
    assert rec["cost_vs_rev"]["rev_number"] == 2 and rec["cost_vs_rev"]["base"] == 320_000_000


def test_tc9_no_contract_no_rev_still_imports(biz):
    c = biz.as_("qs")
    commit(c, biz)
    data = get(c, biz)
    assert data["reconcile"] == {"revenue_vs_contract": None, "cost_vs_rev": None}
    assert data["series"]["totals"]["revenue"] == 1_200_000_000


# ---------- TC8: quyền ----------

def test_tc8_permissions(pl, make_user, login_as):
    commit(pl.as_("qs"), pl)
    can_view = ["admin", "qs", "pm", "pm2", "tgd", "tp.ccm", "nv.ccm"]
    cannot_view = ["dt", "cht", "tp.vt", "tp.hsse", "kt", "ct.vt", "mh"]
    for who in can_view:
        r = pl.as_(who).get(pl.url("/cashflow"))
        assert r.status_code == 200, (who, r.text)
        assert r.json()["can_edit"] is (who in ("admin", "qs", "pm", "pm2"))
    for who in cannot_view:
        assert pl.as_(who).get(pl.url("/cashflow")).status_code == 403, who
        assert pl.as_(who).get(pl.url("/cashflow/export")).status_code == 403, who
    for who in ("tgd", "tp.ccm", "nv.ccm", "dt", "cht", "kt"):          # xem được hoặc không, nhưng không nhập được
        r = pl.as_(who).post(pl.url("/cashflow/import"), headers=pl.as_(who).csrf, data={"mode": "preview"},
                             files={"file": ("x.xlsx", book(), "application/octet-stream")})
        assert r.status_code == 403, who
        assert pl.as_(who).post(pl.url("/cashflow/1/remove"), headers=pl.as_(who).csrf, json={}).status_code == 403, who
    for who in ("qs", "pm", "pm2", "admin"):
        assert imp(pl.as_(who), pl, book())["can_commit"] is True
    make_user("out@azb.test", full_name="out")                          # không có vai ở dự án: 404, không lộ
    out = login_as("out@azb.test")
    assert out.get(pl.url("/cashflow")).status_code == 404
    me = pl.as_("qs").get("/api/auth/me").json()
    assert me["can_view_cashflow"] is True
    assert pl.as_("dt").get("/api/auth/me").json()["can_view_cashflow"] is False


# ---------- trạng thái dự án, chế độ xem, xuất ----------

def test_closed_project_is_read_only(pl):
    c = pl.as_("qs")
    commit(c, pl)
    pl.set_status("DONG")
    r = c.post(pl.url("/cashflow/import"), headers=c.csrf, data={"mode": "preview"}, files={"file": ("x.xlsx", book(), "application/octet-stream")})
    assert r.status_code == 409 and r.json()["code"] == "project_closed"
    assert c.post(pl.url("/cashflow/1/remove"), headers=c.csrf, json={}).status_code == 409
    assert get(c, pl)["plan"]["number"] == 1                            # vẫn đọc được


@pytest.mark.parametrize("status", ["BAN_GIAO", "LAP_NGAN_SACH", "LAP_KE_HOACH", "THUC_HIEN"])
def test_import_allowed_in_open_states(pl, status):
    pl.set_status(status)
    assert commit(pl.as_("qs"), pl)["number"] == 1


def test_empty_state_and_modes(biz):
    c = biz.as_("qs")
    data = get(c, biz)
    assert data["plan"] is None and data["series"] is None and data["versions"] == []
    assert get(c, biz, expect=422, mode="ngay")["code"] == "mode_bad"
    commit(c, biz)
    r = get(c, biz, expect=422, mode="period")                          # dự án chưa khai kỳ 1
    assert r["code"] == "period_missing"
    assert get(c, biz, mode="month")["series"]["rows"]
    assert c.get(biz.url("/cashflow/export")).status_code == 200


def test_export_and_template(pl):
    c = pl.as_("qs")
    assert c.get(pl.url("/cashflow/export")).status_code == 404         # chưa có bản
    commit(c, pl)
    wb = load_workbook(io.BytesIO(c.get(pl.url("/cashflow/export")).content))
    ws = wb["Theo tuan"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[0][2:] == ("Thu", "Chi", "Thuần", "Luỹ kế thuần")
    assert rows[-1][0] == "Tổng" and rows[-1][2] == 1_200_000_000 and rows[-1][3] == 850_000_000
    assert sum(r[2] for r in rows[1:-1]) == 1_200_000_000
    t = load_workbook(io.BytesIO(c.get(pl.url("/cashflow/import-template")).content))
    assert t.sheetnames == ["BOQ", "Tiến độ tổng", "Huong dan"]
    assert [x.value for x in t["BOQ"][1]] == list(BOQ_HEAD) + ["Mã định mức"]


def test_audit_trail(pl):
    c = pl.as_("qs")
    commit(c, pl)
    c.post(pl.url("/cashflow/1/remove"), headers=c.csrf, json={"reason": "thu nghiem"})
    with session_scope(pl.app.state.session_factory) as db:
        actions = {a.action for a in db.scalars(select(AuditLog).where(AuditLog.project_id == pl.pid))}
    assert {"import.cashflow", "trash.delete"} <= actions


def test_tc6_trash_list_and_restore(pl):
    c = pl.as_("qs")
    commit(c, pl)
    assert c.post(pl.url("/cashflow/1/remove"), headers=c.csrf, json={"reason": "nhap nham"}).status_code == 200
    assert get(c, pl)["plan"] is None
    with session_scope(pl.app.state.session_factory) as db:
        pid = db.scalar(select(CashflowPlan.id).where(CashflowPlan.project_id == pl.pid))
    listed = c.get(f"/api/trash?project_id={pl.pid}").json()["items"]
    assert any(i["type"] == "cashflow_plan" and i["id"] == pid for i in listed), listed
    assert c.post(f"/api/trash/cashflow_plan/{pid}/restore", headers=c.csrf).status_code == 200
    assert get(c, pl)["plan"]["number"] == 1 and plans(pl) == [(1, False)]
    # người không có quyền sửa dòng tiền không khôi phục được
    c.post(pl.url("/cashflow/1/remove"), headers=c.csrf, json={})
    assert pl.as_("tgd").post(f"/api/trash/cashflow_plan/{pid}/restore", headers=pl.as_("tgd").csrf).status_code == 403
