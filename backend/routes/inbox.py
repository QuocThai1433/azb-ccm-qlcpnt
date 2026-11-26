"""Việc chờ tôi: danh sách và số đếm hiện trên menu."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..permissions import load_access
from ..services import inbox as svc

router = APIRouter()


@router.get("/inbox")
def list_inbox(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    items = svc.collect(db, load_access(db, ctx.user), ctx.user)
    return {"items": items, "count": len(items)}


@router.get("/inbox/count")
def inbox_count(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    return {"count": len(svc.collect(db, load_access(db, ctx.user), ctx.user))}
