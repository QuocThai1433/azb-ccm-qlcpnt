// Biểu mẫu đầu hồ sơ kế hoạch ký kết (spec 014): dùng khi tạo mới và khi sửa thông tin.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { t } from "../texts.js";
import { modal, toast } from "./dialogs.js";
import { dateField, field } from "./forms.js";

/** Mở hộp tạo (plan = null) hoặc sửa. Trả về kết quả API (có `plan`) hoặc null nếu huỷ. */
export async function openPlanDialog(projectId, plan = null) {
  const [packages, stages, processes] = await Promise.all([
    api.get("/qltc/catalogs", { kind: "GOI_THAU", include_inactive: false }),
    api.get("/qltc/catalogs", { kind: "GIAI_DOAN", include_inactive: false }),
    api.get("/approval/processes", { doc_type: "KHKK", include_inactive: false }),
  ]);
  const when = dateField(t("qltc.khkk.fDate"), "plan_date", date(plan ? plan.date : new Date()));
  const pkg = h("select", { name: "package" }, ...packages.items.map((p) => h("option", { value: p.code, selected: (plan?.package || packages.items[0]?.code) === p.code }, p.name)));
  const stage = h("select", { name: "stage" }, h("option", { value: "" }, t("qltc.khkk.noStage")),
    ...stages.items.map((s) => h("option", { value: s.code, selected: plan?.stage === s.code }, s.name)));
  const process = h("select", { name: "process_id" });
  const note = h("textarea", { name: "note", maxlength: "1000" }, plan?.note || "");

  function paintProcesses() {
    const keep = process.value || (plan?.process ? String(plan.process.id) : "");
    const list = processes.items.filter((p) => p.package === pkg.value);
    process.replaceChildren(h("option", { value: "" }, t("qltc.khkk.autoProcess")),
      ...list.map((p) => h("option", { value: String(p.id) }, p.name)));
    process.value = list.some((p) => String(p.id) === keep) ? keep : "";
  }
  paintProcesses();
  pkg.addEventListener("change", () => { process.value = ""; paintProcesses(); });

  const result = await modal({
    title: plan ? t("qltc.khkk.editTitle") : t("qltc.khkk.createTitle"), okText: plan ? t("common.save") : t("common.add"),
    body: h("div", { class: "stack" },
      h("div", { class: "cb-cols" }, when.element, field(t("qltc.khkk.fPackage"), pkg)),
      h("div", { class: "cb-cols" }, field(t("qltc.khkk.fStage"), stage), field(t("qltc.khkk.fProcess"), process, t("qltc.khkk.processHint"))),
      field(t("qltc.khkk.fNote"), note)),
    onSubmit: () => {
      const d = when.read();
      if (!d.valid || d.empty) { toast(t("qltc.khkk.dateBad"), { type: "error" }); return false; }
      const body = { plan_date: d.iso, package: pkg.value, stage: stage.value, process_id: process.value ? Number(process.value) : null, note: note.value };
      if (plan) return api.patch(`/projects/${projectId}/khkk/${plan.id}`, { ...body, version: plan.version });
      return api.post(`/projects/${projectId}/khkk`, body);
    },
  });
  return result || null;
}
