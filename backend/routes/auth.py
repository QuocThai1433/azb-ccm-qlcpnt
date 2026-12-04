"""Đăng nhập, đăng xuất, thông tin của tôi, đổi mật khẩu."""
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth_deps import SESSION_COOKIE, AuthContext, require_user_allow_pending
from ..config import Settings
from ..deps import get_db, get_settings
from ..models import User
from ..permissions import can, load_access
from ..services import auth as auth_service

router = APIRouter(prefix="/auth")


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)


class ChangePasswordIn(BaseModel):
    current_password: str = Field(max_length=256)
    new_password: str = Field(max_length=256)


def user_payload(user: User) -> dict:
    """Chỉ trả những trường an toàn: tuyệt đối không có mật khẩu hay mã băm."""
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "must_change_password": user.must_change_password,
    }


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings)) -> dict:
    result = auth_service.authenticate(db, settings, body.email, body.password, _client_ip(request))
    response.set_cookie(
        SESSION_COOKIE, result.token, max_age=settings.session_max_hours * 3600, path="/",
        httponly=True, samesite="lax", secure=settings.cookie_secure,
    )
    return {"user": user_payload(result.user), "csrf_token": result.session.csrf_token}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db),
           ctx: AuthContext = Depends(require_user_allow_pending)) -> dict:
    auth_service.logout(db, ctx.user, ctx.session, _client_ip(request))
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}


@router.get("/me")
def me(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user_allow_pending)) -> dict:
    """Người đang đăng nhập, mã CSRF, và vài cờ quyền để giao diện biết hiện mục menu nào.
    Cờ chỉ để hiển thị; quyền thật luôn được máy chủ kiểm lại ở từng yêu cầu (R14)."""
    access = load_access(db, ctx.user)
    return {
        "user": user_payload(ctx.user),
        "csrf_token": ctx.session.csrf_token,
        "is_admin": access.is_admin,
        "can_view_audit": access.is_admin or any(can(access, "audit.view", pid) for pid in access.project_roles),
        "can_edit_catalog": can(access, "catalog.edit"),   # menu "Danh mục mã chuẩn" (spec 002 A3)
        "can_view_library": can(access, "library.view"),   # menu "Thư viện mẫu" (spec 012)
        "can_edit_library": can(access, "library.edit"),   # nút tạo, tải lên, xoá trong thư viện mẫu
        "can_view_qltc": can(access, "qltc.view"),         # nhóm menu "Hợp đồng và thanh toán" (spec 013)
        "can_edit_qltc": can(access, "qltc.edit"),         # thêm, sửa đối tác và danh mục
        "can_config_approval": can(access, "approval.config"),   # sửa quy trình duyệt
        "can_view_cashflow": access.is_admin or any(can(access, "cashflow.view", pid) for pid in access.project_roles),   # dòng tiền (spec 023)
        "can_view_report": access.is_admin or any(can(access, "profit.view", pid) for pid in access.project_roles),   # báo cáo hợp đồng (spec 019)
    }


@router.post("/change-password")
def change_password(body: ChangePasswordIn, request: Request, db: Session = Depends(get_db),
                    settings: Settings = Depends(get_settings),
                    ctx: AuthContext = Depends(require_user_allow_pending)) -> dict:
    auth_service.change_password(db, settings, ctx.user, ctx.session, body.current_password,
                                 body.new_password, _client_ip(request))
    return {"ok": True}
