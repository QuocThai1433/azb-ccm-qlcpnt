"""Bảng báo cáo tổng các dự án ở trang chủ (spec 020)."""
from datetime import date, timedelta

from sqlalchemy import select

from backend import clock
from backend.db import session_scope
from backend.models import Contract, CostLine, OutputLine, PeriodReport, Project, StockMove
from backend.services import b4 as svc
from tests.test_006_b3 import close, rn  # noqa: F401  (fixture rn dùng chung)
from tests.test_007_b4 import overrun

URL = "/api/dashboard/portfolio"


def rows(client) -> list[dict]:
    return client.get(URL).json()["projects"]


def only(client) -> dict:
    (row,) = rows(client)
    return row


def set_project(rn, **fields):
    with session_scope(rn.app.state.session_factory) as db:
        for k, v in fields.items():
            setattr(db.get(Project, rn.pid), k, v)


# ---------- TC1: ai thấy dự án nào ----------

def test_tc1_visibility(rn):
    r = rows(rn.as_("admin"))
    assert [p["code"] for p in r] == ["B-01"] and r[0]["name"] == "Du an thu nghiem B"
    assert [p["code"] for p in rows(rn.as_("pm"))] == ["B-01"]
    assert rn.as_("pm").get(URL).json()["today"] == clock.today().isoformat()             # trục Gantt dùng ngày của máy chủ
    set_project(rn, deleted_at=clock.now())                                      # dự án vào Thùng rác không còn trong bảng
    assert rows(rn.as_("admin")) == []


def test_status_name_for_active_and_finished_filter(rn):
    """Mỗi dòng có trạng thái dự án (chữ tiếng Việt) để giao diện lọc Đang hoạt động / Đã kết thúc (DONG)."""
    row = only(rn.as_("admin"))
    assert row["status"] != "DONG" and row["status_name"]
    set_project(rn, status="DONG")
    row = only(rn.as_("admin"))
    assert row["status"] == "DONG" and row["status_name"] == "Đã đóng"


def test_tc1_user_without_role_sees_nothing(rn, make_user, login_as):
    make_user("la@azb.test", full_name="la")                                      # có tài khoản nhưng chưa có vai trò ở dự án nào
    assert rows(login_as("la@azb.test")) == []


# ---------- TC2: tổng giá trị ----------

def test_tc2_value_contract_missing_and_permission(rn):
    assert only(rn.as_("pm"))["value"] == 1_000_000_000 and only(rn.as_("pm"))["has_contract"]
    cht = only(rn.as_("cht"))                                                     # CHT xem báo cáo nhưng không có quyền xem giá trị hợp đồng
    assert cht["value"] is None and cht["has_contract"] is True
    assert "1000000000" not in rn.as_("cht").get(URL).text                        # số không bị gửi ra rồi mới ẩn
    with session_scope(rn.app.state.session_factory) as db:
        db.delete(db.scalar(select(Contract).where(Contract.project_id == rn.pid)))
    miss = only(rn.as_("pm"))
    assert miss["value"] == 0 and miss["has_contract"] is False


# ---------- TC3: thanh thời gian ----------

def test_tc3_time_bar_states(rn):
    today = clock.today()
    p = rn.project()                                                              # fixture: bắt đầu thứ Hai cách đây 6 tuần, kéo dài 83 ngày
    rn_row = only(rn.as_("pm"))["time"]
    assert rn_row["state"] == "RUNNING" and rn_row["pct"] == round((today - p.start_date).days * 100 / 83, 1)
    set_project(rn, start_date=today + timedelta(days=3), end_date=today + timedelta(days=30))
    assert only(rn.as_("pm"))["time"] == {"state": "NOT_STARTED", "pct": 0.0}
    set_project(rn, start_date=today - timedelta(days=30), end_date=today - timedelta(days=1))
    assert only(rn.as_("pm"))["time"] == {"state": "PAST_END", "pct": 100.0}
    set_project(rn, status="DONG")                                                # đã đóng thì không bị coi là quá hạn
    assert only(rn.as_("pm"))["time"]["state"] == "RUNNING" and only(rn.as_("pm"))["time"]["pct"] == 100.0
    set_project(rn, start_date=None)
    assert only(rn.as_("pm"))["time"] == {"state": "NO_DATES", "pct": None}
    set_project(rn, start_date=today, end_date=today)                             # kết thúc không sau bắt đầu
    assert only(rn.as_("pm"))["time"]["state"] == "NO_DATES"


