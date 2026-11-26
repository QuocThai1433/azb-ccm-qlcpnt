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
