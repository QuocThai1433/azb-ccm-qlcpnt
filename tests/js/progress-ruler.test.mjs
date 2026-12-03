// Hàm thuần của thước tiến độ dùng chung (ui/progress-ruler.js) và hero lãi của B7 (ui/profit-compare.js).
import test from "node:test";
import assert from "node:assert/strict";
import { hasRulerData, paceText, rulerTop } from "../../frontend/static/js/ui/progress-ruler.js";
import { profitScale } from "../../frontend/static/js/ui/profit-compare.js";

const row = (time, cost) => ({ time, cost });

test("câu kết luận: thấp hơn, sát, cao hơn kế hoạch; thiếu số thì không kết luận", () => {
  assert.match(paceText(row({}, { ac_pct: 41, pv_pct: 44 })), /thấp hơn kế hoạch 3 điểm/i);
  assert.match(paceText(row({}, { ac_pct: 50, pv_pct: 40 })), /cao hơn kế hoạch 10 điểm/i);
  assert.match(paceText(row({}, { ac_pct: 40.2, pv_pct: 40 })), /sát kế hoạch/i);
  assert.equal(paceText(row({}, null)), null);
  assert.equal(paceText(row({}, { ac_pct: null, pv_pct: 40 })), null);
});

test("có dữ liệu để vẽ thước không: theo mốc được chọn", () => {
  const noDates = { state: "NO_DATES", pct: null };
  assert.equal(hasRulerData(row(noDates, null)), false);
  assert.equal(hasRulerData(row({ state: "RUNNING", pct: 10 }, null)), true);
  assert.equal(hasRulerData(row({ state: "RUNNING", pct: 10 }, null), ["plan", "cost"]), false);   // B4 chỉ có kế hoạch và thực tế
  assert.equal(hasRulerData(row(noDates, { pv_pct: 0, ac_pct: 0 }), ["plan", "cost"]), true);      // số 0 vẫn là số
});

test("thang thước dài thêm khi chi vượt 100 %", () => {
  assert.equal(rulerTop([40, 50, 132.4]), 150);
  assert.equal(rulerTop([40, null]), 100);
});

test("thang hai thanh lãi: có vạch 0 khi một bên âm, đoạn thanh đúng chiều", () => {
  const s = profitScale(150, -50);                 // miền [-50, 150], dài 200
  assert.equal(s.hasNegative, true);
  assert.equal(s.zero, 25);
  assert.deepEqual(s.bar(150), { left: 25, width: 75 });
  assert.deepEqual(s.bar(-50), { left: 0, width: 25 });
});

test("thang hai thanh lãi: cả hai dương thì vạch 0 ở mép trái; bằng 0 không chia cho 0", () => {
  const s = profitScale(100, 40);
  assert.equal(s.hasNegative, false);
  assert.equal(s.zero, 0);
  assert.deepEqual(s.bar(40), { left: 0, width: 40 });
  assert.deepEqual(profitScale(0, 0).bar(0), { left: 0, width: 0 });
});
