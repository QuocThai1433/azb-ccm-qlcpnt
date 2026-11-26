"""Hàm dùng chung cho các dịch vụ nghiệp vụ B0 đến B6."""
from typing import Any

from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import Project


def rule(code: str, message: str, fix: str = "", status: int = 409, fields: dict[str, str] | None = None,
         extra: dict | None = None) -> AppError:
    """Lỗi quy tắc nghiệp vụ: câu tiếng Việt nêu rõ sai gì và cách sửa (R11)."""
    return AppError(code, message, fix, status, fields or {}, extra or {})


def require_reason(text: str | None, minimum: int = 10, field: str = "reason") -> str:
    value = (text or "").strip()
    if len(value) < minimum:
        raise rule("reason_required", f"Cần nhập lý do, ít nhất {minimum} ký tự.", "Nhập lý do rõ ràng rồi làm lại.", 422,
                   {field: f"Nhập ít nhất {minimum} ký tự."})
    return value


def check_version(obj: Any, expected: int | None) -> None:
    if expected is not None and obj.version != expected:
        raise AppError.from_key("conflict", status=409)


def project_or_404(db: Session, project_id: int) -> Project:
    p = db.get(Project, project_id)
    if p is None or p.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    return p


def not_found() -> AppError:
    return AppError.from_key("not_found", status=404)
