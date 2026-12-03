// Hàm thuần của khối đầu Trang chủ (ui/home-hero.js): đếm mức, tổng NCR, tổng giá trị, thang thước.
import test from "node:test";
import assert from "node:assert/strict";
import { contextText, ncrTotals, rulerTop, sumValue, tallyLevels } from "../../frontend/static/js/ui/home-hero.js";

const p = (level, note = null, value = 0) => ({ cost: level ? { level } : null, cost_note: level ? null : note, value });

test("đếm dự án theo mức; chưa chốt kỳ tính riêng; không có quyền xem chi phí thì không đếm", () => {
  const t = tallyLevels([p("ON"), p("ON"), p("CHU_Y"), p("VUOT"), p(null, "NO_REPORT"), p(null, "NO_RIGHT")]);
  assert.deepEqual(t, { ON: 2, CHU_Y: 1, VUOT: 1, NONE: 1 });
});

test("không dự án nào thì mọi số bằng 0", () => assert.deepEqual(tallyLevels([]), { ON: 0, CHU_Y: 0, VUOT: 0, NONE: 0 }));

test("tổng NCR đang mở và quá hạn", () => {
  assert.deepEqual(ncrTotals([{ open_ncr: 3, overdue_ncr: 1 }, { open_ncr: 2, overdue_ncr: 0 }]), { open: 5, overdue: 1 });
  assert.deepEqual(ncrTotals([]), { open: 0, overdue: 0 });
});

test("tổng giá trị bỏ qua dự án không có quyền xem giá trị và đếm chúng riêng", () => {
  assert.deepEqual(sumValue([p("ON", null, 100), p("ON", null, 50), p("ON", null, null)]), { total: 150, hidden: 1, known: 2 });
});

test("dự án chưa có hợp đồng không cộng và không bị coi là bị ẩn", () => {
  assert.deepEqual(sumValue([{ value: 0, has_contract: false }, { value: 70, has_contract: true }]), { total: 70, hidden: 0, known: 1 });
  assert.equal(contextText([{ value: 0, has_contract: false }, { value: 0, has_contract: false }]), "2 dự án");
});

test("dòng ngữ cảnh: có số dự án; ẩn tổng giá trị khi không dự án nào cho xem giá trị", () => {
  assert.equal(contextText([]), "");
  assert.match(contextText([p("ON", null, 1e9)]), /^1 dự án · Tổng giá trị 1 tỷ$/);
  assert.equal(contextText([p("ON", null, null), p("ON", null, null)]), "2 dự án");
  assert.match(contextText([p("ON", null, 2e9), p("ON", null, null)]), /chưa gồm 1 dự án/);
});

test("thang thước: tối thiểu 100, vượt thì dài thêm theo bậc 25", () => {
  assert.equal(rulerTop([10, 44, null]), 100);
  assert.equal(rulerTop([100, 101]), 125);
  assert.equal(rulerTop([130.4]), 150);
  assert.equal(rulerTop([null, null, null]), 100);
});
