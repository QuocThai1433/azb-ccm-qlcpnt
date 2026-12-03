// B4: so sánh kế hoạch với thực tế (spec 007): bảng điều khiển, báo cáo kỳ, dòng cấu thành, cờ VO.
import { api } from "../api.js";
import { scopeEntry } from "../ui/scope-toggle.js";
import { h, icon, mount } from "../dom.js";
import { date, datetime, money } from "../fmt.js";
import { link } from "../router.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { barChart, lineChart } from "../ui/charts.js";
import { ask, modal, toast } from "../ui/dialogs.js";
import { healthBlock } from "../ui/home-hero.js";
import { moneyStrip } from "../ui/money-strip.js";
import { pageHead, panel, reportError } from "../ui/page.js";
import { rulerBlock } from "../ui/progress-ruler.js";
import { emptyState, errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";

const KIND = { ON: "ok", CHU_Y: "warn", VUOT: "bad" };

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("b4.title"), t("b4.titleEm"), t("b4.lead")));
  if (await scopeEntry("b4", root)) return root;   // chế độ "Tất cả dự án" (spec 021)
  if (state.projectId == null) {
    root.append(emptyState({ title: t("b4.pickProject"), iconName: "folder" }));
    return root;
  }
  const base = `/projects/${state.projectId}`;
  const box = h("div");
  root.append(box);
  let chosen = "";                 // "" = báo cáo mới nhất (đã chốt hoặc tạm tính)

  async function load() {
    mount(box, loadingState());
    try {
      const dash = await api.get(`${base}/dashboard`);
      const list = await api.get(`${base}/reports`);
      const last = list.items.length ? list.items[list.items.length - 1].period : null;
      const rep = chosen ? await api.get(`${base}/reports/${chosen}`) : (last ? await api.get(`${base}/reports/${last}`) : await api.get(`${base}/reports/current`));
      mount(box, view(dash, list.items, rep));
    } catch (error) {
      mount(box, error.status === 403 ? emptyState({ title: t("b4.noAccess"), hint: t("b4.noAccessHint"), iconName: "lock" }) : errorState(error, load));
    }
  }

  async function drill(rep, row, kind) {
    try {
      const d = await api.get(`${base}/report-lines?node_id=${row.project_code_id}&kind=${kind}${rep.provisional ? "" : `&k=${rep.period}`}`);
      const columns = kind === "ac"
        ? [{ key: "date", label: t("b3.colDate"), render: (x) => date(x.date) }, { key: "code", label: t("b3.colCode") }, { key: "doc_no", label: t("b3.colDocNo"), render: (x) => x.doc_no || "" },
          { key: "amount", label: t("b3.colAmount"), align: "right", render: (x) => money(x.amount) }]
        : [{ key: "week", label: t("b4.week"), render: (x) => date(x.week) }, { key: "code", label: t("b3.colCode") }, { key: "amount", label: t("b3.colAmount"), align: "right", render: (x) => money(x.amount) }];
      await modal({ title: t(kind === "ac" ? "b4.drillAc" : "b4.drillPv", { code: row.code }), okText: t("common.close"), hideCancel: true,
        body: h("div", { class: "stack" }, h("p", {}, h("strong", {}, `${t("b4.total")}: ${money(d.total)}`)),
          dataTable({ caption: t("b4.drillAc"), rows: d.items, empty: { title: t("b4.noItems"), iconName: "inbox" }, columns })) });
    } catch (error) { reportError(error); }
  }

  async function voFlag(row) {
    const note = await ask({ title: t(row.vo_flag ? "b4.voOff" : "b4.voOn", { code: row.code }), label: t("b4.voNote"), required: false, okText: t("common.save") });
    if (note === null || note === undefined) return;
    try { await api.put(`${base}/vo-flags/${row.project_code_id}`, { active: !row.vo_flag, note: note || null }); toast(t("b4.voSaved"), { type: "ok" }); await load(); } catch (error) { reportError(error); }
  }

  function view(dash, reports, rep) {
    const s = dash.summary;
    // Đầu trang (03/12/2026, thay bảy ô cùng cỡ): hero "chi nhanh hơn kế hoạch chưa?" với thước (hai mốc kế hoạch, thực tế), khối mức ổn/chú ý/vượt,
    // rồi MỘT dải bốn khoản tiền. Số tiền chữ gọn ("284 tỷ"), rê chuột ra số đầy đủ. Tỷ lệ tính trên ngân sách như cột "Thực tế/Kế hoạch" của B4.
    const pctOf = (v) => (s.bac > 0 ? Math.round((v * 1000) / s.bac) / 10 : null);
    const ruleRow = { time: { state: "NO_DATES", pct: null }, cost: s.bac > 0 ? { pv_pct: pctOf(s.pv), ac_pct: pctOf(s.ac) } : null, cost_note: "NO_REPORT" };
    const ruleBlock = rulerBlock(ruleRow, { marks: ["plan", "cost"], captions: true, fallback: t("b4.noBudget") });
    const levelNames = { ON: t("b4.statOn"), CHU_Y: t("b4.statWarn"), VUOT: t("b4.statBad") };
    const health = healthBlock({ ...s.counts, NONE: 0 }, levelNames, { title: null, note: t("b4.healthNote") });
    const picker = h("select", { "aria-label": t("b4.pickReport"), onchange: (e) => { chosen = e.target.value; load(); } },
      h("option", { value: "" }, t("b4.latest")), ...reports.map((r) => h("option", { value: String(r.period), selected: String(r.period) === chosen }, `${t("b3.period")} ${r.period}`)));
    const columns = [
      { key: "code", label: t("b3.colCode"), render: (r) => h("span", { class: r.level === 1 ? "cell-title" : "" }, `${"· ".repeat(r.level - 1)}${r.code}`) },
      { key: "name", label: t("b4.colName") },
      { key: "bac", label: t("b4.bac"), align: "right", render: (r) => money(r.bac) },
      { key: "pv", label: t("b4.pv"), align: "right", render: (r) => h("button", { type: "button", class: "cb-btn sm", onclick: () => drill(rep, r, "pv") }, money(r.pv_cum)) },
      { key: "ac", label: t("b4.ac"), align: "right", render: (r) => h("button", { type: "button", class: "cb-btn sm", onclick: () => drill(rep, r, "ac") }, money(r.ac_cum)) },
      { key: "unc", label: t("b4.unchecked"), align: "right", render: (r) => money(r.ac_unchecked_cum) },
      { key: "cv", label: t("b4.cv"), align: "right", render: (r) => `${money(r.cv)}${r.cv_pct != null ? ` (${r.cv_pct}%)` : ""}` },
      { key: "fc", label: t("b4.fc"), align: "right", render: (r) => money(r.fc) },
      { key: "ov", label: t("b4.ov"), align: "right", render: (r) => (r.ov_pct != null ? `${r.ov_pct}%` : "") },
      { key: "level", label: t("b4.level"), render: (r) => h("span", {}, badge(KIND[r.level_name], r.level_text), r.over_plan ? h("div", { class: "small" }, t("b4.overPlan")) : null,
        r.vo_flag ? h("div", { class: "small" }, t("b4.voFlagged")) : null,
        r.proposal === "5" ? h("div", { class: "small" }, h("a", { href: link("/du-an/b5") }, t("b4.propose5"))) : r.proposal === "6" ? h("div", { class: "small" }, t("b4.propose6")) : null) },
      { key: "vo", label: "", render: (r) => (r.level === 1 ? h("button", { type: "button", class: "cb-btn sm", onclick: () => voFlag(r) }, t("b4.vo")) : "") },
    ];
    return h("div", { class: "stack" },
      h("div", { class: "row between" }, h("div", { class: "row" }, picker, rep.provisional ? badge("warn", t("b4.provisional")) : badge("ok", rep.label)),
        h("a", { class: "cb-btn sm", href: `/api${base}/reports/${rep.provisional ? "current" : rep.period}/export` }, t("b3.export"))),
      rep.provisional
        ? h("p", { class: "warn-box", role: "status" }, icon("alert", 16), t("b4.provisionalHint"))
        : h("p", { class: "muted small" }, t("b4.basis", { rev: rep.rev, plan: rep.plan_version, at: datetime(rep.generated_at), t5: rep.thresholds.t5_bp / 100, t6: rep.thresholds.t6_bp / 100 })),
      h("div", { class: "hm" },
        h("section", { class: "hm-hero", "aria-labelledby": "b4-hero-title" }, h("h2", { class: "hm-q", id: "b4-hero-title" }, t("b4.heroTitle")),
          ruleBlock || emptyState({ title: t("b4.noBudget"), iconName: "info" })),
        h("section", { class: "hm-attn", "aria-labelledby": "b4-health-title" }, h("h2", { id: "b4-health-title" }, t("b4.healthTitle")),
          health || h("p", { class: "muted" }, t("b4.noRows")))),
      moneyStrip([
        { label: t("b4.bac"), value: s.bac }, { label: t("b4.pv"), value: s.pv }, { label: t("b4.ac"), value: s.ac }, { label: t("b4.fc"), value: s.fc, emph: true },
      ], { label: t("b4.stripLabel") }),
      h("div", { class: "cb-cols" },
        panel(h("h3", {}, t("b4.chartLine")), lineChart(dash.series, t("b4.chartLine")), dash.series.length < 2 ? h("p", { class: "muted small chart-note" }, t("b4.lineHint")) : null, h("div", { class: "legend" }, h("span", { class: "lg lg-pv" }, t("b4.legendPv")), h("span", { class: "lg lg-ac" }, t("b4.legendAc")))),
        panel(h("h3", {}, t("b4.chartBar")), barChart(dash.bars, t("b4.chartBar")), h("div", { class: "legend" }, h("span", { class: "lg lg-ok" }, t("b4.statOn")), h("span", { class: "lg lg-warn" }, t("b4.statWarn")), h("span", { class: "lg lg-bad" }, t("b4.statBad"))), h("p", { class: "muted small chart-note" }, t("b4.barHint")))),
      panel(dataTable({ caption: t("b4.title"), stickyFirst: true, rows: rep.rows, empty: { title: t("b4.noRows"), hint: rep.message || "", iconName: "inbox" }, columns })),
      dash.ncrs.length ? panel(h("h3", {}, t("b4.openNcr")), ...dash.ncrs.map((n) => h("div", { class: "row between" }, h("a", { href: "/du-an/ncr" }, `${n.number} · ${n.code}`),
        n.overdue_days ? badge("bad", t("b4.overdue", { n: n.overdue_days })) : badge("info", n.status_name)))) : null,
      h("p", { class: "muted small" }, rep.assumption));
  }

  await load();
  return root;
}
