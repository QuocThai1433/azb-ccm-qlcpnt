// Biểu mẫu đầu hợp đồng và đầu phụ lục (spec 016): tạo mới và sửa. Các trường tự tính (địa chỉ, ngân hàng, giá trị...) chỉ hiện ở trang hồ sơ.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { t } from "../texts.js";
import { modal, toast } from "./dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "./forms.js";

/** Nhóm hộp tích chọn nhiều mục của một danh mục. `selected()` trả về mảng mã. */
function checkGroup(legend, items, chosen = []) {
  const boxes = items.map((i) => h("label", { class: "cb-check" }, h("input", { type: "checkbox", value: i.code, checked: chosen.includes(i.code) }), i.name));
  return {
    element: h("fieldset", { class: "cb-field cb-fieldset" }, h("legend", { class: "label" }, legend), h("div", { class: "cb-check-list" }, ...boxes)),
    selected: () => boxes.map((l) => l.querySelector("input")).filter((i) => i.checked).map((i) => i.value),
  };
}

const options = (items, chosen, blank) => [blank ? h("option", { value: "" }, blank) : null,
  ...items.map((i) => h("option", { value: i.code, selected: chosen === i.code }, i.name))];

/**
 * Mở hộp tạo hoặc sửa. `kind`: "HD" hoặc "PL". `item`: hồ sơ đang sửa (null = tạo). `parent`: hợp đồng gốc khi lập phụ lục.
 * Trả về kết quả API (có `item`) hoặc null nếu huỷ.
 */