def test_time_progress_pure():
    d = date(2026, 1, 1)
    assert svc._time_progress(d, d + timedelta(days=100), d + timedelta(days=25), False) == {"state": "RUNNING", "pct": 25.0}
    assert svc._time_progress(d, d + timedelta(days=100), d + timedelta(days=100), False) == {"state": "RUNNING", "pct": 100.0}


# ---------- TC4: thanh chi phí ----------

def test_tc4_cost_bar_before_and_after_close(rn):
    pm = rn.as_("pm")
    r = only(pm)
    assert r["cost"] is None and r["cost_note"] == "NO_REPORT"                    # chưa chốt kỳ nào
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    r = only(pm)
    c = r["cost"]
    assert c["period"] == 1 and c["bac"] > 0 and c["ac"] > 0
    assert c["level"] == svc.level_of(c["bac"], c["pv"], c["ac"], 500, 500)       # dùng đúng công thức B4, không đặt công thức mới
    assert c["ac_pct"] == round(c["ac"] * 100 / c["bac"], 1) and c["pv_pct"] == round(c["pv"] * 100 / c["bac"], 1)
    assert r["cost_note"] is None


def test_tc4_scoped_department_gets_no_cost_bar(rn):
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    r = only(rn.as_("tp.vt"))                                                     # chỉ thấy mã phòng Vật tư: không so với thời gian cả dự án
    assert r["cost"] is None and r["cost_note"] == "NO_RIGHT" and r["value"] is None
    assert only(rn.as_("dt"))["cost"] is None and only(rn.as_("dt"))["cost_note"] == "NO_RIGHT"   # DT có quyền giá trị nhưng không xem báo cáo
    assert only(rn.as_("dt"))["value"] == 1_000_000_000


def test_tc4_zero_budget(rn):
    overrun(rn)
    close(rn.as_("qs"), rn, 1, True)
    with session_scope(rn.app.state.session_factory) as db:
        from backend.models import ReportRow
        rep = db.scalar(select(PeriodReport).where(PeriodReport.project_id == rn.pid))
        for r in db.scalars(select(ReportRow).where(ReportRow.report_id == rep.id)):
            r.bac = 0
    c = only(rn.as_("pm"))["cost"]
    assert c["bac"] == 0 and c["ac_pct"] is None and c["pv_pct"] is None and c["level"] in ("VUOT", "ON")


# ---------- TC5: thời gian cập nhật ----------

def test_tc5_updated_is_end_date_move(rn):
    # Cột Cập nhật chỉ có khi dự án dời ngày hoàn thành sang muộn hơn; sửa thông tin khác không làm xuất hiện.
    set_project(rn, end_date=date(2027, 3, 28), end_baseline=date(2027, 3, 28), end_moved_at=None, end_moved_from=None, end_moved_reason=None)
    pm = rn.as_("admin")                                                          # QT sửa được mọi dự án
    assert only(pm)["updated_at"] is None
    v = lambda: pm.get(f"/api/projects/{rn.pid}").json()["project"]["version"]
    r = pm.patch(f"/api/projects/{rn.pid}", headers=pm.csrf, json={"name": "Ten moi", "version": v()})
    assert r.status_code == 200 and only(pm)["updated_at"] is None
    r = pm.patch(f"/api/projects/{rn.pid}", headers=pm.csrf, json={"end_date": "2027-02-01", "version": v()})     # dời sớm hơn: không tính
    assert r.status_code == 200 and only(pm)["updated_at"] is None
    assert only(pm)["schedule_days"] == 55                                          # 28/03 -> 01/02 = sớm 55 ngày: vượt tiến độ
    r = pm.patch(f"/api/projects/{rn.pid}", headers=pm.csrf, json={"end_date": "2027-04-30", "version": v()})     # muộn hơn thiếu lý do
    assert r.status_code == 422 and "end_delay_reason" in r.json()["fields"]
    r = pm.patch(f"/api/projects/{rn.pid}", headers=pm.csrf, json={"end_date": "2027-04-30", "end_delay_reason": "ngắn", "version": v()})
    assert r.status_code == 422
    r = pm.patch(f"/api/projects/{rn.pid}", headers=pm.csrf, json={"end_date": "2027-04-30", "end_delay_reason": "Chủ đầu tư chậm bàn giao mặt bằng", "version": v()})
    assert r.status_code == 200
    row = only(pm)
    assert row["updated_at"] is not None and row["moved_from"] == "2027-02-01" and "mặt bằng" in row["moved_reason"]
    assert row["end_baseline"] == "2027-03-28" and row["schedule_days"] == -33     # 28/03 -> 30/04 = trễ 33 ngày so với hợp đồng


def test_requires_login(rn, client):
    assert client.get(URL).status_code in (401, 403)
