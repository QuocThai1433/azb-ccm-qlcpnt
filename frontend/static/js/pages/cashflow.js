// Dòng tiền của dự án đang chọn (spec 023): vốn phải ứng trước cao nhất (hero), dải tổng, biểu đồ thu/chi/luỹ kế theo tuần,
// kỳ hoặc tháng, bảng số, đối chiếu với hợp đồng và Rev, hạng mục và các bản đã nhập. Số liệu do máy chủ tính (không lưu).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money, moneyWords } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { boqRows, chartPoints, dayCount, netTone, rowLabel, scheduleBarPos, scheduleSpan } from "../ui/cashflow-model.js";
import { flowChart } from "../ui/charts.js";
import { confirmBox, toast } from "../ui/dialogs.js";
import { openImport } from "../ui/import-dialog.js";
import { moneyStrip } from "../ui/money-strip.js";
import { pageHead, reportError } from "../ui/page.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";
import { badge } from "../ui/badge.js";

const MODE_KEY = "ccm.cfmode";
const MODES = ["week", "period", "month"];

function savedMode() {
  try { const m = localStorage.getItem(MODE_KEY); return MODES.includes(m) ? m : "week"; } catch { return "week"; }
}
function saveMode(m) { try { localStorage.setItem(MODE_KEY, m); } catch { /* trình duyệt chặn lưu thì thôi */ } }

/** Số có dấu: âm hiện dấu − kèm lớp để tô, không chỉ dựa vào màu. */
const signed = (n) => h("span", { class: `cf-n ${netTone(n)}` }, money(n));

/** Thanh thời gian của một hạng mục trên trục chung của dự án; vị trí đặt bằng biến CSS (CSP không cho style nội tuyến). */
function scheduleBar(item, span) {
  const pos = scheduleBarPos(item, span);
  const bar = h("span", { class: "cf-gt-bar" });
  bar.style.setProperty("--l", `${pos.left}%`);
  bar.style.setProperty("--w", `${pos.width}%`);
  return h("div", { class: "cf-gt-track", role: "img", "aria-label": `${date(item.start)} – ${date(item.end)}` }, bar);
}

const LINES_PAGE = 20;

/** "2 vật tư · 1 nhân công · 1 máy" của định mức; không có công thức thì nói rõ. */
function recipeText(recipe) {
  const parts = [["VT", t("norms.vt")], ["NC", t("norms.nc")], ["MTC", t("norms.mtc")]].filter(([k]) => recipe?.[k]).map(([k, name]) => `${recipe[k]} ${name}`);
  return parts.join(" · ") || t("cashflow.noRecipe");
}

