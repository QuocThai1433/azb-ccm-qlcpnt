// Gom kết quả so sánh hai phiên bản kế hoạch (B2) cho dễ đọc. Không đụng DOM nên chạy được trong Node (tests/js/compare-plan.test.mjs).
//   Máy chủ trả mỗi tuần đổi một dòng; nhiều tuần liên tiếp đổi giống hệt nhau thì gom thành một khoảng.

const DAY = 86400000;

function dayNumber(iso) {
  const [y, m, d] = String(iso).split("-").map(Number);
  return Date.UTC(y, m - 1, d) / DAY;
}

/** changes: [{ week: "2026-12-07", old, new, diff }] đã xếp theo tuần.
 *  Trả về [{ from, to, count, old, new, diff, total, weeks }]: các tuần liền nhau (cách đúng 7 ngày)
 *  có cùng old/new/diff nằm chung một nhóm; total = diff × số tuần; weeks giữ lại từng tuần để xem chi tiết. */
export function groupChanges(changes) {
  const groups = [];
  for (const c of changes) {
    const last = groups[groups.length - 1];
    const joins = last && last.old === c.old && last.new === c.new && last.diff === c.diff && dayNumber(c.week) - dayNumber(last.to) === 7;
    if (joins) {
      last.to = c.week;
      last.count += 1;
      last.total += c.diff;
      last.weeks.push(c);
    } else {
      groups.push({ from: c.week, to: c.week, count: 1, old: c.old, new: c.new, diff: c.diff, total: c.diff, weeks: [c] });
    }
  }
  return groups;
}

/** rows: các hạng mục có thay đổi. Trả về { items, cells, net }: số hạng mục đổi, số ô tuần đổi, tổng chênh lệch cả kế hoạch.
 *  net = 0 nghĩa là ngân sách chỉ chuyển giữa các hạng mục/tuần, không tăng giảm tổng. */
export function summarize(rows) {
  let cells = 0;
  let net = 0;
  for (const r of rows) {
    cells += r.changes.length;
    for (const c of r.changes) net += c.diff;
  }
  return { items: rows.length, cells, net };
}
