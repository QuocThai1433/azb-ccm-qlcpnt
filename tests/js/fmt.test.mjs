// Kiểm định dạng số, tiền, ngày giờ (spec 000 TC-G7). Chạy: node --test tests/js
import assert from "node:assert/strict";
import { test } from "node:test";
import { date, datetime, endOfDayIso, groupDigits, rawDigits, money, moneyAxis, moneyWords, number, parseDate, percent, startOfDayIso, waited } from "../../frontend/static/js/fmt.js";

test("tiền có dấu chấm ngăn nghìn, làm tròn đồng", () => {
  assert.equal(money(1234567), "1.234.567");
  assert.equal(money(0), "0");
  assert.equal(money(999), "999");
  assert.equal(money(10000000000), "10.000.000.000");
  assert.equal(money(-300000000), "-300.000.000");
  assert.equal(money(1234.6), "1.235");
  assert.equal(money(null), "");
  assert.equal(money(""), "");
});

test("số thập phân dùng dấu phẩy, phần trăm 2 chữ số", () => {
  assert.equal(number(1234.5), "1.234,5");
  assert.equal(number(0.123456, 3), "0,123");
  assert.equal(percent(8), "8,00%");
  assert.equal(percent(-3), "-3,00%");
});

test("ngày dd/mm/yyyy theo giờ Việt Nam", () => {
  assert.equal(date("2026-12-01T08:00:00+00:00"), "01/12/2026");
  assert.equal(date("2026-11-30T20:00:00+00:00"), "01/12/2026"); // 03:00 sáng 01/12 ở Việt Nam
  assert.equal(date("2026-12-01"), "01/12/2026");               // chỉ có ngày: không bị lệch múi giờ
  assert.equal(date(""), "");
  assert.equal(date("khong-phai-ngay"), "");
});

test("ngày giờ 24 giờ", () => {
  assert.equal(datetime("2026-12-01T08:00:00+00:00"), "01/12/2026 15:00");
  assert.equal(datetime("2026-12-01T17:05:00Z"), "02/12/2026 00:05");
  assert.equal(datetime("2026-12-01T00:00:00+07:00"), "01/12/2026 00:00");
});

test("đọc ngày người dùng gõ", () => {
  assert.equal(parseDate("26/11/2026"), "2026-11-26");
  assert.equal(parseDate(" 1/2/2026 "), "2026-02-01");
  assert.equal(parseDate("31/02/2026"), null);
  assert.equal(parseDate("2026-11-26"), null);
  assert.equal(parseDate("26/11/26"), null);
  assert.equal(parseDate(""), null);
});

test("đầu và cuối ngày theo giờ Việt Nam", () => {
  assert.equal(startOfDayIso("2026-11-26"), "2026-11-26T00:00:00+07:00");
  assert.equal(endOfDayIso("2026-11-26"), "2026-11-26T23:59:59+07:00");
});

test("thời gian đã chờ", () => {
  const now = new Date("2026-12-10T08:00:00Z");
  assert.equal(waited("2026-12-10T01:00:00Z", now), "hôm nay");
  assert.equal(waited("2026-12-09T07:00:00Z", now), "1 ngày");
  assert.equal(waited("2026-12-05T08:00:00Z", now), "5 ngày");
});

test("tiền đọc gọn: tỷ, triệu, dưới triệu giữ nguyên", () => {
  assert.equal(moneyWords(14000000000), "14 tỷ");
  assert.equal(moneyWords(3437500000), "3,4375 tỷ");
  assert.equal(moneyWords(875000000), "875 triệu");
  assert.equal(moneyWords(1125000000), "1,125 tỷ");
  assert.equal(moneyWords(-300000000), "-300 triệu");
  assert.equal(moneyWords(950000), "950.000");
  assert.equal(moneyWords(0), "0");
  assert.equal(moneyWords(null), "");
});

test("ô nhập tiền: chèn dấu chấm khi gõ, đọc lại số thật", () => {
  assert.equal(groupDigits("1234567"), "1.234.567");
  assert.equal(groupDigits("1.234.5678"), "12.345.678");
  assert.equal(groupDigits("-5000"), "-5.000");
  assert.equal(groupDigits("abc12"), "12");
  assert.equal(groupDigits("007"), "7");
  assert.equal(groupDigits("0"), "0");
  assert.equal(groupDigits(""), "");
  assert.equal(rawDigits("1.234.567"), "1234567");
  assert.equal(rawDigits("-5.000"), "-5000");
  assert.equal(rawDigits("1.234,5"), "1234.5");
  assert.equal(rawDigits(""), "");
});

test("moneyAxis: nhãn trục biểu đồ siêu gọn", () => {
  assert.equal(moneyAxis(284000000000), "284 tỷ");
  assert.equal(moneyAxis(1250000000), "1,25 tỷ");
  assert.equal(moneyAxis(500000000), "500 tr");
  assert.equal(moneyAxis(-2500000000), "-2,5 tỷ");
  assert.equal(moneyAxis(0), "0");
  assert.equal(moneyAxis(null), "");
});
