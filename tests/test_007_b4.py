"""B4: so sánh, mức cảnh báo, báo cáo kỳ bất biến, NCR, bảng điều khiển (spec 007)."""
import io
from datetime import timedelta

import pytest
from openpyxl import load_workbook
from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog, Ncr, PlanCell, PlanVersion, Project
from backend.services import b4 as svc
from tests.test_006_b3 import close, day, lines, put_line, rn  # noqa: F401  (fixture rn dùng chung)

BAC, PV = 1_000_000_000, 400_000_000


# ---------- TC1 đến TC7: công thức và mức (số nguyên chính xác) ----------

def row(bac=BAC, pv=PV, ac=0, vo=False, t5=500, t6=500):
    r = {"bac": bac, "pv_cum": pv, "ac_cum": ac, "level_name": svc.level_of(bac, pv, ac, t5, t6, vo)}
    return svc.derived(r)


@pytest.mark.parametrize("tc, ac, cv, cv_pct, fc, ov, level", [
    ("TC1", 395_000_000, -5_000_000, "-1,25", 995_000_000, "-0,50", "ON"),
    ("TC2", 410_000_000, 10_000_000, "2,50", 1_010_000_000, "1,00", "CHU_Y"),
    ("TC3", 430_000_000, 30_000_000, "7,50", 1_030_000_000, "3,00", "CHU_Y"),
    ("TC4", 460_000_000, 60_000_000, "15,00", 1_060_000_000, "6,00", "VUOT"),
    ("TC5", 300_000_000, -100_000_000, "-25,00", 900_000_000, "-10,00", "CHU_Y"),
    ("TC6a", 450_000_000, 50_000_000, "12,50", 1_050_000_000, "5,00", "CHU_Y"),        # đúng 5,00%: chưa vượt
    ("TC6b", 450_000_001, 50_000_001, "12,50", 1_050_000_001, "5,00", "VUOT"),         # hiển thị 5,00% nhưng số chính xác đã vượt
])
def test_tc1_to_6_formulas(tc, ac, cv, cv_pct, fc, ov, level):
    r = row(ac=ac)
    assert (r["cv"], r["cv_pct"], r["fc"], r["ov_pct"], r["level_name"]) == (cv, cv_pct, fc, ov, level), tc


def test_tc3_and_tc4_proposal():
    assert row(ac=430_000_000)["proposal"] == "6" and row(ac=460_000_000)["proposal"] == "5" and row(ac=395_000_000)["proposal"] is None


def test_tc7_zero_plan_and_zero_budget():
    r = row(bac=BAC, pv=0, ac=5)
    assert r["over_plan"] and r["cv_pct"] is None and r["level_name"] == "CHU_Y"
    assert row(bac=0, pv=0, ac=1)["level_name"] == "VUOT"
    assert row(bac=0, pv=0, ac=0)["level_name"] == "ON"


def test_tc8_threshold_applied_at_calculation():
    assert row(ac=460_000_000, t5=1000)["level_name"] == "CHU_Y"                      # ngưỡng 10%
    assert row(ac=460_000_000, t5=500)["level_name"] == "VUOT"


# ---------- dữ liệu thử cho luồng chốt kỳ ----------

def seed_plan(rn):
    """KH v1 (đã duyệt): 40.01 có 20M ở tuần 1, 20M ở tuần 2 (kỳ 1), 20M ở kỳ 2."""
    with session_scope(rn.app.state.session_factory) as db:
        v = db.scalar(select(PlanVersion).where(PlanVersion.project_id == rn.pid))
        for off, amount in ((0, 20_000_000), (7, 20_000_000), (14, 20_000_000)):
            db.add(PlanCell(version_id=v.id, project_code_id=rn.node["40.01"], week_start=rn.p1 + timedelta(days=off), amount=amount))
        for code, amount in (("30.01.01", 60_000_000), ("30.01.02", 40_000_000)):          # mã 30 đi đúng kế hoạch
            db.add(PlanCell(version_id=v.id, project_code_id=rn.node[code], week_start=rn.p1, amount=amount))
        return v.id


