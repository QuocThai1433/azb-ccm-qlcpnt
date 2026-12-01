// Biểu mẫu đầu thanh toán (spec 017): tạo mới theo loại (thầu phụ/NCC, mua hàng tập trung, chi phí BCH) và sửa.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { t } from "../texts.js";
import { modal, toast } from "./dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "./forms.js";

const KIND_LABEL = () => ({ NTP: t("qltc.pay.kindNtp"), MH: t("qltc.pay.kindMh"), BCH: t("qltc.pay.kindBch") });

function checkGroup(legend, items, chosen = []) {
  const boxes = items.map((i) => h("label", { class: "cb-check" }, h("input", { type: "checkbox", value: i.code, checked: chosen.includes(i.code) }), i.name));
  return { element: h("fieldset", { class: "cb-field cb-fieldset" }, h("legend", { class: "label" }, legend), h("div", { class: "cb-check-list" }, ...boxes)),
    selected: () => boxes.map((l) => l.querySelector("input")).filter((i) => i.checked).map((i) => i.value) };
}

/**
 * Tạo mới (`item` = null; `kinds` là các loại người này được lập) hoặc sửa (`item`).
 * Trả về kết quả API (có `item`) hoặc null nếu huỷ.
 */
export async function openPaymentDialog(projectId, { kinds = ["NTP"], item = null } = {}) {
  const cat = (k) => api.get("/qltc/catalogs", { kind: k, include_inactive: false });
  const [packages, works, types, processes, opts] = await Promise.all([cat("GOI_THAU"), cat("CONG_VIEC"), cat("LOAI_TT"),
    api.get("/approval/processes", { doc_type: "TT", include_inactive: false }), item ? Promise.resolve(null) : api.get(`/projects/${projectId}/payments/options`)]);
  const labels = KIND_LABEL();
  const kindSel = h("select", { name: "kind" }, ...kinds.map((k) => h("option", { value: k }, labels[k])));
  const when = dateField(t("qltc.pay.fDate"), "pay_date", date(item ? item.date : new Date()));
  const pkg = h("select", { name: "package" }, ...packages.items.map((p) => h("option", { value: p.code, selected: (item?.package || packages.items[0]?.code) === p.code }, p.name)));
  const process = h("select", { name: "process_id" });
  const note = h("textarea", { name: "note", maxlength: "1000" }, item?.note || "");
  const typeSel = h("select", { name: "pay_type" });
  const typeField = field(t("qltc.pay.fType"), typeSel);
  const contractSel = h("select", { name: "contract_id", "data-search": "" });
  const partnerSel = h("select", { name: "partner_id", "data-search": "" });
  const custodianSel = h("select", { name: "custodian_user_id", "data-search": "" });
  const request = h("input", { type: "text", name: "request_no", inputmode: "numeric", autocomplete: "off", value: "1" });
  const prevTotal = moneyInput("prev_total", item?.prev_total_manual ?? "");
  const advance = moneyInput("advance", item?.advance_input ?? "");
  const recoup = moneyInput("recoup", item?.recoup_input ?? "");
  const worksG = checkGroup(t("qltc.pay.fWorks"), works.items, item?.works || []);

  const kind = () => (item ? item.kind : kindSel.value);
  const hasContract = () => (item ? !!item.contract : !!contractSel.value);

  function paintProcesses() {
    const keep = process.value || (item?.process ? String(item.process.id) : "");
    const list = processes.items.filter((p) => p.package === pkg.value);
    process.replaceChildren(h("option", { value: "" }, t("qltc.pay.autoProcess")), ...list.map((p) => h("option", { value: String(p.id) }, p.name)));
    process.value = list.some((p) => String(p.id) === keep) ? keep : "";
  }
  function paintTypes() {
    const noContract = kind() === "NTP" && !hasContract();
    const list = noContract ? types.items.filter((x) => x.code === "04") : types.items.filter((x) => x.code !== "04");
    const keep = noContract ? "04" : (typeSel.value && typeSel.value !== "04" ? typeSel.value : (item?.pay_type && item.pay_type !== "04" ? item.pay_type : "01"));
    typeSel.replaceChildren(...list.map((x) => h("option", { value: x.code, selected: x.code === keep }, `${x.code}: ${x.name}`)));
    typeSel.value = list.some((x) => x.code === keep) ? keep : (list[0]?.code || "");
  }
  const rows = { contract: h("div", { class: "stack" }), noContract: h("div", { class: "stack" }), bch: h("div", { class: "stack" }), chain: h("div", { class: "stack" }) };
  function paintVisible() {
    const k = kind();
    rows.contract.hidden = !(k === "NTP");
    rows.noContract.hidden = !(k === "NTP" && !hasContract());
    rows.bch.hidden = !(k === "BCH");
    rows.chain.hidden = !(k !== "NTP");
    typeField.hidden = k === "MH";
    paintTypes();
  }

  if (!item) {
    contractSel.append(h("option", { value: "" }, t("qltc.pay.noContract")),
      ...opts.contracts.map((c) => h("option", { value: String(c.id), disabled: !!c.pending }, `${c.number} – ${c.partner.code} ${c.partner.name}${c.pending ? " " + t("qltc.pay.pendingTag", { n: c.pending }) : ""}`)));
    partnerSel.append(h("option", { value: "" }, t("qltc.pay.pickOne")), ...opts.partners.map((p) => h("option", { value: String(p.id) }, `${p.code} – ${p.name}`)));
    custodianSel.append(h("option", { value: "" }, t("qltc.pay.pickOne")), ...opts.users.map((u) => h("option", { value: String(u.id) }, `${u.full_name} – ${u.email}`)));
    contractSel.addEventListener("change", () => {
      const c = opts.contracts.find((x) => String(x.id) === contractSel.value);
      if (c) { pkg.value = c.package; paintProcesses(); }
      pkg.disabled = !!c;
      paintVisible();
    });
    kindSel.addEventListener("change", paintVisible);
  }
  pkg.addEventListener("change", paintProcesses);
  rows.contract.append(field(t("qltc.pay.fContract"), contractSel));
  rows.noContract.append(field(t("qltc.pay.fPartner"), partnerSel));
  rows.bch.append(field(t("qltc.pay.fCustodian"), custodianSel));
  rows.chain.append(h("div", { class: "cb-cols" }, field(t("qltc.pay.fRequest"), request, t("qltc.pay.requestHint")), field(t("qltc.pay.fPrevTotal"), prevTotal, t("qltc.pay.prevHint"))));
  paintProcesses();
  paintVisible();

  const editExtras = item && item.kind === "NTP"
    ? h("div", { class: "cb-cols" }, field(t("qltc.pay.fAdvance"), advance, t("qltc.pay.autoHint")), field(t("qltc.pay.fRecoup"), recoup, t("qltc.pay.autoHint"))) : null;
  const editPrev = item && item.kind !== "NTP" && item.is_first ? field(t("qltc.pay.fPrevTotal"), prevTotal, t("qltc.pay.prevHint")) : null;

  const result = await modal({
    title: item ? t("qltc.pay.editTitle") : t("qltc.pay.createTitle"), okText: item ? t("common.save") : t("common.add"), wide: true,
    body: h("div", { class: "stack" },
      !item && kinds.length > 1 ? field(t("qltc.pay.fKind"), kindSel) : null,
      h("div", { class: "cb-cols" }, when.element, item ? null : field(t("qltc.pay.fPackage"), pkg)),
      !item ? rows.contract : null, !item ? rows.noContract : null, !item ? rows.bch : null, !item ? rows.chain : null,
      h("div", { class: "cb-cols" }, typeField, field(t("qltc.pay.fProcess"), process)),
      worksG.element, editExtras, editPrev,
      field(t("qltc.pay.fNote"), note)),
    onSubmit: () => {
      const d = when.read();
      if (!d.valid || d.empty) { toast(t("qltc.pay.dateBad"), { type: "error" }); return false; }
      const body = { pay_date: d.iso, works: worksG.selected(), pay_type: typeSel.value, process_id: process.value ? Number(process.value) : null, note: note.value };
      if (item) {
        if (item.kind === "NTP") { body.advance = moneyValue(advance); body.recoup = moneyValue(recoup); }
        else if (item.is_first) body.prev_total = moneyValue(prevTotal) || "0";
        return api.patch(`/projects/${projectId}/payments/${item.id}`, { ...body, version: item.version });
      }
      Object.assign(body, { kind: kind(), package: pkg.value });
      if (kind() === "NTP") {
        if (contractSel.value) body.contract_id = Number(contractSel.value);
        else body.partner_id = partnerSel.value ? Number(partnerSel.value) : null;
      } else {
        body.request_no = request.value.trim() || "1";
        body.prev_total = moneyValue(prevTotal) || "0";
        if (kind() === "BCH") body.custodian_user_id = custodianSel.value ? Number(custodianSel.value) : null;
      }
      return api.post(`/projects/${projectId}/payments`, body);
    },
  });
  return result || null;
}
