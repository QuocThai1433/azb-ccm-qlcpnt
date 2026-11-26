"""Quản lý người dùng, vai trò, phòng ban (chỉ QT). Danh sách phòng ban ai đăng nhập cũng đọc được."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import roles as R
from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..pagination import PageParams, page_params
from ..permissions import PermittedContext, require_permission
from ..services import users as svc

router = APIRouter()
admin_only = require_permission("users.manage")


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class UserCreateIn(BaseModel):
    email: str = Field(max_length=254)
    full_name: str = Field(max_length=200)
    department_ids: list[int] = Field(default_factory=list, max_length=20)


class UserUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, max_length=200)
    department_ids: list[int] | None = Field(default=None, max_length=20)
    version: int | None = None


class RoleIn(BaseModel):
    role: str = Field(max_length=10)
    project_id: int | None = None


class DepartmentCreateIn(BaseModel):
    code: str = Field(max_length=30)
    name: str = Field(max_length=100)


class DepartmentUpdateIn(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None
    sort_order: int | None = None
    version: int | None = None


# ---------- người dùng ----------

@router.get("/users")
def list_users(q: str | None = Query(None, max_length=100), params: PageParams = Depends(page_params),
               db: Session = Depends(get_db), ctx: PermittedContext = Depends(admin_only)) -> dict:
    items, total = svc.list_users(db, params, q)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}


@router.post("/users")
def create_user(body: UserCreateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(admin_only)) -> dict:
    user, temp = svc.create_user(db, ctx.auth.user, body.email, body.full_name, body.department_ids, _ip(request))
    # Mật khẩu tạm chỉ trả đúng một lần này; không lưu bản gốc, không ghi nhật ký.
    return {"user": svc.user_out(db, user), "temp_password": temp}


@router.patch("/users/{user_id}")
def update_user(user_id: int, body: UserUpdateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(admin_only)) -> dict:
    user = svc.update_user(db, ctx.auth.user, user_id, body.full_name, body.department_ids, body.version, _ip(request))
    return {"user": svc.user_out(db, user)}


@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: int, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(admin_only)) -> dict:
    user, temp = svc.reset_password(db, ctx.auth.user, user_id, _ip(request))
    return {"user": svc.user_out(db, user), "temp_password": temp}


@router.post("/users/{user_id}/deactivate")
def deactivate_user(user_id: int, request: Request, db: Session = Depends(get_db),
                    ctx: PermittedContext = Depends(admin_only)) -> dict:
    return {"user": svc.user_out(db, svc.set_active(db, ctx.auth.user, user_id, False, _ip(request)))}


@router.post("/users/{user_id}/activate")
def activate_user(user_id: int, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(admin_only)) -> dict:
    return {"user": svc.user_out(db, svc.set_active(db, ctx.auth.user, user_id, True, _ip(request)))}


# ---------- vai trò ----------

@router.get("/users/{user_id}/roles")
def list_roles(user_id: int, db: Session = Depends(get_db), ctx: PermittedContext = Depends(admin_only)) -> dict:
    return {"roles": svc.user_out(db, svc.get_user(db, user_id))["roles"]}


@router.post("/users/{user_id}/roles")
def grant_role(user_id: int, body: RoleIn, request: Request, db: Session = Depends(get_db),
               ctx: PermittedContext = Depends(admin_only)) -> dict:
    svc.grant_role(db, ctx.auth.user, user_id, body.role, body.project_id, _ip(request))
    return {"user": svc.user_out(db, svc.get_user(db, user_id))}


@router.post("/users/{user_id}/roles/{assignment_id}/revoke")
def revoke_role(user_id: int, assignment_id: int, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(admin_only)) -> dict:
    svc.revoke_role(db, ctx.auth.user, user_id, assignment_id, _ip(request))
    return {"user": svc.user_out(db, svc.get_user(db, user_id))}


@router.get("/roles")
def role_catalog(ctx: AuthContext = Depends(require_user)) -> dict:
    """Danh mục vai trò (để giao diện không phải chép lại danh sách). `system`: vai trò toàn hệ thống, không gán theo dự án."""
    return {"items": [{"code": code, "name": name, "system": code in R.SYSTEM_ROLES} for code, name in R.ROLE_NAMES.items()]}


# ---------- phòng ban ----------

@router.get("/departments")
def list_departments(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    return {"items": svc.list_departments(db)}


@router.post("/departments")
def create_department(body: DepartmentCreateIn, request: Request, db: Session = Depends(get_db),
                      ctx: PermittedContext = Depends(admin_only)) -> dict:
    return {"department": svc.department_out(svc.create_department(db, ctx.auth.user, body.code, body.name, _ip(request)))}


@router.patch("/departments/{dept_id}")
def update_department(dept_id: int, body: DepartmentUpdateIn, request: Request, db: Session = Depends(get_db),
                      ctx: PermittedContext = Depends(admin_only)) -> dict:
    dept = svc.update_department(db, ctx.auth.user, dept_id, body.name, body.is_active, body.sort_order,
                                 body.version, _ip(request))
    return {"department": svc.department_out(dept)}
