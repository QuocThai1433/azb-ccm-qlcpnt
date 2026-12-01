// Biểu mẫu đầu hồ sơ kế hoạch doanh thu chi phí (spec 015): dùng khi tạo mới và khi sửa thông tin.
import { api } from "../api.js";
import { h } from "../dom.js";
import { date } from "../fmt.js";
import { t } from "../texts.js";
import { modal, toast } from "./dialogs.js";
import { dateField, field } from "./forms.js";

/** Mở hộp tạo (plan = null) hoặc sửa. Trả về kết quả API (có `plan`) hoặc null nếu huỷ. */
export async function openPlanDialog(projectId, plan = null) {
  const [packages, processes] = await Promise.all([
    api.get("/qltc/catalogs", { kind: "GOI_THAU", include_inactive: false }),
    api.get("/approval/processes", { doc_type: "BCTC", include_inactive: false }),
  ]);
  const when = dateField(t("qltc.bc.fDate"), "plan_date", date(plan ? plan.date : new Date()));
  const pkg = h("select", { name: "package" }, ...packages.items.map((p) => h("option", { value: p.code, selected: (plan?.package || packages.items[0]?.code) === p.code }, p.name)));
  const item = h("input", { type: "text", name: "item", autocomplete: "off", maxlength: "200", value: plan?.item || "" });
  const process = h("select", { name: "process_id" });
  const note = h("textarea", { name: "note", maxlength: "1000" }, plan?.note || "");

  function paintProcesses() {
    const keep = process.value || (plan?.process ? String(plan.process.id) : "");
    const list = processes.items.filter((p) => p.package === pkg.value);
    process.replaceChildren(h("option", { value: "" }, t("qltc.bc.autoProcess")),
      ...list.map((p) => h("option", { value: String(p.id) }, p.name)));
    process.value = list.some((p) => String(p.id) === keep) ? keep : "";
  }
  paintProcesses();
  pkg.addEventListener("change", () => { process.value = ""; paintProcesses(); });

  const result = await modal({
    title: plan ? t("qltc.bc.editTitle") : t("qltc.bc.createTitle"), okText: plan ? t("common.save") : t("common.add"),
    body: h("div", { class: "stack" },
      h("div", { class: "cb-cols" }, when.element, field(t("qltc.bc.fPackage"), pkg)),
      h("div", { class: "cb-cols" }, field(t("qltc.bc.fItem"), item, t("qltc.bc.itemHint")), field(t("qltc.bc.fProcess"), process, t("qltc.bc.processHint"))),
      field(t("qltc.bc.fNote"), note)),
    onSubmit: () => {
      const d = when.read();
      if (!d.valid || d.empty) { toast(t("qltc.bc.dateBad"), { type: "error" }); return false; }
      if (!item.value.trim()) { toast(t("qltc.bc.itemBad"), { type: "error" }); return false; }
      const body = { plan_date: d.iso, package: pkg.value, item: item.value, process_id: process.value ? Number(process.value) : null, note: note.value };
      if (plan) return api.patch(`/projects/${projectId}/profit-plans/${plan.id}`, { ...body, version: plan.version });
      return api.post(`/projects/${projectId}/profit-plans`, body);
    },
  });
  return result || null;
}
