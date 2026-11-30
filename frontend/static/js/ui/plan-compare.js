// Thân hộp so sánh hai phiên bản kế hoạch B2: một dòng tóm tắt, rồi mỗi khoảng tuần đổi giống nhau là một dòng bảng.
import { groupChanges, summarize } from "../compare-plan.js";
import { h } from "../dom.js";
import { date, money } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { dataTable } from "./table.js";

function diffCell(n) {
  if (!n) return h("span", { class: "diff zero" }, "0");
  const up = n > 0;
  return h("span", { class: `diff ${up ? "up" : "down"}` }, h("span", { "aria-hidden": "true" }, up ? "▲ " : "▼ "), `${up ? "+" : "−"}${money(Math.abs(n))}`);
}

export function compareBody(rows) {
  const s = summarize(rows);
  const lines = rows.flatMap((r) => groupChanges(r.changes).map((g) => ({ ...g, code: r.code, name: r.name, same_total: r.same_total })));
  return h("div", { class: "stack cmp" },
    h("p", { class: "cmp-summary" }, t("b2.cmpSummary", { items: s.items, cells: s.cells }), " ",
      h("strong", {}, s.net === 0 ? t("b2.cmpNetZero") : t("b2.cmpNet", { diff: `${s.net > 0 ? "+" : "−"}${money(Math.abs(s.net))}` }))),
    dataTable({ caption: t("b2.cmpCaption"), stickyFirst: true, rows: lines, columns: [
      { key: "code", label: t("b2.cmpItem"), render: (g) => h("span", {},
        h("span", { class: "cell-title" }, g.code), g.name ? h("span", { class: "cell-sub" }, ` ${g.name}`) : null,
        g.same_total ? null : h("span", { class: "cmp-badge" }, badge("warn", t("b2.diffTotal")))) },
      { key: "total", label: t("b2.cmpTotal"), align: "right", render: (g) => diffCell(g.total) },
      { key: "from", label: t("b2.cmpPeriod"), render: (g) => h("span", {},
        h("span", { class: "cmp-range" }, g.count > 1 ? `${date(g.from)} – ${date(g.to)}` : date(g.from)),
        h("span", { class: "cell-sub cmp-weeks" }, t("b2.cmpWeeks", { n: g.count }))) },
      { key: "old", label: t("b2.cmpBefore"), align: "right", render: (g) => money(g.old) },
      { key: "new", label: t("b2.cmpAfter"), align: "right", render: (g) => money(g.new) },
    ] }));
}
