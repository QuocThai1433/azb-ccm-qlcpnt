"""B0 (spec 003): hợp đồng, BOQ, dự toán, tệp, bàn giao, đính chính, nhập Excel."""
import io

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Attachment
from tests.world import docx_bytes, pdf_bytes

CONTRACT = {"number": "HD-01/2026", "name": "Hop dong thi cong", "signed_date": "2026-11-01", "investor": "Cong ty A",
            "value": 10_000_000_000}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def contract(c, biz, **over):
    return c.post(biz.url("/contract"), headers=c.csrf, json={**CONTRACT, **over})


def upload(c, biz, kind="HOP_DONG", name="hd.pdf", data=None, note=None, reason=None):
    form = {"kind": kind}
    if note:
        form["note"] = note
    if reason:
        form["reason"] = reason
    return c.post(biz.url("/attachments"), headers=c.csrf, data=form, files={"file": (name, data if data is not None else pdf_bytes(), "application/octet-stream")})


def boq(c, biz, **body):
    return c.post(biz.url("/boq-lines"), headers=c.csrf, json=body)


def bid(c, biz, code, amount, **extra):
    return c.put(biz.url("/bid-estimates"), headers=c.csrf, json={"project_code_id": biz.node[code], "amount": amount, **extra})


def fill_all(c, biz, bid_amount=9_200_000_000):
    """Hồ sơ đủ 3 mục kiểm (BOQ và dự toán vẫn nhập thêm để các test về B1 và nhập Excel còn dùng)."""
    assert contract(c, biz).status_code == 200
    assert upload(c, biz, "HOP_DONG").status_code == 200
    assert upload(c, biz, "BAN_VE", "ban-ve.pdf").status_code == 200
    g = boq(c, biz, item="Phan mong", is_group=True, seq="1").json()["id"]
    assert boq(c, biz, item="Be tong", parent_id=g, unit="m3", qty="100", unit_price=2_000_000, seq="1.1").status_code == 200
    assert bid(c, biz, "30", bid_amount // 2).status_code == 200
    assert bid(c, biz, "40", bid_amount - bid_amount // 2).status_code == 200
    assert c.put(biz.url("/handover/no-notes"), headers=c.csrf, json={"value": True}).status_code == 200


def get(c, biz):
    return c.get(biz.url("/b0")).json()


# ---------- TC1, TC2: hợp đồng ----------

def test_tc1_one_contract_per_project(biz):
    dt = biz.as_("dt")
    assert contract(dt, biz).status_code == 200
    r = contract(dt, biz, number="HD-02")
    assert r.status_code == 409 and r.json()["code"] == "contract_exists"


@pytest.mark.parametrize("drop, field", [("number", "number"), ("signed_date", "signed_date"), ("investor", "investor"), ("value", "value"), ("name", "name")])
def test_tc2_missing_contract_fields(biz, drop, field):
    dt = biz.as_("dt")
    body = {k: v for k, v in CONTRACT.items() if k != drop}
    r = dt.post(biz.url("/contract"), headers=dt.csrf, json=body)
    assert r.status_code == 422 and field in r.json()["fields"], r.text


def test_contract_value_rules(biz):
    dt = biz.as_("dt")
    assert contract(dt, biz, value=-1).status_code == 422
    assert contract(dt, biz, value=1.5).status_code == 422                 # không số lẻ
    r = contract(dt, biz, vat=10, duration_days=365, completion_date="2027-11-01")
    assert r.status_code == 200 and r.json()["contract"]["vat"] == 10.0


def test_contract_schedule_compares_update_date_with_signed_date(biz):
    """Ngày cập nhật so với ngày ký cho biết trễ bao nhiêu ngày; số liệu hợp đồng giữ nguyên khi sửa."""
    from datetime import date, datetime, timezone
    from types import SimpleNamespace

    from backend.services.b0 import contract_schedule

    dt = biz.as_("dt")
    r = contract(dt, biz, duration_days=30)                       # ký 01/11/2026, hạn 01/12/2026
    assert r.status_code == 200
    r = dt.patch(biz.url("/contract"), headers=dt.csrf, json={"notes": "dinh chinh", "version": r.json()["contract"]["version"]})
    out = r.json()["contract"]
    assert out["signed_date"] == "2026-11-01" and out["value"] == CONTRACT["value"] and out["schedule"]["planned_end"] == "2026-12-01"
    # cập nhật 11/12/2026 (giờ VN): cách ngày ký 40 ngày, trễ 10 ngày so với hạn
    c = SimpleNamespace(signed_date=date(2026, 11, 1), duration_days=30, completion_date=None,
                        updated_at=datetime(2026, 12, 11, 8, 0, tzinfo=timezone.utc))
    s = contract_schedule(c)
    assert (s["elapsed_days"], s["late_days"], s["remaining_days"]) == (40, 10, 0)
    c.updated_at = datetime(2026, 11, 21, 8, 0, tzinfo=timezone.utc)
    s = contract_schedule(c)
    assert (s["elapsed_days"], s["late_days"], s["remaining_days"]) == (20, 0, 10)
    c.duration_days = None                                         # chưa có hạn thì không kết luận trễ
    assert contract_schedule(c)["late_days"] is None


# ---------- TC3: BOQ ----------

def test_tc3_boq_amounts_and_group_totals(biz):
    dt = biz.as_("dt")
    g = boq(dt, biz, item="Nhom", is_group=True, seq="1").json()["id"]
    # ba dòng có số lẻ: 0,333 × 1000 = 333; 1,5 × 3 = 4,5 → 5 (làm tròn); 2,25 × 1000,...
    r1 = boq(dt, biz, item="a", parent_id=g, unit="m", qty="0,333", unit_price=1000, seq="1.1")
    r2 = boq(dt, biz, item="b", parent_id=g, unit="m", qty="1,5", unit_price=3, seq="1.2")
    r3 = boq(dt, biz, item="c", parent_id=g, unit="m", qty="2,25", unit_price=7, seq="1.3")
    assert (r1.json()["amount"], r2.json()["amount"], r3.json()["amount"]) == (333, 5, 16)   # 4,5→5; 15,75→16
    data = get(dt, biz)
    group = next(x for x in data["boq"] if x["id"] == g)
    assert group["amount"] == 333 + 5 + 16 == data["boq_total"]            # nhóm bằng tổng con, tuyệt đối
    assert boq(dt, biz, item="x", parent_id=g, qty="1", unit_price=1, unit="m").status_code == 200
    # tối đa 3 cấp, cha phải là nhóm
    g2 = boq(dt, biz, item="G2", is_group=True, parent_id=g).json()["id"]
    g3 = boq(dt, biz, item="G3", is_group=True, parent_id=g2).json()["id"]
    assert boq(dt, biz, item="G4", is_group=True, parent_id=g3).status_code == 422
    leaf = r1.json()["id"]
    assert boq(dt, biz, item="con", parent_id=leaf).status_code == 422


def test_boq_validation(biz):
    dt = biz.as_("dt")
    assert boq(dt, biz, item="", qty="1", unit_price=1).status_code == 422
    assert boq(dt, biz, item="a", qty="-1", unit_price=1).status_code == 422
    assert boq(dt, biz, item="a", qty="1,2345", unit_price=1).status_code == 422     # tối đa 3 chữ số thập phân
    assert boq(dt, biz, item="a", qty="1", unit_price=1, unit="lạ").status_code == 422
    r = boq(dt, biz, item="a", qty="2", unit_price=5)
    rid = r.json()["id"]
    u = dt.patch(biz.url(f"/boq-lines/{rid}"), headers=dt.csrf, json={"qty": "3", "version": 1})
    assert u.status_code == 200 and u.json()["amount"] == 15
    stale = dt.patch(biz.url(f"/boq-lines/{rid}"), headers=dt.csrf, json={"qty": "9", "version": 1})
    assert stale.status_code == 409 and stale.json()["code"] == "conflict"


# ---------- TC4, TC5: cảnh báo lệch, lãi ----------

def test_bid_overlap_and_inactive(biz):
    dt = biz.as_("dt")
    assert bid(dt, biz, "30.01", 100).status_code == 200
    r = bid(dt, biz, "30", 200)                                              # cha khi con đã có số: cộng đôi
    assert r.status_code == 409 and r.json()["code"] == "bid_overlap"
    r = bid(dt, biz, "30.01.01", 5)
    assert r.status_code == 409
    assert bid(dt, biz, "50", -5).status_code == 422
    assert bid(dt, biz, "30.02", 50).status_code == 200


# ---------- TC6: kiểm trước khi gửi ----------

def test_tc6_submit_blocked_lists_missing(biz):
    """27/11/2026: chỉ còn 3 mục kiểm (hợp đồng + tệp Hợp đồng, tệp Bản vẽ, lưu ý); BOQ và dự toán không còn bắt buộc."""
    dt = biz.as_("dt")
    r = dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    assert r.status_code == 422 and r.json()["code"] == "handover_checklist"
    assert len(r.json()["missing"]) == 3
    assert [c["key"] for c in get(dt, biz)["checklist"]] == ["contract", "drawings", "notes"]
    contract(dt, biz)
    upload(dt, biz, "HOP_DONG")
    miss = dt.post(biz.url("/handover/submit"), headers=dt.csrf).json()["missing"]
    assert len(miss) == 2 and any("Bản vẽ" in m for m in miss) and any("lưu ý" in m for m in miss)
    upload(dt, biz, "BAN_VE", "bv.pdf")
    dt.post(biz.url("/handover-notes"), headers=dt.csrf, json={"content": "Chu y nen mong", "level": "CAO"})
    assert dt.post(biz.url("/handover/submit"), headers=dt.csrf).status_code == 200


def test_many_attachments_and_boq_kind_without_manual_boq(biz):
    """Khách gửi file: đính kèm nhiều tệp (kể cả loại BOQ, Dự toán) mà không nhập BOQ tay; tổng BOQ lệch hợp đồng không còn cảnh báo."""
    dt = biz.as_("dt")
    contract(dt, biz)
    names = [("HOP_DONG", "hd.pdf"), ("BAN_VE", "bv1.pdf"), ("BAN_VE", "bv2.pdf"), ("BOQ", "boq.pdf"), ("DU_TOAN", "dutoan.pdf")]
    for kind, name in names:
        assert upload(dt, biz, kind, name).status_code == 200, name
    data = get(dt, biz)
    assert len(data["attachments"]) == 5
    assert {a["kind_name"] for a in data["attachments"]} >= {"BOQ hợp đồng", "Dự toán dự thầu", "Bản vẽ"}
    assert data["warnings"] == [] and "profit" not in data
    assert upload(dt, biz, "KHONG_CO", "x.pdf").status_code == 422


def test_tc17_attach_by_link(biz):
    """TC17 (28/11/2026): link tới nơi chứa hồ sơ tổng hợp, tích nhiều loại; chỉ nhận http/https; tính vào mục kiểm."""
    dt = biz.as_("dt")
    contract(dt, biz)

    def link(**over):
        body = {"kinds": ["HOP_DONG", "BAN_VE", "BOQ"], "url": "https://drive.example.com/folder/abc", **over}
        return dt.post(biz.url("/attachments/link"), headers=dt.csrf, json=body)

    assert link().status_code == 200
    for bad in ("javascript:alert(1)", "ftp://x.com/a", "khong-phai-link", "https://"):
        assert link(url=bad).status_code == 422, bad
    assert link(kinds=[]).status_code == 422 and link(kinds=["KHONG_CO"]).status_code == 422
    data = get(dt, biz)
    assert len(data["attachments"]) == 1
    a = data["attachments"][0]
    assert a["url"] == "https://drive.example.com/folder/abc" and a["kind_name"] == "Hợp đồng, Bản vẽ, BOQ hợp đồng"
    checks = {c["key"]: c["ok"] for c in data["checklist"]}
    assert checks["contract"] and checks["drawings"]                       # một link đủ cả Hợp đồng lẫn Bản vẽ
    assert dt.get(biz.url(f"/attachments/{a['id']}/download")).status_code == 404     # link không có tệp để tải
    assert dt.post(biz.url(f"/attachments/{a['id']}/remove"), headers=dt.csrf, json={}).status_code == 200
    assert get(dt, biz)["attachments"] == []


def test_tc18_file_multiple_kinds(biz):
    """TC18 (27/11/2026): một tệp tích nhiều loại (HĐ + BOQ) tính vào đủ mục kiểm; loại sai hoặc rỗng bị từ chối; nhận bàn giao rồi chỉ nhận Khác."""
    dt, pm = biz.as_("dt"), biz.as_("pm")
    contract(dt, biz)
    assert upload(dt, biz, kind="HOP_DONG,BOQ", name="hd-boq.pdf").status_code == 200
    data = get(dt, biz)
    a = data["attachments"][0]
    assert a["kinds"] == ["HOP_DONG", "BOQ"] and a["kind_name"] == "Hợp đồng, BOQ hợp đồng" and a["kind"] == "HOP_DONG"
    checks = {c["key"]: c["ok"] for c in data["checklist"]}
    assert checks["contract"] and not checks["drawings"]                  # tệp này là HĐ + BOQ, chưa có bản vẽ
    assert upload(dt, biz, kind="BOQ,BAN_VE,BOQ", name="bv.pdf").status_code == 200      # trùng được gộp, thứ tự theo chuẩn
    kinds = [x["kinds"] for x in get(dt, biz)["attachments"]]
    assert kinds[1] == ["BAN_VE", "BOQ"]
    assert {c["key"]: c["ok"] for c in get(dt, biz)["checklist"]}["drawings"]
    for bad in ("", ",", "HOP_DONG,ZZZ", "ZZZ"):                           # loại lạ hoặc rỗng: 422
        assert upload(dt, biz, kind=bad, name="x.pdf").status_code == 422, bad
    assert len(get(dt, biz)["attachments"]) == 2
    assert upload(dt, biz, kind="BOQ", name="mot.pdf").status_code == 200  # một loại đơn như cũ
    assert get(dt, biz)["attachments"][2]["kinds"] == ["BOQ"]
    assert dt.put(biz.url("/handover/no-notes"), headers=dt.csrf, json={"value": True}).status_code == 200
    assert dt.post(biz.url("/handover/submit"), headers=dt.csrf).status_code == 200      # đủ 3 mục kiểm nhờ tệp tích nhiều loại
    assert pm.post(biz.url("/handover/accept"), headers=pm.csrf).status_code == 200
    assert upload(pm, biz, kind="KHAC,BOQ", name="y.pdf", note="bo sung").status_code == 409     # sau nhận: mọi loại phải là Khác
    assert upload(pm, biz, kind="KHAC", name="z.pdf", note="bo sung").status_code == 200


# ---------- TC7, TC8, TC9: nhận, trả lại ----------

def test_tc7_accept_moves_project_and_locks_dt(biz, app):
    dt, pm = biz.as_("dt"), biz.as_("pm")
    fill_all(dt, biz)
    assert dt.post(biz.url("/handover/submit"), headers=dt.csrf).status_code == 200
    assert boq(dt, biz, item="them", qty="1", unit_price=1).status_code == 409             # đã gửi: DT bị khoá
    r = pm.post(biz.url("/handover/accept"), headers=pm.csrf)
    assert r.status_code == 200
    assert biz.project().status == "LAP_NGAN_SACH"
    assert boq(dt, biz, item="them", qty="1", unit_price=1).status_code in (403, 409)      # DT chỉ còn xem
    with session_scope(app.state.session_factory) as db:
        e = db.scalars(select(AuditLog).where(AuditLog.action == "handover.accept")).one()
        assert e.email_snapshot == "pm@azb.test" and e.at is not None
    assert pm.post(biz.url("/handover/accept"), headers=pm.csrf).status_code == 409        # không nhận lần hai


def test_accept_needs_pm_on_project_and_dt_cannot(biz):
    dt = biz.as_("dt")
    fill_all(dt, biz)
    dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    assert dt.post(biz.url("/handover/accept"), headers=dt.csrf).status_code == 403
    qs = biz.as_("qs")
    assert qs.post(biz.url("/handover/accept"), headers=qs.csrf).status_code == 403


def test_accept_requires_project_pm_set(biz):
    dt, pm = biz.as_("dt"), biz.as_("pm")
    fill_all(dt, biz)
    dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    from backend.models import Project
    with session_scope(biz.app.state.session_factory) as db:
        db.get(Project, biz.pid).pm_user_id = None
    r = pm.post(biz.url("/handover/accept"), headers=pm.csrf)
    assert r.status_code == 409 and r.json()["code"] == "pm_missing"


def test_tc8_return_requires_reason_then_dt_edits(biz):
    dt, pm = biz.as_("dt"), biz.as_("pm")
    fill_all(dt, biz)
    dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    for bad in (None, "", "ngan"):
        r = pm.post(biz.url("/handover/return"), headers=pm.csrf, json={"reason": bad})
        assert r.status_code == 422 and "reason" in r.json()["fields"]
    r = pm.post(biz.url("/handover/return"), headers=pm.csrf, json={"reason": "Thieu ban ve ket cau tang ham"})
    assert r.status_code == 200 and r.json()["status"] == "NHAP"
    assert boq(dt, biz, item="them", qty="1", unit_price=1, unit="m").status_code == 200   # sửa được lại
    h = get(dt, biz)["handover"]
    assert h["status"] == "NHAP" and "Thieu ban ve" in h["return_reason"]


def test_tc9_only_one_open_handover(biz, app):
    dt = biz.as_("dt")
    dt.put(biz.url("/handover/no-notes"), headers=dt.csrf, json={"value": True})
    from backend.models import Handover
    with session_scope(app.state.session_factory) as db:
        db.add(Handover(project_id=biz.pid, status="DA_GUI"))
        from sqlalchemy.exc import IntegrityError
        with pytest.raises(IntegrityError):
            db.flush()                                                              # chỉ mục duy nhất từng phần chặn phiếu thứ hai
        db.rollback()


# ---------- TC10, TC11: đính chính ----------

def accepted(biz):
    dt, pm = biz.as_("dt"), biz.as_("pm")
    fill_all(dt, biz)
    dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    pm.post(biz.url("/handover/accept"), headers=pm.csrf)
    return dt, pm


def test_tc10_correction_needs_reason_and_logs_old_new(biz, app):
    dt, pm = accepted(biz)
    r = pm.patch(biz.url("/contract"), headers=pm.csrf, json={"value": 10_100_000_000})
    assert r.status_code == 422 and "reason" in r.json()["fields"]
    r = pm.patch(biz.url("/contract"), headers=pm.csrf, json={"value": 10_100_000_000, "reason": "Phu luc dieu chinh gia tri"})
    assert r.status_code == 200
    with session_scope(app.state.session_factory) as db:
        e = db.scalars(select(AuditLog).where(AuditLog.action == "contract.update")).one()
        assert "10000000000" in e.before_json and "10100000000" in e.after_json and "Phu luc" in e.after_json
    assert dt.patch(biz.url("/contract"), headers=dt.csrf, json={"investor": "Khac", "reason": "x" * 20}).status_code == 403
    # Sau khi Rev01 được duyệt (dự án sang LAP_KE_HOACH) mọi chỉnh sửa bị từ chối.
    biz.set_status("LAP_KE_HOACH")
    r = pm.patch(biz.url("/contract"), headers=pm.csrf, json={"value": 1, "reason": "x" * 20})
    assert r.status_code == 409 and r.json()["code"] == "b0_locked"
    assert boq(pm, biz, item="a", qty="1", unit_price=1, reason="x" * 20).status_code == 409
    assert bid(pm, biz, "50", 5, reason="x" * 20).status_code == 409


def test_after_receipt_only_other_attachment_with_note(biz):
    dt, pm = accepted(biz)
    r = upload(dt, biz, "BAN_VE", "them.pdf", note="x")
    assert r.status_code == 409
    assert upload(dt, biz, "KHAC", "khac.pdf").status_code == 409                          # thiếu ghi chú
    assert upload(dt, biz, "KHAC", "khac.pdf", note="Bien ban hop").status_code == 200


# ---------- TC12, TC13: nhập Excel ----------

def xlsx(rows, head):
    wb = Workbook()
    wb.active.append(head)
    for r in rows:
        wb.active.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


BOQ_HEAD = ["STT", "Hạng mục", "Đơn vị", "Khối lượng", "Đơn giá", "Thành tiền"]
BID_HEAD = ["Mã chi phí", "Số tiền", "Ghi chú"]


def send(c, url, data, mode="preview", sha=None, name="boq.xlsx"):
    form = {"mode": mode}
    if sha:
        form["expected_sha256"] = sha
    return c.post(url, headers=c.csrf, data=form, files={"file": (name, data, XLSX)})


def test_tc12_boq_excel_all_or_nothing(biz):
    dt = biz.as_("dt")
    url = biz.url("/boq/import")
    bad = xlsx([("1", "Phan mong", None, None, None, None),
                ("1.1", "Be tong", "m3", 100, 2000000, 999),              # thành tiền lệch
                ("1.2", "Thep", "kg", None, 5000, None),                 # thiếu khối lượng
                ("2", "", "m", 1, 1, None),                              # thiếu hạng mục
                ("3.1", "Mo coi", "m", 1, 1, None)], BOQ_HEAD)           # nhóm cha không có
    out = send(dt, url, bad).json()
    assert out["can_commit"] is False
    rows = {e["row"] for e in out["errors"]}
    assert {3, 4, 5, 6} <= rows
    assert send(dt, url, bad, "commit", out["sha256"]).status_code == 422
    assert get(dt, biz)["boq"] == []
    good = xlsx([("1.2", "Thep", "kg", "1,5", 1000, 1500), ("1", "Phan mong", None, None, None, None), ("1.1", "Be tong", "m3", 100, 2000000, 200000000)], BOQ_HEAD)
    out = send(dt, url, good).json()
    assert out["errors"] == [], out
    r = send(dt, url, good, "commit", out["sha256"])
    assert r.status_code == 200 and r.json()["imported"] == 3
    d = get(dt, biz)
    assert d["boq_total"] == 200_000_000 + 1500 and len(d["boq"]) == 3


def test_tc12_bid_excel_unknown_code_and_blank(biz):
    dt = biz.as_("dt")
    url = biz.url("/bid-estimates/import")
    data = xlsx([("ZZ99", 100, None), ("30", "abc", None), ("40", 500, "ghi chu")], BID_HEAD)
    out = send(dt, url, data, name="bid.xlsx").json()
    assert {e["row"] for e in out["errors"]} == {2, 3}
    assert "ánh xạ" in out["errors"][0]["message"]
    ok = xlsx([("30", 100, None), ("40", 500, "ghi chu")], BID_HEAD)
    out = send(dt, url, ok, name="bid.xlsx").json()
    r = send(dt, url, ok, "commit", out["sha256"], name="bid.xlsx")
    assert r.status_code == 200 and get(dt, biz)["bid_total"] == 600


def test_tc13_same_hash_warns(biz):
    dt = biz.as_("dt")
    url = biz.url("/bid-estimates/import")
    ok = xlsx([("30", 100, None)], BID_HEAD)
    out = send(dt, url, ok, name="b.xlsx").json()
    assert out["warnings"] == []
    send(dt, url, ok, "commit", out["sha256"], name="b.xlsx")
    again = send(dt, url, ok, name="b.xlsx").json()
    assert any("đã nhập ngày" in w for w in again["warnings"])
    assert again["errors"]                                                          # mã 30 đã có dự toán nên cũng báo lỗi


# ---------- TC14: tệp ----------

def test_tc14_file_rules(biz, app):
    dt, qs = biz.as_("dt"), biz.as_("qs")
    assert upload(dt, biz, "HOP_DONG", "virus.pdf", data=b"MZ\x90\x00 this is an exe").status_code == 422      # đổi đuôi .exe thành .pdf
    assert upload(dt, biz, "HOP_DONG", "a.exe", data=pdf_bytes()).status_code == 422
    assert upload(dt, biz, "HOP_DONG", "../../etc/passwd.pdf").status_code == 422
    assert upload(dt, biz, "HOP_DONG", "a\\b.pdf").status_code == 422
    big = pdf_bytes() + b"0" * (50 * 1024 * 1024)
    r = upload(dt, biz, "HOP_DONG", "big.pdf", data=big)
    assert r.status_code == 413 and r.json()["code"] == "file_too_big"
    assert upload(dt, biz, "HOP_DONG", "ok.docx", data=docx_bytes()).status_code == 200
    r = upload(dt, biz, "HOP_DONG", "ok.pdf")
    aid = r.json()["id"]
    # tải về: tên ngẫu nhiên, ngoài thư mục web, chỉ người có quyền
    with session_scope(app.state.session_factory) as db:
        a = db.get(Attachment, aid)
        assert a.stored_name != "ok.pdf" and len(a.sha256) == 64
        import hashlib
        assert a.sha256 == hashlib.sha256(pdf_bytes()).hexdigest()
    ok = qs.get(biz.url(f"/attachments/{aid}/download"))
    assert ok.status_code == 200 and ok.content == pdf_bytes() and "attachment" in ok.headers["content-disposition"]
    # bấm tên tệp để xem: PDF mở trong tab (inline), có kiểu nội dung đúng; vẫn kiểm quyền như tải về
    v = qs.get(biz.url(f"/attachments/{aid}/download?view=1"))
    assert v.status_code == 200 and v.headers["content-disposition"].startswith("inline") and v.headers["content-type"] == "application/pdf"
    assert biz.as_("mh").get(biz.url(f"/attachments/{aid}/download?view=1")).status_code == 403
    assert biz.as_("cht").get(biz.url(f"/attachments/{aid}/download")).status_code == 403
    assert biz.as_("mh").get(biz.url(f"/attachments/{aid}/download")).status_code == 403


def test_attachment_of_other_project_is_404(biz, make_project, make_user, grant, login_as):
    dt = biz.as_("dt")
    aid = upload(dt, biz, "HOP_DONG", "ok.pdf").json()["id"]
    other = make_project("B-02", "Khac")
    uid = make_user("other.dt@azb.test")
    grant(uid, "DT", other)
    c = login_as("other.dt@azb.test")
    assert c.get(f"/api/projects/{other}/attachments/{aid}/download").status_code == 404
    assert c.get(f"/api/projects/{biz.pid}/attachments/{aid}/download").status_code == 404


# ---------- TC15: DT chỉ thấy B0 ----------

def test_tc15_dt_sees_only_assigned_project(biz, make_project):
    dt = biz.as_("dt")
    other = make_project("B-03", "Khong gan")
    assert dt.get(f"/api/projects/{other}/b0").status_code == 404
    assert dt.get(biz.url("/b0")).status_code == 200


def test_note_rules(biz):
    dt = biz.as_("dt")
    assert dt.post(biz.url("/handover-notes"), headers=dt.csrf, json={"content": " ", "level": "TB"}).status_code == 422
    assert dt.post(biz.url("/handover-notes"), headers=dt.csrf, json={"content": "ok", "level": "XX"}).status_code == 422
    nid = dt.post(biz.url("/handover-notes"), headers=dt.csrf, json={"content": "Luu y 1", "level": "THAP"}).json()["id"]
    assert dt.put(biz.url("/handover/no-notes"), headers=dt.csrf, json={"value": True}).status_code == 409   # đang có lưu ý
    assert dt.post(biz.url(f"/handover-notes/{nid}/remove"), headers=dt.csrf, json={}).status_code == 200
    assert dt.put(biz.url("/handover/no-notes"), headers=dt.csrf, json={"value": True}).status_code == 200


def test_b0_templates_and_permissions(biz):
    dt = biz.as_("dt")
    r = dt.get(biz.url("/b0/import-template?kind=boq"))
    assert r.status_code == 200 and r.headers["content-type"].startswith(XLSX)
    assert dt.get(biz.url("/b0/import-template?kind=zzz")).status_code == 404
    for who in ("qs", "pm", "tgd"):                                                      # xem được nhưng không sửa được
        c = biz.as_(who)
        assert c.get(biz.url("/b0")).status_code == 200
        assert boq(c, biz, item="a", qty="1", unit_price=1).status_code in (403, 409)


# ---------- TC-G8: mọi thao tác ghi của B0 có nhật ký ----------

def test_every_b0_write_is_audited(biz, app):
    from tests.audited_routes import B0
    dt, pm = biz.as_("dt"), biz.as_("pm")
    fill_all(dt, biz)
    g = boq(dt, biz, item="Nhom X", is_group=True, seq="9").json()["id"]
    dt.patch(biz.url(f"/boq-lines/{g}"), headers=dt.csrf, json={"item": "Nhom Y"})
    dt.post(biz.url(f"/boq-lines/{g}/remove"), headers=dt.csrf, json={})
    dt.patch(biz.url("/contract"), headers=dt.csrf, json={"notes": "ghi chu"})
    d = get(dt, biz)
    dt.post(biz.url(f"/bid-estimates/{d['bid'][0]['id']}/remove"), headers=dt.csrf, json={})
    nid = dt.post(biz.url("/handover-notes"), headers=dt.csrf, json={"content": "Luu y", "level": "TB"}).json()["id"]
    dt.post(biz.url(f"/handover-notes/{nid}/remove"), headers=dt.csrf, json={})
    aid = upload(dt, biz, "KHAC", "k.pdf").json()["id"]
    dt.post(biz.url(f"/attachments/{aid}/remove"), headers=dt.csrf, json={})
    dt.post(biz.url("/attachments/link"), headers=dt.csrf, json={"kinds": ["KHAC"], "url": "https://example.com/a"})
    bid(dt, biz, "30", 1)
    send(dt, biz.url("/bid-estimates/import"), xlsx([("50", 7, None)], BID_HEAD), "preview", None, "b.xlsx")
    data = xlsx([("50", 7, None)], BID_HEAD)
    sha = send(dt, biz.url("/bid-estimates/import"), data, name="b.xlsx").json()["sha256"]
    send(dt, biz.url("/bid-estimates/import"), data, "commit", sha, "b.xlsx")
    data = xlsx([("5", "Hang", "m", 1, 5, None)], BOQ_HEAD)
    sha = send(dt, biz.url("/boq/import"), data).json()["sha256"]
    send(dt, biz.url("/boq/import"), data, "commit", sha)
    dt.put(biz.url("/handover/no-notes"), headers=dt.csrf, json={"value": True})
    assert dt.post(biz.url("/handover/submit"), headers=dt.csrf).status_code == 200
    pm.post(biz.url("/handover/return"), headers=pm.csrf, json={"reason": "Tra lai de bo sung"})
    dt.post(biz.url("/handover/submit"), headers=dt.csrf)
    pm.post(biz.url("/handover/accept"), headers=pm.csrf)
    with session_scope(app.state.session_factory) as db:
        recorded = {a.action for a in db.scalars(select(AuditLog))}
    missing = set(B0.values()) - recorded
    assert not missing, f"Thiếu nhật ký cho: {sorted(missing)}"
