// B0: hợp đồng, tệp đính kèm (nhiều tệp), lưu ý quan trọng và phiếu bàn giao (spec 003).
// BOQ và dự toán dự thầu đã bỏ khỏi giao diện 27/11/2026: khách gửi file đính kèm, không nhập tay (docs/quyet-dinh.md).
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { ask, confirmBox, modal, toast } from "../ui/dialogs.js";
import { dateField, field, moneyInput, moneyValue } from "../ui/forms.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { createFilePicker } from "../ui/filepicker.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";
import { fileLink } from "../ui/filelink.js";

const isoToView = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b0.title"), t("b0.titleEm"), t("b0.lead")));
  if (await scopeEntry("b0", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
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
    const value = moneyInput("value", c ? String(c.value) : ""), vat = f("vat", c?.vat ?? ""), duration = f("duration_days", c?.duration_days ?? "");
    value.readOnly = !mode();
    const signed = dateField(t("b0.fSigned"), "signed_date", isoToView(c?.signed_date));
    const completion = dateField(t("b0.fCompletion"), "completion_date", isoToView(c?.completion_date));
    // Điều khoản tài chính (theo mẫu Bravo): bốn tỷ lệ % và số tiền tạm ứng.
    const refund = f("refund", c?.refund ?? ""), retention = f("retention", c?.retention ?? "");
    const warrantyRetention = f("warranty_retention", c?.warranty_retention ?? ""), payRate = f("payment", c?.payment ?? "");
    for (const el of [refund, retention, warrantyRetention, payRate]) el.inputMode = "decimal";
    const advance = moneyInput("advance_value", c?.advance_value != null ? String(c.advance_value) : "");
    advance.readOnly = !mode();
    const contractEnd = dateField(t("b0.fContractEnd"), "contract_end_date", isoToView(c?.contract_end_date));
    const liquidation = dateField(t("b0.fLiquidation"), "liquidation_date", isoToView(c?.liquidation_date));
    const guaranteeEnd = dateField(t("b0.fGuaranteeEnd"), "guarantee_end_date", isoToView(c?.guarantee_end_date));
    const notes = h("textarea", { name: "notes", rows: 2, readonly: !mode() }, c?.notes || "");
    const save = async () => {
      const reason = await reasonIfNeeded();
      if (reason === null) return;
      const body = {
        number: number.value, name: name.value, investor: investor.value, value: moneyValue(value) === "" ? null : moneyValue(value),
        signed_date: signed.read().iso, completion_date: completion.read().iso, vat: vat.value || null,
        duration_days: duration.value ? Number(duration.value) : null, notes: notes.value, reason,
        refund: refund.value || null, retention: retention.value || null, warranty_retention: warrantyRetention.value || null,
        contract_end_date: contractEnd.read().iso, liquidation_date: liquidation.read().iso, guarantee_end_date: guaranteeEnd.read().iso,
        payment: payRate.value || null, advance_value: moneyValue(advance) === "" ? null : moneyValue(advance),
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
      h("h3", { class: "h3" }, t("b0.termsHead")),
      h("div", { class: "cb-cols" }, field(t("b0.fRefund"), refund), field(t("b0.fRetention"), retention)),
      h("div", { class: "cb-cols" }, field(t("b0.fWarrantyRetention"), warrantyRetention), field(t("b0.fPayRate"), payRate)),
      field(t("b0.fAdvance"), advance),
      h("div", { class: "cb-cols" }, contractEnd.element, liquidation.element),
      h("div", { class: "cb-cols" }, guaranteeEnd.element),
      field(t("b0.fNotes"), notes),
      mode() ? h("div", {}, h("button", { type: "button", class: "cb-btn primary", onclick: save }, t("b0.contractEdit"))) : null));
  }

  async function removeRow(path) {
    if (!(await confirmBox(t("b0.removeTitle"), t("b0.removeMsg"), { okText: t("b0.removeOk"), danger: true }))) return;
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    await run(() => api.post(`${base}/${path}`, { reason }), t("b0.removed"));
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

  // Loại tệp đoán theo tên để người dùng đỡ phải chọn lại từng tệp (vẫn sửa được). Tên có cả "HĐ" và "BOQ" thì tích cả hai.
  const guessKinds = (name) => {
    const n = name.toLowerCase();
    const found = [];
    if (/(^|[^a-z])h[đd]([^a-z]|$)|hop dong|hợp đồng|hopdong/.test(n)) found.push("HOP_DONG");
    if (/ban[ _-]?ve|bản[ _-]?vẽ|\.dwg$/.test(n)) found.push("BAN_VE");
    if (/boq|khoi luong|khối lượng/.test(n)) found.push("BOQ");
    if (/du toan|dự toán|dutoan/.test(n)) found.push("DU_TOAN");
    return found.length ? found : ["KHAC"];
  };
  const KINDS = [["HOP_DONG", "Hợp đồng"], ["BAN_VE", "Bản vẽ"], ["BOQ", "BOQ hợp đồng"], ["DU_TOAN", "Dự toán dự thầu"], ["KHAC", "Khác"]];
  const sizeText = (n) => (n >= 1048576 ? `${(n / 1048576).toFixed(1).replace(".", ",")} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

  /** Đính kèm nhiều tệp một lượt: chọn hoặc kéo thả, mỗi tệp tích một hoặc nhiều loại (tự đoán theo tên, sửa được). */
  async function fileDialog(dropped = []) {
    // Sau khi PM/SM nhận bàn giao chỉ thêm được loại Khác kèm ghi chú (spec 003 mục 5).
    const onlyOther = data.project.status !== "BAN_GIAO";
    const kinds = onlyOther ? KINDS.filter(([k]) => k === "KHAC") : KINDS;
    const note = h("input", { type: "text", name: "note", autocomplete: "off" });
    const list = h("div", { class: "file-rows" });
    const boxes = new Map();                     // tệp -> các ô tích loại
    const picker = createFilePicker({
      multiple: true, accept: [".pdf", ".xlsx", ".xlsm", ".xls", ".docx", ".doc", ".dwg", ".png", ".jpg", ".jpeg"], maxBytes: 50 * 1024 * 1024,
      onChange: (files) => {
        boxes.clear();
        mount(list, files.map((f) => {
          const guess = onlyOther ? ["KHAC"] : guessKinds(f.name);
          const own = kinds.map(([k, l]) => ({ k, input: h("input", { type: "checkbox", name: "kinds", value: k, checked: guess.includes(k) }), l }));
          boxes.set(f, own);
          return h("div", { class: "file-row" }, h("div", { class: "file-row-name" }, h("span", { class: "cell-title" }, f.name), h("span", { class: "cell-sub" }, sizeText(f.size))),
            h("div", { class: "cb-check-list", role: "group", "aria-label": `${t("b0.kind")}: ${f.name}` }, ...own.map((b) => h("label", { class: "cb-check" }, b.input, b.l))));
        }));
      },
    });
    if (dropped.length) picker.setFiles(dropped);
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const result = await modal({
      title: t("b0.addFile"), okText: t("b0.addFiles"), wide: true,
      message: onlyOther ? t("b0.afterHandoverHint") : t("b0.multiHint"),
      body: h("div", { class: "stack" }, picker.element, list, field(t("b0.colNote"), note)),
      onSubmit: async () => {
        const files = picker.files;
        if (!files.length) return false;
        const pickedOf = (f) => (boxes.get(f) || []).filter((b) => b.input.checked).map((b) => b.k);
        const empty = files.find((f) => !pickedOf(f).length);
        if (empty) { toast(t("b0.fileKindPick", { name: empty.name }), { type: "error" }); return false; }
        const failed = []; let ok = 0;
        for (const f of files) {      // lần lượt từng tệp để báo đúng tệp nào lỗi
          const fd = new FormData();
          fd.append("kind", pickedOf(f).join(",")); if (note.value) fd.append("note", note.value); if (reason) fd.append("reason", reason); fd.append("file", f);
          try { await api.upload(`${base}/attachments`, fd); ok += 1; } catch (error) { failed.push(`${f.name}: ${error.message}`); }
        }
        return { ok, failed };
      } });
    if (!result) return;
    if (result.ok) toast(t("b0.addedFiles", { count: result.ok }), { type: "ok" });
    if (result.failed.length) toast(t("b0.addFailed", { list: result.failed.join(" · ") }), { type: "error", ms: 12000 });
    await load();
  }

  /** Đính kèm bằng đường link tới nơi chứa hồ sơ tổng hợp (Drive, SharePoint...): dán link, tích các loại tài liệu có trong đó. */
  async function linkDialog() {
    const onlyOther = data.project.status !== "BAN_GIAO";
    const kinds = onlyOther ? KINDS.filter(([k]) => k === "KHAC") : KINDS;
    const url = h("input", { type: "url", name: "url", autocomplete: "off", placeholder: "https://" });
    const boxes = kinds.map(([k, l]) => ({ k, input: h("input", { type: "checkbox", name: "kinds", value: k, checked: onlyOther }), l }));
    const list = h("div", { class: "cb-check-list", role: "group", "aria-label": t("b0.linkKinds") },
      ...boxes.map((b) => h("label", { class: "cb-check" }, b.input, b.l)));
    const reason = await reasonIfNeeded();
    if (reason === null) return;
    const ok = await modal({
      title: t("b0.addLink"), okText: t("b0.addLinkOk"),
      message: onlyOther ? t("b0.afterHandoverHint") : t("b0.linkHint"),
      body: h("div", { class: "stack" }, field(t("b0.linkUrl"), url), h("div", { class: "stack" }, h("span", { class: "cell-title" }, t("b0.linkKinds")), list)),
      onSubmit: async () => {
        if (!url.value.trim()) { url.focus(); return false; }
        const picked = boxes.filter((b) => b.input.checked).map((b) => b.k);
        if (!picked.length) { toast(t("b0.linkPickKind"), { type: "error" }); return false; }
        await api.post(`${base}/attachments/link`, { kinds: picked, url: url.value, reason: reason || null });
        return true;
      } });
    if (!ok) return;
    toast(t("b0.addedLink"), { type: "ok" });
    await load();
  }

  function filesPanel() {
    const editable = !!mode() || data.project.status !== "BAN_GIAO";
    const panelEl = panel(h("div", { class: "stack" }, h("h2", { class: "h3" }, t("b0.attachments")),
      h("p", { class: "muted small" }, t("b0.attachHint")),
      h("div", { class: "row" }, h("button", { type: "button", class: "cb-btn primary", onclick: () => fileDialog() }, icon("plus", 14), t("b0.addFiles")),
        h("button", { type: "button", class: "cb-btn", onclick: linkDialog }, icon("plus", 14), t("b0.addLink")),
        h("span", { class: "muted small" }, t("files.dropHint"))),
      dataTable({ caption: t("b0.attachments"), rows: data.attachments, empty: { title: t("b0.empty"), iconName: "inbox" }, columns: [
        { key: "name", label: t("b0.attachments"), render: (a) => h("div", {}, (a.url ? h("div", { class: "cell-title" }, a.name) : fileLink(a.name, `/api${base}/attachments/${a.id}/download`)), h("div", { class: "cell-sub" }, a.url ? `${a.kind_name} · ${t("b0.linkTag")}` : `${a.kind_name} · ${sizeText(a.size)}`)) },
        { key: "note", label: t("b0.colNote"), render: (a) => a.note || "" },
        { key: "x", label: "", render: (a) => h("div", { class: "row" }, a.url ? h("a", { class: "cb-btn sm", href: a.url, target: "_blank", rel: "noopener noreferrer" }, t("b0.openLink"))
            : h("a", { class: "cb-btn sm", href: `/api${base}/attachments/${a.id}/download` }, t("b0.download")),
          mode() === "draft" || mode() === "fix" ? h("button", { type: "button", class: "cb-btn sm danger", onclick: () => removeRow(`attachments/${a.id}/remove`) }, t("b0.remove")) : null) },
      ] })));
    if (editable) {   // kéo thả tệp vào cả khối là mở hộp đính kèm với các tệp đó
      panelEl.addEventListener("dragover", (e) => { if (e.dataTransfer?.types?.includes("Files")) { e.preventDefault(); panelEl.classList.add("is-drop"); } });
      panelEl.addEventListener("dragleave", (e) => { if (!panelEl.contains(e.relatedTarget)) panelEl.classList.remove("is-drop"); });
      panelEl.addEventListener("drop", (e) => { e.preventDefault(); panelEl.classList.remove("is-drop"); if (e.dataTransfer.files.length) fileDialog([...e.dataTransfer.files]); });
    }
    return panelEl;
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
    return h("div", { class: "stack" }, handoverPanel(), contractPanel(), filesPanel(), notesPanel());
  }

  await load();
  return root;
}