def overrun(rn):
    seed_plan(rn)
    put_line(rn, "BRAVO", "40.01", 50_000_000, d=day(rn.p1, 1, 1), doc_no="B1")        # PV kỳ 1 = 40M, AC = 50M: vượt 11,1% ngân sách 90M
    put_line(rn, "BRAVO", "50", 40_000_000, d=day(rn.p1, 1, 2), doc_no="B2")           # ngân sách 30M, không kế hoạch: vượt
    put_line(rn, "BRAVO", "30.01.01", 5_000_000, d=day(rn.p1, 1, 3), doc_no="B3")      # nguồn đối chiếu của mã 30: không tính
    put_line(rn, "XUAT_KHO", "30.01.01", 60_000_000, d=day(rn.p1, 1, 3), doc_no="X1", check="DA_KIEM")
    put_line(rn, "XUAT_KHO", "30.01.02", 40_000_000, d=day(rn.p1, 1, 4), doc_no="X2", check="DA_KIEM")


def report(c, rn, k="current"):
    return c.get(rn.url(f"/reports/{k}")).json()


def by_code(rep):
    return {r["code"]: r for r in rep["rows"]}


def test_close_generates_immutable_report_and_ncr(rn):
    overrun(rn)
    qs = rn.as_("qs")
    assert close(qs, rn, 1, True).status_code == 200
    rep = report(qs, rn, 1)
    r = by_code(rep)
    assert not rep["provisional"] and rep["plan_version"] == 1 and rep["rev"] == 1 and rep["thresholds"] == {"t5_bp": 500, "t6_bp": 500}
    assert (r["40"]["bac"], r["40"]["pv_cum"], r["40"]["ac_cum"], r["40"]["cv"], r["40"]["fc"], r["40"]["level_name"]) == (90_000_000, 40_000_000, 50_000_000, 10_000_000, 100_000_000, "VUOT")
    assert r["40"]["ac_unchecked_cum"] == 50_000_000 and r["40"]["ov_pct"] == "11,11"       # TC12: chưa kiểm vẫn nằm trong AC
    assert r["30"]["ac_cum"] == 100_000_000                                                  # TC12: dòng Bravo mã 30 là đối chiếu, không tính
    assert r["50"]["level_name"] == "VUOT" and r["20"]["level_name"] == "ON"
    # TC13: cha = tổng con ở mọi cột; NCR chỉ ở cấp 1
    for col in ("bac", "pv_cum", "ac_cum", "ac_period"):
        assert r["30"][col] == r["30.01"][col] + r["30.02"][col] and r["30.01"][col] == r["30.01.01"][col] + r["30.01.02"][col]
    # TC14: NCR cho mỗi mã cấp 1 vượt, số tăng dần
    items = qs.get(rn.url("/ncrs")).json()["items"]
    assert [(n["number"], n["code"], n["status"]) for n in items] == [("NCR-B-01-001", "40", "MO"), ("NCR-B-01-002", "50", "MO")]
    assert items[0]["bac"] == 90_000_000 and items[0]["ac"] == 50_000_000 and items[0]["fc"] == 100_000_000 and items[0]["ov"] == "11,11%"


def test_tc10_old_report_unchanged_after_adjustment_and_new_plan(rn):
    overrun(rn)
    qs, kt = rn.as_("qs"), rn.as_("kt")
    close(qs, rn, 1, True)
    before = report(qs, rn, 1)["rows"]
    lid = next(x["id"] for x in lines(kt, rn)["lines"] if x["doc_no"] == "B1")
    assert kt.post(rn.url(f"/costs/{lid}/adjust"), headers=kt.csrf, json={"amount": -50_000_000, "reason": "Hach toan nham ky truoc"}).status_code == 200
    with session_scope(rn.app.state.session_factory) as db:
        db.add(PlanVersion(project_id=rn.pid, number=2, status="DA_DUYET", based_rev_id=1))
    after = report(qs, rn, 1)
    assert after["rows"] == before and after["plan_version"] == 1 and after["rev"] == 1


