"""Lỗi nghiệp vụ và bộ xử lý lỗi chung.

Mọi lỗi trả về người dùng đều có dạng
    {"code": "...", "message": "tiếng Việt", "how_to_fix": "cách sửa", "fields": {...}}
(spec 000 R11, TC-G11). Không bao giờ lộ đường dẫn, câu SQL hay vết gọi hàm.
"""
import logging
import secrets

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import messages

log = logging.getLogger("ccm")


class AppError(Exception):
    """Lỗi có chủ ý, thông báo đã viết sẵn cho người dùng."""

    def __init__(self, code: str, message: str, how_to_fix: str = "", status: int = 400,
                 fields: dict[str, str] | None = None, extra: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.how_to_fix = how_to_fix
        self.status = status
        self.fields = fields or {}
        self.extra = extra or {}   # dữ liệu thêm cho giao diện, ví dụ gợi ý "Thêm vào ánh xạ"

    @classmethod
    def from_key(cls, key: str, status: int = 400, fields: dict[str, str] | None = None,
                 extra: dict | None = None, **fmt) -> "AppError":
        message, how_to_fix = messages.text(key, **fmt)
        return cls(key, message, how_to_fix, status, fields, extra)


def payload(code: str, message: str, how_to_fix: str = "", fields: dict[str, str] | None = None,
            extra: dict | None = None) -> dict:
    body = {"code": code, "message": message, "how_to_fix": how_to_fix, "fields": fields or {}}
    if extra:
        body.update(extra)
    return body


def _json(status: int, body: dict) -> JSONResponse:
    return JSONResponse(status_code=status, content=body)


_STATUS_KEYS = {401: "unauthorized", 403: "forbidden", 404: "not_found", 405: "method_not_allowed"}


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(request: Request, exc: AppError):
        return _json(exc.status, payload(exc.code, exc.message, exc.how_to_fix, exc.fields, exc.extra))

    @app.exception_handler(StaleDataError)
    async def _stale_data(request: Request, exc: StaleDataError):
        # Hai người cùng sửa một dòng (khoá lạc quan, R9): người lưu sau nhận 409, không ghi đè.
        message, how_to_fix = messages.text("conflict")
        return _json(409, payload("conflict", message, how_to_fix))

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        key = _STATUS_KEYS.get(exc.status_code, "internal" if exc.status_code >= 500 else "validation")
        if key == "internal":
            return await _unhandled(request, exc)
        message, how_to_fix = messages.text(key)
        return _json(exc.status_code, payload(key, message, how_to_fix))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        fields: dict[str, str] = {}
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path")]
            name = ".".join(loc) or "_"
            fields[name] = messages.text("required" if err.get("type") == "missing" else "invalid_value")[0]
        message, how_to_fix = messages.text("validation")
        return _json(422, payload("validation", message, how_to_fix, fields))

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        from .schema_check import is_schema_error   # import tại chỗ: schema_check kéo theo db, db import errors

        if is_schema_error(exc):
            # CSDL thiếu bảng/cột = chưa nâng cấp: nói thẳng nguyên nhân thay vì "sự cố" mơ hồ.
            log.error("CSDL chưa nâng cấp %s %s: %s", request.method, request.url.path, exc)
            message, how_to_fix = messages.text("schema_outdated")
            return _json(503, payload("schema_outdated", message, how_to_fix))
        ref = "E-" + secrets.token_hex(4).upper()
        # Chi tiết (kể cả vết gọi hàm) chỉ ghi vào log máy chủ, không trả cho người dùng.
        log.error("Lỗi chưa lường trước [%s] %s %s", ref, request.method, request.url.path, exc_info=exc)
        message, how_to_fix = messages.text("internal", ref=ref)
        return _json(500, payload("internal", message, how_to_fix))
