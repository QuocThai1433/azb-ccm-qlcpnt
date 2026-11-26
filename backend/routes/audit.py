"""Xem nhật ký hoạt động. Chỉ đọc: không có API sửa hay xoá nhật ký (TC11)."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import roles as R
from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..errors import AppError
from ..pagination import PageParams, page_params
from ..permissions import can, load_access
from ..services import audit as svc

router = APIRouter()


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


@router.get("/audit-log")
def list_audit_log(
    user_id: int | None = None,
    project_id: int | None = None,
    action: str | None = Query(None, max_length=60),
    object_type: str | None = Query(None, max_length=40),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    q: str | None = Query(None, max_length=100),
    params: PageParams = Depends(page_params),
    db: Session = Depends(get_db),
    ctx: AuthContext = Depends(require_user),
) -> dict:
    """QT xem toàn hệ thống; PM/SM chỉ xem nhật ký của dự án mình làm PM/SM; người khác bị từ chối."""
    access = load_access(db, ctx.user)
    if access.is_admin:
        allowed: set[int] | None = None
    else:
        allowed = {pid for pid in access.project_roles if can(access, "audit.view", pid)}
        if not allowed:
            raise AppError.from_key("forbidden", status=403)
        if project_id is not None and project_id not in allowed:
            raise AppError.from_key("not_found", status=404)  # không lộ dự án khác
    items, total = svc.list_entries(
        db, params, allowed_project_ids=allowed, user_id=user_id, project_id=project_id, action=action,
        object_type=object_type, date_from=_utc(date_from), date_to=_utc(date_to), q=q)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}