def test_tc11_provisional_not_stored(rn):
    overrun(rn)
    qs = rn.as_("qs")
    cur = report(qs, rn)
    assert cur["provisional"] and "Tạm tính" in cur["label"] and cur["period"] == 4
    assert qs.get(rn.url("/reports")).json()["items"] == []
    put_line(rn, "NHAP_TAY", "40.01", 7_000_000, d=day(rn.p1, 4, 0), doc_no="N9")
    assert by_code(report(qs, rn))["40"]["ac_cum"] == by_code(cur)["40"]["ac_cum"] + 7_000_000
    assert qs.get(rn.url("/reports/1")).status_code == 404


def test_tc9_vo_flag_forces_over_level(rn):
    seed_plan(rn)
    qs = rn.as_("qs")
    put_line(rn, "BRAVO", "40.01", 40_000_000, d=day(rn.p1, 1, 1), doc_no="B1")        # đúng kế hoạch: ổn
    assert by_code(report(qs, rn, "current"))["40"]["level_name"] != "VUOT"
    r = qs.put(rn.url(f"/vo-flags/{rn.node['40']}"), headers=qs.csrf, json={"active": True, "note": "VO CDT ngay 20/11"})
    assert r.status_code == 200
    assert rn.as_("pm").put(rn.url(f"/vo-flags/{rn.node['40']}"), headers=rn.as_("pm").csrf, json={"active": False}).status_code == 403
    assert close(qs, rn, 1, True).status_code == 200
    assert by_code(report(qs, rn, 1))["40"]["level_name"] == "VUOT"
    with session_scope(rn.app.state.session_factory) as db:
        a = db.scalars(select(AuditLog).where(AuditLog.action == "vo.flag")).one()
        assert a.email_snapshot == "qs@azb.test" and "VO CDT" in (a.after_json or "")


def test_tc8_closed_report_keeps_old_threshold(rn):
    overrun(rn)
    qs = rn.as_("qs")
    close(qs, rn, 1, True)
    with session_scope(rn.app.state.session_factory) as db:
        db.get(Project, rn.pid).threshold5_bp = 5000
    assert report(qs, rn, 1)["thresholds"]["t5_bp"] == 500 and by_code(report(qs, rn, 1))["40"]["level_name"] == "VUOT"
    assert report(qs, rn)["thresholds"]["t5_bp"] == 5000


# ---------- NCR ----------

LONG = "Nguyen nhan: gia vat tu tang va khoi luong phat sinh"


def first_ncr(rn):
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    return rn.as_("qs").get(rn.url("/ncrs")).json()["items"][0]["id"]


def test_tc15_explain_rules(rn):
    nid = first_ncr(rn)
    ccm, vt = rn.as_("tp.ccm"), rn.as_("tp.vt")
    url = rn.url(f"/ncrs/{nid}/explain")
    assert vt.post(url, headers=vt.csrf, json={"cause": LONG, "action": LONG}).status_code == 404       # code 40 ngoài phạm vi P.VT
    r = ccm.post(url, headers=ccm.csrf, json={"cause": "ngan", "action": LONG})
    assert r.status_code == 422 and "cause" in r.json()["fields"]
    assert rn.as_("kt").post(url, headers=rn.as_("kt").csrf, json={"cause": LONG, "action": LONG}).status_code == 403
    r = ccm.post(url, headers=ccm.csrf, json={"cause": LONG, "action": "Dieu chinh tien do va dam phan lai don gia"})
    assert r.status_code == 200 and r.json()["status"] == "DA_GIAI_TRINH"


