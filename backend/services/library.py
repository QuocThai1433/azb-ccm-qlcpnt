"""Thư viện mẫu dùng chung cả hệ thống (spec 010): cây thư mục theo bước B0–B7 và file mẫu.

- 8 thư mục gốc có `step_code`, được tạo trong migration `0010` (và `ensure_root_folders` phòng khi thiếu); không đổi
  tên, không xoá. Bên trong tạo thêm thư mục con, sâu tối đa 4 cấp kể cả cấp gốc.
- File theo R10 của spec 000 và thêm `xlsm`; máy chủ chỉ lưu và phát lại byte, không bao giờ mở hay chạy macro.
- Xoá chỉ là xoá mềm (R7). Xoá thư mục xoá cả cây con trong một giao dịch; các nút con mang `deleted_with_id` để
  khôi phục thư mục cha thì khôi phục luôn cây con, còn Thùng rác chỉ hiện thư mục gốc của lần xoá.
- Quyền do route kiểm (`library.view`, `library.edit`); hàm ở đây không kiểm quyền.
"""
import hashlib
import re
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock
from ..errors import AppError
from ..models import LibraryFile, LibraryFolder, User
from . import audit, files, trash
from .common import check_version, not_found, rule

MAX_DEPTH = 4                  # kể cả thư mục gốc
MAX_FILES_PER_UPLOAD = 20
EXTRA_EXT = ("xlsm",)          # ngoại lệ R10 chỉ dành cho thư viện mẫu (spec 010 mục 3)
_NAME_BAD = re.compile(r"[\\/\x00-\x1f:*?\"<>|]|\.\.")

# Giữ đồng bộ với migrations/versions/0010_thu_vien_mau.py và docs/nghiep-vu.md.
ROOT_FOLDERS = [
    ("B0", "B0 Hợp đồng & bàn giao"), ("B1", "B1 KH tổng thể"), ("B2", "B2 KH chi tiết"),
    ("B3", "B3 Ghi nhận thực tế"), ("B4", "B4 So sánh, đánh giá"), ("B5", "B5 Kiểm soát thay đổi ngân sách"),
    ("B6", "B6 Điều chỉnh KH chi tiết"), ("B7", "B7 Đóng dự án & quyết toán"),
]


# ---------- tiện ích ----------

def ensure_root_folders(db: Session) -> None:
    """Tạo 8 thư mục gốc nếu thiếu (idempotent). Migration đã tạo sẵn; hàm này phòng CSDL dựng bằng cách khác."""
    have = set(db.scalars(select(LibraryFolder.step_code).where(LibraryFolder.step_code.is_not(None))))
    added = False
    for code, name in ROOT_FOLDERS:
        if code not in have:
            db.add(LibraryFolder(parent_id=None, name=name, name_key=name.lower(), step_code=code))
            added = True
    if added:
        db.commit()


def _clean_name(raw: str | None) -> str:
    name = (raw or "").strip()
    if not name or len(name) > 100 or _NAME_BAD.search(name):
        raise rule("folder_name_bad", "Tên thư mục không hợp lệ.",
                   "Nhập 1–100 ký tự, không dùng các ký tự \\ / : * ? \" < > | hoặc dấu ..", 422,
                   {"name": "Tên thư mục không hợp lệ."})
    return name


def _folder(db: Session, folder_id: int) -> LibraryFolder:
    f = db.get(LibraryFolder, folder_id)
    if f is None or f.deleted_at is not None:
        raise not_found()
    return f


def _depth(db: Session, folder: LibraryFolder) -> int:
    depth, cur = 1, folder
    while cur.parent_id is not None:
        cur = db.get(LibraryFolder, cur.parent_id)
        depth += 1
    return depth


def _sibling_exists(db: Session, parent_id: int | None, name_key: str, exclude_id: int | None = None) -> bool:
    stmt = select(LibraryFolder.id).where(LibraryFolder.parent_id == parent_id, LibraryFolder.name_key == name_key,
                                          LibraryFolder.deleted_at.is_(None))
    if exclude_id is not None:
        stmt = stmt.where(LibraryFolder.id != exclude_id)
    return db.scalar(stmt) is not None


def _dup_name_error(name: str) -> AppError:
    return rule("folder_name_dup", f"Đã có thư mục tên \"{name}\" trong thư mục này.",
                "Đặt tên khác, hoặc mở thư mục đã có.", 409, {"name": "Tên này đã được dùng."})


