// Băng chuyền (slide) cho hero Trang chủ (03/12/2026, lão đại: "cho chạy slide từng dự án"). Mỗi slide là một khối đã dựng sẵn (tổng, rồi từng dự án).
// Tự chạy sang slide kế sau mỗi `ms` mili giây; thanh tiến trình chạy trong chấm đang chọn và CHÍNH nó báo hết giờ (sự kiện animationend),
// nên tạm dừng chỉ cần dừng animation, không cần hẹn giờ riêng. Tự dừng khi: người dùng bấm Tạm dừng, rê chuột hoặc có tiêu điểm bàn phím trong khối,
// khối ra khỏi màn hình, hoặc tab ẩn. Máy bật "giảm chuyển động" thì không tự chạy (vẫn bấm mũi tên và chấm để chuyển).
// Trợ năng: vùng carousel có tên, mỗi slide là nhóm "i / n", slide không hiện bị `aria-hidden` và `inert`, có nút Tạm dừng thật (WCAG 2.2.2).
import { h, icon } from "../dom.js";
import { t } from "../texts.js";

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** slides: [{ label (tên cho chấm và trình đọc màn hình), node (khối đã dựng), replay? (chạy lại số đếm khi slide hiện) }]. Trả phần tử gốc `.hm-show`. */
export function slideshow(slides, { ms = 7000, label = "" } = {}) {
  const n = slides.length;
  const auto = n > 1 && !reduced();
  let cur = 0, userPaused = false, hover = false, focus = false, visible = true;

  const root = h("div", { class: "hm-show", role: "region", "aria-roledescription": "carousel", "aria-label": label });
  root.style.setProperty("--ms", `${ms}ms`);
  const stage = h("div", { class: "hm-stage" });
  const els = slides.map((s, i) => h("div", { class: "hm-slide", role: "group", "aria-roledescription": "slide", "aria-label": `${i + 1} / ${n}: ${s.label}` }, s.node));
  stage.append(...els);
  root.append(stage);
  if (n <= 1) { els[0]?.classList.add("is-active"); return root; }

  const dots = slides.map((s, i) => h("button", { type: "button", class: "hm-dot", "aria-label": `${i + 1} / ${n}: ${s.label}`, title: s.label, onclick: () => go(i) }, h("span", { class: "hm-dot-bar" })));
  const prev = h("button", { type: "button", class: "cb-btn sm hm-nav hm-prev", "aria-label": t("home.hm.prev"), onclick: () => go(cur - 1) }, icon("chevron", 16));
  const next = h("button", { type: "button", class: "cb-btn sm hm-nav hm-next", "aria-label": t("home.hm.next"), onclick: () => go(cur + 1) }, icon("chevron", 16));
  const pp = auto ? h("button", { type: "button", class: "cb-btn sm hm-pp", onclick: () => { userPaused = !userPaused; sync(); } }) : null;
  root.append(h("div", { class: "hm-ctl" }, prev, h("div", { class: "hm-dots" }, dots), next, pp));

  function sync() {
    const paused = userPaused || hover || focus || !visible || document.hidden;
    root.classList.toggle("is-paused", paused);
    if (pp) pp.textContent = userPaused ? t("home.hm.play") : t("home.hm.pause");
  }

  function mark(first = false) {
    els.forEach((el, i) => {
      const on = i === cur;
      el.classList.toggle("is-active", on);
      el.setAttribute("aria-hidden", String(!on));
      if (on) el.removeAttribute("inert"); else el.setAttribute("inert", "");
    });
    dots.forEach((d, i) => {
      d.classList.toggle("is-on", i === cur);
      if (i === cur) d.setAttribute("aria-current", "true"); else d.removeAttribute("aria-current");
      const bar = d.firstChild;
      bar.classList.remove("run");
      if (i === cur && auto) { void bar.offsetWidth; bar.classList.add("run"); }   // chạy lại thanh tiến trình từ đầu
    });
    if (!first) slides[cur].replay?.();
  }

  function go(i) {
    cur = (i + n) % n;
    mark();
  }

  root.addEventListener("animationend", (e) => { if (e.target.classList?.contains("hm-dot-bar") && e.target.classList.contains("run")) go(cur + 1); });
  root.addEventListener("pointerenter", () => { hover = true; sync(); });
  root.addEventListener("pointerleave", () => { hover = false; sync(); });
  root.addEventListener("focusin", () => { focus = true; sync(); });
  root.addEventListener("focusout", (e) => { if (!root.contains(e.relatedTarget)) { focus = false; sync(); } });
  root.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") { e.preventDefault(); go(cur - 1); }
    else if (e.key === "ArrowRight") { e.preventDefault(); go(cur + 1); }
  });
  const io = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; sync(); });
  io.observe(root);
  const onVis = () => { if (!root.isConnected) { document.removeEventListener("visibilitychange", onVis); io.disconnect(); return; } sync(); };
  document.addEventListener("visibilitychange", onVis);

  mark(true);
  sync();
  return root;
}
