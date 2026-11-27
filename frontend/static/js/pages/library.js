// Thư viện mẫu dùng chung (spec 012): cây thư mục B0–B7 bên trái, file của thư mục đang chọn bên phải.
// Ai có tài khoản cũng xem và tải về; chỉ QT, Phòng dự thầu, phòng CCM thấy nút tạo/đổi tên/xoá/tải lên (máy chủ vẫn kiểm quyền thật).
import { api } from "../api.js";
import { h, icon, mount } from "../dom.js";
import { datetime } from "../fmt.js";
import { state } from "../state.js";
import { t } from "../texts.js";
import { ask, confirmBox, modal, showFieldErrors, toast } from "../ui/dialogs.js";
import { createFilePicker } from "../ui/filepicker.js";
import { pageHead, reportError } from "../ui/page.js";
import { errorState, loadingState } from "../ui/states.js";
import { dataTable } from "../ui/table.js";
import { fileLink } from "../ui/filelink.js";

const ACCEPT = [".pdf", ".xlsx", ".xlsm", ".xls", ".docx", ".doc", ".dwg", ".png", ".jpg", ".jpeg"];   // R10 + xlsm của thư viện mẫu
const MAX_BYTES = 50 * 1024 * 1024;
const MAX_PER_UPLOAD = 20;
const MAX_DEPTH = 4;

