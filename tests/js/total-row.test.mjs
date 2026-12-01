// Gộp mọi dự án thành một dòng cho biểu đồ tiến độ ở Trang chủ (ui/portfolio-progress.js: totalRow).
import test from "node:test";
import assert from "node:assert/strict";
import { totalRow } from "../../frontend/static/js/ui/portfolio-progress.js";

const proj = (start, end, pct, state, cost) => ({ start_date: start, end_date: end, time: { state, pct }, cost });

test("không có dự án thì không có dòng tổng", () => assert.equal(totalRow([]), null));

test("thời gian cộng theo số ngày, chi phí cộng theo ngân sách", () => {
  const rows = [
    proj("2026-01-01", "2026-01-11", 50, "RUNNING", { bac: 100, pv: 40, ac: 20 }),      // 10 ngày, qua 5
    proj("2026-01-01", "2026-01-31", 100, "PAST_END", { bac: 300, pv: 300, ac: 330 }),   // 30 ngày, qua 30
    proj(null, null, null, "NO_DATES", null),                                            // bỏ qua
  ];
  const r = totalRow(rows);
  assert.equal(r.time.pct, 87.5);                  // 35 / 40 ngày
  assert.equal(r.cost.pv_pct, 85);                 // 340 / 400
  assert.equal(r.cost.ac_pct, 87.5);               // 350 / 400
  assert.equal(r.cost.reports, 2);
  assert.equal(r.count, 3);
});

test("chưa dự án nào có báo cáo kỳ thì không có dãy chi phí", () => {
  const r = totalRow([proj("2026-01-01", "2026-01-11", 50, "RUNNING", null)]);
  assert.equal(r.cost, null);
  assert.equal(r.time.pct, 50);
});
