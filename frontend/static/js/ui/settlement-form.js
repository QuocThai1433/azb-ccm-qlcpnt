// Biểu mẫu đầu quyết toán hợp đồng (spec 018): lập mới (chọn hợp đồng) và sửa thông tin.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { t } from "../texts.js";
import { modal, toast } from "./dialogs.js";
import { dateField, field } from "./forms.js";

/** Lập mới (`item` = null) hoặc sửa (`item`). Trả về kết quả API (có `item`) hoặc null nếu huỷ. */
export async function openSettlementDialog(projectId, { item = null } = {}) {
  const [titles, processes, opts] = await Promise.all([api.get("/qltc/catalogs", { kind: "CHUC_VU", include_inactive: false }),
    api.get("/approval/processes", { doc_type: "QT", include_inactive: false }), item ? Promise.resolve(null) : api.get(`/projects/${projectId}/settlements/options`)]);
  const when = dateField(t("qltc.qt.fDate"), "doc_date", date(item ? item.date : new Date()));
  const start = dateField(t("qltc.qt.fWarrantyStart"), "warranty_start", item?.warranty_start ? date(item.warranty_start) : "", t("qltc.qt.warrantyStartHint"));
  const authDate = dateField(t("qltc.qt.fAuthDate"), "auth_date", item?.auth_date ? date(item.auth_date) : "");
  const text = (name, value, max) => h("input", { type: "text", name, autocomplete: "off", maxlength: String(max), value: value || "" });
  const signer = text("signer_name", item?.signer_name, 200);
  const authNo = text("auth_no", item?.auth_no, 100);
  const titleSel = h("select", { name: "signer_title" }, h("option", { value: "" }, ""), ...titles.items.map((x) => h("option", { value: x.code, selected: item?.signer_title === x.code }, x.name)));
  const guarantee = h("input", { type: "checkbox", name: "guarantee", checked: !!item?.guarantee });
  const note = h("textarea", { name: "note", maxlength: "1000" }, item?.note || "");
  const contractSel = h("select", { name: "contract_id", "data-search": "" });
  const process = h("select", { name: "process_id" });

  function paintProcesses(pkg) {
    const keep = process.value || (item?.process ? String(item.process.id) : "");
    const list = processes.items.filter((p) => !pkg || p.package === pkg || (item && p.package === item.package));
    process.replaceChildren(h("option", { value: "" }, t("qltc.qt.autoProcess")), ...list.map((p) => h("option", { value: String(p.id) }, p.name)));
    process.value = list.some((p) => String(p.id) === keep) ? keep : "";
  }
  if (!item) {
    contractSel.append(h("option", { value: "" }, t("qltc.qt.pickOne")),
      ...opts.contracts.map((c) => h("option", { value: String(c.id), disabled: !!c.blocked }, `${c.number} – ${c.partner.code} ${c.partner.name}${c.blocked ? " (" + c.blocked + ")" : ""}`)));
    contractSel.addEventListener("change", () => paintProcesses(opts.contracts.find((x) => String(x.id) === contractSel.value)?.package));
  }
  paintProcesses(item?.package);

  return (await modal({
    title: item ? t("qltc.qt.editTitle") : t("qltc.qt.createTitle"), okText: item ? t("common.save") : t("common.add"), wide: true,
    body: h("div", { class: "stack" },
      item ? null : field(t("qltc.qt.fContract"), contractSel, opts.contracts.length ? "" : t("qltc.qt.noContractOk")),
      h("div", { class: "cb-cols" }, when.element, start.element),
      h("div", { class: "cb-cols" }, field(t("qltc.qt.fSigner"), signer), field(t("qltc.qt.fTitle"), titleSel)),
      h("div", { class: "cb-cols" }, field(t("qltc.qt.fAuthNo"), authNo), authDate.element),
      h("label", { class: "cb-check" }, guarantee, t("qltc.qt.fGuarantee")), h("p", { class: "hint" }, t("qltc.qt.guaranteeHint")),
      field(t("qltc.qt.fProcess"), process), field(t("qltc.qt.fNote"), note)),
    onSubmit: () => {
      const d = when.read();
      if (!d.valid || d.empty) { toast(t("qltc.qt.dateBad"), { type: "error" }); return false; }
      const s = start.read(), a = authDate.read();
      const body = { doc_date: d.iso, warranty_start: s.empty ? null : s.iso, auth_date: a.empty ? null : a.iso, signer_name: signer.value, signer_title: titleSel.value || null,
        auth_no: authNo.value, guarantee: guarantee.checked, process_id: process.value ? Number(process.value) : null, note: note.value };
      if (item) return api.patch(`/projects/${projectId}/settlements/${item.id}`, { ...body, version: item.version });
      body.contract_id = contractSel.value ? Number(contractSel.value) : null;
      return api.post(`/projects/${projectId}/settlements`, body);
    },
  })) || null;
}
