"""Khung nhập Excel dùng chung cho B0 đến B3 (BOQ, dự toán, Rev, kế hoạch tuần, chi phí thực tế).

Quy trình giống spec 002 mục 6: `preview` đọc và kiểm, chưa ghi gì; `commit` gửi lại đúng tệp kèm SHA-256, kiểm lại
rồi ghi tất cả hoặc không ghi gì. Mỗi loại tệp khai một `ImportSpec` (cột, hàm kiểm, hàm ghi). Cột là **cột tạm**
vì công ty chưa gửi file mẫu (Q4).
"""
import io
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..cost_codes import IMPORT_MAX_ROWS
from ..errors import AppError
from ..models import ImportBatch, User
from . import audit, excel_import, files
from .excel_import import Parsed, RowError


@dataclass
class ImportSpec:
    kind: str                                             # ví dụ "boq", "bid", "rev", "plan", "cost"
    columns: list[tuple[str, str, bool]]                  # (khoá, tiêu đề, bắt buộc)
    # validate(db, parsed) -> (items, errors, warnings)
    validate: Callable[[Session, Parsed], tuple[list[Any], list[RowError], list[str]]]
    # write(db, actor, items, ip) -> số dòng đã ghi (không commit)
    write: Callable[[Session, User, list[Any], str | None], int]
    label: str = "dòng"
    max_rows: int = IMPORT_MAX_ROWS
    guide: list[str] = field(default_factory=list)       # dòng hướng dẫn ở trang 2 của tệp mẫu
    keep_original: bool = False                           # lưu tệp gốc để truy vết (spec 006)


def run(db: Session, actor: User, spec: ImportSpec, *, project_id: int | None, filename: str | None, data: bytes,
        mode: str, expected_sha256: str | None, files_dir: str = "", source: str | None = None, ip: str | None = None,
        guard: Callable[[], None] | None = None) -> dict:
    """Xem trước hoặc nhập. `guard()` (nếu có) ném lỗi khi trạng thái dự án không cho nhập."""
    if mode not in ("preview", "commit"):
        raise AppError.from_key("import_mode", status=422)
    if guard:
        guard()
    parsed = excel_import.read_sheet(filename, data, spec.columns, max_rows=spec.max_rows)
    items, errors, warnings = spec.validate(db, parsed)
    errors = sorted(errors, key=lambda e: (e.row, e.column))
    previous = db.scalars(select(ImportBatch).where(
        ImportBatch.kind == spec.kind, ImportBatch.sha256 == parsed.sha256, ImportBatch.deleted_at.is_(None),
        ImportBatch.project_id == project_id).order_by(ImportBatch.id.desc())).first()
    warn = list(warnings)
    if previous is not None:
        warn.insert(0, f"Tệp này đã nhập ngày {previous.created_at.strftime('%d/%m/%Y')}. Chỉ nhập lại nếu bạn chắc chắn.")
    result = {"rows_read": len(parsed.rows), "errors": [e.as_dict() for e in errors], "warnings": warn,
              "sha256": parsed.sha256, "can_commit": bool(parsed.rows) and not errors}
    if mode == "preview":
        return result
    if not expected_sha256 or expected_sha256.strip().lower() != parsed.sha256:
        raise AppError.from_key("import_hash_mismatch", status=409)
    if errors or not parsed.rows:
        raise AppError.from_key("import_has_errors", status=422, count=max(len(errors), 1), extra={"errors": result["errors"]})
    count = spec.write(db, actor, items, ip)
    stored = None
    if spec.keep_original and files_dir:
        stored, _ = files.store_bytes(files_dir, data)
    db.add(ImportBatch(project_id=project_id, kind=spec.kind, source=source, filename=(filename or "")[:300],
                       sha256=parsed.sha256, rows=count, stored_name=stored, created_by=actor.id, updated_by=actor.id))
    audit.record(db, action=f"import.{spec.kind}", user_id=actor.id, email=actor.email, object_type="import_batch",
                 project_id=project_id, after={"filename": (filename or "")[:200], "sha256": parsed.sha256, "rows": count,
                                               "source": source}, summary=f"Nhập Excel {filename or ''}: {count} {spec.label}", ip=ip)
    db.commit()
    return {**result, "imported": count}


def build_template(spec: ImportSpec) -> bytes:
    """Tệp mẫu do máy chủ tự sinh: trang đầu chỉ có tiêu đề, trang hai là hướng dẫn."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Du lieu"
    ws.append([h for _, h, _ in spec.columns])
    for col in range(1, len(spec.columns) + 1):
        letter = ws.cell(row=1, column=col).column_letter
        ws.column_dimensions[letter].width = 24
        for row in range(2, 502):
            ws.cell(row=row, column=col).number_format = "@"
    guide = wb.create_sheet("Huong dan")
    for line in spec.guide:
        guide.append([line])
    guide.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def cell_text(raw: dict, key: str) -> str:
    return (raw.get(key) or "").strip()
