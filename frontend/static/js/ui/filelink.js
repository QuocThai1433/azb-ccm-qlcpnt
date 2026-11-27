// Tên tệp bấm được để mở xem (PDF, ảnh mở ở tab mới); loại khác (xlsm, dwg...) bấm sẽ tải về.
// Máy chủ quyết định mở hay tải (`?view=1`, xem backend/services/files.py `serve`), giao diện chỉ gắn liên kết.
import { h } from "../dom.js";
import { t } from "../texts.js";

const VIEWABLE = ["pdf", "png", "jpg", "jpeg"];

export function canView(name) {
  return VIEWABLE.includes(String(name).split(".").pop().toLowerCase());
}

/** Liên kết tên tệp. `downloadUrl` là địa chỉ tải về có sẵn của tệp (chưa kèm `?view=1`). */
export function fileLink(name, downloadUrl, extraClass = "") {
  const view = canView(name);
  return h("a", {
    class: `file-link cell-title ${extraClass}`.trim(), href: `${downloadUrl}?view=1`,
    title: view ? t("files.openTitle") : t("files.downloadTitle"),
    ...(view ? { target: "_blank", rel: "noopener noreferrer" } : {}),
  }, name);
}