/** Dòng BOQ kèm mã định mức (spec 023 TC13): tên công tác, bộ môn lấy từ Định mức; mã lạ có nhãn; nút Xem chỉ với người có quyền xem định mức. */
function boqLinesBlock(lines) {
  const withCode = lines.filter((l) => l.norm_code).length;
  const body = h("div", { class: "stack" });
  let page = 1;
  function paint() {
    const slice = lines.slice((page - 1) * LINES_PAGE, page * LINES_PAGE);
    mount(body, dataTable({
      caption: t("cashflow.linesTitle"), stickyFirst: true,
      columns: [
        { key: "item_code", label: t("cashflow.colCode"), render: (l) => h("strong", {}, l.item_code) },
        { key: "name", label: t("cashflow.colContent"), className: "cf-name-col", render: (l) => h("div", {}, h("span", { class: "cell-title" }, l.name), l.seq ? h("div", { class: "cell-sub" }, `${t("cashflow.colSeq")} ${l.seq}${l.unit ? ` · ${l.unit}` : ""}`) : null) },
        { key: "norm_code", label: t("cashflow.colNorm"), render: (l) => (l.norm_code
          ? h("div", { class: "row" }, h("span", { class: "cf-code" }, l.norm_code),
              l.norm ? (state.canViewQltc ? h("button", { type: "button", class: "cb-btn sm", onclick: () => import("./norms.js").then((m) => m.showDetail(l.norm_code)) }, t("cashflow.viewNorm")) : null)
                     : badge("warn", t("cashflow.normUnknown")))
          : h("span", { class: "muted" }, "–")) },
        { key: "work", label: t("cashflow.colNormWork"), render: (l) => (l.norm ? h("div", {}, h("span", {}, l.norm.name), l.norm.discipline ? h("div", { class: "cell-sub" }, l.norm.discipline) : null,
          h("div", { class: "cell-sub" }, recipeText(l.norm.recipe))) : "") },
        { key: "revenue", label: t("cashflow.colBoqRev"), align: "right", render: (l) => money(l.revenue) },
        { key: "cost", label: t("cashflow.colBoqCost"), align: "right", render: (l) => money(l.cost) },
      ],
      rows: slice, empty: { title: t("cashflow.emptyTitle"), iconName: "folder" },
      pager: lines.length > LINES_PAGE ? { page, pageSize: LINES_PAGE, total: lines.length, onPage: (p) => { page = p; paint(); } } : null,
    }));
  }
  paint();
  return h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("cashflow.linesTitle")),
    h("p", { class: "hint" }, withCode ? t("cashflow.linesNote", { n: withCode, total: lines.length }) : t("cashflow.linesNoNorm")), body);
}

function reconcileBlock(rec) {
  const diffText = (n) => `${n > 0 ? "+" : "−"}${moneyWords(Math.abs(n))}`;
  const rows = [];
  const rev = rec.revenue_vs_contract;
  if (!rev) rows.push({ ok: null, text: t("cashflow.reconNoContract") });
  else if (rev.diff === 0) rows.push({ ok: true, text: t("cashflow.reconRevMatch") });
  else rows.push({ ok: false, text: t(rev.diff > 0 ? "cashflow.reconRevOver" : "cashflow.reconRevUnder", { other: moneyWords(rev.other), base: moneyWords(rev.base), diff: diffText(rev.diff) }) });
  const cost = rec.cost_vs_rev;
  if (!cost) rows.push({ ok: null, text: t("cashflow.reconNoRev") });
  else if (cost.diff === 0) rows.push({ ok: true, text: t("cashflow.reconCostMatch", { n: cost.rev_number }) });
  else rows.push({ ok: false, text: t(cost.diff > 0 ? "cashflow.reconCostOver" : "cashflow.reconCostUnder", { n: cost.rev_number, other: moneyWords(cost.other), base: moneyWords(cost.base), diff: diffText(cost.diff) }) });
  return h("div", { class: "cf-recon stack-sm" }, h("h3", { class: "sub-title" }, t("cashflow.reconTitle")),
    ...rows.map((r) => (r.ok === false
      ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), r.text)
      : h("p", { class: "hint" }, r.ok ? icon("check", 14) : null, r.ok ? " " : "", r.text))));
}

function hero(data, mode) {
  const s = data.series;
  const f = s.peaks.funding;
  const at = f ? rowLabel(mode, s.rows.find((r) => r.key === f.at) || { key: f.at }) : "";
  return h("div", { class: "hm hm-solo cf-hero" },
    h("section", { class: "hm-hero", "aria-labelledby": "cf-hero-title" },
      h("h2", { class: "hm-q", id: "cf-hero-title" }, t("cashflow.heroTitle")),
      h("div", { class: "hm-top" },
        h("div", {}, h("p", { class: "hm-figure", title: f ? `${money(f.amount)} đ` : null }, f ? moneyWords(f.amount) : t("cashflow.heroNoneFigure")),
          h("p", { class: "hm-numlabel" }, t("cashflow.heroLabel"))),
        h("p", { class: `hm-pace ${f ? "above" : "below"}` }, icon(f ? "down" : "check", 14), h("span", {}, f ? t("cashflow.heroAt", { at }) : t("cashflow.heroNone"))))));
}

