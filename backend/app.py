"""Dựng ứng dụng FastAPI.

`create_app(settings)` là nhà máy: test gọi với Settings giả. Điểm vào chạy thật là `backend/main.py`.
"""
import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from .config import ROOT, Settings, load_settings
from .db import make_engine, make_session_factory
from .errors import install_error_handlers
from .routes import (cashflow, profit_plan, qltc_print, contract_settlement, approval, audit, khkk, payment, subcontract, auth, b0, b1, b2, b3, b4, b5, b7, cross, catalog, code_imports, code_mappings, health, inbox, library, project_codes, projects, qltc,
                     registration, trash, users, norms)

FRONTEND_DIR = ROOT / "frontend"
mimetypes.add_type("font/woff2", ".woff2")   # Windows và Python không luôn biết kiểu tệp font

# Chỉ cho tải tài nguyên từ chính máy chủ này: không CDN, không font ngoài (spec 000 TC-G5).
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


class NoCacheStaticFiles(StaticFiles):
    """Tệp giao diện luôn gửi `Cache-Control: no-cache` để trình duyệt không giữ bản JS/CSS cũ."""

    async def get_response(self, path: str, scope):
        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            # Đường dẫn giao diện như /quan-tri/nhat-ky không phải tệp thật: trả index.html để JS tự định tuyến.
            # Đường dẫn có đuôi tệp (.js, .css...) và /api/ vẫn 404 thật.
            norm = path.replace("\\", "/")   # Windows: StaticFiles chuẩn hoá đường dẫn bằng dấu \
            last = norm.rsplit("/", 1)[-1]
            if exc.status_code != 404 or "." in last or norm.startswith(("api/", "static/")):
                raise
            response = await super().get_response("index.html", scope)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(settings: Settings | None = None, frontend_dir: Path | None = FRONTEND_DIR) -> FastAPI:
    settings = settings or load_settings()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    # Tắt trang tài liệu API tự sinh: nó tải script từ CDN, trái với quy tắc không gọi ra ngoài.
    app = FastAPI(title="CCM – Quản lý chi phí nhà thầu", docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)

    install_error_handlers(app)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        if settings.cookie_secure:
            # Chỉ khi chạy sau HTTPS: bảo trình duyệt luôn dùng HTTPS cho địa chỉ này.
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"  # dữ liệu API không để trình duyệt giữ lại
        return response

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(users.router, prefix="/api")
    app.include_router(registration.router, prefix="/api")
    app.include_router(projects.router, prefix="/api")
    app.include_router(code_imports.router, prefix="/api")    # trước project_codes: /cost-codes/import không bị nuốt bởi /{node_id}
    app.include_router(project_codes.router, prefix="/api")
    app.include_router(catalog.router, prefix="/api")
    app.include_router(library.router, prefix="/api")
    app.include_router(qltc.router, prefix="/api")
    app.include_router(norms.router, prefix="/api")
    app.include_router(approval.router, prefix="/api")
    app.include_router(khkk.router, prefix="/api")
    app.include_router(subcontract.router, prefix="/api")
    app.include_router(payment.router, prefix="/api")
    app.include_router(contract_settlement.router, prefix="/api")
    app.include_router(qltc_print.router, prefix="/api")
    app.include_router(profit_plan.router, prefix="/api")
    app.include_router(cashflow.router, prefix="/api")
    app.include_router(b0.router, prefix="/api")
    app.include_router(b1.router, prefix="/api")
    app.include_router(b2.router, prefix="/api")
    app.include_router(b3.router, prefix="/api")
    app.include_router(b4.router, prefix="/api")
    app.include_router(cross.router, prefix="/api")
    app.include_router(b5.router, prefix="/api")
    app.include_router(b7.router, prefix="/api")
    app.include_router(code_mappings.router, prefix="/api")
    app.include_router(audit.router, prefix="/api")
    app.include_router(trash.router, prefix="/api")
    app.include_router(inbox.router, prefix="/api")

    if frontend_dir is not None and frontend_dir.exists():
        app.mount("/", NoCacheStaticFiles(directory=frontend_dir, html=True), name="frontend")
    return app
