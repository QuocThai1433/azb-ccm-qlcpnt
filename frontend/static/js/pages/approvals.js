// Hồ sơ cần xử lý (spec 013, sổ tay mục 13): các hồ sơ đang chờ chính bạn duyệt, mở ra xem đường duyệt rồi Duyệt hoặc Trả về.
import { api } from "../api.js";
import { h, mount } from "../dom.js";
import { datetime } from "../fmt.js";
import { t } from "../texts.js";
import { badge } from "../ui/badge.js";
import { modal, toast } from "../ui/dialogs.js";
import { field } from "../ui/forms.js";
import { pageHead, reportError } from "../ui/page.js";
import { dataTable } from "../ui/table.js";
import { errorState, loadingState } from "../ui/states.js";

/** Nhãn hạn xử lý: quá hạn (đỏ), hết hạn hôm nay, còn n ngày. */
function dueBadge(item) {
  if (!item.due_at) return "";
  if (item.overdue) return badge("bad", t("qltc.approvals.overdue"));
  const days = Math.ceil((new Date(item.due_at).getTime() - Date.now()) / 86400000);
  return days <= 0 ? badge("warn", t("qltc.approvals.dueToday")) : badge("info", t("qltc.approvals.dueIn", { n: days }));
}

export async function render() {
  const box = h("div");
  const root = h("section", { class: "stack" }, pageHead(t("qltc.approvals.title"), t("qltc.approvals.titleEm"), t("qltc.approvals.lead")), box);

  async function load() {
    mount(box, loadingState());
    try {
      const { items } = await api.get("/approval/pending");
      mount(box, dataTable({
        caption: t("nav.approvals"),
        stickyFirst: true,
        columns: [
          { key: "doc_label", label: t("qltc.approvals.colDoc"), sortable: true, render: (i) => h("span", { class: "cell-title" }, i.doc_label || `#${i.doc_id}`) },
          { key: "doc_type_name", label: t("qltc.approvals.colType"), sortable: true },
          { key: "project_code", label: t("qltc.approvals.colProject"), render: (i) => i.project_code || t("qltc.approvals.noProject") },
          { key: "step", label: t("qltc.approvals.colStep"), render: (i) => `${i.step}. ${i.step_level} (${i.step_department})` },
          { key: "submitted_by", label: t("qltc.approvals.colFrom") },
          { key: "since", label: t("qltc.approvals.colSince"), sortable: true, render: (i) => datetime(i.since) },
          { key: "due", label: t("qltc.approvals.colDue"), render: dueBadge },
          { key: "act", label: "", className: "sticky-last", render: (i) => h("button", { type: "button", class: "cb-btn sm primary", onclick: () => open(i.id) }, t("qltc.approvals.open")) },
        ],
        rows: items,
        empty: { title: t("qltc.approvals.empty"), hint: t("qltc.approvals.emptyHint"), iconName: "inbox" },
      }));
    } catch (error) {
      mount(box, errorState(error, load));
    }
  }

  async function open(id) {
    let inst;
    try { inst = (await api.get(`/approval/instances/${id}`)).instance; } catch (error) { reportError(error); load(); return; }
    const current = inst.steps.find((s) => s.seq === inst.current_seq);
    const roleLabel = (s) => (s.user_name ? t("qltc.approvals.assigned", { name: s.user_name }) : t("qltc.approvals.anyOf", { role: s.role_name }));
    const stepState = (s) => (inst.status === "DA_DUYET" || s.seq < inst.current_seq ? "done" : s.seq === inst.current_seq && inst.status === "DANG_DUYET" ? "now" : "wait");

    const timeline = h("ol", { class: "timeline" }, ...inst.steps.map((s) => h("li", { class: `tl-${stepState(s)}`, "aria-current": stepState(s) === "now" ? "step" : null },
      h("span", { class: "tl-dot", "aria-hidden": "true" }),
      h("span", { class: "tl-body" },
        h("strong", {}, `${s.seq}. ${s.level}`),
        h("span", { class: "tl-sub" }, `${s.department} · ${roleLabel(s)} · ${s.days} ngày`),
        h("span", { class: "tl-state" }, { done: t("qltc.approvals.done"), now: t("qltc.approvals.now"), wait: t("qltc.approvals.waiting") }[stepState(s)])))));
    const history = inst.actions.length
      ? h("ul", { class: "acct-list" }, ...inst.actions.map((a) => h("li", {},
        h("span", { class: "acct-main" }, h("strong", {}, t("qltc.approvals.decisionNames")[a.decision] || a.decision), ` · ${a.user_name || ""} · ${datetime(a.at)}`,
          a.comment ? h("span", { class: "tl-sub" }, a.comment) : null))))
      : null;

    const rApprove = h("input", { type: "radio", name: "decision", value: "DUYET", checked: true });
    const retLabel = current && current.return_to_seq ? t("qltc.approvals.returnToStep", { n: current.return_to_seq }) : t("qltc.approvals.returnToAuthor");
    const rReturn = h("input", { type: "radio", name: "decision", value: "TRA_VE", disabled: !current?.can_return });
    const comment = h("textarea", { name: "comment", maxlength: "2000" });
    const canAct = inst.can_act;

    const done = await modal({
      title: t("qltc.approvals.detailTitle", { doc: inst.doc_label || `#${inst.doc_id}` }), wide: true,
      okText: t("qltc.approvals.send"), hideOk: !canAct, cancelText: canAct ? t("common.cancel") : t("common.close"),
      body: h("div", { class: "stack" },
        h("p", { class: "hint" }, [inst.doc_type_name, " · ", t("qltc.approvals.cycle", { n: inst.cycle }), " · ", t("qltc.approvals.submittedBy", { name: inst.submitted_by })].join("")),
        h("h3", { class: "sub-title" }, t("qltc.approvals.timeline")), timeline,
        history ? [h("h3", { class: "sub-title" }, t("qltc.approvals.history")), history] : null,
        canAct
          ? h("div", { class: "stack" },
            h("fieldset", { class: "cb-field cb-fieldset" }, h("legend", { class: "label" }, t("qltc.approvals.decision")),
              h("label", { class: "cb-check" }, rApprove, t("qltc.approvals.approve")),
              h("label", { class: "cb-check" }, rReturn, retLabel)),
            field(t("qltc.approvals.comment"), comment, t("qltc.approvals.commentHint")))
          : h("p", { class: "hint" }, t("qltc.approvals.closedView"))),
      onSubmit: () => api.post(`/approval/instances/${id}/decide`, { decision: rReturn.checked ? "TRA_VE" : "DUYET", comment: comment.value }),
    });
    if (done) {
      toast(rReturn.checked ? t("qltc.approvals.returned") : t("qltc.approvals.approved"), { type: "ok" });
      load();
    }
  }

  await load();
  return root;
}