def test_tc16_close_and_return_rules(rn):
    nid = first_ncr(rn)
    pm, ccm = rn.as_("pm"), rn.as_("tp.ccm")
    close_url, ret_url = rn.url(f"/ncrs/{nid}/close"), rn.url(f"/ncrs/{nid}/return")
    assert pm.post(close_url, headers=pm.csrf, json={"conclusion": "DA_KHAC_PHUC"}).status_code == 409          # chưa giải trình
    ccm.post(rn.url(f"/ncrs/{nid}/explain"), headers=ccm.csrf, json={"cause": LONG, "action": LONG})
    assert ccm.post(close_url, headers=ccm.csrf, json={"conclusion": "DA_KHAC_PHUC"}).status_code == 403       # chỉ PM/SM
    assert pm.post(close_url, headers=pm.csrf, json={}).status_code == 422
    assert pm.post(ret_url, headers=pm.csrf, json={"reason": "ngan"}).status_code == 422
    assert pm.post(ret_url, headers=pm.csrf, json={"reason": "Chua ro nguyen nhan goc"}).json()["status"] == "MO"
    ccm.post(rn.url(f"/ncrs/{nid}/explain"), headers=ccm.csrf, json={"cause": LONG, "action": LONG})
    r = pm.post(close_url, headers=pm.csrf, json={"conclusion": "CAP_NHAT_NGAN_SACH"})
    assert r.status_code == 200 and r.json()["status"] == "DONG" and r.json()["conclusion"] == "CAP_NHAT_NGAN_SACH"


def test_tc17_overdue_label_and_inbox(rn):
    nid = first_ncr(rn)
    with session_scope(rn.app.state.session_factory) as db:
        db.get(Ncr, nid).due_date = rn.p1  # đã quá hạn
    ccm = rn.as_("tp.ccm")
    n = next(x for x in ccm.get(rn.url("/ncrs")).json()["items"] if x["id"] == nid)
    assert n["overdue_days"] > 0
    items = ccm.get("/api/inbox").json()["items"]
    assert any("Quá hạn" in i["title"] and "NCR-B-01-001" in i["title"] for i in items)


def test_tc14_tc18_repeat_and_new_ncr_after_close(rn):
    nid = first_ncr(rn)
    qs, pm, ccm = rn.as_("qs"), rn.as_("pm"), rn.as_("tp.ccm")
    put_line(rn, "BRAVO", "40.01", 40_000_000, d=day(rn.p1, 2, 1), doc_no="K2")
    assert close(qs, rn, 2, True).status_code == 200                                      # kỳ 2: mã 40 vẫn vượt, NCR còn mở
    items = qs.get(rn.url("/ncrs")).json()["items"]
    assert [n["number"] for n in items] == ["NCR-B-01-001", "NCR-B-01-002"]               # không mở thêm
    d = qs.get(rn.url(f"/ncrs/{nid}")).json()
    assert any("Kỳ 2 vẫn VƯỢT" in e["text"] for e in d["events"])
    ccm.post(rn.url(f"/ncrs/{nid}/explain"), headers=ccm.csrf, json={"cause": LONG, "action": LONG})
    pm.post(rn.url(f"/ncrs/{nid}/close"), headers=pm.csrf, json={"conclusion": "CHAP_NHAN_VUOT"})
    put_line(rn, "BRAVO", "40.01", 1_000_000, d=day(rn.p1, 3, 1), doc_no="K3")
    assert close(qs, rn, 3, True).status_code == 200
    new = [n for n in qs.get(rn.url("/ncrs")).json()["items"] if n["code"] == "40" and n["status"] == "MO"]
    assert len(new) == 1 and new[0]["ref_ncr_id"] == nid and new[0]["number"] == "NCR-B-01-003"


# ---------- dòng cấu thành, xuất, bảng điều khiển, phạm vi ----------

