// Danh mục mã chi phí chuẩn của công ty (QT và TP/NV của P.CCM). Sửa ở đây không đổi dự án đã tạo.
import { h } from "../dom.js";
import { t } from "../texts.js";
import { pageHead } from "../ui/page.js";
import { codeTreeView } from "./code-tree-view.js";

export async function render() {
  const root = h("section", { class: "stack" },
    pageHead(t("catalog.title"), t("catalog.titleEm"), t("catalog.lead")),
    h("p", { class: "hint cell-sub" }, t("catalog.note")));
  root.append(await codeTreeView({
    mode: "catalog", base: "/cost-code-catalog", canEdit: true,
    importColumns: "Mã, Tên, Mã cha, Đơn vị tính, Phòng", templateKind: "catalog_tree",
  }));
  return root;
}