function strip(data, mode) {
  const { totals, peaks } = data.series;
  const unit = t(`cashflow.unit.${mode}`);
  const cp = peaks.cost_peak;
  const cpRow = cp ? data.series.rows.find((r) => r.key === cp.at) : null;
  return moneyStrip([
    { label: t("cashflow.stripRevenue"), value: totals.revenue },
    { label: t("cashflow.stripCost"), value: totals.cost },
    { label: t("cashflow.stripNet"), value: totals.net, tone: totals.net < 0 ? "bad" : null },
    { label: t("cashflow.stripPeak", { unit }), value: cp ? cp.amount : null, text: cp ? null : t("cashflow.stripPeakNone"), sub: cpRow ? rowLabel(mode, cpRow) : null },
  ], { label: t("cashflow.title") });
}

/** Trang riêng `/du-an/dong-tien` (đường dẫn cũ, còn dùng được); nội dung chính nằm ở trang B1 qua `cashflowSection`. */
export async function render() {
  const head = pageHead(t("cashflow.title"), t("cashflow.titleEm"), t("cashflow.lead"));
  if (state.projectId == null) {
    return h("section", { class: "stack" }, head, emptyState({ title: t("cashflow.pickProject"), iconName: "folder" }));
  }
  return h("section", { class: "stack" }, head, await cashflowSection(state.projectId));
}

