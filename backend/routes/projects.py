"""Danh sách dự án người dùng được thấy (bản tối thiểu của spec 001; spec 002 thêm tạo và sửa dự án)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..models import Project
from ..pagination import PageParams, like_pattern, page_params, paginate
from ..permissions import load_access, require_project_visible, visible_project_ids

router = APIRouter()


def project_out(p: Project) -> dict:
    return {"id": p.id, "code": p.code, "name": p.name}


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
    return {"items": [project_out(p) for p in rows], "total": total, "page": params.page,
            "page_size": params.page_size}


@router.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Dự án không thấy được trả 404, không phân biệt với dự án không tồn tại."""
    access = load_access(db, ctx.user)
    return {"project": project_out(require_project_visible(db, access, project_id))}