function fileSize(bytes) {
  if (bytes >= 1048576) return `${(bytes / 1048576).toFixed(1).replace(".", ",")} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export async function render() {
  const canEdit = state.canEditLibrary;
  let folders = [];        // danh sách phẳng từ /library/tree
  let selectedId = null;
  let sort = "name";

  const side = h("aside", { class: "panel lib-side" });
  const main = h("div", { class: "panel panel-pad lib-main" });
  const root = h("section", { class: "stack" }, pageHead(t("library.title"), t("library.titleEm"), t("library.lead")), h("div", { class: "lib" }, side, main));

  const byId = () => new Map(folders.map((f) => [f.id, f]));
  const childrenOf = () => {
    const kids = new Map();
    for (const f of folders) {
      const key = f.parent_id ?? 0;
      if (!kids.has(key)) kids.set(key, []);
      kids.get(key).push(f);
    }
    return kids;
  };
  const depthOf = (folder, map) => {
    let depth = 1;
    for (let cur = folder; cur.parent_id != null; cur = map.get(cur.parent_id)) depth += 1;
    return depth;
  };
  const pathOf = (folder, map) => {
    const names = [];
    for (let cur = folder; cur; cur = cur.parent_id == null ? null : map.get(cur.parent_id)) names.unshift(cur.name);
    return names;
  };

  // ---------- cây thư mục ----------
  function paintSide() {
    const kids = childrenOf();
    const ordered = [];   // thứ tự duyệt cây, dùng cho ô chọn ở khổ điện thoại
    const branch = (parentKey, depth) => h("ul", { class: "lib-tree" }, (kids.get(parentKey) || []).map((f) => {
      ordered.push({ f, depth });
      return h("li", { class: `lib-d${depth}` }, nodeButton(f), kids.has(f.id) ? branch(f.id, depth + 1) : null);
    }));
    const tree = branch(0, 1);
    const select = h("select", { name: "lib-folder" }, ordered.map(({ f, depth }) => h("option", { value: f.id }, `${"  ".repeat(depth - 1)}${f.name}`)));
    select.value = String(selectedId);
    select.addEventListener("change", () => choose(Number(select.value)));
    mount(side,
      h("div", { class: "lib-tree-wrap" }, h("h2", { class: "lib-side-title" }, t("library.treeLabel")), tree),
      h("label", { class: "cb-field lib-pick" }, h("span", {}, t("library.pick")), select));
  }

  function nodeButton(f) {
    return h("button", { type: "button", class: "lib-node", "aria-current": f.id === selectedId ? "true" : null, onclick: () => choose(f.id) },
      icon("folder", 16), h("span", { class: "lib-name" }, f.name),
      h("span", { class: "lib-count", "aria-label": t("library.folderCount", { n: f.total_files }) }, f.total_files));
  }

  async function loadTree() {
    folders = (await api.get("/library/tree")).items;
    if (!folders.some((f) => f.id === selectedId)) selectedId = folders.find((f) => f.parent_id == null)?.id ?? null;
    paintSide();
  }

  function choose(id) {
    selectedId = id;
    paintSide();
    loadFiles();
  }

  // ---------- thao tác thư mục ----------
  function nameDialog({ title, okText, initial, send }) {
    const input = h("input", { type: "text", name: "name", maxlength: 100, autocomplete: "off", value: initial });
    return modal({
      title, okText,
      body: h("label", { class: "cb-field" }, h("span", {}, t("library.folderNameLabel")), input),
      onSubmit: async (dialog) => {
        const value = input.value.trim();
        if (!value) { showFieldErrors(dialog, { name: t("common.required") }); return false; }
        return send(value);   // lỗi từ máy chủ (trùng tên, ký tự cấm...) hiện ngay dưới ô tên, hộp không đóng
      },
    });
  }

  async function newFolder(f) {
    const done = await nameDialog({
      title: t("library.newFolderTitle", { name: f.name }), okText: t("library.create"), initial: "",
      send: (name) => api.post("/library/folders", { parent_id: f.id, name }),
    });
    if (!done?.folder) return;
    toast(t("library.created", { name: done.folder.name }), { type: "ok" });
    selectedId = done.folder.id;
    await loadTree();
    loadFiles();
  }

  async function renameFolder(f) {
    const done = await nameDialog({
      title: t("library.renameTitle", { name: f.name }), okText: t("common.save"), initial: f.name,
      send: (name) => api.patch(`/library/folders/${f.id}`, { name, version: f.version }),
    });
    if (!done?.folder) return;
    toast(t("library.renamed"), { type: "ok" });
    await loadTree();
    loadFiles();
  }

  async function deleteFolder(f) {
    try {
      const info = await api.get(`/library/folders/${f.id}/impact`);
      const key = info.folders ? "library.deleteMsg" : (info.files ? "library.deleteMsgFilesOnly" : "library.deleteMsgEmpty");
      const sure = await confirmBox(t("library.deleteTitle", { name: f.name }), t(key, { folders: info.folders, files: info.files }),
        { okText: t("library.deleteOk"), danger: true });
      if (!sure) return;
      await api.post(`/library/folders/${f.id}/delete`);
      toast(t("library.deleted"), { type: "ok" });
      selectedId = f.parent_id;
      await loadTree();
      loadFiles();
    } catch (error) {
      reportError(error);
    }
  }

  // ---------- thao tác file ----------
  async function editNote(file) {
    const value = await ask({ title: t("library.noteTitle", { name: file.name }), label: t("library.noteLabel"), input: file.note || "", multiline: true, required: false,
      validate: (v) => (v.length > 500 ? t("library.noteLabel") : "") });
    if (value === null) return;
    try {
      await api.patch(`/library/files/${file.id}`, { note: value, version: file.version });
      toast(t("library.noteSaved"), { type: "ok" });
      loadFiles();
    } catch (error) {
      reportError(error);
    }
  }

  async function deleteFile(file) {
    if (!(await confirmBox(t("library.deleteFileTitle", { name: file.name }), t("library.deleteFileMsg"), { okText: t("library.deleteFileOk"), danger: true }))) return;
    try {
      await api.post(`/library/files/${file.id}/delete`);
      toast(t("library.fileDeleted"), { type: "ok" });
      await loadTree();
      loadFiles();
    } catch (error) {
      reportError(error);
    }
  }

  /** Gửi `entries` ([{file, note}]) lên thư mục; file trùng mã băm thì hỏi lại rồi gửi tiếp với xác nhận. Trả về số file đã lưu. */
  async function sendFiles(folderId, entries, confirmDuplicates = false) {
    const form = new FormData();
    for (const { file, note } of entries) { form.append("files", file); form.append("notes", note); }
    form.append("confirm_duplicates", confirmDuplicates ? "true" : "false");
    const { results } = await api.upload(`/library/folders/${folderId}/files`, form);
    let saved = 0;
    const duplicates = [];
    results.forEach((r, i) => {
      if (r.status === "ok") saved += 1;
      else if (r.status === "duplicate") duplicates.push({ entry: entries[i], info: r });
      else toast(t("library.uploadFailed", { name: r.name, message: `${r.message || ""} ${r.how_to_fix || ""}`.trim() }), { type: "error", ms: 9000 });
    });
    for (const { entry, info } of duplicates) {
      if (await confirmBox(t("library.dupTitle", { name: info.name }), t("library.dupMsg", { folder: info.folder }), { okText: t("library.dupOk") })) {
        saved += await sendFiles(folderId, [entry], true);
      }
    }
    return saved;
  }

  // ---------- phần phải: tiêu đề, tải lên, bảng file ----------
  function uploadBox(folder) {
    const pendingBox = h("div", { class: "lib-pending" });
    const picker = createFilePicker({
      accept: ACCEPT, multiple: true, maxBytes: MAX_BYTES, hint: t("library.uploadHint"),
      onChange: (list) => {
        if (list.length > MAX_PER_UPLOAD) { toast(t("library.tooMany"), { type: "error" }); picker.clear(); mount(pendingBox); return; }
        const notes = list.map((file) => h("input", { type: "text", maxlength: 500, placeholder: t("library.noteHolder"), "aria-label": t("library.noteFor", { name: file.name }) }));
        const send = h("button", { type: "button", class: "cb-btn primary" }, t("library.upload", { n: list.length }));
        send.addEventListener("click", async () => {
          send.disabled = true;
          try {
            const saved = await sendFiles(folder.id, list.map((file, i) => ({ file, note: notes[i].value.trim() })));
            if (saved) toast(t("library.uploaded", { n: saved }), { type: "ok" });
            picker.clear();
            mount(pendingBox);
            await loadTree();
            loadFiles();
          } catch (error) {
            reportError(error);
            send.disabled = false;
          }
        });
        mount(pendingBox,
          h("ul", { class: "lib-pending-list" }, list.map((file, i) => h("li", {}, h("span", { class: "lib-pending-name" }, file.name, h("span", { class: "muted small" }, ` · ${fileSize(file.size)}`)), notes[i]))),
          h("div", { class: "row" }, send, h("button", { type: "button", class: "cb-btn ghost", onclick: () => { picker.clear(); mount(pendingBox); } }, t("library.uploadClear"))));
      },
    });
    return h("div", { class: "lib-upload" }, h("p", { class: "lib-warn" }, icon("alert", 16), h("span", {}, t("library.warn"))), picker.element, pendingBox);
  }

  function filesTable(folder, items) {
    const sortSelect = h("select", { name: "lib-sort" },
      h("option", { value: "name" }, t("library.sortName")), h("option", { value: "uploaded" }, t("library.sortNew")));
    sortSelect.value = sort;
    sortSelect.addEventListener("change", () => { sort = sortSelect.value; loadFiles(); });
    return h("div", { class: "stack" },
      items.length > 1 ? h("div", { class: "toolbar" }, h("label", { class: "cb-field" }, h("span", {}, t("library.sort")), sortSelect)) : null,
      dataTable({
        caption: folder.name,
        columns: [
          { key: "name", label: t("library.colName"), render: (r) => fileLink(r.name, `/api/library/files/${r.id}/download`, "lib-file-name") },
          { key: "ext", label: t("library.colType"), render: (r) => r.ext.toUpperCase() },
          { key: "size", label: t("library.colSize"), align: "right", render: (r) => fileSize(r.size) },
          { key: "note", label: t("library.colNote"), render: (r) => r.note || "–" },
          { key: "uploaded_by", label: t("library.colBy"), render: (r) => r.uploaded_by || "–" },
          { key: "uploaded_at", label: t("library.colAt"), render: (r) => datetime(r.uploaded_at) },
          { key: "actions", label: "", render: (r) => h("div", { class: "row lib-row-actions" },
            h("a", { class: "cb-btn sm", href: `/api/library/files/${r.id}/download`, download: r.name }, icon("download", 14), t("library.download")),
            canEdit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => editNote(r) }, t("library.editNote")) : null,
            canEdit ? h("button", { type: "button", class: "cb-btn sm", onclick: () => deleteFile(r) }, t("library.deleteFile")) : null) },
        ],
        rows: items,
        empty: { title: t("library.emptyTitle"), hint: canEdit ? t("library.emptyHintEdit") : t("library.emptyHintView"), iconName: "folder" },
      }));
  }

  function paintMain(data) {
    const map = byId();
    const folder = map.get(selectedId);
    const names = pathOf(folder, map);
    const depth = depthOf(folder, map);
    const actions = canEdit ? h("div", { class: "row lib-actions" },
      depth < MAX_DEPTH ? h("button", { type: "button", class: "cb-btn sm primary", onclick: () => newFolder(folder) }, icon("plus", 14), t("library.newFolder")) : null,
      !folder.is_root ? h("button", { type: "button", class: "cb-btn sm", onclick: () => renameFolder(folder) }, t("library.renameFolder")) : null,
      !folder.is_root ? h("button", { type: "button", class: "cb-btn sm", onclick: () => deleteFolder(folder) }, t("library.deleteFolder")) : null) : null;
    mount(main,
      h("div", { class: "lib-head" },
        h("div", {},
          names.length > 1 ? h("p", { class: "lib-crumb muted small" }, names.slice(0, -1).join(" › ")) : null,
          h("h2", { class: "lib-title" }, folder.name),
          folder.is_root && canEdit ? h("p", { class: "muted small" }, t("library.rootNote")) : null),
        actions),
      canEdit ? uploadBox(folder) : null,
      filesTable(folder, data.items));
  }

  async function loadFiles() {
    if (selectedId == null) return;
    mount(main, loadingState());
    try {
      paintMain(await api.get(`/library/folders/${selectedId}/files`, { sort }));
    } catch (error) {
      mount(main, errorState(error, loadFiles));
    }
  }

  mount(main, loadingState());
  try {
    await loadTree();
    await loadFiles();
  } catch (error) {
    mount(main, errorState(error, () => window.location.reload()));
  }
  return root;
}
