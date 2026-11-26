// Kiểm phần tính toán của cây mã chi phí (spec 002). Chạy: node --test tests/js
import assert from "node:assert/strict";
import { test } from "node:test";
import { ancestorIds, buildIndex, fold, indexOfRow, matches, pathText, visibleRows } from "../../frontend/static/js/ui/tree-model.js";

const N = (id, code, parent_id, level, extra = {}) => ({ id, code, name: extra.name ?? `Ten ${code}`, parent_id, level, effective_active: true, context_only: false, ...extra });
const nodes = [
  N(1, "20", null, 1, { name: "Thiết bị" }),
  N(2, "20.01", 1, 2, { name: "Cẩu tháp" }),
  N(3, "30", null, 1, { name: "Vật tư" }),
  N(4, "30.01", 3, 2, { name: "Xi măng" }),
  N(5, "30.01.01", 4, 3, { name: "PC40" }),
  N(6, "30.02", 3, 2, { name: "Cát", effective_active: false }),
  N(7, "30.02.01", 6, 3, { name: "Cát vàng", effective_active: false }),
];

test("bỏ dấu tiếng Việt và so khớp không phân biệt hoa thường", () => {
  assert.equal(fold("Vật Tư Đặc Biệt"), "vat tu dac biet");
  assert.ok(matches(nodes[2], "vat tu"));
  assert.ok(matches(nodes[2], "VẬT"));
  assert.ok(matches(nodes[3], "30.01 xi mang"));
  assert.ok(!matches(nodes[3], "cat"));
  assert.ok(matches(nodes[0], "   "));               // từ khoá rỗng khớp mọi nút
});

test("chỉ hiện nút gốc khi chưa mở nhánh nào, cha trước con khi mở", () => {
  assert.deepEqual(visibleRows(nodes).map((r) => r.node.code), ["20", "30"]);
  const rows = visibleRows(nodes, { expanded: new Set([3, 4]) });
  assert.deepEqual(rows.map((r) => r.node.code), ["20", "30", "30.01", "30.01.01", "30.02"]);
  assert.equal(rows.find((r) => r.node.code === "30").expanded, true);
  assert.equal(rows.find((r) => r.node.code === "30.02").expanded, false);          // 30.02 có con nhưng chưa mở
  assert.equal(rows.find((r) => r.node.code === "30.01.01").hasChildren, false);
});

test("ẩn nút ngừng dùng và cả nhánh dưới nó khi tắt Hiện cả mã ngừng dùng", () => {
  const rows = visibleRows(nodes, { expanded: new Set([3, 6]), showInactive: false });
  assert.deepEqual(rows.map((r) => r.node.code), ["20", "30", "30.01"]);
  assert.equal(rows.find((r) => r.node.code === "30").hasChildren, true);
  const all = visibleRows(nodes, { expanded: new Set([3, 6]), showInactive: true });
  assert.ok(all.some((r) => r.node.code === "30.02.01"));
});

test("tìm kiếm chỉ hiện nút khớp cùng tổ tiên và tự mở nhánh", () => {
  const rows = visibleRows(nodes, { query: "pc40" });
  assert.deepEqual(rows.map((r) => r.node.code), ["30", "30.01", "30.01.01"]);
  assert.ok(rows[0].expanded && rows[1].expanded);
  assert.deepEqual(visibleRows(nodes, { query: "khong co" }), []);
  assert.deepEqual(visibleRows(nodes, { query: "cat", showInactive: false }), []);                      // nút khớp đều đã ngừng dùng
  assert.deepEqual(visibleRows(nodes, { query: "cat", showInactive: true }).map((r) => r.node.code), ["30", "30.02", "30.02.01"]);
});

test("đường dẫn và tổ tiên", () => {
  const { byId } = buildIndex(nodes);
  assert.deepEqual(ancestorIds(byId, 5), [4, 3]);
  assert.equal(pathText(byId, 5), "30 › 30.01 › 30.01.01");
  assert.equal(pathText(byId, 3), "30");
});

test("nút có cha không nằm trong danh sách được coi là gốc", () => {
  const partial = [N(10, "20.01", 99, 2), N(11, "20.01.05", 10, 3)];
  assert.deepEqual(visibleRows(partial, { expanded: new Set([10]) }).map((r) => r.node.code), ["20.01", "20.01.05"]);
});

test("nút chỉ làm đường dẫn không bị ẩn khi tắt hiện mã ngừng dùng", () => {
  const withContext = [N(20, "20", null, 1, { context_only: true, effective_active: undefined }), N(21, "20.01", 20, 2)];
  assert.deepEqual(visibleRows(withContext, { expanded: new Set([20]), showInactive: false }).map((r) => r.node.code), ["20", "20.01"]);
});

test("vị trí hàng trong danh sách đang hiện", () => {
  const rows = visibleRows(nodes, { expanded: new Set([3]) });
  assert.deepEqual(rows.map((r) => r.node.code), ["20", "30", "30.01", "30.02"]);
  assert.equal(indexOfRow(rows, 4), 2);
  assert.equal(indexOfRow(rows, 7), -1);
});
