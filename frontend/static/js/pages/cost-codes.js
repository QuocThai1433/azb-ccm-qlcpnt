// Cây mã chi phí của dự án đang chọn.
import { api } from "../api.js";
import { h } from "../dom.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { pageHead } from "../ui/page.js";
import { emptyState } from "../ui/states.js";
import { codeTreeView } from "./code-tree-view.js";

export async function render() {
  const root = h("section", { class: "stack" }, pageHead(t("codes.title"), t("codes.titleEm"), t("codes.lead")));
  if (state.projectId == null) {
    root.append(emptyState({ title: t("codes.pickProject"), hint: t("codes.pickProjectHint"), iconName: "folder" }));
    return root;
  }
  // Quyền sửa lấy từ máy chủ (không đoán ở giao diện); máy chủ vẫn kiểm lại mọi thao tác ghi.
  const { project } = await api.get(`/projects/${state.projectId}`);
  root.append(await codeTreeView({
    mode: "project", base: `/projects/${project.id}/cost-codes`, canEdit: project.permissions.edit_codes,
    importColumns: "Mã, Tên, Mã cha, Đơn vị tính, Phòng", templateKind: "project_tree",
  }));
  return root;
}
