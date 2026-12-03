// Ghi nhận thủ công chi phí nhiều dự án một lượt (spec 021 việc C): lưới nhập, mỗi dòng chọn một dự án.
// Gửi POST /api/cross/costs: có dòng lỗi thì máy chủ không ghi dòng nào, giao diện đánh dấu đúng dòng lỗi.
import { api, ApiError } from "../api.js";
import { h } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { confirmBox, modal, toast } from "./dialogs.js";
import { readDate } from "./datepicker.js";
import { MAX_ROWS, enterableProjects, isBlankRow, mapIndexes } from "./cross-model.js";
import { moneyInput, moneyValue } from "./forms.js";

export { enterableProjects };

const DOC_TYPES = ["HOA_DON", "NGHIEM_THU", "CHAM_CONG", "KHAC"];
export { MAX_ROWS };

export async function openCrossEntry({ onDone = null, defaultProjectId = null } = {}) {
  const projects = enterableProjects(state.projects);
  if (!projects.length) { toast(t("cross.entry.noProject"), { type: "error" }); return null; }
  const codeCache = new Map();
  const rows = [];
  const grid = h("div", { class: "xe-grid", role: "table", "aria-label": t("cross.entry.title") });
  const summary = h("p", { class: "muted small xe-summary", "aria-live": "polite" });
  const addBtn = h("button", { type: "button", class: "cb-btn sm", onclick: () => addRow(rows.at(-1)) }, t("cross.entry.addRow"));

  async function codesOf(pid) {
    if (!codeCache.has(pid)) codeCache.set(pid, api.get(`/projects/${pid}/cost-codes/pickable`).then((d) => d.items));
    return codeCache.get(pid);
  }

  function cell(label, control) {
    return h("div", { class: "xe-cell", role: "cell" }, h("span", { class: "xe-cap" }, label), control);
  }

  function addRow(prev = null) {
    if (rows.length >= MAX_ROWS) { toast(t("cross.entry.maxRows", { n: MAX_ROWS }), { type: "error" }); return; }
    const pid0 = prev ? prev.project.value : (defaultProjectId && projects.some((p) => p.id === defaultProjectId) ? String(defaultProjectId) : "");
    const r = {
      project: h("select", { "aria-label": t("cross.entry.project"), "data-search": "" }, h("option", { value: "" }, t("cross.entry.pickProject")),
        ...projects.map((p) => h("option", { value: String(p.id), selected: String(p.id) === pid0 }, `${p.code} – ${p.name}`))),
      date: h("input", { name: "date", "data-date": "", "aria-label": t("b3.colDate"), value: prev ? prev.date.value : "" }),
      code: h("select", { "aria-label": t("b3.colCode"), "data-search": "" }, h("option", { value: "" }, t("b3.pickCode"))),
      type: h("select", { "aria-label": t("b3.colDoc") }, ...DOC_TYPES.map((k) => h("option", { value: k }, t(`b3.doc_${k}`)))),
      no: h("input", { type: "text", autocomplete: "off", "aria-label": t("b3.colDocNo") }),
      party: h("input", { type: "text", autocomplete: "off", "aria-label": t("b3.colParty") }),
      amount: moneyInput("amount"),
      days: h("input", { type: "text", inputmode: "decimal", autocomplete: "off", "aria-label": t("b3.workDays"), disabled: true }),
      msg: h("div", { class: "xe-msg", role: "alert", hidden: true }),
    };
    r.amount.setAttribute("aria-label", t("b3.colAmount"));
    if (prev) r.type.value = prev.type.value;
    r.days.disabled = r.type.value !== "CHAM_CONG";
    r.type.addEventListener("change", () => { r.days.disabled = r.type.value !== "CHAM_CONG"; if (r.days.disabled) r.days.value = ""; });
    async function fillCodes() {
      const pid = Number(r.project.value);
      r.code.replaceChildren(h("option", { value: "" }, t("b3.pickCode")));   // đổi dự án thì mã cũ không còn gắn sai
      r.code.value = "";
      if (!pid) return;
      try {
        const items = await codesOf(pid);
        if (Number(r.project.value) !== pid) return;                         // người dùng đã đổi dự án khác trong lúc chờ
        r.code.replaceChildren(h("option", { value: "" }, t("b3.pickCode")), ...items.map((n) => h("option", { value: String(n.id) }, `${n.code} – ${n.name}`)));
      } catch { r.msg.hidden = false; r.msg.textContent = t("cross.entry.codesFail"); }
    }
    r.project.addEventListener("change", () => { fillCodes(); mark(r, null); });
    const remove = h("button", { type: "button", class: "cb-btn sm danger-soft", "aria-label": t("cross.entry.removeRow"), onclick: () => {
      if (rows.length === 1) { r.project.value = ""; r.code.value = ""; r.no.value = ""; r.party.value = ""; r.amount.value = ""; r.days.value = ""; fillCodes(); mark(r, null); return; }
      rows.splice(rows.indexOf(r), 1); r.el.remove(); count();
    } }, "×");
    r.el = h("div", { class: "xe-row", role: "row" },
      cell(t("cross.entry.project"), r.project), cell(t("b3.colDate"), r.date), cell(t("b3.colCode"), r.code), cell(t("b3.colDoc"), r.type),
      cell(t("b3.colDocNo"), r.no), cell(t("b3.colParty"), r.party), cell(t("b3.colAmount"), r.amount), cell(t("b3.workDays"), r.days),
      h("div", { class: "xe-cell xe-del", role: "cell" }, remove), r.msg);
    rows.push(r);
    grid.append(r.el);
    count();
    fillCodes().then(() => { if (prev && prev.code.value && r.project.value === prev.project.value) r.code.value = prev.code.value; });
    r.project.focus?.();
  }

  function mark(r, item, kind = "error") {
    r.el.classList.toggle("has-error", !!item && kind === "error");
    r.el.classList.toggle("has-warn", !!item && kind === "warn");
    r.msg.hidden = !item;
    r.msg.textContent = item ? item.message : "";
  }

  function count() {
    const filled = rows.filter((r) => !isBlankRow(snapshot(r))).length;
    summary.textContent = t("cross.entry.summary", { n: filled, p: new Set(rows.filter((r) => r.project.value && !isBlankRow(snapshot(r))).map((r) => r.project.value)).size });
    addBtn.disabled = rows.length >= MAX_ROWS;
  }

  function snapshot(r) {
    const d = readDate(r.date);
    return { project_id: Number(r.project.value) || null, date: d.iso, project_code_id: Number(r.code.value) || null, doc_type: r.type.value,
      doc_no: r.no.value.trim() || null, party: r.party.value.trim() || null, amount: moneyValue(r.amount) || null, work_days: r.days.value.trim() || null, _badDate: !d.valid };
  }

  grid.addEventListener("input", count);
  grid.addEventListener("change", count);
  addRow();
  for (let i = 0; i < 2; i += 1) addRow(rows.at(-1));

  function lineErrors(sent, items, kind) {
    const byRow = mapIndexes(sent, items);
    for (const r of rows) mark(r, byRow.get(rows.indexOf(r)) || null, kind);
    const first = rows.find((r) => byRow.has(rows.indexOf(r)));
    first?.el.scrollIntoView?.({ block: "center" });
  }

  async function submit() {
    const sent = [];
    const lines = [];
    rows.forEach((r, i) => { const s = snapshot(r); if (isBlankRow(s)) return; sent.push(i); lines.push(s); });
    for (const r of rows) mark(r, null);
    if (!lines.length) throw new ApiError(422, { code: "cross_empty", message: t("cross.entry.empty"), how_to_fix: "" });
    const bad = lines.map((l, k) => (l._badDate ? { index: k, message: t("cross.entry.badDate") } : null)).filter(Boolean);
    if (bad.length) { lineErrors(sent, bad); throw new ApiError(422, { code: "cross_rows_invalid", message: t("cross.entry.rowsInvalid", { n: bad.length }) }); }
    const payload = lines.map(({ _badDate, ...rest }) => rest);
    let allow = false;
    for (;;) {
      try {
        return await api.post("/cross/costs", { lines: payload, allow_duplicates: allow });
      } catch (error) {
        if (error instanceof ApiError && error.code === "cross_rows_invalid") {
          lineErrors(sent, error.data.errors || []);
          throw new ApiError(422, { code: error.code, message: t("cross.entry.rowsInvalid", { n: (error.data.errors || []).length }), how_to_fix: t("cross.entry.rowsFix") });
        }
        if (error instanceof ApiError && error.code === "cross_duplicates") {
          lineErrors(sent, error.data.warnings || [], "warn");
          if (await confirmBox(t("cross.entry.dupTitle"), t("cross.entry.dupMsg", { n: (error.data.warnings || []).length }), { okText: t("cross.entry.dupOk") })) { allow = true; continue; }
          return false;                                                   // giữ hộp mở để người dùng sửa
        }
        throw error;
      }
    }
  }

  const header = h("div", { class: "xe-row xe-head", role: "row" }, ...[t("cross.entry.project"), t("b3.colDate"), t("b3.colCode"), t("b3.colDoc"), t("b3.colDocNo"), t("b3.colParty"),
    t("b3.colAmount"), t("b3.workDays"), ""].map((x, i) => h("div", { class: `xe-cell${i === 8 ? " xe-del" : ""}`, role: "columnheader" }, x)));
  grid.prepend(header);
  const result = await modal({
    title: t("cross.entry.title"), message: t("cross.entry.lead"), okText: t("cross.entry.save"), wide: true,
    body: h("div", { class: "stack xe" }, h("div", { class: "xe-scroll" }, grid), h("div", { class: "row between" }, addBtn, summary)),
    onSubmit: submit,
  });
  if (result && result.created != null) {
    toast(t("cross.entry.done", { n: result.created, p: result.projects.length }), { type: "ok" });
    if (onDone) await onDone(result);
  }
  return result || null;
}
