// Kiểm gom thay đổi khi so sánh hai phiên bản kế hoạch B2. Chạy: node --test tests/js
import assert from "node:assert/strict";
import { test } from "node:test";
import { groupChanges, summarize } from "../../frontend/static/js/compare-plan.js";

const wk = (week, old = 1125, nw = 1218, diff = 93) => ({ week, old, new: nw, diff });

test("các tuần liền nhau cùng mức đổi gom thành một khoảng, qua năm vẫn liền", () => {
  const g = groupChanges([wk("2026-12-21"), wk("2026-12-28"), wk("2027-01-04"), wk("2027-01-11")]);
  assert.equal(g.length, 1);
  assert.deepEqual([g[0].from, g[0].to, g[0].count, g[0].total], ["2026-12-21", "2027-01-11", 4, 372]);
  assert.equal(g[0].weeks.length, 4);
});

test("đổi mức hoặc đứt tuần thì tách nhóm", () => {
  const g = groupChanges([wk("2026-12-07"), wk("2026-12-14", 1125, 1300, 175), wk("2026-12-28", 1125, 1300, 175)]);
  assert.equal(g.length, 3);
  assert.deepEqual(g.map((x) => x.count), [1, 1, 1]);
});

test("không có thay đổi thì không có nhóm", () => {
  assert.deepEqual(groupChanges([]), []);
});

test("tổng hợp: cộng chênh lệch, hai hạng mục bù nhau thì ròng bằng 0", () => {
  const rows = [
    { code: "20.01", changes: [wk("2026-12-07"), wk("2026-12-14")] },
    { code: "60", changes: [wk("2026-12-07", 1875, 1781, -93), wk("2026-12-14", 1875, 1781, -93)] },
  ];
  assert.deepEqual(summarize(rows), { items: 2, cells: 4, net: 0 });
});
