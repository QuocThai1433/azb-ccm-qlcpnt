// Hai thành phần số tiền dùng ở B4, B5, B7 (03/12/2026, thay cụm ô `.stat` cùng cỡ, cùng viền):
//   - moneyStrip: MỘT dải một hàng, các ô ngăn bằng vạch mảnh, số gọn ("284 tỷ") và rê chuột ra số đầy đủ.
//   - beforeAfterTable: bảng "trước, sau, chênh" cho phiếu đổi ngân sách.
// Chỉ đổi cách trình bày; số liệu do nơi gọi đưa vào. Mọi chữ qua hàm `h` (textContent), không dùng innerHTML.
import { h } from "../dom.js";
import { money, moneyWords } from "../fmt.js";

/** items: { label, value (số tiền) hoặc text (chữ thay thế), sub (dòng phụ), emph (ô nhấn: số lớn hơn), tone ("bad" khi âm) }.
 *  Không có số (null) thì hiện dấu gạch. */
export function moneyStrip(items, { label = null } = {}) {
  return h("dl", { class: "mb", "aria-label": label },
    items.map((it) => {
      const missing = it.value == null && it.text == null;
      const text = it.text ?? (missing ? "—" : moneyWords(it.value));
      return h("div", { class: `mb-i${it.emph ? " emph" : ""}${it.tone ? ` ${it.tone}` : ""}` },
        h("dt", {}, it.label),
        h("dd", { class: "mb-v", title: it.value != null ? `${money(it.value)} đ` : null }, text),
        it.sub ? h("dd", { class: "mb-sub" }, it.sub) : null);
    }));
}

/** rows: { label, before, after, delta, neg } (chuỗi đã định dạng); heads: { label, before, after, delta }. Bảng có chú thích cho trình đọc màn hình. */
export function beforeAfterTable(rows, heads, caption) {
  return h("table", { class: "ba" },
    h("caption", { class: "visually-hidden" }, caption),
    h("thead", {}, h("tr", {}, h("th", { scope: "col" }, heads.label), h("th", { scope: "col", class: "num" }, heads.before), h("th", { scope: "col", class: "num" }, heads.after), h("th", { scope: "col", class: "num" }, heads.delta))),
    h("tbody", {}, rows.map((r) => h("tr", { class: r.neg ? "neg" : "" },
      h("th", { scope: "row" }, r.label), h("td", { class: "num" }, r.before), h("td", { class: "num ba-after" }, r.after), h("td", { class: "num ba-delta" }, r.delta)))));
}
