"""023 phần A: phép tính dòng tiền thuần (TC1–TC4). Không cần CSDL."""
from datetime import date, timedelta

import pytest

from backend.services import cashflow as cf


def test_tc1_total_equals_t_and_s_shape():
    # 21 ngày đủ 3 tuần (thứ Hai 07/12/2026 đến Chủ nhật 27/12/2026)
    out = cf.spread(100_000_000, date(2026, 12, 7), date(2026, 12, 27))
    assert sum(out.values()) == 100_000_000
    a, b, c = (out[date(2026, 12, 7)], out[date(2026, 12, 14)], out[date(2026, 12, 21)])
    assert b > a and b > c                      # tuần giữa lớn nhất: hình S
    assert abs(a - c) <= 1                      # đối xứng (lệch tối đa phần dư đồng)


def test_tc1_cum_edges():
    assert cf.cum(1000, 0, 10) == 0
    assert cf.cum(1000, 10, 10) == 1000
    assert cf.cum(1000, 5, 10) == 500           # F(0,5) = 0,5
    assert cf.cum(1000, -3, 10) == 0 and cf.cum(1000, 99, 10) == 1000   # chặn 0..D


def test_tc2_single_week_and_mid_week_start():
    # trong đúng một tuần: cả số tiền vào tuần đó
    one = cf.spread(5_000_000, date(2026, 12, 9), date(2026, 12, 11))
    assert one == {date(2026, 12, 7): 5_000_000}
    # một ngày
    assert cf.spread(7, date(2026, 12, 9), date(2026, 12, 9)) == {date(2026, 12, 7): 7}
    # bắt đầu giữa tuần (thứ Tư 09/12) kéo qua tuần sau: tuần đầu chỉ tính phần ngày nằm trong khoảng
    out = cf.spread(1_000_000, date(2026, 12, 9), date(2026, 12, 20))
    assert set(out) == {date(2026, 12, 7), date(2026, 12, 14)}
    assert sum(out.values()) == 1_000_000
    assert out[date(2026, 12, 7)] == cf.cum(1_000_000, 5, 12)    # 09–13/12 = 5 ngày đầu


def test_tc3_remainder_to_last_week_and_sums_consistent():
    # 100 đồng chia cho 3 tuần: tổng luôn đúng, không âm
    for total in (1, 2, 3, 99, 100, 1_000_003, 123_456_789_012):
        for days in (1, 2, 7, 8, 14, 15, 100):
            start = date(2026, 11, 26)                              # giữa tuần, gần cuối tháng
            out = cf.spread(total, start, start + timedelta(days=days - 1))
            assert sum(out.values()) == total, (total, days)
            assert all(v > 0 for v in out.values())


def test_tc3_week_period_month_totals_match_and_boundaries():
    items = [cf.ItemFlow("A", date(2026, 11, 26), date(2027, 1, 10), 900_000_001, 700_000_003),
             cf.ItemFlow("B", date(2026, 12, 28), date(2027, 1, 3), 50_000_000, 40_000_000)]
    flows = cf.build(items)
    p1 = date(2026, 11, 23)
    s_week = cf.series(flows, "week", p1)
    s_period = cf.series(flows, "period", p1)
    s_month = cf.series(flows, "month", p1)
    for s in (s_week, s_period, s_month):
        assert sum(r["revenue"] for r in s["rows"]) == 950_000_001
        assert sum(r["cost"] for r in s["rows"]) == 740_000_003
        assert s["rows"][-1]["cumulative"] == 950_000_001 - 740_000_003
    # tuần 28/12/2026 (thứ Hai) tính vào tháng 12 dù 3 ngày của tuần thuộc tháng 1
    keys = [r["key"] for r in s_month["rows"]]
    assert keys == ["2026-11", "2026-12", "2027-01"]


def test_tc3_leap_year():
    out = cf.spread(1_000_000, date(2028, 2, 27), date(2028, 3, 2))    # 2028 nhuận: có 29/02
    assert sum(out.values()) == 1_000_000 and len(out) == 2


def test_tc4_revenue_and_cost_independent_with_net_and_cumulative():
    items = [cf.ItemFlow("A", date(2026, 12, 7), date(2026, 12, 13), 1_000, 600)]   # một tuần
    s = cf.series(cf.build(items), "week")
    assert s["rows"] == [{"key": "2026-12-07", "start": "2026-12-07", "end": "2026-12-13",
                          "revenue": 1_000, "cost": 600, "net": 400, "cumulative": 400}]
    assert s["totals"] == {"revenue": 1_000, "cost": 600, "net": 400}


def test_tc4_gap_weeks_filled_and_funding_peak():
    # Hạng mục chi sớm, thu muộn: thuần luỹ kế âm rồi dương
    items = [cf.ItemFlow("A", date(2026, 12, 7), date(2026, 12, 13), 0, 500),
             cf.ItemFlow("B", date(2026, 12, 28), date(2027, 1, 3), 900, 0)]
    s = cf.series(cf.build(items), "week")
    keys = [r["key"] for r in s["rows"]]
    assert keys == ["2026-12-07", "2026-12-14", "2026-12-21", "2026-12-28"]   # tuần trống được lấp
    assert s["peaks"]["funding"] == {"amount": 500, "at": "2026-12-07"}
    assert s["peaks"]["cost_peak"] == {"amount": 500, "at": "2026-12-07"}
    assert s["rows"][-1]["cumulative"] == 400


def test_tc4_zero_and_empty():
    assert cf.spread(0, date(2026, 12, 7), date(2026, 12, 20)) == {}
    s = cf.series(cf.build([]), "week")
    assert s["rows"] == [] and s["peaks"] == {"funding": None, "cost_peak": None}
    assert s["totals"] == {"revenue": 0, "cost": 0, "net": 0}


def test_period_without_p1_start_and_bad_mode():
    flows = cf.build([cf.ItemFlow("A", date(2026, 12, 7), date(2026, 12, 20), 100, 50)])
    assert cf.series(flows, "period", None)["rows"][0]["key"] == "K0"
    with pytest.raises(ValueError):
        cf.series(flows, "day")
    with pytest.raises(ValueError):
        cf.spread(1, date(2026, 12, 8), date(2026, 12, 7))
