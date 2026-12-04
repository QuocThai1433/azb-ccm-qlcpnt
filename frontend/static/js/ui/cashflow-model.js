// Hàm thuần của trang Dòng tiền (spec 023): nhãn tuần/kỳ/tháng, điểm vẽ biểu đồ, tuần đáy, giọng điệu số âm.
// Không đụng DOM nên chạy được bằng `node --test` (tests/js/cashflow.test.mjs).

const pad = (n) => String(n).padStart(2, "0");

/** "2026-12-07" → "07/12" (không năm; năm nằm ở chú thích trục). */
export function dayMonth(iso) {
  if (!iso) return "";
  const [, m, d] = iso.split("-");
  return `${d}/${m}`;
}

/** Nhãn đầy đủ của một dòng dãy: tuần "07/12–13/12", tháng "12/2026", kỳ "Kỳ 3 (07/12–20/12)". */
export function rowLabel(mode, row) {
  if (mode === "month") {
    const [y, m] = row.key.split("-");
    return `${pad(Number(m))}/${y}`;
  }
  if (mode === "period") {
    const n = row.key.replace("K", "");
    return row.start ? `Kỳ ${n} (${dayMonth(row.start)}–${dayMonth(row.end)})` : `Kỳ ${n}`;
  }
  return `${dayMonth(row.start)}–${dayMonth(row.end)}`;
}

/** Nhãn ngắn dưới trục: tuần "07/12", tháng "12/26", kỳ "K3". */
export function tickLabel(mode, row) {
  if (mode === "month") {
    const [y, m] = row.key.split("-");
    return `${m}/${y.slice(2)}`;
  }
  if (mode === "period") return row.key;
  return dayMonth(row.start);
}

/** Điểm vẽ: [{ label, tick, revenue, cost, cumulative }] giữ thứ tự thời gian. */
export function chartPoints(rows, mode) {
  return rows.map((r) => ({ label: rowLabel(mode, r), tick: tickLabel(mode, r), revenue: r.revenue, cost: r.cost, net: r.net, cumulative: r.cumulative }));
}

/** Dòng có thuần luỹ kế thấp nhất, chỉ khi âm (dự án phải ứng vốn); không âm thì null. */
export function troughRow(rows) {
  let low = null;
  for (const r of rows) if (r.cumulative < 0 && (low === null || r.cumulative < low.cumulative)) low = r;
  return low;
}

/** "neg" khi âm, "pos" khi dương, "zero" khi 0: dùng để thêm chữ/dấu, không chỉ màu. */
export function netTone(n) {
  return n < 0 ? "neg" : n > 0 ? "pos" : "zero";
}

/** Cách nhóm số tuần dài thành bước nhãn: tối đa `max` nhãn trên trục. */
export function tickStep(count, max = 12) {
  return Math.max(1, Math.ceil(count / max));
}

/** Bước vạch "đẹp" (1, 2, 5 × 10^n) đủ lớn để chia khoảng `raw` thành không quá `parts` vạch. */
export function niceStep(raw, parts = 4) {
  if (!(raw > 0)) return 1;
  const want = raw / parts;
  const pow = 10 ** Math.floor(Math.log10(want));
  return [1, 2, 5, 10].map((m) => m * pow).find((x) => x >= want * 0.999999);
}

/** Trục tiền bao cả cột (≥ 0) và đường luỹ kế (có thể âm). Vạch rơi đúng bội của `step`, nên luôn có vạch 0:
 *  { top, bottom, step } với bottom ≤ 0 ≤ top. Không có số liệu: { top: 1, bottom: 0, step: 1 }. */
export function flowRange(points) {
  const hi = Math.max(0, ...points.flatMap((p) => [p.revenue, p.cost, p.cumulative]));
  const lo = Math.min(0, ...points.map((p) => p.cumulative));
  if (hi === 0 && lo === 0) return { top: 1, bottom: 0, step: 1 };
  const step = niceStep(hi - lo);
  return { top: Math.ceil(hi / step) * step, bottom: Math.floor(lo / step) * step, step };
}
