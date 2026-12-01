// Đối tác (spec 013): đội thi công, nhà thầu phụ, nhà cung cấp và tài khoản ngân hàng của họ.
// Ai có tài khoản cũng xem được; chỉ người có quyền `qltc.edit` thấy nút thêm, sửa, xoá.
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { confirmBox, modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { debounce, pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

export async function render() {
  const canEdit = state.canEditQltc;
  const meta = await api.get("/qltc/meta");
  const kinds = meta.partner_kinds;
  const box = h("div");
  const search = h("input", { type: "search", autocomplete: "off", placeholder: t("qltc.partners.search"), "aria-label": t("qltc.partners.search") });
  const kindSelect = h("select", { "aria-label": t("qltc.partners.kindLabel") },
    h("option", { value: "" }, t("qltc.partners.allKinds")), ...kinds.map((k) => h("option", { value: k.code }, k.name)));
  const root = h(
    "section", { class: "stack" },
    pageHead(t("qltc.partners.title"), t("qltc.partners.titleEm"), t("qltc.partners.lead")),
    h("div", { class: "toolbar" },
      h("label", { class: "cb-field grow" }, h("span", { class: "visually-hidden" }, t("common.search")), search),
      h("label", { class: "cb-field" }, h("span", { class: "visually-hidden" }, t("qltc.partners.kindLabel")), kindSelect),
      canEdit ? h("button", { type: "button", class: "cb-btn primary", onclick: () => open(null) }, icon("plus", 14), t("qltc.partners.add")) : null),
    box,
  );

  async function load() {
    mount(box, loadingState());
    try {
      const filtered = !!(search.value.trim() || kindSelect.value);
      const { items } = await api.get("/qltc/partners", { q: search.value.trim(), kind: kindSelect.value });
      mount(box, dataTable({
        caption: t("nav.partners"),
        stickyFirst: true,
        columns: [
          { key: "code", label: t("qltc.partners.colCode"), sortable: true, render: (p) => h("span", { class: "cell-title" }, p.code) },
          { key: "name", label: t("qltc.partners.colName"), sortable: true },
          { key: "kind_name", label: t("qltc.partners.colKind"), sortable: true },
          { key: "tax_code", label: t("qltc.partners.colTax"), render: (p) => p.tax_code || "" },
          { key: "bank", label: t("qltc.partners.colBank"), render: (p) => {
            const a = p.accounts.find((x) => x.is_default);
            return a ? `${a.account_no} · ${a.bank_name}` : "";
          } },
          { key: "active", label: t("qltc.partners.colStatus"), render: (p) => (p.active ? badge("ok", t("common.active")) : badge("neutral", t("qltc.partners.stop"))) },
          canEdit ? { key: "act", label: "", className: "sticky-last", render: (p) => h("span", { class: "row" },
            h("button", { type: "button", class: "cb-btn sm", onclick: () => open(p) }, t("common.edit")),
            h("button", { type: "button", class: "cb-btn sm", onclick: () => remove(p) }, t("qltc.partners.remove"))) } : null,
        ].filter(Boolean),
        rows: items,
        empty: filtered
          ? { title: t("qltc.partners.emptyFilter"), hint: t("common.noResultsHint"), iconName: "search" }
          : { title: t("qltc.partners.empty"), hint: canEdit ? t("qltc.partners.emptyHint") : "", iconName: "folder" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  /** Thêm (partner = null) hoặc sửa một đối tác. Tài khoản ngân hàng chỉ thêm được sau khi đối tác đã lưu. */
  async function open(partner) {
    const creating = !partner;
    const code = h("input", { type: "text", name: "code", autocomplete: "off", maxlength: "30", value: partner?.code || "" });
    const name = h("input", { type: "text", name: "name", autocomplete: "off", maxlength: "300", value: partner?.name || "" });
    const kind = h("select", { name: "kind" }, ...kinds.map((k) => h("option", { value: k.code, selected: (partner?.kind || "NTP") === k.code }, k.name)));
    const tax = h("input", { type: "text", name: "tax_code", autocomplete: "off", maxlength: "30", value: partner?.tax_code || "" });
    const address = h("input", { type: "text", name: "address", autocomplete: "off", maxlength: "500", value: partner?.address || "" });
    const note = h("textarea", { name: "note", maxlength: "1000" }, partner?.note || "");
    const active = h("input", { type: "checkbox", name: "active", checked: partner ? partner.active : true });
    const accountsBox = h("div", { class: "stack" });
    let current = partner;

    function paintAccounts() {
      if (!current) { mount(accountsBox, h("p", { class: "hint" }, t("qltc.partners.createFirst"))); return; }
      const accNo = h("input", { type: "text", name: "account_no", autocomplete: "off", maxlength: "50" });
      const bank = h("input", { type: "text", name: "bank_name", autocomplete: "off", maxlength: "200" });
      const addBtn = h("button", { type: "button", class: "cb-btn sm", onclick: async () => {
        try {
          await api.post(`/qltc/partners/${current.id}/accounts`, { account_no: accNo.value, bank_name: bank.value });
          toast(t("qltc.partners.accountAdded"), { type: "ok" });
          await refresh();
        } catch (error) { reportError(error); }
      } }, icon("plus", 14), t("qltc.partners.addAccount"));
      mount(accountsBox,
        current.accounts.length
          ? h("ul", { class: "acct-list" }, ...current.accounts.map((a) => h("li", {},
            h("span", { class: "acct-main" }, h("strong", {}, a.account_no), " · ", a.bank_name, a.is_default ? [" ", badge("info", t("qltc.partners.defaultTag"))] : null),
            h("span", { class: "row" },
              a.is_default ? null : h("button", { type: "button", class: "cb-btn sm", onclick: () => act(() => api.patch(`/qltc/partner-accounts/${a.id}`, { is_default: true, version: a.version }), t("qltc.partners.accountUpdated")) }, t("qltc.partners.setDefault")),
              h("button", { type: "button", class: "cb-btn sm", onclick: () => act(() => api.post(`/qltc/partner-accounts/${a.id}/remove`, {}), t("qltc.partners.accountRemoved")) }, t("qltc.partners.removeAccount")))))
          )
          : h("p", { class: "hint" }, t("qltc.partners.noAccounts")),
        h("div", { class: "cb-cols" }, field(t("qltc.partners.accountNo"), accNo), field(t("qltc.partners.bank"), bank)),
        h("div", { class: "row" }, addBtn));
    }
    async function act(call, message) {
      try { await call(); toast(message, { type: "ok" }); await refresh(); } catch (error) { reportError(error); }
    }
    async function refresh() {
      const { items } = await api.get("/qltc/partners", { q: current.code });
      current = items.find((p) => p.id === current.id) || current;
      paintAccounts();
    }
    paintAccounts();

    const saved = await modal({
      title: creating ? t("qltc.partners.createTitle") : t("qltc.partners.editTitle", { code: partner.code }),
      okText: creating ? t("common.add") : t("common.save"), wide: true,
      body: h("div", { class: "stack" },
        h("div", { class: "cb-cols" },
          field(t("qltc.partners.fieldCode"), code, t("qltc.partners.codeHint")),
          field(t("qltc.partners.fieldName"), name)),
        h("div", { class: "cb-cols" }, field(t("qltc.partners.kindLabel"), kind), field(t("qltc.partners.fieldTax"), tax)),
        field(t("qltc.partners.fieldAddress"), address),
        field(t("qltc.partners.fieldNote"), note),
        creating ? null : h("label", { class: "cb-check" }, active, t("qltc.partners.fieldActive")),
        creating ? null : h("fieldset", { class: "cb-field cb-fieldset" }, h("legend", { class: "label" }, t("qltc.partners.accounts")), accountsBox)),
      onSubmit: () => {
        const body = { code: code.value, name: name.value, kind: kind.value, tax_code: tax.value, address: address.value, note: note.value };
        if (creating) return api.post("/qltc/partners", body);
        return api.patch(`/qltc/partners/${partner.id}`, { ...body, active: active.checked, version: current.version });
      },
    });
    if (saved) { toast(creating ? t("qltc.partners.created") : t("qltc.partners.updated"), { type: "ok" }); load(); }
    else if (!creating) load();      // đã thêm/xoá tài khoản trong hộp thì danh sách cần vẽ lại dù huỷ
  }

  async function remove(partner) {
    if (!(await confirmBox(t("qltc.partners.removeTitle", { code: partner.code }), t("qltc.partners.removeMsg"), { okText: t("qltc.partners.removeOk"), danger: true }))) return;
    try {
      await api.post(`/qltc/partners/${partner.id}/remove`, {});
      toast(t("qltc.partners.removed"), { type: "ok" });
      load();
    } catch (error) { reportError(error); }
  }

  search.addEventListener("input", debounce(load, 300));
  kindSelect.addEventListener("change", load);
  await load();
  return root;
}