def _subtree_ids(db: Session, root_id: int) -> list[int]:
    """Id của mọi thư mục con (chưa xoá) bên dưới `root_id`, không gồm chính nó."""
    result: list[int] = []
    frontier = [root_id]
    while frontier:
        rows = list(db.scalars(select(LibraryFolder.id).where(LibraryFolder.parent_id.in_(frontier),
                                                               LibraryFolder.deleted_at.is_(None))))
        result.extend(rows)
        frontier = rows
    return result


def _folder_out(f: LibraryFolder) -> dict:
    return {"id": f.id, "parent_id": f.parent_id, "name": f.name, "step_code": f.step_code,
            "is_root": f.step_code is not None, "version": f.version}


def _log(db: Session, actor: User, action: str, obj: Any, summary: str, ip: str | None,
         before: dict | None = None, after: dict | None = None) -> None:
    audit.record(db, action=action, user_id=actor.id, email=actor.email,
                 object_type="library_folder" if isinstance(obj, LibraryFolder) else "library_file",
                 object_id=obj.id, summary=summary, ip=ip, before=before, after=after)


# ---------- đọc ----------

def tree(db: Session) -> list[dict]:
    """Cả cây thư mục kèm số file trực tiếp (`files`) và số file cả cây con (`total_files`)."""
    ensure_root_folders(db)
    folders = list(db.scalars(select(LibraryFolder).where(LibraryFolder.deleted_at.is_(None))
                              .order_by(LibraryFolder.step_code.is_(None), LibraryFolder.step_code, LibraryFolder.name_key)))
    direct = dict(db.execute(select(LibraryFile.folder_id, func.count()).where(LibraryFile.deleted_at.is_(None))
                             .group_by(LibraryFile.folder_id)).all())
    by_id = {f.id: _folder_out(f) | {"files": direct.get(f.id, 0), "total_files": direct.get(f.id, 0)} for f in folders}
    parent_of = {f.id: f.parent_id for f in folders}
    for f in folders:                                        # cộng dồn lên các thư mục tổ tiên
        n, pid = direct.get(f.id, 0), f.parent_id
        while n and pid in by_id:
            by_id[pid]["total_files"] += n
            pid = parent_of.get(pid)
    return [by_id[f.id] for f in folders]


def list_files(db: Session, folder_id: int, sort: str = "name") -> dict:
    folder = _folder(db, folder_id)
    order = LibraryFile.created_at.desc() if sort == "uploaded" else func.lower(LibraryFile.original_name)
    rows = db.execute(select(LibraryFile, User.full_name).outerjoin(User, User.id == LibraryFile.created_by)
                      .where(LibraryFile.folder_id == folder.id, LibraryFile.deleted_at.is_(None)).order_by(order)).all()
    return {"folder": _folder_out(folder),
            "items": [{"id": f.id, "name": f.original_name, "ext": f.original_name.rsplit(".", 1)[-1].lower()
                       if "." in f.original_name else "", "size": f.size, "note": f.note, "version": f.version,
                       "uploaded_by": who, "uploaded_at": f.created_at.isoformat()} for f, who in rows]}


def impact(db: Session, folder_id: int) -> dict:
    """Xoá thư mục này sẽ kéo theo bao nhiêu thư mục con và file (để hộp xác nhận nêu rõ)."""
    folder = _folder(db, folder_id)
    sub = _subtree_ids(db, folder.id)
    ids = [folder.id, *sub]
    n_files = db.scalar(select(func.count()).select_from(LibraryFile)
                        .where(LibraryFile.folder_id.in_(ids), LibraryFile.deleted_at.is_(None))) or 0
    return {"name": folder.name, "folders": len(sub), "files": n_files, "is_root": folder.step_code is not None}


# ---------- thư mục ----------

def create_folder(db: Session, actor: User, parent_id: int | None, name: str | None, ip: str | None = None) -> LibraryFolder:
    if parent_id is None:
        raise rule("folder_parent_required", "Thư mục mới phải nằm trong một thư mục.",
                   "Chọn thư mục B0–B7 (hoặc thư mục con của nó) rồi tạo thư mục mới.", 422)
    parent = _folder(db, parent_id)
    clean = _clean_name(name)
    if _depth(db, parent) + 1 > MAX_DEPTH:
        raise rule("folder_depth", f"Thư mục chỉ được lồng tối đa {MAX_DEPTH} cấp.",
                   "Tạo thư mục ở cấp cao hơn, hoặc dùng ghi chú của file để phân loại.", 422)
    key = clean.lower()
    if _sibling_exists(db, parent.id, key):
        raise _dup_name_error(clean)
    folder = LibraryFolder(parent_id=parent.id, name=clean, name_key=key, created_by=actor.id, updated_by=actor.id)
    db.add(folder)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _dup_name_error(clean) from None
    _log(db, actor, "library.folder.create", folder, f"Tạo thư mục mẫu: {clean} (trong {parent.name})", ip, after={"name": clean})
    db.commit()
    return folder