def test_tc19_drill_down_matches_numbers_and_scope(rn):
    overrun(rn)
    qs = rn.as_("qs")
    close(qs, rn, 1, True)
    ac = qs.get(rn.url(f"/report-lines?node_id={rn.node['30']}&kind=ac&k=1")).json()
    assert ac["total"] == by_code(report(qs, rn, 1))["30"]["ac_cum"] == 100_000_000 and sorted(i["doc_no"] for i in ac["items"]) == ["X1", "X2"]
    pv = qs.get(rn.url(f"/report-lines?node_id={rn.node['40']}&kind=pv&k=1")).json()
    assert pv["total"] == 40_000_000 and len(pv["items"]) == 2
    assert rn.as_("tp.vt").get(rn.url(f"/report-lines?node_id={rn.node['40']}&kind=ac&k=1")).status_code == 404


def test_tc20_dashboard_counts_and_series(rn):
    overrun(rn)
    qs = rn.as_("qs")
    close(qs, rn, 1, True)
    d = qs.get(rn.url("/dashboard")).json()
    assert d["summary"]["counts"] == {"ON": 5, "CHU_Y": 0, "VUOT": 2} or sum(d["summary"]["counts"].values()) == 7
    assert d["summary"]["counts"]["VUOT"] == 2 and d["series"] == [{"period": 1, "pv": 140_000_000, "ac": 190_000_000}]
    assert {n["number"] for n in d["ncrs"]} == {"NCR-B-01-001", "NCR-B-01-002"} and d["assumption"]


def test_tc21_export_matches_and_scoped(rn):
    overrun(rn)
    qs = rn.as_("qs")
    close(qs, rn, 1, True)
    wb = load_workbook(io.BytesIO(qs.get(rn.url("/reports/1/export")).content))
    cells = [[c.value for c in r] for r in wb.active.iter_rows()]
    assert any(r[0] == "40" and r[2] == 90_000_000 and r[4] == 50_000_000 for r in cells)
    assert any("Xuất bởi" in str(r[0]) for r in cells) and any("EVM" in str(r[0]) for r in cells)       # TC22: giả định ở chân báo cáo
    vt = load_workbook(io.BytesIO(rn.as_("tp.vt").get(rn.url("/reports/1/export")).content))
    codes = {r[0].value for r in vt.active.iter_rows(min_row=3) if r[0].value and str(r[0].value)[0].isdigit()}
    assert codes and all(c.startswith("30") for c in codes)


def test_tc22_assumption_in_report(rn):
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    a = report(rn.as_("qs"), rn, 1)["assumption"]
    assert "khoản chênh" in a and "EVM" in a


def test_tc23_overview_and_permissions(rn):
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    pm = rn.as_("pm")
    o = pm.get("/api/dashboard/overview").json()["projects"]
    assert [p["code"] for p in o] == ["B-01"] and o[0]["counts"]["VUOT"] == 2 and o[0]["open_ncr"] == 2
    assert rn.as_("dt").get("/api/dashboard/overview").json()["projects"] == []
    assert rn.as_("dt").get(rn.url("/reports/1")).status_code == 403
    vt = rn.as_("tp.vt").get(rn.url("/ncrs")).json()["items"]
    assert vt == []                                                                         # NCR của mã 40, 50 không thuộc P.VT
    assert all(r["code"].startswith("30") for r in report(rn.as_("tp.vt"), rn, 1)["rows"])


def test_close_fails_without_plan_keeps_period_open(rn):
    with session_scope(rn.app.state.session_factory) as db:
        for v in db.scalars(select(PlanVersion).where(PlanVersion.project_id == rn.pid)):
            db.delete(v)
    r = close(rn.as_("qs"), rn, 1, True)
    assert r.status_code == 409 and r.json()["code"] == "report_inputs"
    assert rn.as_("qs").get(rn.url("/periods")).json()["periods"][0]["status"] == "MO"
