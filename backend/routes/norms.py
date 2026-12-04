"""Tra cứu định mức nội bộ AZB (spec 024). Chỉ xem: ai có `qltc.view` thì xem được; nạp dữ liệu bằng lệnh `import-norms`."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..deps import get_db
from ..pagination import PageParams, page_params
from ..permissions import PermittedContext, require_permission
from ..services import norms as svc

router = APIRouter()
viewer = require_permission("qltc.view")


@router.get("/norms/tree")
def norm_tree(db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return svc.tree(db)


@router.get("/norms")
def list_norms(discipline: str | None = Query(None, max_length=10), work_type: str | None = Query(None, max_length=10),
               status: str | None = Query(None, max_length=20), q: str | None = Query(None, max_length=100),
               params: PageParams = Depends(page_params), db: Session = Depends(get_db),
               ctx: PermittedContext = Depends(viewer)) -> dict:
    items, total = svc.list_norms(db, params, discipline, work_type, status, q)
    return {"items": items, "total": total, "page": params.page, "page_size": params.page_size}


@router.get("/norms/{code:path}")
def norm_detail(code: str, db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return svc.norm_detail(db, code)
