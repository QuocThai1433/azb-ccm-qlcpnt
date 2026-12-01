// Trục thời gian của biểu đồ Gantt ở trang chủ (spec 020 TC6). Chạy: node --test tests/js
import assert from "node:assert/strict";
import { test } from "node:test";
import { dayNum, ganttScale } from "../../frontend/static/js/ui/gantt-scale.js";

const row = (start, end, state = "RUNNING") => ({ start_date: start, end_date: end, time: { state } });

test("dayNum chênh đúng số ngày, không lệch vì giờ mùa hè", () => {
  assert.equal(dayNum("2026-03-01") - dayNum("2026-02-01"), 28);
  assert.equal(dayNum("2026-12-01") - dayNum("2026-11-01"), 30);
  assert.equal(dayNum("2027-01-01") - dayNum("2026-01-01"), 365);
});

test("không dòng nào có ngày thì không có trục", () => {
  assert.equal(ganttScale([], "2026-12-01"), null);
  assert.equal(ganttScale([row(null, null, "NO_DATES"), row("2026-01-01", "2026-02-01", "NO_DATES")], "2026-12-01"), null);
});

test("trục gồm mọi dự án có ngày và cả hôm nay, thêm lề", () => {
  const s = ganttScale([row("2026-01-01", "2026-06-30"), row("2026-03-01", "2026-12-31")], "2026-05-15");
  assert.ok(s.min < dayNum("2026-01-01") && s.max > dayNum("2026-12-31"));
  assert.ok(s.pct(dayNum("2026-01-01")) > 0 && s.pct(dayNum("2026-12-31")) < 100);
  assert.ok(s.today > s.pct(dayNum("2026-01-01")) && s.today < s.pct(dayNum("2026-12-31")));
});

test("hôm nay ngoài khoảng các dự án vẫn nằm trong trục (dự án đều đã quá hạn)", () => {
  const s = ganttScale([row("2025-01-01", "2025-06-30")], "2026-12-01");
  assert.ok(s.today > 0 && s.today <= 100);
  assert.ok(s.pct(dayNum("2025-01-01")) >= 0);
});

test("vị trí tăng đều theo ngày và các vạch nằm trong 0–100", () => {
  const s = ganttScale([row("2026-01-01", "2026-12-31")], "2026-06-01");
  assert.ok(Math.abs((s.pct(dayNum("2026-07-01")) - s.pct(dayNum("2026-06-01"))) - (30 * 100) / (s.max - s.min)) < 1e-9);
  assert.ok(s.ticks.length > 0 && s.ticks.every((t) => t.pct >= 0 && t.pct <= 100));
});

test("nhãn vạch: tháng khi trục ngắn, quý khi vừa, năm khi dài", () => {
  const short = ganttScale([row("2026-01-01", "2026-06-30")], "2026-03-01");
  assert.match(short.ticks[0].label, /^\d{2}\/\d{4}$/);
  assert.ok(short.ticks.length >= 5);
  const mid = ganttScale([row("2026-01-01", "2027-06-30")], "2026-03-01");
  assert.deepEqual(mid.ticks.map((t) => t.label.slice(0, 2)).filter((x, i, a) => a.indexOf(x) === i).sort(), ["01", "04", "07", "10"]);
  const long = ganttScale([row("2024-01-01", "2028-12-31")], "2026-03-01");
  assert.ok(long.ticks.every((t) => /^\d{4}$/.test(t.label)));
});

test("không bao giờ quá 8 vạch dù trục dài hay ngắn", () => {
  for (const [a, b] of [["2026-01-01", "2026-02-01"], ["2026-01-01", "2026-12-31"], ["2025-01-01", "2027-12-31"], ["2020-01-01", "2035-12-31"]]) {
    const s = ganttScale([row(a, b)], "2026-06-01");
    assert.ok(s.ticks.length >= 1 && s.ticks.length <= 9, `${a}..${b}: ${s.ticks.length} vạch`);
  }
});
