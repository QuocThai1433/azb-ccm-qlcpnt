// Chốt kỳ nhiều dự án (spec 022 việc C). Mỗi dự án có bảng kiểm riêng; dự án có cảnh báo phải được tick "đã xem" riêng,
// không có ô tick chung. Dự án bị chặn không gửi đi. Bước không đảo ngược nên phải gõ lại số kỳ sắp chốt.
import { api } from "../api.js";
import { h } from "../dom.js";
import { money } from "../fmt.js";
import { t } from "../texts.js";
import { showResult } from "./bulk-dialog.js";
import { bulkItems } from "./cross-model.js";
import { modal, showFieldErrors } from "./dialogs.js";

/** Các cảnh báo của một dự án thành danh sách câu ngắn. */
export function warningLines(check) {
  const out = [];
  if (check.unchecked_count) out.push(t("cross.close.unchecked", { n: check.unchecked_count, amount: money(check.unchecked_amount) }));
  if (check.review_count) out.push(t("cross.close.review", { n: check.review_count, amount: money(check.review_amount) }));
  for (const m of check.missing_main_source || []) out.push(t("cross.close.missing", { code: m.code, name: m.name, source: m.source }));
  return out;
}

/** Hộp bảng kiểm chốt kỳ. Trả kết quả của máy chủ, hoặc null nếu huỷ / không còn kỳ nào chốt được. */
export async function runClose({ entries }) {
  const { items } = await api.post("/cross/bulk/b3/close_period/precheck", { items: bulkItems(entries) });
  const byId = new Map(entries.map((e) => [e.projectId, e]));
  const ticks = new Map();                                             // mã dự án → ô tick "đã xem cảnh báo"
  const count = h("strong", { class: "bc-n" }, "0");
  const countInput = h("input", { type: "text", inputmode: "numeric", autocomplete: "off", name: "confirm", "aria-label": t("cross.close.typeCount") });

  const cards = items.map((it) => {
    const e = byId.get(it.project_id);
    const head = h("div", { class: "bc-head" }, h("strong", {}, it.project_code || e?.code || t("cross.dash")), h("span", { class: "muted" }, ` ${it.project_name || e?.name || ""}`),
      h("span", { class: "bc-k" }, t("cross.close.period", { k: it.number })));
    if (it.blocked) {
      return h("li", { class: "bc-card is-blocked" }, head, h("p", { class: "bc-why small" }, t("cross.close.blocked", { why: it.blocked })));
    }
    const lines = warningLines(it.check);
    if (!it.check.has_warnings) {
      return h("li", { class: "bc-card" }, head, h("p", { class: "bc-ok small muted" }, t("cross.close.clean", { n: it.check.lines })));
    }
    const box = h("input", { type: "checkbox", class: "xv-check", onchange: refresh, "aria-label": t("cross.close.ack", { code: it.project_code }) });
    ticks.set(it.project_id, box);
    return h("li", { class: "bc-card has-warn" }, head, h("ul", { class: "bc-warn small" }, ...lines.map((l) => h("li", {}, l))),
      h("label", { class: "bc-ack" }, box, h("span", {}, t("cross.close.ackText"))));
  });

  const chosen = () => items.filter((it) => !it.blocked && (!it.check.has_warnings || ticks.get(it.project_id)?.checked));
  function refresh() { count.textContent = String(chosen().length); }
  refresh();
  if (items.every((it) => it.blocked)) {
    // Không có kỳ nào chốt được: chỉ cho xem lý do, không có nút chốt.
    await modal({ title: t("cross.close.noneTitle"), message: t("cross.close.noneMsg"), body: h("ul", { class: "bc-list" }, ...cards), okText: t("common.close"), hideCancel: true, wide: true });
    return null;
  }

  const body = h("div", { class: "stack bd" }, h("ul", { class: "bc-list", "aria-label": t("cross.close.listLabel") }, ...cards),
    h("p", { class: "small", "aria-live": "polite" }, t("cross.close.willClose"), " ", count),
    h("label", { class: "cb-field" }, h("span", {}, t("cross.close.typeCount")), countInput));

  const result = await modal({
    title: t("cross.close.title"), message: t("cross.close.msg"), body, okText: t("cross.close.okBtn"), danger: true, wide: true,
    onSubmit: async (dialog) => {
      const send = chosen();
      if (!send.length) { showFieldErrors(dialog, { confirm: t("cross.close.noneChosen") }); return false; }
      if (countInput.value.trim() !== String(send.length)) { showFieldErrors(dialog, { confirm: t("cross.close.typeWrong", { n: send.length }) }); return false; }
      return api.post("/cross/bulk/b3/close_period", {
        items: send.map((it) => ({ project_id: it.project_id, object_id: it.number })), confirm_count: send.length,
        acknowledged: send.filter((it) => it.check.has_warnings).map((it) => it.project_id),
      });
    },
  });
  if (!result) return null;
  await showResult(result, t("cross.bulk.verb.close_period"));
  return result;
}