def rename_folder(db: Session, actor: User, folder_id: int, name: str | None, version: int | None,
                  ip: str | None = None) -> LibraryFolder:
    folder = _folder(db, folder_id)
    if folder.step_code is not None:
        raise _root_locked()
    check_version(folder, version)
    clean = _clean_name(name)
    key = clean.lower()
    if _sibling_exists(db, folder.parent_id, key, exclude_id=folder.id):
        raise _dup_name_error(clean)
    old = folder.name
    folder.name, folder.name_key, folder.updated_by = clean, key, actor.id
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _dup_name_error(clean) from None
    _log(db, actor, "library.folder.rename", folder, f"Đổi tên thư mục mẫu: {old} → {clean}", ip,
         before={"name": old}, after={"name": clean})
    db.commit()
    return folder


def _root_locked() -> AppError:
    return rule("folder_root_locked", "Thư mục B0–B7 là thư mục gốc của hệ thống, không đổi tên hay xoá được.",
                "Tạo thư mục con bên trong để sắp xếp file.", 403)


def delete_folder(db: Session, actor: User, folder_id: int, ip: str | None = None) -> dict:
    """Xoá mềm thư mục cùng toàn bộ thư mục con và file bên trong, trong một giao dịch."""
    folder = _folder(db, folder_id)
    if folder.step_code is not None:
        raise _root_locked()
    info = impact(db, folder.id)
    sub = _subtree_ids(db, folder.id)
    now = clock.now()
    stamp = {"deleted_at": now, "deleted_by": actor.id, "deleted_with_id": folder.id}
    if sub:
        db.execute(update(LibraryFolder).where(LibraryFolder.id.in_(sub)).values(**stamp))
    db.execute(update(LibraryFile).where(LibraryFile.folder_id.in_([folder.id, *sub]), LibraryFile.deleted_at.is_(None))
               .values(**stamp))
    folder.deleted_at, folder.deleted_by, folder.updated_by = now, actor.id, actor.id
    _log(db, actor, "library.folder.delete", folder,
         f"Xoá thư mục mẫu: {folder.name} ({info['folders']} thư mục con, {info['files']} file)", ip)
    db.commit()
    return info


# ---------- file ----------

def check_upload_count(n: int) -> None:
    if n == 0:
        raise rule("upload_empty", "Chưa chọn file nào.", "Chọn ít nhất một file để tải lên.", 422)
    if n > MAX_FILES_PER_UPLOAD:
        raise rule("upload_too_many", f"Mỗi lần chỉ tải tối đa {MAX_FILES_PER_UPLOAD} file.", "Chia thành nhiều lần tải.", 422)


def upload(db: Session, actor: User, folder_id: int, items: list[tuple[str | None, bytes, str | None]],
           files_dir: str, confirm_duplicates: bool = False, ip: str | None = None) -> list[dict]:
    """Tải nhiều file một lượt: mỗi file xử lý riêng (file lỗi không chặn file khác). Trả về kết quả từng file.

    `status`: `ok` | `duplicate` (trùng mã băm với file đã có, cần xác nhận) | `error`.
    """
    folder = _folder(db, folder_id)
    check_upload_count(len(items))
    results: list[dict] = []
    for filename, data, note in items:
        shown = (filename or "").strip() or "(không tên)"
        try:
            name, content_type = files.validate_upload(filename, data, EXTRA_EXT)
            clean_note = (note or "").strip() or None
            if clean_note and len(clean_note) > 500:
                raise rule("note_long", "Ghi chú dài quá 500 ký tự.", "Rút gọn ghi chú rồi tải lại.", 422)
            sha = hashlib.sha256(data).hexdigest()
            same = db.execute(select(LibraryFolder.name).join(LibraryFile, LibraryFile.folder_id == LibraryFolder.id)
                              .where(LibraryFile.sha256 == sha, LibraryFile.deleted_at.is_(None),
                                     LibraryFolder.deleted_at.is_(None))).scalars().first()
            if same and not confirm_duplicates:
                results.append({"name": name, "status": "duplicate", "folder": same,
                                "message": f"File này đã có ở thư mục \"{same}\"."})
                continue
            stored, _ = files.store_bytes(files_dir, data)
            row = LibraryFile(folder_id=folder.id, original_name=name, stored_name=stored, size=len(data), sha256=sha,
                              content_type=content_type, note=clean_note, created_by=actor.id, updated_by=actor.id)
            db.add(row)
            db.flush()
            _log(db, actor, "library.file.upload", row, f"Tải file mẫu: {name} (vào {folder.name})", ip, after={"name": name})
            results.append({"name": name, "status": "ok", "id": row.id})
        except AppError as exc:
            results.append({"name": shown, "status": "error", "message": exc.message, "how_to_fix": exc.how_to_fix})
    db.commit()
    return results


