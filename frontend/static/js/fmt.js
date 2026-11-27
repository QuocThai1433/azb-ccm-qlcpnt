// Định dạng số, tiền, ngày giờ theo quy tắc chung (spec 000 R1–R3, TC-G7).
// File này không đụng DOM nên chạy được cả trong Node để kiểm thử (tests/js/fmt.test.mjs).
//   Tiền: 1234567 -> "1.234.567"        Ngày: "2026-12-01T08:00:00Z" -> "01/12/2026" (giờ Việt Nam)

const TZ = "Asia/Ho_Chi_Minh";
const moneyFmt = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });
const dtFmt = new Intl.DateTimeFormat("en-GB", {
  timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});
const DATE_ONLY = /^(\d{4})-(\d{2})-(\d{2})$/;

/** Tiền VND: số nguyên đồng, dấu chấm ngăn nghìn. Rỗng nếu không có giá trị. */
export function money(value) {
  if (value == null || value === "") return "";
  return moneyFmt.format(Math.round(Number(value)));
}

/** Ô nhập tiền: "1234567" -> "1.234.567" (giữ dấu - đầu và phần lẻ sau dấu phẩy nếu có). Chữ khác bị bỏ. */
export function groupDigits(text) {
  const s = String(text ?? "");
  const neg = s.trim().startsWith("-");
  const [intPart, ...rest] = s.replace(/[^\d,]/g, "").split(",");
  const grouped = intPart.replace(/^0+(?=\d)/, "").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return (neg ? "-" : "") + grouped + (rest.length ? "," + rest.join("") : "");
}

/** Ngược lại: "1.234.567" -> "1234567", "1.234,5" -> "1234.5" (dạng gửi cho máy chủ). */
export function rawDigits(text) {
  const s = String(text ?? "").trim();
  return (s.startsWith("-") ? "-" : "") + s.replace(/[^\d,]/g, "").replace(",", ".");
}

/** Tiền đọc cho gọn khi chỉ xem: 14.000.000.000 -> "14 tỷ", 875.000.000 -> "875 triệu", 3.437.500.000 -> "3,4375 tỷ".
 *  Dưới 1 triệu giữ nguyên số đầy đủ. Khi nhập/sửa số thì dùng money() để thấy đủ chữ số. */
export function moneyWords(value) {
  if (value == null || value === "") return "";
  const v = Math.round(Number(value));
  const a = Math.abs(v);
  const f = (x) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 4 }).format(x);
  if (a >= 1e9) return `${f(v / 1e9)} tỷ`;
  if (a >= 1e6) return `${f(v / 1e6)} triệu`;
  return moneyFmt.format(v);
}

/** Số tiền siêu gọn cho trục và nhãn biểu đồ: 284.000.000.000 -> "284 tỷ", 1.250.000.000 -> "1,25 tỷ", 500.000.000 -> "500 tr". */
export function moneyAxis(value) {
  if (value == null || value === "") return "";
  const v = Math.round(Number(value));
  const a = Math.abs(v);
  const f = (x, d) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: d }).format(x);
  if (a >= 1e9) return `${f(v / 1e9, 2)} tỷ`;
  if (a >= 1e6) return `${f(v / 1e6, 1)} tr`;
  return moneyFmt.format(v);
}

/** Số thập phân kiểu Việt Nam (dấu phẩy thập phân), tối đa `digits` chữ số lẻ. */
export function number(value, digits = 3) {
  if (value == null || value === "") return "";
  return new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(Number(value));
}

export function percent(value, digits = 2) {
  if (value == null || value === "") return "";
  return new Intl.NumberFormat("vi-VN", { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(Number(value)) + "%";
}

function partsOf(value) {
  const d = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(d.getTime())) return null;
  const map = {};
  for (const p of dtFmt.formatToParts(d)) map[p.type] = p.value;
  return map;
}

/** Ngày dd/mm/yyyy theo giờ Việt Nam. Chuỗi chỉ có ngày ("2026-12-01") thì đổi dạng, không đổi múi giờ. */
export function date(value) {
  if (!value) return "";
  if (typeof value === "string") {
    const m = DATE_ONLY.exec(value);
    if (m) return `${m[3]}/${m[2]}/${m[1]}`;
  }
  const p = partsOf(value);
  return p ? `${p.day}/${p.month}/${p.year}` : "";
}

/** Ngày giờ dd/mm/yyyy HH:mm (24 giờ) theo giờ Việt Nam. */
export function datetime(value) {
  if (!value) return "";
  const p = partsOf(value);
  return p ? `${p.day}/${p.month}/${p.year} ${p.hour}:${p.minute}` : "";
}

/** "26/11/2026" -> "2026-11-26"; sai định dạng hoặc ngày không có thật (31/02) -> null. */
export function parseDate(text) {
  const m = /^\s*(\d{1,2})\/(\d{1,2})\/(\d{4})\s*$/.exec(String(text || ""));
  if (!m) return null;
  const [d, mo, y] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const probe = new Date(Date.UTC(y, mo - 1, d));
  if (probe.getUTCFullYear() !== y || probe.getUTCMonth() !== mo - 1 || probe.getUTCDate() !== d) return null;
  return `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

/** Đầu ngày / cuối ngày theo giờ Việt Nam (UTC+7, không có giờ mùa hè) để lọc theo khoảng ngày. */
export function startOfDayIso(isoDate) {
  return `${isoDate}T00:00:00+07:00`;
}
export function endOfDayIso(isoDate) {
  return `${isoDate}T23:59:59+07:00`;
}

/** Đã chờ bao lâu: "hôm nay", "1 ngày", "5 ngày" (so với `now`). */
export function waited(since, now = new Date()) {
  const d = new Date(since);
  if (Number.isNaN(d.getTime())) return "";
  const days = Math.floor((now.getTime() - d.getTime()) / 86400000);
  return days <= 0 ? "hôm nay" : `${days} ngày`;
}