/** Khối Dòng tiền của một dự án (thanh công cụ, hero, biểu đồ, bảng, các bản đã nhập); trang B1 và trang riêng cùng dùng. */
export async function cashflowSection(projectId) {
  const base = `/projects/${projectId}/cashflow`;
  let mode = savedMode();
  let number = null;                  // null = bản mới nhất
  const toolbar = h("div", { class: "toolbar" });
  const box = h("div", { class: "stack" });
  const root = h("div", { class: "stack cf-section" }, toolbar, box);

  async function load() {
    // Tải lại (đổi Tuần/Kỳ/Tháng, đổi bản): giữ nội dung cũ tới khi có số mới và giữ vị trí cuộn, không thì trang co lại rồi nhảy lên đầu.
    const reload = box.childElementCount > 0 && !box.firstElementChild.classList.contains("cb-state");
    const keepY = window.scrollY;
    const hadFocus = reload && box.contains(document.activeElement);
    if (!reload) mount(box, loadingState());
    else root.classList.add("cf-still");   // vẽ lại số mới thì không chạy lại hiệu ứng hiện dần, khỏi giống tải lại trang
    try {
      let data;
      try {
        data = await api.get(base, { mode, ...(number ? { number } : {}) });
      } catch (e) {
        if (e.status === 422 && mode === "period") { mode = "week"; saveMode(mode); data = await api.get(base, { mode, ...(number ? { number } : {}) }); }
        else throw e;
      }
      paint(data);
      if (reload) {
        window.scrollTo(0, keepY);
        if (hadFocus) box.querySelector('.pc-toggle [aria-pressed="true"]')?.focus({ preventScroll: true });
      }
    } catch (error) {
      mount(toolbar, "");
      mount(box, error.status === 403 ? emptyState({ title: t("cashflow.noAccess"), hint: t("cashflow.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  function tools(data) {
    const items = [];
    if (data.can_edit) items.push(h("button", { type: "button", class: "cb-btn primary", onclick: importFile }, icon("plus", 14), t("cashflow.importBtn")));
    items.push(h("a", { class: "cb-btn", href: `/api/projects/${projectId}/cashflow/import-template`, download: "" }, icon("download", 14), t("cashflow.template")));
    if (data.plan) items.push(h("a", { class: "cb-btn", href: `/api/projects/${projectId}/cashflow/export${number ? `?number=${number}` : ""}`, download: "" }, icon("download", 14), t("cashflow.exportBtn")));
    mount(toolbar, ...items);
  }

  function paint(data) {
    tools(data);
    if (!data.plan) {
      mount(box, emptyState({ title: t("cashflow.emptyTitle"), hint: data.can_edit ? t("cashflow.emptyHint") : t("cashflow.emptyHintView"), iconName: "folder" }));
      return;
    }
    const unit = t(`cashflow.unit.${mode}`);
    const pts = chartPoints(data.series.rows, mode);
    const segment = (key, label) => h("button", { type: "button", class: `cb-btn sm${key === mode ? " primary" : ""}`, "aria-pressed": String(key === mode),
      disabled: key === "period" && !data.can_period, title: key === "period" && !data.can_period ? t("cashflow.periodOff") : null,
      onclick: () => { mode = key; saveMode(key); load(); } }, label);
    const chartCard = h("div", { class: "panel cf-card stack" },
      h("div", { class: "cf-card-head" }, h("h3", { class: "sub-title" }, t("cashflow.chartTitle")),
        h("div", { class: "pc-toggle", role: "group", "aria-label": t("cashflow.modeLabel") },
          segment("week", t("cashflow.modeWeek")), segment("period", t("cashflow.modePeriod")), segment("month", t("cashflow.modeMonth")))),
      h("ul", { class: "cf-key" }, h("li", {}, h("i", { class: "cf-sw rev" }), t("cashflow.keyRev")), h("li", {}, h("i", { class: "cf-sw cost" }), t("cashflow.keyCost")),
        h("li", {}, h("i", { class: "cf-sw cum" }), t("cashflow.keyCum")), data.series.peaks.funding ? h("li", {}, h("i", { class: "cf-sw low" }), t("cashflow.keyLow")) : null),
      flowChart(pts, t("cashflow.chartLabel", { unit })),
      h("p", { class: "hint" }, t("cashflow.note")));
    const table = dataTable({
      caption: t("cashflow.tableCaption", { unit }), stickyFirst: true,
      columns: [
        { key: "label", label: t("cashflow.colPeriod"), render: (r) => rowLabel(mode, r) },
        { key: "revenue", label: t("cashflow.colRev"), align: "right", render: (r) => money(r.revenue) },
        { key: "cost", label: t("cashflow.colCost"), align: "right", render: (r) => money(r.cost) },
        { key: "net", label: t("cashflow.colNet"), align: "right", render: (r) => signed(r.net) },
        { key: "cumulative", label: t("cashflow.colCum"), align: "right", render: (r) => signed(r.cumulative) },
      ],
      rows: data.series.rows, empty: { title: t("cashflow.emptyTitle"), iconName: "folder" },
    });
    const boq = dataTable({
      caption: t("cashflow.boqTitle"), stickyFirst: true, rowClass: (r) => (r.total ? "is-total" : ""),
      columns: [
        { key: "code", label: t("cashflow.colCode"), render: (i) => h("strong", {}, i.total ? t("cashflow.total") : i.code) },
        { key: "name", label: t("cashflow.colName"), render: (i) => (i.total ? "" : i.name) },
        { key: "lines", label: t("cashflow.colLines"), align: "right" },
        { key: "revenue", label: t("cashflow.colBoqRev"), align: "right", render: (i) => money(i.revenue) },
        { key: "cost", label: t("cashflow.colBoqCost"), align: "right", render: (i) => money(i.cost) },
        { key: "gap", label: t("cashflow.colGap"), align: "right", render: (i) => signed(i.revenue - i.cost) },
        { key: "margin", label: t("cashflow.colMargin"), align: "right", render: (i) => (i.revenue > 0 ? `${(((i.revenue - i.cost) / i.revenue) * 100).toFixed(1).replace(".", ",")} %` : "–") },
      ],
      rows: boqRows(data.items), empty: { title: t("cashflow.emptyTitle"), iconName: "folder" },
    });
    const boqLinesPanel = boqLinesBlock(data.boq_lines || []);
    const span = scheduleSpan(data.items);
    const schedule = dataTable({
      caption: t("cashflow.scheduleTitle"), stickyFirst: true,
      columns: [
        { key: "code", label: t("cashflow.colCode"), render: (i) => h("strong", {}, i.code) },
        { key: "name", label: t("cashflow.colName") },
        { key: "start", label: t("cashflow.colStart"), render: (i) => date(i.start) },
        { key: "end", label: t("cashflow.colEnd"), render: (i) => date(i.end) },
        { key: "days", label: t("cashflow.colDays"), align: "right", render: (i) => String(dayCount(i.start, i.end)) },
        { key: "bar", label: t("cashflow.colTimeline"), className: "cf-gt-col", render: (i) => scheduleBar(i, span) },
      ],
      rows: data.items, empty: { title: t("cashflow.emptyTitle"), iconName: "folder" },
    });
    const viewing = data.plan.number;
    const latest = data.versions[0]?.number;
    const versions = dataTable({
      caption: t("cashflow.versionsTitle"),
      columns: [
        { key: "number", label: t("cashflow.colVer"), render: (v) => h("strong", {}, v.number === viewing ? `${v.number} · ${t("cashflow.current")}` : String(v.number)) },
        { key: "created_at", label: t("cashflow.colAt"), render: (v) => datetime(v.created_at) },
        { key: "created_by", label: t("cashflow.colBy") },
        { key: "filename", label: t("cashflow.colFile") },
        { key: "revenue", label: t("cashflow.colRev"), align: "right", render: (v) => money(v.revenue) },
        { key: "cost", label: t("cashflow.colCost"), align: "right", render: (v) => money(v.cost) },
        { key: "act", label: "", className: "sticky-last", render: (v) => h("div", { class: "row" },
          v.number === viewing ? null : h("button", { type: "button", class: "cb-btn sm", onclick: () => { number = v.number === latest ? null : v.number; load(); } }, t("cashflow.viewVer")),
          data.can_edit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => removeVersion(v.number) }, icon("trash", 14), t("cashflow.removeVer")) : null) },
      ],
      rows: data.versions, empty: { title: t("cashflow.emptyTitle"), iconName: "folder" },
    });
    mount(box,
      viewing !== latest ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), t("cashflow.viewingOld", { n: viewing }), " ",
        h("button", { type: "button", class: "cb-btn sm", onclick: () => { number = null; load(); } }, t("cashflow.backLatest"))) : null,
      hero(data, mode), strip(data, mode), reconcileBlock(data.reconcile), chartCard,
      h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("cashflow.tableCaption", { unit })), table),
      h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("cashflow.boqTitle")), h("p", { class: "hint" }, t("cashflow.boqNote")), boq),
      boqLinesPanel,
      h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("cashflow.scheduleTitle")),
        h("p", { class: "hint" }, span ? t("cashflow.scheduleNote", { from: date(span.fromIso), to: date(span.toIso) }) : t("cashflow.boqNote")), schedule),
      h("div", { class: "panel stack" }, h("h3", { class: "sub-title" }, t("cashflow.versionsTitle")), versions));
  }

  async function importFile() {
    const done = await openImport({ title: t("cashflow.importTitle"), url: `${base}/import`, columns: t("cashflow.importColumns"), templateUrl: `/api/projects/${projectId}/cashflow/import-template` });
    if (done?.imported) { number = null; toast(t("cashflow.imported", { n: done.imported }), { type: "ok" }); load(); }
  }

  async function removeVersion(n) {
    if (!(await confirmBox(t("cashflow.removeTitle", { n }), t("cashflow.removeMsg"), { okText: t("cashflow.removeOk"), danger: true }))) return;
    try {
      await api.post(`${base}/${n}/remove`, {});
      toast(t("cashflow.removed", { n }), { type: "ok" });
      if (number === n) number = null;
      load();
    } catch (error) { reportError(error); }
  }

  await load();
  return root;
}
