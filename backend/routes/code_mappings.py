"""Ánh xạ mã nguồn sang mã chi phí của dự án (spec 002 mục 5). Đọc theo phạm vi code; ghi cần `codes.edit`."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..cost_codes import SOURCES
from ..deps import get_db
from ..permissions import PermittedContext, load_access, require_permission, require_project_visible
from ..services import code_mappings as svc

router = APIRouter()
editor = require_permission("codes.edit", "project_id")


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class MappingIn(BaseModel):
    source: str = Field(max_length=40)
    source_code: str = Field(max_length=100)
    project_code_id: int


class MappingUpdateIn(BaseModel):
    source: str | None = Field(default=None, max_length=40)
    source_code: str | None = Field(default=None, max_length=100)
    project_code_id: int | None = None
    version: int | None = None


@router.get("/code-mapping-sources")
def sources(ctx: AuthContext = Depends(require_user)) -> dict:
    return {"items": [{"key": k, "name": v} for k, v in SOURCES.items()]}


@router.get("/projects/{project_id}/code-mappings")
def list_mappings(project_id: int, source: str | None = Query(None, max_length=40), q: str | None = Query(None, max_length=100),
                  db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    access = load_access(db, ctx.user)
    require_project_visible(db, access, project_id)
    return {"items": svc.list_mappings(db, project_id, access, source, q)}


def _one(db: Session, project_id: int, mapping_id: int, access) -> dict:
    return next(m for m in svc.list_mappings(db, project_id, access) if m["id"] == mapping_id)


@router.post("/projects/{project_id}/code-mappings")
def add(project_id: int, body: MappingIn, request: Request, db: Session = Depends(get_db),
        ctx: PermittedContext = Depends(editor)) -> dict:
    row = svc.add_mapping(db, ctx.auth.user, project_id, body.source, body.source_code, body.project_code_id, _ip(request))
    return {"mapping": _one(db, project_id, row.id, ctx.access)}


@router.patch("/projects/{project_id}/code-mappings/{mapping_id}")
def update(project_id: int, mapping_id: int, body: MappingUpdateIn, request: Request, db: Session = Depends(get_db),
           ctx: PermittedContext = Depends(editor)) -> dict:
    changes = {k: getattr(body, k) for k in body.model_fields_set - {"version"}}
    row = svc.update_mapping(db, ctx.auth.user, project_id, mapping_id, version=body.version, ip=_ip(request), **changes)
    return {"mapping": _one(db, project_id, row.id, ctx.access)}


@router.post("/projects/{project_id}/code-mappings/{mapping_id}/remove")
def remove(project_id: int, mapping_id: int, request: Request, db: Session = Depends(get_db),
           ctx: PermittedContext = Depends(editor)) -> dict:
    svc.remove_mapping(db, ctx.auth.user, project_id, mapping_id, _ip(request))
    return {"ok": True}
