// Hộp xác nhận và bảng kết quả của thao tác hàng loạt trên danh sách nhiều dự án (spec 022 việc B).
// Bước không đảo ngược (duyệt cuối quyết toán = đóng dự án) bắt gõ lại số dòng; máy chủ cũng đòi số khớp.
import { api } from "../api.js";
import { h } from "../dom.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { modal, showFieldErrors } from "./dialogs.js";
import { bulkItems, needsTypedCount } from "./cross-model.js";
import { dataTable } from "./table.js";

const NEGATIVE = new Set(["reject", "return"]);

/** Hỏi xác nhận rồi chạy. Trả về kết quả của máy chủ, hoặc null nếu huỷ. Đã hiện bảng kết quả khi xong. */
export async function runBulk({ step, key, entries }) {
  const negative = NEGATIVE.has(key);
  const typed = needsTypedCount(step, key);
  const n = entries.length;
  const unique = [...new Map(entries.map((e) => [e.projectId, e])).values()];
  const verb = t(`cross.bulk.verb.${key}`);

  const reasonInput = negative ? h("textarea", { name: "reason", rows: 3, "aria-label": t("cross.bulk.reason") }) : null;
  const countInput = typed ? h("input", { type: "text", inputmode: "numeric", autocomplete: "off", name: "confirm", "aria-label": t("cross.bulk.typeCount", { n }) }) : null;
  const body = h("div", { class: "stack bd" },
    h("ul", { class: "bd-list", "aria-label": t("cross.bulk.projectsLabel") },
      ...unique.map((e) => h("li", {}, h("strong", {}, e.code), h("span", { class: "muted" }, ` ${e.name}`)))),
    negative ? h("label", { class: "cb-field" }, h("span", {}, t("cross.bulk.reason")), reasonInput, h("span", { class: "hint cell-sub" }, t("cross.bulk.reasonHint"))) : null,
    typed ? h("label", { class: "cb-field" }, h("span", {}, t("cross.bulk.typeCount", { n })), countInput) : null);

  const result = await modal({
    title: t("cross.bulk.askTitle", { verb, n, p: unique.length }),
    message: t(`cross.bulk.msg.${key}`),
    body, okText: t("cross.bulk.okBtn", { verb, n }), danger: negative || typed, wide: true,
    onSubmit: async (dialog) => {
      if (negative && reasonInput.value.trim().length < 10) { showFieldErrors(dialog, { reason: t("cross.bulk.reasonShort") }); return false; }
      if (typed && countInput.value.trim() !== String(n)) { showFieldErrors(dialog, { confirm: t("cross.bulk.typeWrong", { n }) }); return false; }
      return api.post(`/cross/bulk/${step}/${key}`, {
        items: bulkItems(entries), reason: negative ? reasonInput.value.trim() : null, confirm_count: typed ? n : null,
      });
    },
  });
  if (!result) return null;
  await showResult(result, verb);
  return result;
}

/** Bảng kết quả từng dự án: Xong / Bỏ qua kèm lý do. */
export function showResult(d, verb) {
  const columns = [
    { key: "project_code", label: t("cross.bulk.colProject"), render: (r) => h("strong", {}, r.project_code || t("cross.dash")) },
    { key: "outcome", label: t("cross.bulk.colResult"), render: (r) => (r.outcome === "ok" ? badge("ok", t("cross.bulk.done", { verb })) : badge("warn", t("cross.bulk.skippedBadge"))) },
    { key: "message", label: t("cross.bulk.colReason"), render: (r) => r.message || "" },
  ];
  return modal({
    title: t("cross.bulk.resultTitle"), message: t("cross.bulk.resultSummary", { ok: d.ok, skipped: d.skipped }),
    body: dataTable({ caption: t("cross.bulk.resultTitle"), columns, rows: d.items, empty: { title: t("cross.emptyTitle") } }),
    okText: t("common.close"), hideCancel: true, wide: true,
  });
}
