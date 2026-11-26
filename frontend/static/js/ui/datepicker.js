// Ô ngày tuỳ biến: gõ dd/mm/yyyy hoặc chọn trên lịch (tuần bắt đầu từ thứ Hai). Không dùng ô ngày gốc của trình duyệt.
//   <label class="cb-field"><span>Từ ngày</span><input data-date name="from"></label>   (initDates() tự nâng cấp)
//   readDate(input) -> { iso: "2026-11-26" | null, valid: true|false, empty: true|false }
import { h } from "../dom.js";
import { date as fmtDate, parseDate } from "../fmt.js";

const MONTH_NAMES = ["Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4", "Tháng 5", "Tháng 6", "Tháng 7", "Tháng 8", "Tháng 9", "Tháng 10", "Tháng 11", "Tháng 12"];
const WEEKDAYS = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];
let closeOpenCalendar = null;

const pad = (n) => String(n).padStart(2, "0");
const toIso = (y, m, d) => `${y}-${pad(m + 1)}-${pad(d)}`;

export function readDate(input) {
  const text = input.value.trim();
  if (!text) return { iso: null, valid: true, empty: true };
  const iso = parseDate(text);
  return { iso, valid: iso !== null, empty: false };
}

export function enhanceDate(input) {
  if (input._date) return;
  input._date = true;
  input.type = "text";
  input.inputMode = "numeric";
  input.autocomplete = "off";
  input.maxLength = 10;
  if (!input.placeholder) input.placeholder = "dd/mm/yyyy";

  // Tự thêm dấu / khi gõ số: 26112026 -> 26/11/2026
  input.addEventListener("input", () => {
    const d = input.value.replace(/\D/g, "").slice(0, 8);
    input.value = d.length <= 2 ? d : d.length <= 4 ? `${d.slice(0, 2)}/${d.slice(2)}` : `${d.slice(0, 2)}/${d.slice(2, 4)}/${d.slice(4)}`;
  });
  input.addEventListener("blur", () => {
    const { valid } = readDate(input);
    input.setAttribute("aria-invalid", valid ? "false" : "true");
    input.closest(".cb-field")?.classList.toggle("has-error", !valid);
  });

  const wrap = h("div", { class: "cb-date" });
  input.before(wrap);
  wrap.append(input);
  const toggle = h("button", { type: "button", class: "cal-btn", "aria-label": "Mở lịch chọn ngày" }, "▾");
  wrap.append(toggle);

  let popup = null;
  const close = () => {
    popup?.remove();
    popup = null;
    document.removeEventListener("pointerdown", onOutside, true);
    window.removeEventListener("resize", close);
    window.removeEventListener("scroll", onScroll, true);
    if (closeOpenCalendar === close) closeOpenCalendar = null;
  };
  const onOutside = (e) => { if (popup && !popup.contains(e.target) && !wrap.contains(e.target)) close(); };
  const onScroll = (e) => { if (popup && !popup.contains(e.target)) close(); };

  function open() {
    closeOpenCalendar?.();
    const start = readDate(input).iso ? new Date(`${readDate(input).iso}T00:00:00`) : new Date();
    let year = start.getFullYear();
    let month = start.getMonth();
    popup = h("div", { class: "cb-cal", role: "dialog", "aria-label": "Chọn ngày" });
    document.body.append(popup);
    const render = () => {
      const selected = readDate(input).iso;
      const first = new Date(year, month, 1);
      const offset = (first.getDay() + 6) % 7;             // thứ Hai = 0
      const days = new Date(year, month + 1, 0).getDate();
      const prevDays = new Date(year, month, 0).getDate();
      const todayIso = toIso(new Date().getFullYear(), new Date().getMonth(), new Date().getDate());
      const cells = [];
      for (let i = 0; i < 42; i++) {
        let y = year, m = month, d = i - offset + 1, out = false;
        if (d < 1) { m = month - 1; d = prevDays + d; out = true; }
        else if (d > days) { m = month + 1; d -= days; out = true; }
        const dt = new Date(y, m, d);
        const iso = toIso(dt.getFullYear(), dt.getMonth(), dt.getDate());
        cells.push(h("button", {
          type: "button", class: `${out ? "out" : ""}${iso === todayIso ? " today" : ""}${iso === selected ? " sel" : ""}`,
          "aria-label": fmtDate(iso), "aria-pressed": iso === selected ? "true" : "false",
          onclick: () => { input.value = fmtDate(iso); input.dispatchEvent(new Event("input", { bubbles: true })); input.dispatchEvent(new Event("change", { bubbles: true })); input.dispatchEvent(new Event("blur")); close(); input.focus(); },
        }, String(dt.getDate())));
      }
      popup.replaceChildren(
        h("div", { class: "cb-cal-head" },
          h("button", { type: "button", "aria-label": "Tháng trước", onclick: () => { month--; if (month < 0) { month = 11; year--; } render(); } }, "‹"),
          h("span", {}, `${MONTH_NAMES[month]} năm ${year}`),
          h("button", { type: "button", "aria-label": "Tháng sau", onclick: () => { month++; if (month > 11) { month = 0; year++; } render(); } }, "›")),
        h("div", { class: "cb-cal-grid" }, ...WEEKDAYS.map((w) => h("span", { class: "dow" }, w)), ...cells),
        h("div", { class: "cb-cal-foot" },
          h("button", { type: "button", class: "cb-btn sm ghost", onclick: () => { input.value = ""; input.dispatchEvent(new Event("change", { bubbles: true })); input.dispatchEvent(new Event("blur")); close(); } }, "Xoá ngày"),
          h("button", { type: "button", class: "cb-btn sm ghost", onclick: () => { const n = new Date(); input.value = fmtDate(toIso(n.getFullYear(), n.getMonth(), n.getDate())); input.dispatchEvent(new Event("change", { bubbles: true })); input.dispatchEvent(new Event("blur")); close(); } }, "Hôm nay")),
      );
    };
    render();
    const rect = input.getBoundingClientRect();
    const below = window.innerHeight - rect.bottom;
    // Tính theo bề rộng thật của lịch (ở khổ hẹp lịch có thể rộng hơn 300px) để không tràn ra ngoài màn hình.
    popup.style.left = `${Math.max(8, Math.min(rect.left, window.innerWidth - popup.offsetWidth - 8))}px`;
    if (below < 340 && rect.top > below) popup.style.bottom = `${window.innerHeight - rect.top + 6}px`;
    else popup.style.top = `${rect.bottom + 6}px`;
    document.addEventListener("pointerdown", onOutside, true);
    window.addEventListener("resize", close);
    window.addEventListener("scroll", onScroll, true);
    closeOpenCalendar = close;
  }

  toggle.addEventListener("click", () => (popup ? close() : open()));
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); if (!popup) open(); }
    if (e.key === "Escape" && popup) { e.stopPropagation(); close(); }
  });
}

function scan(root) {
  if (!root || root.nodeType !== 1) return;
  if (root.matches?.("input[data-date]")) enhanceDate(root);
  root.querySelectorAll?.("input[data-date]").forEach(enhanceDate);
}

export function initDates() {
  scan(document.body);
  new MutationObserver((records) => records.forEach((r) => r.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true });
}
