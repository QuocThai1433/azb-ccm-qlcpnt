// Phần thuần của màn xem gộp nhiều dự án (spec 021, TC3 và TC4).
import test from "node:test";
import assert from "node:assert/strict";
import { STEP_PATH, STATUS_OPTIONS, badgeKind, buildQuery, hasFilter, mergeGroups, toggleAll } from "../../frontend/static/js/ui/cross-model.js";

test("mọi bước có đường dẫn và danh sách trạng thái lọc (trừ b3 từng dòng)", () => {
  for (const step of ["b0", "b1", "b2", "b3", "b4", "ncr", "b5", "b6", "b7"]) {
    assert.match(STEP_PATH[step], /^\/du-an\//);
    assert.ok(STATUS_OPTIONS[step].length > 0);
  }
});

test("mergeGroups không lặp nhóm khi nạp trang kế hai lần", () => {
  const a = [{ project_id: 1 }, { project_id: 2 }];
  const merged = mergeGroups(a, [{ project_id: 2 }, { project_id: 3 }]);
  assert.deepEqual(merged.map((g) => g.project_id), [1, 2, 3]);
  assert.deepEqual(mergeGroups(merged, []).map((g) => g.project_id), [1, 2, 3]);
});

test("buildQuery bỏ ô trống, sắp id dự án, đổi tên ngày", () => {
  assert.deepEqual(buildQuery({ q: "  ", projects: new Set(), status: "", dateFrom: "", dateTo: "", includeClosed: false, view: "" }), { limit: 20 });
  const q = buildQuery({ q: " abc ", projects: new Set([5, 2]), status: "NHAP", dateFrom: "2026-01-01", dateTo: "2026-02-01", includeClosed: true, view: "lines" }, { after: "b-01", limit: 10 });
  assert.deepEqual(q, { after: "b-01", limit: 10, q: "abc", projects: "2,5", status: "NHAP", date_from: "2026-01-01", date_to: "2026-02-01", include_closed: "true", view: "lines" });
});

test("toggleAll: thu nếu đang mở hết, mở hết nếu chưa; rỗng thì rỗng", () => {
  const groups = [{ project_id: 1 }, { project_id: 2 }];
  assert.deepEqual([...toggleAll(new Set(), groups)], [1, 2]);
  assert.deepEqual([...toggleAll(new Set([1]), groups)], [1, 2]);
  assert.equal(toggleAll(new Set([1, 2]), groups).size, 0);
  assert.equal(toggleAll(new Set(), []).size, 0);
});

test("badgeKind: NCR mở là cam, kỳ mở là xanh nhạt; trạng thái xấu là đỏ", () => {
  assert.equal(badgeKind("ncr", "MO"), "warn");
  assert.equal(badgeKind("b3", "MO"), "info");
  assert.equal(badgeKind("b1", "DA_DUYET"), "ok");
  assert.equal(badgeKind("b4", "VUOT"), "bad");
  assert.equal(badgeKind("b0", "NONE"), "neutral");
});

test("hasFilter", () => {
  assert.equal(hasFilter({ q: "", projects: new Set(), status: "" }), false);
  assert.equal(hasFilter({ q: "x" }), true);
  assert.equal(hasFilter({ projects: new Set([1]) }), true);
  assert.equal(hasFilter({ includeClosed: true }), true);
});

import { MAX_ROWS, enterableProjects, isBlankRow, mapIndexes } from "../../frontend/static/js/ui/cross-model.js";

test("enterableProjects: chỉ dự án Thực hiện mà người này có việc ở B3", () => {
  const ps = [{ id: 1, status: "THUC_HIEN", step_access: { B3: "edit" } }, { id: 2, status: "THUC_HIEN", step_access: { B3: "view" } },
    { id: 3, status: "DONG", step_access: { B3: "edit" } }, { id: 4, status: "THUC_HIEN" }];
  assert.deepEqual(enterableProjects(ps).map((p) => p.id), [1]);
});

test("isBlankRow: dòng chỉ có dự án/ngày/loại mặc định là dòng trống", () => {
  assert.equal(isBlankRow({ project_id: 1, date: "2026-12-01", doc_type: "HOA_DON" }), true);
  assert.equal(isBlankRow({ amount: "1000" }), false);
  assert.equal(isBlankRow({ project_code_id: 5 }), false);
  assert.equal(MAX_ROWS, 200);
});

test("mapIndexes: đưa chỉ số dòng đã gửi về chỉ số dòng trên lưới", () => {
  const m = mapIndexes([0, 2, 5], [{ index: 1, message: "a" }, { index: 2, message: "b" }]);
  assert.equal(m.get(2).message, "a");
  assert.equal(m.get(5).message, "b");
  assert.equal(m.has(0), false);
});

// ---- Spec 022 việc B: chọn dòng và duyệt hàng loạt
import { approveKey, bulkItems, eligibleEntries, isDimmed, needsTypedCount, negativeKey, selKey, selectable, summarize, whyNot } from "../../frontend/static/js/ui/cross-model.js";

const act = (key, ok = true, why = null) => ({ key, ok, why });
const pmRow = (id) => ({ key: `rev-${id}`, obj: id, actions: [act("approve_pm"), act("reject")] });
const dim = { key: "rev-9", obj: 9, actions: [act("approve_pm", false, "Đang chờ PM/SM duyệt."), act("reject", false, "Đang chờ PM/SM duyệt.")] };
const none = { key: "rev-1", obj: 1, actions: [] };

test("TC2 dòng mờ khi có hành động nhưng không làm được; dòng không chờ duyệt không mờ", () => {
  assert.equal(isDimmed(dim), true);
  assert.equal(isDimmed(none), false);
  assert.equal(isDimmed(pmRow(1)), false);
  assert.equal(whyNot(dim), "Đang chờ PM/SM duyệt.");
  assert.equal(whyNot(pmRow(1)), "");
  assert.equal(selectable(pmRow(1)), true);
  assert.equal(selectable(dim), false);
  assert.equal(selectable(none), false);
});

test("approveKey và negativeKey tách hành động duyệt khỏi trả lại", () => {
  assert.equal(approveKey(pmRow(1)), "approve_pm");
  assert.equal(negativeKey(pmRow(1)), "reject");
  assert.equal(approveKey({ actions: [act("confirm")] }), "confirm");
  assert.equal(negativeKey({ actions: [act("confirm")] }), null);
});

test("summarize: cùng hành động thì trả khoá, khác nhau thì mixed, không có thì null", () => {
  const e = (pid, row) => ({ projectId: pid, row });
  assert.deepEqual(summarize([e(1, pmRow(1)), e(2, pmRow(2)), e(2, pmRow(3))]), { n: 3, projects: 2, approve: "approve_pm", negative: "reject" });
  const final = { key: "rev-4", obj: 4, actions: [act("approve_final"), act("reject")] };
  assert.equal(summarize([e(1, pmRow(1)), e(2, final)]).approve, "mixed");
  assert.equal(summarize([e(1, pmRow(1)), e(2, final)]).negative, "reject");
  assert.equal(summarize([e(1, { actions: [act("confirm")] })]).negative, null);
  assert.equal(summarize([]).approve, null);
});

test("TC6 chỉ duyệt cuối quyết toán phải gõ lại số", () => {
  assert.equal(needsTypedCount("b7", "approve_final"), true);
  assert.equal(needsTypedCount("b7", "approve_pm"), false);
  assert.equal(needsTypedCount("b1", "approve_final"), false);
  assert.equal(needsTypedCount("b3", "close_period"), true);
});

test("bulkItems và selKey; eligibleEntries bỏ dòng mờ, tối đa 100", () => {
  assert.deepEqual(bulkItems([{ projectId: 5, row: pmRow(7) }]), [{ project_id: 5, object_id: 7 }]);
  assert.equal(selKey(5, pmRow(7)), "5:rev-7");
  const groups = [{ project_id: 1, code: "A", name: "a", rows: [pmRow(1), dim, none] }, { project_id: 2, code: "B", name: "b", rows: [pmRow(2)] }];
  assert.deepEqual(eligibleEntries(groups).map((x) => x.projectId), [1, 2]);
  const big = [{ project_id: 1, code: "A", name: "a", rows: Array.from({ length: 150 }, (_, i) => pmRow(i)) }];
  assert.equal(eligibleEntries(big).length, 100);
});

test("022 chốt kỳ: dòng kỳ mở chọn được, dòng bị chặn mờ kèm lý do", () => {
  const ok = { actions: [{ key: "close_period", ok: true, why: null }] };
  const blocked = { actions: [{ key: "close_period", ok: false, why: "Kỳ 4 chưa kết thúc." }] };
  assert.equal(approveKey(ok), "close_period");
  assert.equal(selectable(blocked), false);
  assert.equal(whyNot(blocked), "Kỳ 4 chưa kết thúc.");
  assert.deepEqual(bulkItems([{ projectId: 7, row: { obj: 3 } }]), [{ project_id: 7, object_id: 3 }]);
});
