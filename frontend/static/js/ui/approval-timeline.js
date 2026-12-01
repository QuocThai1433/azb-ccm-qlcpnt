// Đường duyệt và lịch sử xử lý của một lần duyệt (spec 013). Dùng ở trang Hồ sơ cần xử lý và trong từng hồ sơ (014 trở đi).
// `inst` là kết quả của GET /api/approval/instances/{id}.
import { h } from "../dom.js";
import { datetime } from "../fmt.js";
import { t } from "../texts.js";

export function approvalTimeline(inst) {
  const roleLabel = (s) => (s.user_name ? t("qltc.approvals.assigned", { name: s.user_name }) : t("qltc.approvals.anyOf", { role: s.role_name }));
  const stepState = (s) => (inst.status === "DA_DUYET" || s.seq < inst.current_seq ? "done" : s.seq === inst.current_seq && inst.status === "DANG_DUYET" ? "now" : "wait");
  const stateText = { done: t("qltc.approvals.done"), now: t("qltc.approvals.now"), wait: t("qltc.approvals.waiting") };

  const timeline = h("ol", { class: "timeline" }, ...inst.steps.map((s) => h("li", { class: `tl-${stepState(s)}`, "aria-current": stepState(s) === "now" ? "step" : null },
    h("span", { class: "tl-dot", "aria-hidden": "true" }),
    h("span", { class: "tl-body" },
      h("strong", {}, `${s.seq}. ${s.level}`),
      h("span", { class: "tl-sub" }, `${s.department} · ${roleLabel(s)} · ${s.days} ngày`),
      h("span", { class: "tl-state" }, stateText[stepState(s)])))));

  const names = t("qltc.approvals.decisionNames");
  const history = inst.actions.length
    ? h("ul", { class: "acct-list" }, ...inst.actions.map((a) => h("li", {},
      h("span", { class: "acct-main" }, h("strong", {}, names[a.decision] || a.decision), ` · ${a.user_name || ""} · ${datetime(a.at)}`,
        a.comment ? h("span", { class: "tl-sub" }, a.comment) : null))))
    : null;
  return { timeline, history };
}
