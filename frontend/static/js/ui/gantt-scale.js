// Trục thời gian chung cho biểu đồ Gantt ở bảng báo cáo tổng (spec 020). Hàm thuần, không đụng DOM, có test ở tests/js/gantt.test.mjs.
const DAY = 86400000;

/** "2026-12-01" -> số ngày kể từ 1/1/1970 (UTC), để trừ ngày không bị lệch múi giờ hay giờ mùa hè. */
export function dayNum(iso) {
  return Math.floor(Date.UTC(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10))) / DAY);
}

function isoOf(n) {
  const d = new Date(n * DAY);
  return { y: d.getUTCFullYear(), m: d.getUTCMonth() };
}

/** Vạch chia theo tháng, quý hoặc năm tuỳ độ dài trục để nhãn không chồng nhau. Trả về [{ pct, label }]. */
function ticksFor(min, max) {
  const span = max - min;
  const step = span <= 450 ? 1 : span <= 1100 ? 3 : 12;     // số tháng giữa hai vạch
  const out = [];
  const first = isoOf(min);
  let y = first.y;
  let m = first.m;
  for (let guard = 0; guard < 400; guard += 1) {
    if (m % step === 0) {
      const at = Math.floor(Date.UTC(y, m, 1) / DAY);
      if (at > max) break;
      if (at >= min) out.push({ pct: ((at - min) / span) * 100, label: step === 12 ? String(y) : `${String(m + 1).padStart(2, "0")}/${y}` });
    } else if (Math.floor(Date.UTC(y, m, 1) / DAY) > max) {
      break;
    }
    m += 1;
    if (m > 11) { m = 0; y += 1; }
  }
  return out;
}

/**
 * Trục chung cho mọi dòng: từ ngày bắt đầu sớm nhất đến ngày kết thúc muộn nhất, luôn gồm cả hôm nay, thêm lề hai đầu.
 * Dòng thiếu ngày (state NO_DATES) không tham gia. Không dòng nào có ngày thì trả về null (bảng không vẽ Gantt).
 * `pct(n)` đổi số ngày thành phần trăm vị trí 0–100 trên trục.
 */
export function ganttScale(rows, todayIso) {
  const spans = rows.filter((r) => r.start_date && r.end_date && r.time && r.time.state !== "NO_DATES").map((r) => [dayNum(r.start_date), dayNum(r.end_date)]);
  if (!spans.length) return null;
  const today = dayNum(todayIso);
  let min = Math.min(today, ...spans.map((s) => s[0]));
  let max = Math.max(today, ...spans.map((s) => s[1]));
  const pad = Math.max(7, Math.round((max - min) * 0.03));
  min -= pad;
  max += pad;
  const span = max - min;
  const pct = (n) => ((n - min) / span) * 100;
  return { min, max, pct, today: pct(today), ticks: ticksFor(min, max) };
}
