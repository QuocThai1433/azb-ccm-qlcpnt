// B0: hợp đồng, BOQ, dự toán dự thầu, tệp, lưu ý quan trọng và phiếu bàn giao (spec 003).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { money } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, modal, toast } from "../ui/dialogs.js";
import { dateField, field } from "../ui/forms.js";
import { openImport } from "../ui/import-dialog.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { createFilePicker } from "../ui/filepicker.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const milliText = (m) => { const s = (Math.abs(m) / 1000).toFixed(3).replace(/\.?0+$/, "").replace(".", ","); return (m < 0 ? "-" : "") + s; };
const isoToView = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b0.title"), t("b0.titleEm"), t("b0.lead")));
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b0.pickProject"), hint: t("b0.pickProjectHint"), iconName: "folder" }));
    return root;
  }
  const pid = state.projectId;
  const base = `/projects/${pid}`;
  const box = h("div");
  root.append(box);
  let data = null;

  async function load() {
    mount(box, loadingState());
    try {
      data = await api.get(`${base}/b0`);
      mount(box, view());
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b0.noAccess"), hint: t("b0.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  const mode = () => data.permissions.edit_mode;

  /** Ở chế độ đính chính (PM/SM) mọi thay đổi cần lý do; trả về chuỗi lý do, "" nếu không cần, null nếu huỷ. */
  async function reasonIfNeeded() {
    if (mode() !== "fix") return "";
    return ask({ title: t("b0.reasonFix"), label: t("b0.reasonLabel"), multiline: true, okText: t("common.save") });
  }

  async function run(fn, okText) {
    try { await fn(); if (okText) toast(okText, { type: "ok" }); await load(); } catch (error) { reportError(error); if (error.status === 409) await load(); }
  }

  function contractPanel() {
    const c = data.contract;
    const f = (name, val = "") => h("input", { type: "text", name, value: val ?? "", autocomplete: "off", readonly: !mode() });
    const number = f("number", c?.number), name = f("name", c?.name), investor = f("investor", c?.investor);
    const value = f("value", c ? String(c.value) : ""), vat = f("vat", c?.vat ?? ""), duration = f("duration_days", c?.duration_days ?? "");
    const signed = dateField(t("b0.fSigned"), "signed_date", isoToView(c?.signed_date));
    const completion = dateField(t("b0.fCompletion"), "completion_date", isoToView(c?.completion_date));
    const payment = h("textarea", { name: "payment_terms", rows: 2, readonly: !mode() }, c?.payment_terms || "");
    const notes = h("textarea", { name: "notes", rows: 2, readonly: !mode() }, c?.notes || "");
    const save = async () => {
      const reason = await reasonIfNeeded();
      if (reason === null) return;
      const body = {
        number: number.value, name: name.value, investor: investor.value, value: value.value.trim() === "" ? null : value.value,
        signed_date: signed.read().iso, completion_date: completion.read().iso, vat: vat.value || null,
        duration_days: duration.value ? Number(duration.value) : null, payment_terms: payment.value, notes: notes.value, reason,
      };
      await run(() => (c ? api.patch(`${base}/contract`, { ...body, version: c.version }) : api.post(`${base}/contract`, body)), t("b0.contractSaved"));
    };
    const s = c?.schedule;
    const schedule = !s ? null : h("div", { class: "stack" }, h("strong", {}, t("b0.schedTitle")),
      h("div", {}, t("b0.schedElapsed", { date: isoToView(s.compared_date), signed: isoToView(s.signed_date), n: s.elapsed_days })),
      s.late_days === null ? null : s.late_days > 0 ? badge("bad", t("b0.schedLate", { n: s.late_days }))
        : s.remaining_days === 0 ? badge("ok", t("b0.schedOnDay")) : badge("ok", t("b0.schedLeft", { n: s.remaining_days })),
      h("small", { class: "muted" }, t("b0.schedNote")));
    return panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("b0.contract")), schedule,
      h("div", { class: "cb-cols" }, field(t("b0.fNumber"), number), field(t("b0.fName"), name)),
      h("div", { class: "cb-cols" }, signed.element, field(t("b0.fInvestor"), investor)),
      h("div", { class: "cb-cols" }, field(t("b0.fValue"), value), field(t("b0.fVat"), vat)),
      h("div", { class: "cb-cols" }, field(t("b0.fDuration"), duration), completion.element),
      field(t("b0.fPayment"), payment), field(t("b0.fNotes"), notes),
      mode() ? h("div", {}, h("button", { type: "button", class: "cb-btn primary", onclick: save }, t("b0.contractEdit"))) : null));
  }

  function profitLine() {
    if (!data.profit) return null;
    const p = data.profit;
    return h("div", { class: "row" }, h("strong", {}, t("b0.profit")), `${money(p.profit)} (${p.profit_pct}%)`,
      p.negative ? badge("bad", t("b0.profitNeg")) : null);
  }

  async function boqDialog(parent = null, group = false) {
    const item = h("input", { type: "text", name: "item", autocomplete: "off" });
    const seq = h("input", { type: "text", name: "seq", autocomplete: "off" });
    const unit = h("input", { type: "text", name: "unit", autocomplete: "off" });
    const qty = h("input", { type: "text", name: "qty", inputmode: "decimal", autocomplete: "off" });
    const price = h("input", { type: "text", name: "unit_price", inputmode: "numeric", autocomplete: "off" });
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const done = await modal({
      title: group ? t("b0.addGroup") : t("b0.addBoq"), okText: t("common.add"),
      body: h("div", { class: "stack" }, field(t("b0.colSeq"), seq), field(t("b0.colItem"), item),
        group ? null : h("div", { class: "stack" }, field(t("b0.colUnit"), unit), field(t("b0.colQty"), qty), field(t("b0.colPrice"), price))),
      onSubmit: () => api.post(`${base}/boq-lines`, { parent_id: parent, seq: seq.value, item: item.value, is_group: group, unit: unit.value || null,
        qty: group ? undefined : qty.value, unit_price: group ? undefined : price.value, reason }),
    });
    if (done) { toast(t("b0.added"), { type: "ok" }); await load(); }
  }

  function boqPanel() {
    const groups = data.boq.filter((r) => r.is_group);
    const editable = !!mode();
    return panel(h("div", { class: "stack" }, h("div", { class: "row between" }, h("h2", { class: "h3" }, t("b0.boq")),
      h("strong", {}, `${t("b0.boqTotal")}: ${money(data.boq_total)}`)),
      editable ? h("div", { class: "row" },
        h("button", { type: "button", class: "cb-btn sm", onclick: () => boqDialog(groups.length ? pickParent(groups) : null, false) }, icon("plus", 14), t("b0.addBoq")),
        h("button", { type: "button", class: "cb-btn sm", onclick: () => boqDialog(null, true) }, t("b0.addGroup")),
        h("button", { type: "button", class: "cb-btn sm", onclick: importBoq }, t("b0.importBoq"))) : null,
      dataTable({ caption: t("b0.boq"), stickyFirst: true, rows: data.boq, empty: { title: t("b0.empty"), iconName: "inbox" },
        columns: [
          { key: "seq", label: t("b0.colSeq") },
          { key: "item", label: t("b0.colItem"), render: (r) => h("span", { class: r.is_group ? "cell-title" : "" }, `${"· ".repeat(r.level - 1)}${r.item}`) },
          { key: "unit", label: t("b0.colUnit"), render: (r) => r.unit || "" },
          { key: "qty", label: t("b0.colQty"), align: "right", render: (r) => (r.is_group ? "" : milliText(r.qty_milli)) },
          { key: "unit_price", label: t("b0.colPrice"), align: "right", render: (r) => (r.is_group ? "" : money(r.unit_price)) },
          { key: "amount", label: t("b0.colAmount"), align: "right", render: (r) => money(r.amount) },
          editable ? { key: "x", label: "", render: (r) => h("button", { type: "button", class: "cb-btn sm danger", onclick: () => removeRow(`boq-lines/${r.id}/remove`) }, t("b0.remove")) } : null,
        ].filter(Boolean) })));
  }

  function pickParent(groups) { return groups[groups.length - 1].id; }   // dòng mới vào nhóm gần nhất; sửa nhóm cha ở bản sau nếu cần

  async function removeRow(path) {
    if (!(await confirmBox(t("b0.removeTitle"), t("b0.removeMsg"), { okText: t("b0.removeOk"), danger: true }))) return;
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    await run(() => api.post(`${base}/${path}`, { reason }), t("b0.removed"));
  }

  async function importBoq() {
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const r = await openImport({ title: t("b0.importBoq"), url: `${base}/boq/import`, columns: "STT, Hạng mục, Đơn vị, Khối lượng, Đơn giá, Thành tiền",
      templateUrl: `/api${base}/b0/import-template?kind=boq`, extra: { reason } });
    if (r?.imported != null) { toast(t("imp.imported", { count: r.imported }), { type: "ok" }); await load(); }
  }

  async function bidDialog() {
    const { items } = await api.get(`${base}/cost-codes/pickable`);
    const code = h("select", { name: "project_code_id", "data-search": "", "aria-label": t("b0.colCode") },
      h("option", { value: "" }, t("b0.pickCode")), ...items.map((n) => h("option", { value: String(n.id) }, `${n.code} – ${n.name}`)));
    const amount = h("input", { type: "text", name: "amount", inputmode: "numeric", autocomplete: "off" });
    const note = h("input", { type: "text", name: "note", autocomplete: "off" });
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const done = await modal({
      title: t("b0.addBid"), okText: t("common.add"),
      body: h("div", { class: "stack" }, field(t("b0.colCode"), code), field(t("b0.colAmount"), amount), field(t("b0.colNote"), note)),
      onSubmit: () => api.put(`${base}/bid-estimates`, { project_code_id: Number(code.value) || null, amount: amount.value, note: note.value || null, reason }),
    });
    if (done) { toast(t("b0.added"), { type: "ok" }); await load(); }
  }

  async function importBid() {
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const r = await openImport({ title: t("b0.importBid"), url: `${base}/bid-estimates/import`, columns: "Mã chi phí, Số tiền, Ghi chú",
      templateUrl: `/api${base}/b0/import-template?kind=bid`, extra: { reason } });
    if (r?.imported != null) { toast(t("imp.imported", { count: r.imported }), { type: "ok" }); await load(); }
  }

  function bidPanel() {
    const editable = !!mode();
    return panel(h("div", { class: "stack" }, h("div", { class: "row between" }, h("h2", { class: "h3" }, t("b0.bid")),
      h("strong", {}, `${t("b0.bidTotal")}: ${money(data.bid_total)}`)), profitLine(),
      editable ? h("div", { class: "row" },
        h("button", { type: "button", class: "cb-btn sm", onclick: bidDialog }, icon("plus", 14), t("b0.addBid")),
        h("button", { type: "button", class: "cb-btn sm", onclick: importBid }, t("b0.importBid"))) : null,
      dataTable({ caption: t("b0.bid"), stickyFirst: true, rows: data.bid, empty: { title: t("b0.empty"), iconName: "inbox" },
        columns: [
          { key: "code", label: t("b0.colCode"), render: (r) => h("div", {}, h("div", { class: "cell-title" }, r.code), h("div", { class: "cell-sub" }, r.name)) },
          { key: "amount", label: t("b0.colAmount"), align: "right", render: (r) => money(r.amount) },
          { key: "note", label: t("b0.colNote"), render: (r) => r.note || "" },
          editable ? { key: "x", label: "", render: (r) => h("button", { type: "button", class: "cb-btn sm danger", onclick: () => removeRow(`bid-estimates/${r.id}/remove`) }, t("b0.remove")) } : null,
        ].filter(Boolean) })));
  }

  async function noteDialog() {
    const content = h("textarea", { name: "content", rows: 3 });
    const level = h("select", { name: "level", "aria-label": t("b0.level") }, ...["THAP", "TB", "CAO"].map((k) => h("option", { value: k }, t(`b0.L_${k}`))));
    level.value = "TB";
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const done = await modal({ title: t("b0.addNote"), okText: t("common.add"), body: h("div", { class: "stack" }, field(t("b0.notes"), content), field(t("b0.level"), level)),
      onSubmit: () => api.post(`${base}/handover-notes`, { content: content.value, level: level.value, reason }) });
    if (done) { toast(t("b0.added"), { type: "ok" }); await load(); }
  }

  function notesPanel() {
    const editable = !!mode();
    return panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("b0.notes")),
      data.notes.length ? h("ul", { class: "plain-list" }, ...data.notes.map((n) => h("li", {}, badge(n.level === "CAO" ? "bad" : (n.level === "TB" ? "warn" : "neutral"), n.level_name), " ", n.content, " ",
        editable ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeRow(`handover-notes/${n.id}/remove`) }, t("b0.remove")) : null)))
        : h("p", { class: "muted" }, data.handover.no_notes ? t("b0.noNotes") : t("b0.empty")),
      editable && mode() === "draft" ? h("div", { class: "row" },
        h("button", { type: "button", class: "cb-btn sm", onclick: noteDialog }, icon("plus", 14), t("b0.addNote")),
        h("label", { class: "cb-check" }, h("input", { type: "checkbox", checked: data.handover.no_notes, onchange: (e) => run(() => api.put(`${base}/handover/no-notes`, { value: e.target.checked })) }), t("b0.noNotes"))) : null));
  }

  async function fileDialog() {
    const kind = h("select", { name: "kind", "aria-label": t("b0.kind") }, ...[["HOP_DONG", "Hợp đồng"], ["BAN_VE", "Bản vẽ"], ["DU_TOAN", "Dự toán dự thầu"], ["KHAC", "Khác"]].map(([k, l]) => h("option", { value: k }, l)));
    const note = h("input", { type: "text", name: "note", autocomplete: "off" });
    const picker = createFilePicker({ accept: [".pdf", ".xlsx", ".xls", ".docx", ".doc", ".dwg", ".png", ".jpg"], maxBytes: 50 * 1024 * 1024 });
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const done = await modal({ title: t("b0.addFile"), okText: t("b0.addFile"), body: h("div", { class: "stack" }, field(t("b0.kind"), kind), field(t("b0.colNote"), note), picker.element),
      onSubmit: () => {
        if (!picker.files[0]) return false;
        const fd = new FormData();
        fd.append("kind", kind.value); if (note.value) fd.append("note", note.value); if (reason) fd.append("reason", reason); fd.append("file", picker.files[0]);
        return api.upload(`${base}/attachments`, fd);
      } });
    if (done) { toast(t("b0.added"), { type: "ok" }); await load(); }
  }

  function filesPanel() {
    return panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("b0.attachments")),
      h("div", {}, h("button", { type: "button", class: "cb-btn sm", onclick: fileDialog }, icon("plus", 14), t("b0.addFile"))),
      dataTable({ caption: t("b0.attachments"), rows: data.attachments, empty: { title: t("b0.empty"), iconName: "inbox" }, columns: [
        { key: "name", label: t("b0.attachments"), render: (a) => h("div", {}, h("div", { class: "cell-title" }, a.name), h("div", { class: "cell-sub" }, `${a.kind_name} · ${Math.round(a.size / 1024)} KB`)) },
        { key: "note", label: t("b0.colNote"), render: (a) => a.note || "" },
        { key: "x", label: "", render: (a) => h("div", { class: "row" }, h("a", { class: "cb-btn sm", href: `/api${base}/attachments/${a.id}/download` }, t("b0.download")),
          mode() === "draft" || mode() === "fix" ? h("button", { type: "button", class: "cb-btn sm danger", onclick: () => removeRow(`attachments/${a.id}/remove`) }, t("b0.remove")) : null) },
      ] })));
  }

  function handoverPanel() {
    const ho = data.handover;
    const items = data.checklist.map((c) => h("li", {}, c.ok ? badge("ok", c.label) : badge("warn", c.label)));
    return panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("b0.status")), h("div", {}, badge("info", t(`b0.s_${ho.status}`))),
      ho.return_reason ? h("p", { class: "cb-form-error" }, t("b0.returned", { reason: ho.return_reason })) : null,
      mode() === "fix" ? h("p", { class: "hint" }, t("b0.fixMode")) : (!mode() ? h("p", { class: "hint cell-sub" }, icon("lock", 13), " ", t("b0.locked")) : null),
      h("h3", {}, t("b0.checklist")), h("ul", { class: "plain-list" }, ...items),
      ...data.warnings.map((w) => h("p", { class: "warn-box", role: "status" }, icon("alert", 16), w)),
      h("div", { class: "row" },
        data.permissions.submit && ho.status !== "DA_GUI" ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/handover/submit`), t("b0.submitted")) }, t("b0.submit")) : null,
        data.permissions.accept && ho.status === "DA_GUI" ? h("button", { type: "button", class: "cb-btn primary", onclick: () => run(() => api.post(`${base}/handover/accept`), t("b0.accepted")) }, t("b0.accept")) : null,
        data.permissions.accept && ho.status === "DA_GUI" ? h("button", { type: "button", class: "cb-btn", onclick: giveBack }, t("b0.returnBtn")) : null)));
  }

  async function giveBack() {
    const reason = await ask({ title: t("b0.returnTitle"), label: t("b0.reasonLabel"), multiline: true, okText: t("b0.returnOk") });
    if (reason) await run(() => api.post(`${base}/handover/return`, { reason }), t("b0.returned2"));
  }

  function view() {
    return h("div", { class: "stack" }, handoverPanel(), contractPanel(), boqPanel(), bidPanel(), notesPanel(), filesPanel());
  }

  await load();
  return root;
}

