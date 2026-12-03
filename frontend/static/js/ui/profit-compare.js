// Hero của B7 (03/12/2026): "Lãi thực tế có đạt kế hoạch không?". Số lớn là lãi thực tế, câu kết luận nói cao hơn hay thấp hơn kế hoạch bao nhiêu,
// bên dưới hai thanh so lãi kế hoạch với lãi thực tế trên cùng một trục có vạch số 0 (lãi âm thì thanh đỏ chạy sang trái vạch).
// Chỉ đổi cách trình bày; số liệu là `settlement.numbers` có sẵn. Chữ qua hàm `h` (textContent), không dùng innerHTML.
import { h, icon } from "../dom.js";
import { money, moneyWords, number } from "../fmt.js";
import { t } from "../texts.js";

/** Thang chung cho hai thanh: miền là [min(0, kế hoạch, thực tế), max(0, ...)]; trả vị trí vạch 0 và đoạn của một giá trị (đơn vị %). */
export function profitScale(plan, real) {
  const lo = Math.min(0, plan, real);
  const hi = Math.max(0, plan, real);
  const span = hi - lo || 1;
  const pos = (v) => ((v - lo) / span) * 100;
  const zero = pos(0);
  return { zero, hasNegative: lo < 0, bar: (v) => ({ left: Math.min(zero, pos(v)), width: Math.abs(pos(v) - zero) }) };
}

function percentText(v) {
  return v == null || v === "" ? "" : ` · ${number(Number(v), 1).replace(/^-/, "−")}%`;   // dấu trừ thật cho khớp số tiền âm bên cạnh
}

function barRow({ kind, shape, name, value, pctValue, scale }) {
  const neg = value < 0;
  const { left, width } = scale.bar(value);
  const bar = h("span", { class: `pb-bar ${kind}${neg ? " neg" : ""}` });
  bar.style.setProperty("--l", `${left}%`);
  bar.style.setProperty("--w", `${width}%`);
  const track = h("div", { class: "pb-track", "aria-hidden": "true" }, bar);
  if (scale.hasNegative) { const z = h("span", { class: "pb-zero" }); z.style.setProperty("--z", `${scale.zero}%`); track.append(z); }
  return h("div", { class: "pb-row" },
    h("span", { class: "pb-name" }, h("span", { class: `rl-key ${shape} ${kind === "plan" ? "s2" : "s3"}`, "aria-hidden": "true" }), name),
    track,
    h("strong", { class: `pb-val${neg ? " neg" : ""}`, title: `${money(value)} đ` }, `${neg ? "−" : ""}${moneyWords(Math.abs(value))}${percentText(pctValue)}`));
}

/** `n`: { plan, real, plan_pct, real_pct, diff, negative } của settlement.numbers. */
export function profitHero(n) {
  const diff = n.diff != null ? n.diff : n.real - n.plan;
  const tone = diff === 0 ? "even" : diff > 0 ? "good" : "bad";   // lãi cao hơn kế hoạch là tốt (xanh), thấp hơn là xấu (đỏ); câu chữ và biểu tượng luôn đi kèm màu
  const iconName = diff === 0 ? "info" : diff > 0 ? "check" : "alert";
  const sentence = diff === 0 ? t("b7.paceEven") : t(diff > 0 ? "b7.paceUp" : "b7.paceDown", { v: moneyWords(Math.abs(diff)) });
  const scale = profitScale(n.plan, n.real);
  const neg = n.real < 0;
  return h("section", { class: "hm-hero", "aria-labelledby": "pf-hero-title" },
    h("h2", { class: "hm-q", id: "pf-hero-title" }, t("b7.heroTitle")),
    h("div", { class: "hm-top" },
      h("div", {}, h("p", { class: `hm-figure pf-fig${neg ? " neg" : ""}` }, `${neg ? "−" : ""}${moneyWords(Math.abs(n.real))}`),
        h("p", { class: "hm-numlabel" }, `${t("b7.realProfit")}${percentText(n.real_pct)}`)),
      h("p", { class: `hm-pace ${tone}` }, icon(iconName, 20), h("span", {}, sentence))),
    h("div", { class: "pb" },
      barRow({ kind: "plan", shape: "diamond", name: t("b7.planProfit"), value: n.plan, pctValue: n.plan_pct, scale }),
      barRow({ kind: "real", shape: "square", name: t("b7.realProfit"), value: n.real, pctValue: n.real_pct, scale })));
}
