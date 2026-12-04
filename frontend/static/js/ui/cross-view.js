// Xem gộp nhiều dự án theo bước (spec 021 việc A): danh sách nhóm theo dự án, thu gọn được, kiểu Bravo.
// Dữ liệu từ GET /api/cross/{bước}; mỗi nhóm là một dự án có tổng và các dòng con. Chỉ xem và lọc, bấm dòng để vào dự án.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date, money, moneyWords } from "../fmt.js";
import { navigate } from "../router.js";
import { setProject, state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "./badge.js";
import { readDate } from "./datepicker.js";
import { openCrossEntry, enterableProjects } from "./cross-entry.js";
import { dateField } from "./forms.js";
import { BULK_STEPS, LINE_STATUS_OPTIONS, MAX_BULK, STATUS_OPTIONS, STEP_PATH, badgeKind, buildQuery, eligibleEntries, hasFilter, isDimmed, mergeGroups, negativeKey, selKey,
  selectable, summarize, toggleAll, whyNot } from "./cross-model.js";
import { runClose } from "./bulk-close.js";
import { runBulk } from "./bulk-dialog.js";
import { changeProjects, createChange, editAmount, editLabel, editSettlement } from "./cross-edit.js";
import { debounce, reportError } from "./page.js";
import { setScopeMode } from "./scope-toggle.js";
import { emptyState, errorState, loadingState } from "./states.js";
import { dataTable } from "./table.js";
import { openImport } from "./import-dialog.js";
import { toast } from "./dialogs.js";

/** Nhãn trạng thái: có nghĩa riêng theo bước cho NONE ("Chưa chốt kỳ"...) và MO ("Đang mở" của kỳ), còn lại dùng chung. */
export function statusLabel(step, code) {
  const own = code === "NONE" ? t(`cross.statusNone.${step}`) : code === "MO" ? t(`cross.statusMo.${step}`) : null;
  if (own && !own.startsWith("cross.")) return own;
  return t(`cross.status_.${code}`);
}

const dash = (title = "") => h("span", { class: "muted", title: title || null }, t("cross.dash"));

function cellOf(kind, row, key, step) {
  const value = row.cells[key];
  if (value == null || value === "") return dash(kind === "money" ? t("cross.noRight") : "");
  if (kind === "money") return h("span", { title: money(value) }, moneyWords(value));
  if (kind === "date") return date(value);
  if (kind === "percent") return `${String(value).replace(".", ",")}%`;
  if (kind === "badge") return badge(badgeKind(step, row.status), String(value));
  return String(value);
}

function totalText(group) {
  if (group.total == null) return null;
  const count = group.total_label === "ncr_open";
  return h("span", { class: "xv-total" },
    h("span", { class: "xv-total-l" }, t(`cross.total.${group.total_label}`)),
    h("strong", { title: count ? null : money(group.total) }, count ? String(group.total) : moneyWords(group.total)));
}

/** Trang gộp của một bước. Trả về phần tử; tự nạp dữ liệu. */
export function crossPage(step) {
  const f = { q: "", projects: new Set(), status: "", dateFrom: "", dateTo: "", includeClosed: false, view: "" };
  let groups = [];
  let columns = {};
  let nextAfter = null;
  let skipped = 0;
  let open = new Set();
  let token = 0;
  let busyMore = false;
  const bulk = BULK_STEPS.has(step);
  const selected = new Map();                // khoá chọn → { projectId, code, name, row }: các dòng đang tích (spec 022)

  const listBox = h("div", { class: "xv-list" });
  const summary = h("p", { class: "xv-summary muted small", "aria-live": "polite" });
  const root = h("section", { class: "xv stack" });

  // ---- hành động
  function openProject(id) {
    setProject(id);                          // chọn dự án rồi mở lại đúng bước ở chế độ "Dự án này"
    setScopeMode(step, "self");
    navigate(STEP_PATH[step]);
  }

  async function load(append = false) {
    const mine = ++token;
    if (!append) {
      groups = [];
      nextAfter = null;
      selected.clear();
      paintBar();
      open = new Set();
      listBox.replaceChildren(loadingState());
    }
    busyMore = append;
    if (append) paint();
    try {
      const d = await api.get(`/cross/${step}`, buildQuery(f, { after: append ? nextAfter : "" }));
      if (mine !== token) return;
      groups = append ? mergeGroups(groups, d.groups) : d.groups;
      columns = { ...columns, ...d.columns };
      nextAfter = d.next_after;
      skipped = append ? skipped + d.skipped : d.skipped;
      busyMore = false;
      paint();
    } catch (error) {
      if (mine !== token) return;
      busyMore = false;
      if (append) { reportError(error); paint(); } else listBox.replaceChildren(errorState(error, () => load()));
    }
  }

  const reload = debounce(() => load(), 300);

  // ---- vẽ danh sách
  function groupEl(g) {
    const isOpen = open.has(g.project_id);
    const bodyId = `xv-body-${step}-${g.project_id}`;
    const head = h("button", {
      type: "button", class: "xv-head", "aria-expanded": String(isOpen), "aria-controls": bodyId, "aria-label": t("cross.expand", { code: g.code }),
      onclick: () => { if (open.has(g.project_id)) open.delete(g.project_id); else open.add(g.project_id); paint(); },
    },
    h("span", { class: "xv-caret", "aria-hidden": "true" }, "▸"),
    h("span", { class: "xv-id" }, h("span", { class: "xv-code" }, g.code), h("span", { class: "xv-name" }, g.name)),
    h("span", { class: "xv-meta" }, h("span", { class: "xv-count" }, t("cross.rowsN", { n: g.count })), totalText(g)));
    const body = h("div", { class: "xv-body", id: bodyId, hidden: !isOpen });
    if (isOpen) {
      const cols = (columns[g.columns] || []).map((c) => ({
        key: c.key, label: t(`cross.col.${c.key}`), align: c.kind === "money" || c.kind === "percent" ? "right" : undefined,
        render: (row) => cellOf(c.kind, row, c.key, step),
      }));
      if (bulk) cols.unshift({ key: "_sel", label: t("cross.bulk.colSelect"), className: "xv-selcol", render: (row) => selectBox(g, row) });
      if (g.rows.some((r) => r.edit)) cols.push({ key: "_edit", label: t("cross.edit.col"), className: "xv-editcol", render: (row) => editButton(g, row) });
      body.append(
        dataTable({ caption: `${g.code} ${g.name}`, columns: cols, rows: g.rows, empty: { title: t("cross.emptyTitle") }, onRowClick: () => openProject(g.project_id),
          rowClass: (row) => (isDimmed(row) ? "xv-dim" : "") }),
        h("div", { class: "xv-foot row" },
          g.more > 0 ? h("span", { class: "muted small" }, t("cross.more", { n: g.more })) : null,
          h("button", { type: "button", class: "cb-btn sm", onclick: () => openProject(g.project_id) }, t("cross.openProject", { code: g.code }))));
    }
    return h("section", { class: `xv-group${isOpen ? " is-open" : ""}`, "data-project": String(g.project_id) }, head, body);
  }

  // ---- sửa/ghi trực tiếp trên dòng (spec 022 việc A): hộp thoại của đúng dự án, xong thì làm tươi danh sách
  function editButton(g, row) {
    if (!row.edit) return "";
    return h("button", { type: "button", class: "cb-btn sm", onclick: async () => {
      try {
        const ok = row.edit.kind === "settlement" ? await editSettlement({ group: g, edit: row.edit }) : await editAmount({ group: g, row, kind: row.edit.kind });
        if (ok) await load();
      } catch (error) { reportError(error); }
    } }, editLabel(row.edit));
  }

  // ---- chọn dòng và hành động hàng loạt (spec 022 việc B)
  function selectBox(g, row) {
    if (!row.actions?.length) return "";                                // dòng không chờ duyệt: không có ô tích
    const key = selKey(g.project_id, row);
    const can = selectable(row);
    const box = h("input", { type: "checkbox", class: "xv-check", disabled: !can, checked: selected.has(key), "aria-label": t("cross.bulk.selectRow", { code: g.code }),
      title: can ? null : whyNot(row),
      onchange: (e) => {
        if (e.target.checked && selected.size >= MAX_BULK) { e.target.checked = false; toast(t("cross.bulk.pickCap", { n: MAX_BULK }), { type: "error" }); return; }
        if (e.target.checked) selected.set(key, { projectId: g.project_id, code: g.code, name: g.name, row }); else selected.delete(key);
        paintBar();
      } });
    return h("span", { class: "xv-sel-cell", title: can ? null : whyNot(row) }, box);
  }

  const bar2 = h("div", { class: "xv-sel", role: "region", "aria-label": t("cross.bulk.selected", { n: 0, p: 0 }), hidden: true });
  function paintBar() {
    const entries = [...selected.values()];
    bar2.hidden = !entries.length;
    if (!entries.length) { bar2.replaceChildren(); return; }
    const sum = summarize(entries);
    const mixed = sum.approve === "mixed" || sum.negative === "mixed";
    bar2.setAttribute("aria-label", t("cross.bulk.selected", { n: sum.n, p: sum.projects }));
    const act = (key, primary) => h("button", { type: "button", class: `cb-btn${primary ? " primary" : ""}`, disabled: mixed,
      onclick: () => doBulk(key, entries) }, `${t(`cross.bulk.verb.${key}`)} ${["reject", "return"].includes(key) ? entries.filter((e) => negativeKey(e.row) === key).length : sum.n}`);
    bar2.replaceChildren(...[
      h("span", { class: "xv-sel-n", "aria-live": "polite" }, t("cross.bulk.selected", { n: sum.n, p: sum.projects })),
      mixed ? h("span", { class: "xv-sel-warn small" }, t("cross.bulk.mixed")) : null,
      sum.approve && sum.approve !== "mixed" ? act(sum.approve, true) : null,
      sum.negative && sum.negative !== "mixed" ? act(sum.negative, false) : null,
      h("button", { type: "button", class: "cb-btn", onclick: () => { selected.clear(); paint(); paintBar(); } }, t("cross.bulk.clear"))].filter(Boolean));
  }

  async function doBulk(key, entries) {
    // Với trả lại chỉ gửi các dòng thật sự có hành động trả lại làm được.
    const chosen = ["reject", "return"].includes(key) ? entries.filter((e) => negativeKey(e.row) === key) : entries;
    try {
      const result = key === "close_period" ? await runClose({ entries: chosen }) : await runBulk({ step, key, entries: chosen });
      if (result) { selected.clear(); await load(); }
    } catch (error) { reportError(error); }
  }

  function pickEligible() {
    const picks = eligibleEntries(groups);
    if (!picks.length) { toast(t("cross.bulk.pickNone"), { type: "info" }); return; }
    selected.clear();
    for (const e of picks) selected.set(selKey(e.projectId, e.row), e);
    paint();
    paintBar();
  }

  function paint() {
    toggleBtn.textContent = groups.length && groups.every((g) => open.has(g.project_id)) ? t("cross.collapseAll") : t("cross.expandAll");
    toggleBtn.disabled = !groups.length;
    clearBtn.disabled = !hasFilter(f);
    summary.textContent = groups.length ? t("cross.summary", { n: groups.length }) + (nextAfter ? "+" : "") : "";
    if (!groups.length) {
      const filtered = hasFilter(f);
      listBox.replaceChildren(...[
        skipped ? h("p", { class: "xv-skipped", role: "status" }, t("cross.skipped", { n: skipped })) : null,
        emptyState({ title: t(filtered ? "cross.emptyFilteredTitle" : "cross.emptyTitle"), hint: t(filtered ? "cross.emptyFilteredHint" : "cross.emptyHint"),
          actionLabel: filtered ? t("cross.clearFilter") : "", onAction: filtered ? clearFilters : null, iconName: "folder" })].filter(Boolean));
      return;
    }
    listBox.replaceChildren(...[
      skipped ? h("p", { class: "xv-skipped", role: "status" }, t("cross.skipped", { n: skipped })) : null,
      ...groups.map(groupEl),
      nextAfter ? h("div", { class: "xv-more row" }, h("button", { type: "button", class: "cb-btn", disabled: busyMore, onclick: () => load(true) }, t(busyMore ? "common.loading" : "cross.loadMore"))) : null].filter(Boolean));
  }

  // ---- thanh lọc
  const searchInput = h("input", { type: "search", class: "xv-search", "aria-label": t("cross.search"), placeholder: t("cross.search"), autocomplete: "off",
    oninput: (e) => { f.q = e.target.value; reload(); } });

  const pickSummary = h("summary", { class: "cb-btn sm" });
  const checks = state.projects.map((p) => {
    const box = h("input", { type: "checkbox", value: String(p.id), onchange: (e) => { if (e.target.checked) f.projects.add(p.id); else f.projects.delete(p.id); paintPick(); reload(); } });
    return { id: p.id, box, el: h("label", { class: "cb-check" }, box, h("span", {}, `${p.code} – ${p.name}`)) };
  });
  const pickMenu = h("div", { class: "xv-pick-menu", role: "group", "aria-label": t("cross.projectsFilter") },
    h("button", { type: "button", class: "cb-btn sm", onclick: () => { f.projects.clear(); paintPick(); load(); } }, t("cross.projectsClear")),
    ...checks.map((c) => c.el));
  const picker = h("details", { class: "xv-pick" }, pickSummary, pickMenu);
  picker.addEventListener("focusout", (e) => { if (!picker.contains(e.relatedTarget)) picker.open = false; });
  picker.addEventListener("keydown", (e) => { if (e.key === "Escape") { picker.open = false; pickSummary.focus(); } });
  function paintPick() {
    pickSummary.textContent = f.projects.size ? t("cross.projectsN", { n: f.projects.size }) : t("cross.projectsAll");
    for (const c of checks) c.box.checked = f.projects.has(c.id);
  }

  const statusSel = h("select", { "aria-label": t("cross.status"), onchange: (e) => { f.status = e.target.value; load(); } });
  function paintStatus() {
    const codes = f.view === "lines" ? LINE_STATUS_OPTIONS : STATUS_OPTIONS[step];
    statusSel.replaceChildren(h("option", { value: "" }, t("cross.allStatus")), ...codes.map((c) => h("option", { value: c }, statusLabel(step, c))));
    statusSel.value = f.status;
  }

  const from = dateField(t("cross.from"), "from");
  const to = dateField(t("cross.to"), "to");
  const onDate = (key, ctl) => () => { const r = readDate(ctl.input); if (!r.valid) return; f[key] = r.iso || ""; load(); };
  for (const [key, ctl] of [["dateFrom", from], ["dateTo", to]]) { ctl.input.addEventListener("change", onDate(key, ctl)); ctl.input.addEventListener("blur", onDate(key, ctl)); }

  const closedBox = h("input", { type: "checkbox", onchange: (e) => { f.includeClosed = e.target.checked; load(); } });

  function clearFilters() {
    Object.assign(f, { q: "", status: "", dateFrom: "", dateTo: "", includeClosed: false });
    f.projects.clear();
    searchInput.value = ""; from.input.value = ""; to.input.value = ""; closedBox.checked = false; statusSel.value = "";
    paintPick();
    load();
  }

  const viewBtns = step === "b3" ? ["", "lines"].map((v) => h("button", { type: "button", class: "cb-btn sm", "aria-pressed": String(f.view === v), "data-view": v,
    onclick: () => { f.view = v; f.status = ""; for (const b of viewBtns) { b.setAttribute("aria-pressed", String(b.dataset.view === v)); b.classList.toggle("primary", b.dataset.view === v); } paintStatus(); load(); } },
    t(v ? "cross.viewLines" : "cross.viewPeriods"))) : [];
  for (const b of viewBtns) b.classList.toggle("primary", b.dataset.view === f.view);

  const toggleBtn = h("button", { type: "button", class: "cb-btn sm", onclick: () => { open = toggleAll(open, groups); paint(); } }, t("cross.expandAll"));
  const clearBtn = h("button", { type: "button", class: "cb-btn sm", onclick: clearFilters }, t("cross.clearFilter"));
  // Nhập Excel nhiều dự án vào bản nháp của B1 (Rev) hoặc B2 (kế hoạch), spec 022 việc D.
  const DRAFT_IMPORT = { b1: "rev", b2: "plan" };
  async function importDrafts() {
    const kind = DRAFT_IMPORT[step];
    const r = await openImport({ title: t(`cross.imp.${kind}Title`), url: `/cross/${kind}/import`, columns: t(`cross.imp.${kind}Columns`), groups: true,
      templateUrl: `/api/cross/${kind}/import-template` });
    if (r?.imported != null) { toast(t("imp.importedGroups", { rows: r.imported, n: r.projects }), { type: "ok" }); await load(); }
  }
  const pickBtn = bulk ? h("button", { type: "button", class: "cb-btn sm", onclick: pickEligible }, t("cross.bulk.pickEligible")) : null;
  const newChange = step === "b5" && changeProjects(state.projects).length
    ? h("button", { type: "button", class: "cb-btn sm primary", onclick: async () => { try { if (await createChange()) await load(); } catch (error) { reportError(error); } } }, t("cross.edit.createChange")) : null;
  const bar = h("div", { class: "xv-bar" },
    h("div", { class: "xv-filters" }, searchInput, picker, h("div", { class: "xv-status" }, statusSel), from.element, to.element,
      h("label", { class: "cb-check" }, closedBox, h("span", {}, t("cross.includeClosed")))),
    h("div", { class: "xv-actions row" },
      viewBtns.length ? h("div", { class: "row", role: "group", "aria-label": t("cross.view") }, ...viewBtns) : null,
      step === "b3" && enterableProjects(state.projects).length ? h("button", { type: "button", class: "cb-btn sm primary", onclick: () => openCrossEntry({ onDone: () => load() }) }, t("cross.entry.open")) : null,
      DRAFT_IMPORT[step] ? h("button", { type: "button", class: "cb-btn sm primary", onclick: importDrafts }, t("cross.imp.open")) : null,
      newChange, pickBtn, toggleBtn, clearBtn));

  paintPick();
  paintStatus();
  root.append(h("p", { class: "muted" }, t("cross.lead")), bar, summary, listBox, bar2);
  load();
  return root;
}
