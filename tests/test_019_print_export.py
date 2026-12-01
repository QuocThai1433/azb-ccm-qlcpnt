"""019: in Word, xuất Excel hồ sơ QLTC và báo cáo hợp đồng, TC1–TC6 (TC7 giao diện ở test_001_static_ui)."""
import io
import xml.etree.ElementTree as ET
import zipfile

from openpyxl import load_workbook

from tests.test_016_subcontract import uid
from tests.test_017_payment import pay  # noqa: F401  (fixture: dự án có hợp đồng NTP-A đã duyệt)
from tests.test_017_payment import ready_ntp
from tests.test_018_settlement import approve as approve_qt
from tests.test_018_settlement import paid, ready
from tests.test_017_payment import approve as approve_pay

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOCX = "officedocument.wordprocessingml.document"
XLSX = "spreadsheetml.sheet"


def docx_text(resp) -> str:
    """Kiểm tệp là .docx hợp lệ (zip, XML đọc được) và trả toàn bộ chữ."""
    assert resp.status_code == 200, resp.text
    assert DOCX in resp.headers["content-type"] and "attachment" in resp.headers["content-disposition"]
    z = zipfile.ZipFile(io.BytesIO(resp.content))
    assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= set(z.namelist())
    root = ET.fromstring(z.read("word/document.xml"))
    return " ".join(t.text or "" for t in root.iter(f"{W}t"))


def sheet_values(resp) -> list[list]:
    assert resp.status_code == 200, resp.text
    assert XLSX in resp.headers["content-type"]
    return [list(r) for r in load_workbook(io.BytesIO(resp.content)).active.iter_rows(values_only=True)]


# ---------- TC1: hợp đồng ----------

def test_tc1_contract_print_and_export(pay):
    c = pay.as_("qs")
    text = docx_text(c.get(pay.url(f"/subcontracts/{pay.contract}/print")))
    assert "PHIẾU CHẤP THUẬN HỢP ĐỒNG" in text and "HD-B-01-" in text and "29.425.000" in text and "Thau phu NTP-A" in text
    assert "Dao dat" in text and "Tổng giám đốc" in text
    rows = sheet_values(c.get(pay.url(f"/subcontracts/{pay.contract}/export")))
    flat = [str(x) for r in rows for x in r if x is not None]
    assert "Dao dat" in flat and 26_750_000 in [x for r in rows for x in r]


def test_tc1_contract_not_found_and_forbidden(pay):
    assert pay.as_("qs").get(pay.url("/subcontracts/99999/print")).status_code == 404
    assert pay.as_("mh").get(pay.url(f"/subcontracts/{pay.contract}/print")).status_code == 403


# ---------- TC2: thông báo thanh toán ----------

def test_tc2_payment_notice_and_export(pay):
    pid = ready_ntp(pay)
    c = pay.as_("qs")
    text = docx_text(c.get(pay.url(f"/payments/{pid}/print")))
    v = c.get(pay.url(f"/payments/{pid}")).json()["item"]["values"]
    assert "THÔNG BÁO THANH TOÁN" in text and f"{v['request']:,}".replace(",", ".") in text and "Giám sát" in text and "Chỉ huy trưởng" in text
    rows = sheet_values(c.get(pay.url(f"/payments/{pid}/export")))
    assert any(r[1] == "Dao dat" for r in rows)


def test_tc2_notice_only_for_ntp(pay, app, make_user, grant):
    c = pay.as_("qs")
    r = c.post(pay.url("/payments"), headers=c.csrf, json={"kind": "BCH", "package": "XD", "pay_date": "2026-12-01", "custodian_user_id": uid(app, "qs"), "request_no": 1})
    assert r.status_code == 200, r.text
    pid = r.json()["item"]["id"]
    bad = c.get(pay.url(f"/payments/{pid}/print"))
    assert bad.status_code == 409 and bad.json()["code"] == "print_kind"
    assert c.get(pay.url(f"/payments/{pid}/export")).status_code == 200      # Excel dùng được cho mọi loại


# ---------- TC3: quyết toán ----------

def test_tc3_settlement_notice_minutes_export(pay):
    qid = ready(pay)
    c = pay.as_("qs")
    notice = docx_text(c.get(pay.url(f"/settlements/{qid}/print")))
    assert "THÔNG BÁO QUYẾT TOÁN" in notice and "29.425.000" in notice and "Giữ lại bảo hành" in notice
    minutes = docx_text(c.get(pay.url(f"/settlements/{qid}/print?doc=minutes")))
    assert "BIÊN BẢN QUYẾT TOÁN" in minutes and "Đại diện bên B" in minutes and "Nguyen Van A" in minutes
    v = c.get(pay.url(f"/settlements/{qid}")).json()["item"]["values"]
    assert f"{v['settled_incl']:,}".replace(",", ".") in minutes
    assert c.get(pay.url(f"/settlements/{qid}/print?doc=xxx")).status_code == 422
    rows = sheet_values(c.get(pay.url(f"/settlements/{qid}/export")))
    assert any(r[1] == "Dao dat" for r in rows)


# ---------- TC4: báo cáo hợp đồng ----------

def test_tc4_contract_report(pay):
    qid = ready(pay)
    approve_qt(pay, qid)
    admin = pay.as_("admin")
    r = admin.get(pay.url("/reports/contracts"))
    assert r.status_code == 200, r.text
    rep = r.json()
    assert len(rep["items"]) == 1
    it = rep["items"][0]
    assert it["value_incl"] == 29_425_000
    assert it["paid"] > 0 and it["remaining"] == it["value_incl"] - it["paid"]
    assert it["settlement"]["status"] == "DA_DUYET" and it["retention_final"] == it["settlement"]["retention"] > 0
    assert rep["total"]["value_incl"] == it["value_incl"] and rep["total"]["paid"] == it["paid"]
    rows = sheet_values(admin.get(pay.url("/reports/contracts/export")))
    assert any(r0[0] == "Tổng cộng" for r0 in rows)


def test_tc4_report_without_settlement(pay):
    paid(pay)
    it = pay.as_("admin").get(pay.url("/reports/contracts")).json()["items"][0]
    assert it["settlement"] is None and it["retention_final"] == 0 and it["remaining"] == it["value_incl"] - it["paid"]


# ---------- TC5: quyền báo cáo ----------

def test_tc5_report_permission(pay):
    for who, code in (("qs", 200), ("pm", 200), ("tgd", 200), ("mh", 403), ("cht", 403), ("kt", 403)):
        assert pay.as_(who).get(pay.url("/reports/contracts")).status_code == code, who
    me = pay.as_("qs").get("/api/auth/me").json()
    assert me["can_view_report"] is True
    assert pay.as_("mh").get("/api/auth/me").json()["can_view_report"] is False
