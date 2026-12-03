"""Tệp đính kèm (spec 000 R10): chỉ nhận pdf, xlsx, xls, docx, doc, dwg, png, jpg; tối đa 50 MB.

- Loại tệp kiểm **theo nội dung** (chữ ký đầu tệp), không chỉ theo đuôi: đổi đuôi `.exe` thành `.pdf` bị từ chối.
- Tên gốc không được chứa ký tự đường dẫn; tệp lưu ngoài thư mục web với **tên ngẫu nhiên**, kèm mã băm SHA-256.
- Tải về chỉ qua API có kiểm quyền (route gọi `open_path` sau khi tự kiểm quyền).
"""
import hashlib
import io
import re
import secrets
import zipfile
from pathlib import Path

from ..errors import AppError

MAX_BYTES = 50 * 1024 * 1024
ALLOWED_EXT = ("pdf", "xlsx", "xls", "docx", "doc", "dwg", "png", "jpg", "jpeg")
CONTENT_TYPES = {
    "pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
    "xls": "application/vnd.ms-excel", "doc": "application/msword", "dwg": "application/acad",
}
VIEWABLE_EXT = ("pdf", "png", "jpg", "jpeg")   # trình duyệt mở xem được; loại khác (xlsm, dwg...) luôn tải về


def serve(path: Path, name: str, view: bool = False):
    """Trả tệp cho trình duyệt. `view=True` + đuôi xem được (PDF, ảnh) → mở trong tab (inline) với kiểu nội dung
    cố định theo đuôi; còn lại luôn là tải về dạng `octet-stream` để không tự mở/chạy (.xlsm có macro chỉ phát lại byte).
    Không bao giờ cho xem HTML/SVG vì chạy được script (CSP của app vẫn chặn thêm một lớp)."""
    from fastapi.responses import FileResponse
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    headers = {"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}
    if view and ext in VIEWABLE_EXT:
        return FileResponse(path, media_type=CONTENT_TYPES[ext], filename=name,
                            content_disposition_type="inline", headers=headers)
    return FileResponse(path, media_type="application/octet-stream", filename=name, headers=headers)


_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_NAME_BAD = re.compile(r"[\\/\x00-\x1f:*?\"<>|]|\.\.")


def _fail(key: str, status: int = 422, **fmt) -> AppError:
    return AppError.from_key(key, status=status, **fmt)


def safe_name(name: str | None) -> str:
    """Tên tệp gốc để hiển thị: không chứa ký tự đường dẫn, không rỗng, tối đa 200 ký tự."""
    raw = (name or "").strip()
    if not raw or _NAME_BAD.search(raw) or len(raw) > 200:
        raise _fail("file_name_bad")
    return raw


def detect_type(ext: str, head: bytes, data: bytes) -> bool:
    """Chữ ký đầu tệp có khớp với đuôi tệp không?"""
    if ext == "pdf":
        return head.startswith(b"%PDF-")
    if ext == "png":
        return head.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in ("jpg", "jpeg"):
        return head.startswith(b"\xff\xd8\xff")
    if ext in ("xls", "doc"):
        return head.startswith(_OLE)
    if ext == "dwg":
        return head.startswith(b"AC10") or head.startswith(b"AC1")
    if ext in ("xlsx", "xlsm", "docx"):
        if not head.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                if len(names) > 5000:
                    return False
                return any(n.startswith("xl/") for n in names) if ext in ("xlsx", "xlsm") else any(n.startswith("word/") for n in names)
        except zipfile.BadZipFile:
            return False
    return False


def read_upload(file, limit: int = MAX_BYTES) -> bytes:
    """Đọc tệp tải lên, dừng sau `limit` + 1 byte (đủ để báo quá lớn, không đọc cả tệp khổng lồ)."""
    try:
        return file.file.read(limit + 1)
    finally:
        file.file.close()


# ---------- ảnh đại diện dự án (03/12/2026): chỉ PNG, JPG; tối đa 5 MB và 8000 điểm ảnh mỗi cạnh ----------

COVER_MAX_BYTES = 5 * 1024 * 1024
COVER_MAX_PX = 8000
COVER_EXT = ("png", "jpg", "jpeg")


def image_size(ext: str, data: bytes) -> tuple[int, int] | None:
    """Đọc chiều rộng, cao từ tiêu đề PNG hoặc JPG (không giải mã ảnh); None nếu không đọc được."""
    if ext == "png":
        if len(data) < 24 or data[12:16] != b"IHDR":
            return None
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    i, n = 2, len(data)
    while i + 9 < n:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
            i += 2 if marker != 0xFF else 1
            continue
        seg = int.from_bytes(data[i + 2:i + 4], "big")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):   # SOFn: có kích thước
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        if seg < 2:
            return None
        i += 2 + seg
    return None


