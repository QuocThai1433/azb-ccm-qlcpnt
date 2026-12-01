// Danh mục dùng chung của QLTC (spec 013): gói thầu, lĩnh vực, loại hợp đồng, công việc, loại thanh toán, chức vụ,
// phương thức thanh toán, thuế, tiền tệ, giai đoạn. Mã không đổi sau khi tạo; không dùng nữa thì "ngừng dùng".
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

const KIND_KEY = "ccm.qltc.catalogKind";

/** 1000 (phần vạn) -> "10"; 850 -> "8,5". */
const bpToText = (bp) => String(bp / 100).replace(".", ",");
/** "8,5" -> 850; chữ không phải số -> NaN. */
const textToBp = (text) => Math.round(Number(String(text).trim().replace(",", ".")) * 100);

export async function render() {
  const canEdit = state.canEditQltc;
  const meta = await api.get("/qltc/meta");
  const kinds = meta.catalog_kinds;
  let saved = null;
  try { saved = localStorage.getItem(KIND_KEY); } catch { /* không nhớ được thì thôi */ }
  let kind = kinds.some((k) => k.code === saved) ? saved : kinds[0].code;
  const kindName = () => kinds.find((k) => k.code === kind).name;

  const box = h("div");
  const select = h("select", { "aria-label": t("qltc.catalog.kind") }, ...kinds.map((k) => h("option", { value: k.code, selected: k.code === kind }, k.name)));
  const addBtn = canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => open(null) }, icon("plus", 14), t("qltc.catalog.add")) : null;
  const root = h(
    "section", { class: "stack" },
    pageHead(t("qltc.catalog.title"), t("qltc.catalog.titleEm"), t("qltc.catalog.lead")),
    h("div", { class: "toolbar" }, h("label", { class: "cb-field" }, h("span", { class: "label" }, t("qltc.catalog.kind")), select), addBtn),
    box,
  );

  async function load() {
    mount(box, loadingState());
    try {
      const { items } = await api.get("/qltc/catalogs", { kind });
      const tax = kind === "THUE";
      mount(box, dataTable({
        caption: kindName(),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("qltc.catalog.colCode"), sortable: true, render: (i) => h("span", { class: "cell-title" }, i.code) },
          { key: "name", label: t("qltc.catalog.colName"), sortable: true },
          tax ? { key: "value", label: t("qltc.catalog.colTax"), align: "right", render: (i) => (i.value == null ? "" : `${bpToText(i.value)}%`) } : null,
          { key: "note", label: t("qltc.catalog.colNote"), render: (i) => i.note || "" },
          { key: "sort_order", label: t("qltc.catalog.colOrder"), align: "right", sortable: true },
          { key: "active", label: t("qltc.catalog.colStatus"), render: (i) => (i.active ? badge("ok", t("common.active")) : badge("neutral", t("qltc.catalog.stop"))) },
          canEdit ? { key: "act", label: "", className: "sticky-last", render: (i) => h("span", { class: "row" },
            h("button", { type: "button", class: "cb-btn sm", onclick: () => open(i) }, t("common.edit")),
            h("button", { type: "button", class: "cb-btn sm", onclick: () => remove(i) }, t("qltc.catalog.remove"))) } : null,
        ].filter(Boolean),
        rows: items,
        empty: { title: t("qltc.catalog.empty"), hint: canEdit ? t("qltc.catalog.emptyHint") : "", iconName: "grid" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function open(item) {
    const creating = !item;
    const tax = kind === "THUE";
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "30", value: item?.code || "", disabled: !creating });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", maxlength: "300", value: item?.name || "" });
    const note = h("input", { type: "text", name: "note", autocomplete: "off", maxlength: "500", value: item?.note || "" });
    const rate = h("input", { type: "text", name: "value", inputmode: "decimal", autocomplete: "off", value: item?.value == null ? "" : bpToText(item.value) });
    const order = h("input", { type: "text", name: "sort_order", inputmode: "numeric", autocomplete: "off", value: item ? String(item.sort_order) : "" });
    const active = h("input", { type: "checkbox", name: "active", checked: item ? item.active : true });
    const done = await modal({
      title: creating ? t("qltc.catalog.createTitle", { kind: kindName() }) : t("qltc.catalog.editTitle", { code: item.code }),
      okText: creating ? t("common.add") : t("common.save"),
      body: h("div", { class: "stack" },
        field(t("qltc.catalog.fieldCode"), code, creating ? "" : t("qltc.catalog.codeHint")),
        field(t("qltc.catalog.fieldName"), name),
        tax ? field(t("qltc.catalog.fieldTax"), rate, t("qltc.catalog.taxHint")) : null,
        field(t("qltc.catalog.fieldNote"), note),
        field(t("qltc.catalog.fieldOrder"), order),
        creating ? null : h("label", { class: "cb-check" }, active, t("qltc.catalog.fieldActive"))),
      onSubmit: () => {
        const body = { name: name.value, note: note.value };
        if (tax) {
          const bp = textToBp(rate.value);
          if (Number.isNaN(bp)) { toast(t("qltc.catalog.taxBad"), { type: "error" }); return false; }
          body.value = bp;
        }
        if (order.value.trim()) body.sort_order = Number(order.value);
        if (creating) return api.post("/qltc/catalogs", { ...body, kind, code: code.value });
        return api.patch(`/qltc/catalogs/${item.id}`, { ...body, active: active.checked, version: item.version });
      },
    });
    if (done) { toast(creating ? t("qltc.catalog.created") : t("qltc.catalog.updated"), { type: "ok" }); load(); }
  }

  async function remove(item) {
    if (!(await confirmBox(t("qltc.catalog.removeTitle", { code: item.code }), t("qltc.catalog.removeMsg"), { okText: t("qltc.catalog.removeOk"), danger: true }))) return;
    try {
      await api.post(`/qltc/catalogs/${item.id}/remove`, {});
      toast(t("qltc.catalog.removed"), { type: "ok" });
      load();
    } catch (error) { reportError(error); }
  }

  select.addEventListener("change", () => {
    kind = select.value;
    try { localStorage.setItem(KIND_KEY, kind); } catch { /* bỏ qua */ }
    load();
  });
  await load();
  return root;
}
