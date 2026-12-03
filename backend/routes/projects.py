"""Dự án: danh sách, xem, tạo, sửa, đặt PM/SM (spec 001 mục 3, spec 002 mục 2)."""
from datetime import date

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..config import Settings
from ..deps import get_db, get_settings
from ..errors import AppError
from ..models import Project
from ..pagination import PageParams, like_pattern, page_params, paginate
from ..permissions import PermittedContext, load_access, require_permission, require_project_visible, visible_project_ids
from ..services import files, projects as svc

router = APIRouter()


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class ProjectCreateIn(BaseModel):
    code: str = Field(max_length=40)
    name: str = Field(max_length=400)
    location: str | None = Field(default=None, max_length=400)
    investor: str | None = Field(default=None, max_length=400)
    start_date: date | None = None
    end_date: date | None = None
    pm_user_id: int | None = None
    period1_start: date | None = None
    threshold5: float | str | None = None
    threshold6: float | str | None = None
    ncr_explain_days: int = 7
    template_root_ids: list[int] | None = Field(default=None, max_length=200)


class ProjectUpdateIn(BaseModel):
    """Chỉ những trường được gửi mới đổi (`model_fields_set`). Không có `code`, `status`, `pm_user_id`."""

    name: str | None = Field(default=None, max_length=400)
    location: str | None = Field(default=None, max_length=400)
    investor: str | None = Field(default=None, max_length=400)
    start_date: date | None = None
    end_date: date | None = None
    period1_start: date | None = None
    threshold5: float | str | None = None
    threshold6: float | str | None = None
    ncr_explain_days: int | None = None
    end_delay_reason: str | None = None   # bắt buộc khi dời ngày hoàn thành sang muộn hơn
    version: int | None = None


class PmIn(BaseModel):
    user_id: int
    version: int | None = None


@router.get("/projects")
def list_projects(q: str | None = Query(None, max_length=100), params: PageParams = Depends(page_params),
                  db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """QT thấy mọi dự án; người khác chỉ thấy dự án mình có vai trò chưa gỡ (TC7), cả khi tìm kiếm."""
    access = load_access(db, ctx.user)
    stmt = select(Project).where(Project.deleted_at.is_(None))
    if q and q.strip():
        like = like_pattern(q.strip())
        stmt = stmt.where(or_(Project.code.ilike(like, escape="\\"), Project.name.ilike(like, escape="\\")))
    visible = visible_project_ids(db, access)
    if visible is not None:
        stmt = stmt.where(Project.id.in_(visible or {-1}))
    rows, total = paginate(db, stmt.order_by(Project.code), params)
    names = svc.pm_names_of(db, rows)
    # step_access: thanh bước B0–B7 ở thanh bên cần quyền theo bước của từng dự án trong danh sách (27/11/2026).
    items = [{**svc.project_out(p, pm_names=names), "step_access": svc.step_access_of(access, p.id)} for p in rows]
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}


@router.post("/projects")
def create_project(body: ProjectCreateIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(require_permission("projects.create"))) -> dict:
    project = svc.create_project(
        db, ctx.auth.user, code=body.code, name=body.name, location=body.location, investor=body.investor,
        start_date=body.start_date, end_date=body.end_date, pm_user_id=body.pm_user_id,
        period1_start=body.period1_start, threshold5=body.threshold5, threshold6=body.threshold6,
        ncr_explain_days=body.ncr_explain_days, template_root_ids=body.template_root_ids, ip=_ip(request))
    return {"project": svc.project_out(project, db, ctx.access)}


@router.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Dự án không thấy được trả 404, không phân biệt với dự án không tồn tại."""
    access = load_access(db, ctx.user)
    return {"project": svc.project_out(require_project_visible(db, access, project_id), db, access)}


@router.patch("/projects/{project_id}")
def update_project(project_id: int, body: ProjectUpdateIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(require_permission("projects.edit", "project_id"))) -> dict:
    sent = body.model_fields_set - {"version"}
    changes = {name: getattr(body, name) for name in sent}
    project = svc.update_project(db, ctx.auth.user, project_id, version=body.version, ip=_ip(request), **changes)
    return {"project": svc.project_out(project, db, ctx.access)}


@router.post("/projects/{project_id}/cover")
def upload_cover(project_id: int, request: Request, file: UploadFile = File(...), db: Session = Depends(get_db),
                 ctx: PermittedContext = Depends(require_permission("projects.edit", "project_id")),
                 settings: Settings = Depends(get_settings)) -> dict:
    """Đặt hoặc thay ảnh đại diện (PNG hoặc JPG, tối đa 5 MB). Loại ảnh kiểm theo nội dung."""
    data = files.read_upload(file, files.COVER_MAX_BYTES)
    project = svc.set_cover(db, ctx.auth.user, project_id, file.filename, data, settings.files_dir, ip=_ip(request))
    return {"project": svc.project_out(project, db, ctx.access)}


@router.post("/projects/{project_id}/cover/remove")
def remove_cover(project_id: int, request: Request, db: Session = Depends(get_db),
                 ctx: PermittedContext = Depends(require_permission("projects.edit", "project_id"))) -> dict:
    project = svc.remove_cover(db, ctx.auth.user, project_id, ip=_ip(request))
    return {"project": svc.project_out(project, db, ctx.access)}


@router.get("/projects/{project_id}/cover")
def get_cover(project_id: int, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user),
              settings: Settings = Depends(get_settings)):
    """Ảnh đại diện: ai thấy được dự án thì xem được; dự án không thấy hoặc chưa có ảnh đều trả 404."""
    access = load_access(db, ctx.user)
    project = require_project_visible(db, access, project_id)
    if not project.cover_stored:
        raise AppError.from_key("not_found", status=404)
    return files.serve_image(files.open_path(settings.files_dir, project.cover_stored), project.cover_ext)


@router.post("/projects/{project_id}/pm")
def set_pm(project_id: int, body: PmIn, request: Request, db: Session = Depends(get_db),
           ctx: PermittedContext = Depends(require_permission("projects.create"))) -> dict:
    """Đặt hoặc đổi PM/SM phụ trách (chỉ QT). Gán luôn vai trò PM/SM ở dự án; không tự gỡ PM cũ."""
    project = svc.set_pm(db, ctx.auth.user, project_id, body.user_id, version=body.version, ip=_ip(request))
    return {"project": svc.project_out(project, db, ctx.access)}


@router.get("/user-lookup")
def user_lookup(q: str | None = Query(None, max_length=100), db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(require_permission("projects.create"))) -> dict:
    """Gợi ý người đang hoạt động để chọn PM/SM (chỉ id, tên, email)."""
    return {"items": svc.lookup_users(db, q)}