export async function openScDialog(projectId, { kind, item = null, parent = null }) {
  const cat = (k) => api.get("/qltc/catalogs", { kind: k, include_inactive: false });
  const [packages, linhVuc, congViec, chucVu, processes] = await Promise.all([cat("GOI_THAU"), cat("LINH_VUC"), cat("CONG_VIEC"), cat("CHUC_VU"),
    api.get("/approval/processes", { doc_type: "HD", include_inactive: false })]);
  const hd = kind === "HD";
  const extra = hd ? await Promise.all([cat("LOAI_HD"), cat("TIEN_TE"), cat("THUE"), api.get(`/projects/${projectId}/subcontracts/partner-options`)]) : [];
  const [types, currencies, taxes, partnerRes] = extra;
  if (hd && !item && !partnerRes.items.length) {
    toast(t("qltc.sc.noPartners"), { type: "error", ms: 9000 });
    return null;
  }

  const when = dateField(t("qltc.sc.fDate"), "doc_date", date(item ? item.date : new Date()));
  const pkg = h("select", { name: "package" }, ...options(packages.items, item?.package || parent?.package || packages.items[0]?.code));
  const content = h("textarea", { name: "content", maxlength: "1000" }, item?.content || "");
  const fieldsG = checkGroup(t("qltc.sc.fFields"), linhVuc.items, item?.fields || []);
  const worksG = checkGroup(t("qltc.sc.fWorks"), congViec.items, item?.works || []);
  const signer = h("input", { type: "text", name: "signer_name", autocomplete: "off", maxlength: "200", value: item?.signer_name || "" });
  const title = h("select", { name: "signer_title" }, ...options(chucVu.items, item?.signer_title, t("qltc.sc.pickOne")));
  const authNo = h("input", { type: "text", name: "auth_no", autocomplete: "off", maxlength: "100", value: item?.auth_no || "" });
  const authDate = dateField(t("qltc.sc.fAuthDate"), "auth_date", item?.auth_date ? date(item.auth_date) : "");
  const warrantyPct = h("input", { type: "text", name: "warranty_pct", inputmode: "decimal", autocomplete: "off", value: item ? String(item.warranty_pct).replace(".", ",") : (parent ? String(parent.warranty_pct).replace(".", ",") : "") });
  const warrantyMonths = h("input", { type: "text", name: "warranty_months", inputmode: "numeric", autocomplete: "off", value: item?.warranty_months ?? "" });
  const process = h("select", { name: "process_id" });
  const paintProcess = () => {
    const keep = process.value || (item?.process ? String(item.process.id) : "");
    const list = processes.items.filter((p) => p.package === pkg.value);
    process.replaceChildren(h("option", { value: "" }, t("qltc.sc.autoProcess")), ...list.map((p) => h("option", { value: String(p.id) }, p.name)));
    process.value = list.some((p) => String(p.id) === keep) ? keep : "";
  };
  paintProcess();
  pkg.addEventListener("change", () => { process.value = ""; paintProcess(); });

  // Trường riêng của hợp đồng
  let partner, account, type, currency, tax, byActual;
  const hdFields = [];
  if (hd) {
    partner = h("select", { name: "partner_id", "data-search": "" }, h("option", { value: "" }, t("qltc.sc.pickOne")),
      ...partnerRes.items.map((p) => h("option", { value: String(p.partner_id), selected: item?.partner?.id === p.partner_id }, `${p.code} – ${p.name}`)));
    if (item?.partner && !partnerRes.items.some((p) => p.partner_id === item.partner.id)) {
      partner.append(h("option", { value: String(item.partner.id), selected: true }, `${item.partner.code} – ${item.partner.name}`));
    }
    account = h("select", { name: "account_id" });
    const paintAccounts = () => {
      const p = partnerRes.items.find((x) => String(x.partner_id) === partner.value);
      const keep = account.value || (item?.account ? String(item.account.id) : "");
      const list = p ? p.accounts : [];
      account.replaceChildren(h("option", { value: "" }, t("qltc.sc.accountAuto")), ...list.map((a) => h("option", { value: String(a.id) }, `${a.account_no} · ${a.bank_name}`)));
      account.value = list.some((a) => String(a.id) === keep) ? keep : "";
    };
    paintAccounts();
    partner.addEventListener("change", () => { account.value = ""; paintAccounts(); });
    type = h("select", { name: "contract_type" }, ...options(types.items, item?.contract_type, t("qltc.sc.pickOne")));
    currency = h("select", { name: "currency" }, ...options(currencies.items, item?.currency || "VND"));
    tax = h("select", { name: "tax_code" }, ...options(taxes.items, item?.tax_code, t("qltc.sc.noTax")));
    byActual = h("input", { type: "checkbox", name: "by_actual", checked: item?.by_actual || false });
    hdFields.push(
      h("div", { class: "cb-cols" }, field(t("qltc.sc.fType"), type), field(t("qltc.sc.fPartner"), partner)),
      field(t("qltc.sc.fAccount"), account));
  }
  let adjustment, canPay, adjustTerms;
  if (!hd) {
    adjustment = moneyInput("adjustment", item ? item.adjustment : "", { negative: true });
    canPay = h("input", { type: "checkbox", name: "can_pay", checked: item?.can_pay || false });
    adjustTerms = h("input", { type: "checkbox", name: "adjust_terms", checked: item?.adjust_terms || false });
  }

  const result = await modal({
    title: item ? (hd ? t("qltc.sc.editHd") : t("qltc.sc.editPl")) : (hd ? t("qltc.sc.createHd") : t("qltc.sc.createPl")),
    message: parent ? `${t("qltc.sc.parent")}: ${parent.number}` : "", okText: item ? t("common.save") : t("common.add"), wide: true,
    body: h("div", { class: "stack" },
      h("div", { class: "cb-cols" }, when.element, field(t("qltc.sc.fPackage"), pkg)),
      field(t("qltc.sc.fContent"), content),
      ...hdFields,
      h("div", { class: "cb-cols" }, fieldsG.element, worksG.element),
      h("div", { class: "cb-cols" }, field(t("qltc.sc.fSigner"), signer), field(t("qltc.sc.fSignerTitle"), title)),
      h("div", { class: "cb-cols" }, field(t("qltc.sc.fAuthNo"), authNo), authDate.element),
      hd ? h("div", { class: "cb-cols" }, field(t("qltc.sc.fCurrency"), currency), field(t("qltc.sc.fTax"), tax)) : null,
      h("div", { class: "cb-cols" }, field(t("qltc.sc.fWarrantyPct"), warrantyPct), hd ? field(t("qltc.sc.fWarrantyMonths"), warrantyMonths) : null),
      hd ? h("label", { class: "cb-check" }, byActual, t("qltc.sc.fByActual")) : null,
      hd ? h("p", { class: "hint" }, t("qltc.sc.byActualHint")) : null,
      !hd ? field(t("qltc.sc.fAdjustment"), adjustment, t("qltc.sc.adjustHint")) : null,
      !hd ? h("label", { class: "cb-check" }, canPay, t("qltc.sc.fCanPay")) : null,
      !hd ? h("label", { class: "cb-check" }, adjustTerms, t("qltc.sc.fAdjustTerms")) : null,
      field(t("qltc.sc.fProcess"), process)),
    onSubmit: () => {
      const d = when.read();
      const ad = authDate.read();
      if (!d.valid || d.empty || !ad.valid) { toast(t("qltc.sc.dateBad"), { type: "error" }); return false; }
      const body = { doc_date: d.iso, package: pkg.value, content: content.value, fields: fieldsG.selected(), works: worksG.selected(), signer_name: signer.value,
        signer_title: title.value, auth_no: authNo.value, auth_date: ad.iso, process_id: process.value ? Number(process.value) : null };
      if (warrantyPct.value.trim()) body.warranty_pct = warrantyPct.value.trim();
      if (hd) {
        Object.assign(body, { contract_type: type.value, partner_id: partner.value ? Number(partner.value) : null, account_id: account.value ? Number(account.value) : null,
          currency: currency.value, tax_code: tax.value, by_actual: byActual.checked, warranty_months: warrantyMonths.value.trim() || null });
      } else {
        Object.assign(body, { adjustment: moneyValue(adjustment) || "0", can_pay: canPay.checked, adjust_terms: adjustTerms.checked });
        if (!item) body.parent_id = parent.id;
      }
      return item ? api.patch(`/projects/${projectId}/subcontracts/${item.id}`, { ...body, version: item.version }) : api.post(`/projects/${projectId}/subcontracts`, body);
    },
  });
  return result || null;
}
