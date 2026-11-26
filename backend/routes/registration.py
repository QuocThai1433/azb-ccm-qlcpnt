"""Tự đăng ký (công khai) và duyệt yêu cầu đăng ký (chỉ Quản trị viên). Spec 009."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..errors import AppError
from ..pagination import PageParams, page_params
from ..permissions import PermittedContext
from ..services import registration as svc
from .users import admin_only

router = APIRouter()


class RegisterIn(BaseModel):
    # Mặc định rỗng để nghiệp vụ báo lỗi theo từng ô bằng tiếng Việt thay vì lỗi thiếu trường chung.
    email: str = Field("", max_length=254)
    full_name: str = Field("", max_length=200)
    department_id: int | None = None
    password: str = Field("", max_length=256)
    password_confirm: str = Field("", max_length=256)


class RejectIn(BaseModel):
    reason: str | None = Field(None, max_length=300)


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _require_enabled(settings: Settings) -> None:
    if not settings.register_enabled:
        raise AppError.from_key("register_disabled", status=404)


# ---------- công khai (không cần đăng nhập, không có phiên nên không có CSRF) ----------

@router.get("/auth/register/options")
def register_options(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    _require_enabled(settings)
    return svc.public_options(db, settings)


@router.post("/auth/register")
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db),
             settings: Settings = Depends(get_settings)) -> dict:
    _require_enabled(settings)
    svc.submit(db, settings, email=body.email, full_name=body.full_name, department_id=body.department_id,
               password=body.password, password_confirm=body.password_confirm, ip=_ip(request))
    return {"ok": True, "message": svc.SUBMITTED_MESSAGE}


# ---------- chỉ Quản trị viên ----------

@router.get("/registrations")
def list_requests(status: str = Query("pending", pattern="^(pending|approved|rejected)$"),
                  q: str | None = Query(None, max_length=100), params: PageParams = Depends(page_params),
                  db: Session = Depends(get_db), ctx: PermittedContext = Depends(admin_only)) -> dict:
    items, total = svc.list_requests(db, params, status, q)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size,
            "pending_count": svc.pending_count(db)}


@router.post("/registrations/{request_id}/approve")
def approve(request_id: int, request: Request, db: Session = Depends(get_db),
            ctx: PermittedContext = Depends(admin_only)) -> dict:
    user = svc.approve(db, ctx.auth.user, request_id, _ip(request))
    return {"ok": True, "user_id": user.id}


@router.post("/registrations/{request_id}/reject")
def reject(request_id: int, body: RejectIn, request: Request, db: Session = Depends(get_db),
           ctx: PermittedContext = Depends(admin_only)) -> dict:
    svc.reject(db, ctx.auth.user, request_id, body.reason, _ip(request))
    return {"ok": True}