def _file(db: Session, file_id: int) -> LibraryFile:
    f = db.get(LibraryFile, file_id)
    if f is None or f.deleted_at is not None:
        raise not_found()
    folder = db.get(LibraryFolder, f.folder_id)
    if folder is None or folder.deleted_at is not None:
        raise not_found()
    return f


def download(db: Session, file_id: int, files_dir: str) -> tuple[Path, str, str]:
    """Trả về (đường dẫn trên đĩa, tên gốc, loại nội dung). Route tự kiểm quyền xem trước khi gọi."""
    f = _file(db, file_id)
    return files.open_path(files_dir, f.stored_name), f.original_name, f.content_type


def update_note(db: Session, actor: User, file_id: int, note: str | None, version: int | None,
                ip: str | None = None) -> LibraryFile:
    f = _file(db, file_id)
    check_version(f, version)
    clean = (note or "").strip() or None
    if clean and len(clean) > 500:
        raise rule("note_long", "Ghi chú dài quá 500 ký tự.", "Rút gọn ghi chú rồi lưu lại.", 422, {"note": "Tối đa 500 ký tự."})
    f.note, f.updated_by = clean, actor.id
    _log(db, actor, "library.file.note", f, f"Sửa ghi chú file mẫu: {f.original_name}", ip)
    db.commit()
    return f


def delete_file(db: Session, actor: User, file_id: int, ip: str | None = None) -> None:
    f = _file(db, file_id)
    f.deleted_at, f.deleted_by, f.updated_by = clock.now(), actor.id, actor.id
    _log(db, actor, "library.file.delete", f, f"Xoá file mẫu: {f.original_name}", ip)
    db.commit()


# ---------- Thùng rác ----------

def _folder_restore_guard(db: Session, obj: LibraryFolder) -> None:
    if obj.parent_id is not None:
        parent = db.get(LibraryFolder, obj.parent_id)
        if parent is not None and parent.deleted_at is not None:
            raise rule("restore_parent_trashed", f"Thư mục cha \"{parent.name}\" đang nằm trong Thùng rác.",
                       "Khôi phục thư mục cha trước.", 409)
    if _sibling_exists(db, obj.parent_id, obj.name_key):
        raise rule("folder_name_dup", f"Đã có thư mục khác tên \"{obj.name}\" ở chỗ cũ, nên chưa khôi phục được.",
                   "Đổi tên hoặc xoá thư mục đang trùng tên, rồi khôi phục lại.", 409)


def _file_restore_guard(db: Session, obj: LibraryFile) -> None:
    folder = db.get(LibraryFolder, obj.folder_id)
    if folder is not None and folder.deleted_at is not None:
        raise rule("restore_parent_trashed", f"Thư mục chứa file \"{folder.name}\" đang nằm trong Thùng rác.",
                   "Khôi phục thư mục đó trước.", 409)


def _folder_after_restore(db: Session, obj: LibraryFolder) -> None:
    """Khôi phục luôn mọi thư mục con và file đã bị xoá dây chuyền cùng lần xoá với thư mục này."""
    cleared = {"deleted_at": None, "deleted_by": None, "delete_reason": None, "deleted_with_id": None}
    for model in (LibraryFolder, LibraryFile):
        db.execute(update(model).where(model.deleted_with_id == obj.id).values(**cleared))


def register_trash_types() -> None:
    trash.register(trash.TrashType(
        name="library_folder", label="Thư mục mẫu", model=LibraryFolder, describe=lambda o: o.name,
        project_column=None, restore_action="library.edit", restore_guard=_folder_restore_guard,
        after_restore=_folder_after_restore, hide_cascaded=True))
    trash.register(trash.TrashType(
        name="library_file", label="File mẫu", model=LibraryFile, describe=lambda o: o.original_name,
        project_column=None, restore_action="library.edit", restore_guard=_file_restore_guard, hide_cascaded=True))


register_trash_types()
