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
