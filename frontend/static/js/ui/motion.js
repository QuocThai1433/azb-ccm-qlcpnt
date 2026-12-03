// Hiệu ứng động nhẹ cho trang chủ: đếm số, ánh sáng đuổi theo con trỏ trên thẻ, hiện lần lượt.
// Tôn trọng "giảm chuyển động" của hệ điều hành: khi bật thì mọi thứ hiện ngay, không chạy hiệu ứng.
// Không dùng style nội tuyến trong HTML (CSP chặn); gán biến CSS bằng JS thì hợp lệ.

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Đếm từ 0 tới `target` trong `ms` mili giây, chậm dần về cuối. Giá trị cuối luôn đúng dù hiệu ứng bị bỏ qua. */
export function countUp(el, target, ms = 900) {
  const end = Number(target) || 0;
  if (reduced() || end === 0) { el.textContent = String(end); return; }
  const start = performance.now();
  const step = (now) => {
    const k = Math.min(1, (now - start) / ms);
    el.textContent = String(Math.round(end * (1 - Math.pow(1 - k, 3))));
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  setTimeout(() => { el.textContent = String(end); }, ms + 150);   // dự phòng: tab ẩn làm requestAnimationFrame dừng thì số vẫn đúng
}

/** Như `countUp` nhưng cho số lẻ: `format(giá trị)` trả chuỗi hiển thị (ví dụ `number(v, 1)`). Giá trị cuối luôn đúng dù hiệu ứng bị bỏ qua. */
export function countDecimal(el, target, format, ms = 800) {
  const end = Number(target) || 0;
  if (reduced() || end === 0) { el.textContent = format(end); return; }
  const start = performance.now();
  const step = (now) => {
    const k = Math.min(1, (now - start) / ms);
    el.textContent = format(end * (1 - Math.pow(1 - k, 4)));
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  setTimeout(() => { el.textContent = format(end); }, ms + 150);   // dự phòng như countUp
}

/** Đánh số thứ tự `--i` cho các phần tử con để CSS cho hiện lần lượt. */
export function stagger(container, selector) {
  container.querySelectorAll(selector).forEach((el, i) => el.style.setProperty("--i", String(Math.min(i, 12))));
}

/** Vệt sáng đi theo con trỏ trong từng thẻ (đặt --mx, --my theo vị trí chuột). */
export function spotlight(container, selector) {
  if (reduced()) return;
  container.addEventListener("pointermove", (event) => {
    const card = event.target.closest(selector);
    if (!card) return;
    const box = card.getBoundingClientRect();
    card.style.setProperty("--mx", `${event.clientX - box.left}px`);
    card.style.setProperty("--my", `${event.clientY - box.top}px`);
  });
}

/**
 * Bật hiệu ứng chung cho cả ứng dụng (gọi một lần ở shell.js):
 * - vệt sáng đi theo con trỏ trên thẻ số liệu (.stat, a.tile);
 * - khối .panel nằm dưới màn hình hiện dần khi cuộn tới (mỗi lần đổi trang, chỉ khối ngoài khung nhìn).
 * Giảm chuyển động hoặc trình duyệt không có IntersectionObserver thì không làm gì cả: mọi thứ hiện ngay.
 */
export function initMotion(view) {
  if (reduced() || !("IntersectionObserver" in window)) return;
  spotlight(document.body, ".stat, a.tile");
  const watcher = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      watcher.unobserve(entry.target);
      const el = entry.target;
      el.classList.add("rv-in");   // .rv đã được vẽ từ trước nên chuyển động chạy ngay, không cần chờ khung hình
      setTimeout(() => { el.classList.remove("rv", "rv-in"); el.style.removeProperty("transition-delay"); }, 650);   // trả lại trạng thái bình thường, không giữ transform
    }
  }, { rootMargin: "0px 0px -8% 0px" });
  const mark = () => {
    const limit = window.innerHeight;
    let n = 0;
    view.querySelectorAll(".panel").forEach((el) => {
      if (el.closest("dialog") || el.classList.contains("rv")) return;
      if (el.getBoundingClientRect().top < limit) return;   // đang thấy sẵn thì để yên
      el.classList.add("rv");
      el.style.setProperty("transition-delay", `${Math.min(n++, 3) * 0.04}s`);
      watcher.observe(el);
    });
  };
  new MutationObserver(mark).observe(view, { childList: true });
  mark();
}

/**
 * Đợt 2 (02/12/2026): thanh bên vào lần lượt, số đếm từ 0, gợn sóng khi bấm nút.
 * Gọi một lần sau khi thanh bên đã vẽ. Giảm chuyển động thì không làm gì.
 */
export function initMotionExtras(navbar, view) {
  if (reduced()) return;
  if (navbar) {
    navbar.querySelectorAll(".side-link, .side-summary").forEach((el, i) => el.style.setProperty("--i", String(Math.min(i, 24))));
    navbar.classList.add("nav-intro");
    setTimeout(() => navbar.classList.remove("nav-intro"), 1500);
  }
  document.addEventListener("pointerdown", (event) => {
    const btn = event.target.closest?.(".cb-btn");
    if (!btn || btn.disabled || btn.getAttribute("aria-disabled") === "true") return;
    const box = btn.getBoundingClientRect();
    const size = Math.max(box.width, box.height) * 2;
    const dot = document.createElement("span");
    dot.className = "cb-ripple";
    dot.setAttribute("aria-hidden", "true");
    dot.style.width = dot.style.height = `${size}px`;
    dot.style.left = `${event.clientX - box.left - size / 2}px`;
    dot.style.top = `${event.clientY - box.top - size / 2}px`;
    btn.appendChild(dot);
    dot.addEventListener("animationend", () => dot.remove(), { once: true });
  }, { passive: true });
  // Số nguyên trần ở thẻ số liệu thì đếm từ 0 lên mỗi khi trang vừa vẽ (số đã định dạng như "1.234" giữ nguyên).
  const counters = () => view.querySelectorAll(".stat-n, .tile-num").forEach((el) => {
    if (el.dataset.counted || !/^\d{1,7}$/.test(el.textContent.trim())) return;
    el.dataset.counted = "1";
    countUp(el, Number(el.textContent.trim()));
  });
  new MutationObserver(counters).observe(view, { childList: true, subtree: true });
  counters();
}
