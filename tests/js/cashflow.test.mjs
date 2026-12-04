// Hàm thuần của trang Dòng tiền (ui/cashflow-model.js).
import test from "node:test";
import assert from "node:assert/strict";
import { boqRows, chartPoints, dayCount, scheduleBarPos, scheduleSpan, dayMonth, flowRange, netTone, niceStep, rowLabel, tickLabel, tickStep, troughRow } from "../../frontend/static/js/ui/cashflow-model.js";

const wk = (key, revenue, cost, cumulative) => ({ key, start: key, end: key.slice(0, 8) + String(Number(key.slice(8)) + 6).padStart(2, "0"), revenue, cost, net: revenue - cost, cumulative });

test("nhãn ngày, tuần, kỳ, tháng", () => {
  assert.equal(dayMonth("2026-12-07"), "07/12");
  assert.equal(rowLabel("week", wk("2026-12-07", 0, 0, 0)), "07/12–13/12");
  assert.equal(rowLabel("month", { key: "2026-12" }), "12/2026");
  assert.equal(rowLabel("period", { key: "K3", start: "2026-12-07", end: "2026-12-20" }), "Kỳ 3 (07/12–20/12)");
  assert.equal(rowLabel("period", { key: "K0", start: null, end: null }), "Kỳ 0");
  assert.equal(tickLabel("month", { key: "2027-01" }), "01/27");
  assert.equal(tickLabel("period", { key: "K2" }), "K2");
  assert.equal(tickLabel("week", wk("2026-12-14", 0, 0, 0)), "14/12");
});

test("tuần đáy: thuần luỹ kế thấp nhất và chỉ khi âm", () => {
  const rows = [wk("2026-12-07", 0, 500, -500), wk("2026-12-14", 0, 300, -800), wk("2026-12-21", 1500, 0, 700)];
  assert.equal(troughRow(rows).key, "2026-12-14");
  assert.equal(troughRow([wk("2026-12-07", 10, 0, 10)]), null);
  assert.equal(troughRow([]), null);
});

test("giọng điệu số: âm, dương, không", () => {
  assert.deepEqual([netTone(-1), netTone(5), netTone(0)], ["neg", "pos", "zero"]);
});

test("bước nhãn trục: không quá 12 nhãn", () => {
  assert.equal(tickStep(8), 1);
  assert.equal(tickStep(13), 2);
  assert.equal(tickStep(60), 5);
});

test("điểm vẽ giữ thứ tự và số", () => {
  const pts = chartPoints([wk("2026-12-07", 10, 4, 6)], "week");
  assert.deepEqual(pts, [{ label: "07/12–13/12", tick: "07/12", revenue: 10, cost: 4, net: 6, cumulative: 6 }]);
});

test("bước vạch đẹp: 1, 2, 5 × 10^n", () => {
  assert.equal(niceStep(1_400_000_000), 500_000_000);
  assert.equal(niceStep(100), 50);
  assert.equal(niceStep(8), 2);
  assert.equal(niceStep(0), 1);
});

test("trục tiền bao cả cột và đường luỹ kế âm, luôn có vạch 0 và vạch rơi đúng bội của bước", () => {
  const pts = chartPoints([wk("2026-12-07", 0, 900_000_000, -900_000_000), wk("2026-12-14", 500_000_000, 0, -400_000_000)], "week");
  const r = flowRange(pts);
  assert.ok(r.top >= 500_000_000 && r.bottom <= -900_000_000 && r.bottom < 0);
  assert.ok(r.top % r.step === 0);
  assert.ok(r.bottom % r.step === 0);
  assert.equal(r.step, 500_000_000);                                     // 1,4 tỷ chia 4 → bước 500 triệu
  assert.deepEqual(flowRange(chartPoints([wk("2026-12-07", 5, 3, 2)], "week")), { top: 6, bottom: 0, step: 2 });
  assert.deepEqual(flowRange([]), { top: 1, bottom: 0, step: 1 });
});

const IT = (code, start, end, revenue, cost, lines = 1) => ({ code, name: code, start, end, revenue, cost, lines });

test("số ngày thi công tính cả ngày đầu và cuối, qua tháng và năm nhuận", () => {
  assert.equal(dayCount("2026-12-07", "2026-12-07"), 1);
  assert.equal(dayCount("2026-12-30", "2027-01-02"), 4);
  assert.equal(dayCount("2028-02-28", "2028-03-01"), 3);
});

test("BOQ tổng hợp: thêm dòng tổng cộng, rỗng thì rỗng", () => {
  assert.deepEqual(boqRows([]), []);
  const rows = boqRows([IT("A", "2026-12-01", "2026-12-10", 100, 60, 2), IT("B", "2026-12-05", "2026-12-20", 50, 70, 3)]);
  assert.equal(rows.length, 3);
  assert.deepEqual(rows[2], { total: true, code: "", name: "", lines: 5, revenue: 150, cost: 130 });
});

test("trục tiến độ và vị trí thanh: trong 0–100 %, thanh ngắn vẫn thấy, thanh cuối không tràn", () => {
  const items = [IT("A", "2026-12-01", "2026-12-10", 1, 1), IT("B", "2026-12-20", "2026-12-30", 1, 1), IT("C", "2026-12-30", "2026-12-30", 1, 1)];
  const span = scheduleSpan(items);
  assert.deepEqual([span.fromIso, span.toIso, span.days], ["2026-12-01", "2026-12-30", 30]);
  assert.equal(scheduleSpan([]), null);
  for (const it of items) {
    const p = scheduleBarPos(it, span);
    assert.ok(p.left >= 0 && p.left + p.width <= 100.0001, it.code);
    assert.ok(p.width >= 1.5);
  }
  assert.equal(scheduleBarPos(items[0], span).left, 0);
});