def validate_image(filename: str | None, data: bytes) -> tuple[str, str]:
    """Kiểm ảnh đại diện **theo nội dung**; trả về (đuôi chuẩn `png` hoặc `jpg`, kiểu nội dung). Sai thì ném lỗi tiếng Việt nêu cách sửa."""
    if len(data) > COVER_MAX_BYTES:
        raise _fail("image_too_big", 413, max_mb=COVER_MAX_BYTES // (1024 * 1024))
    name = safe_name(filename)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in COVER_EXT:
        raise _fail("image_type_bad")
    if not data or not detect_type(ext, data[:16], data):
        raise _fail("file_content_bad", ext=ext)
    size = image_size(ext, data)
    if size is None or not (0 < size[0] <= COVER_MAX_PX and 0 < size[1] <= COVER_MAX_PX):
        raise _fail("image_dims_bad", max_px=COVER_MAX_PX)
    return ("png", CONTENT_TYPES["png"]) if ext == "png" else ("jpg", CONTENT_TYPES["jpg"])


def serve_image(path: Path, ext: str):
    """Trả ảnh đại diện để hiện trong trang (inline). Kiểu nội dung cố định theo đuôi đã kiểm; URL có `?v=` nên cho giữ đệm riêng tư một ngày."""
    from fastapi.responses import FileResponse
    return FileResponse(path, media_type=CONTENT_TYPES[ext], filename=f"anh-dai-dien.{ext}", content_disposition_type="inline",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})


def validate_upload(filename: str | None, data: bytes, extra_ext: tuple[str, ...] = ()) -> tuple[str, str]:
    """Trả về (tên hiển thị, loại nội dung) nếu hợp lệ; nếu không thì ném lỗi tiếng Việt nêu cách sửa.

    `extra_ext`: đuôi nhận thêm ngoài R10, chỉ nơi nào được spec cho phép mới truyền (thư viện mẫu: `xlsm`).
    """
    if len(data) > MAX_BYTES:
        raise _fail("file_too_big", 413, max_mb=MAX_BYTES // (1024 * 1024))
    name = safe_name(filename)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    allowed = ALLOWED_EXT + tuple(extra_ext)
    if ext not in allowed:
        raise _fail("file_type_bad", types=", ".join(allowed))
    if not data or not detect_type(ext, data[:16], data):
        raise _fail("file_content_bad", ext=ext)
    return name, CONTENT_TYPES[ext]


def store_bytes(files_dir: str, data: bytes) -> tuple[str, str]:
    """Ghi tệp với tên ngẫu nhiên, trả về (tên đã lưu, SHA-256)."""
    root = Path(files_dir)
    root.mkdir(parents=True, exist_ok=True)
    stored = secrets.token_hex(24)
    (root / stored).write_bytes(data)
    return stored, hashlib.sha256(data).hexdigest()


def open_path(files_dir: str, stored_name: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{48}", stored_name or ""):
        raise AppError.from_key("not_found", status=404)
    path = Path(files_dir) / stored_name
    if not path.is_file():
        raise AppError.from_key("not_found", status=404)
    return path
