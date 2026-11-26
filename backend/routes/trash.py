"""Thùng rác: xem các mục đã xoá và khôi phục. Không có nút xoá vĩnh viễn (R7)."""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..errors import AppError
from ..pagination import PageParams, page_params
from ..permissions import can, load_access, require_project_visible
from ..services import trash as svc

router = APIRouter()


@router.get("/trash")
def list_trash(project_id: int | None = None, q: str | None = Query(None, max_length=100),
               params: PageParams = Depends(page_params), db: Session = Depends(get_db),
               ctx: AuthContext = Depends(require_user)) -> dict:
    """Theo dự án (người dùng phải thấy dự án đó). Không chọn dự án thì chỉ QT và người sửa danh mục chuẩn xem được."""
    access = load_access(db, ctx.user)
    if project_id is not None:
        require_project_visible(db, access, project_id)
    elif not (access.is_admin or can(access, "catalog.edit")):   # người sửa danh mục chuẩn xem được mục chuẩn đã xoá
        raise AppError.from_key("project_needed", status=422, fields={"project_id": "Chọn dự án."})
    items, total = svc.list_trash(db, access, params, project_id, q)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}


@router.post("/trash/{type_name}/{obj_id}/restore")
def restore(type_name: str, obj_id: int, request: Request, db: Session = Depends(get_db),
            ctx: AuthContext = Depends(require_user)) -> dict:
    access = load_access(db, ctx.user)
    ip = request.client.host if request.client else None
    obj = svc.restore(db, ctx.user, access, type_name, obj_id, ip)
    return {"ok": True, "type": type_name, "id": obj.id}
