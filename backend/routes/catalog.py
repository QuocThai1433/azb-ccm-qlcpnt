"""Danh mục mã chi phí chuẩn của công ty (spec 002 mục 3). Chỉ QT và TP/NV của P.CCM (`catalog.edit`)."""
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..cost_codes import UNITS
from ..deps import get_db
from ..errors import AppError
from ..models import CostCodeTemplate
from ..permissions import PermittedContext, require_permission
from ..services import catalog as view
from ..services import code_tree as ct
from ..services import trash

router = APIRouter()
editor = require_permission("catalog.edit")
Model = CostCodeTemplate


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class NodeCreateIn(BaseModel):
    parent_id: int | None = None
    code: str = Field(max_length=60)
    name: str = Field(max_length=400)
    unit: str | None = Field(default=None, max_length=40)
    sort_order: int | None = None
    allow_out_of_range: bool = False      # chỉ QT được bật: cho mã cấp 1 ngoài dải 10–80


class NodeUpdateIn(BaseModel):
    """Chỉ trường được gửi mới đổi. `parent_id: null` nghĩa là chuyển thành nút gốc (cấp 1)."""

    code: str | None = Field(default=None, max_length=60)
    name: str | None = Field(default=None, max_length=400)
    parent_id: int | None = None
    unit: str | None = Field(default=None, max_length=40)
    sort_order: int | None = None
    version: int | None = None
    allow_out_of_range: bool = False


class VersionIn(BaseModel):
    version: int | None = None


class TrashIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class DepartmentsIn(BaseModel):
    department_ids: list[int] = Field(default_factory=list, max_length=30)


def _allow_out_of_range(requested: bool, ctx: PermittedContext) -> bool:
    if requested and not ctx.access.is_admin:
        raise AppError.from_key("forbidden", status=403)
    return requested


def _node(db: Session, node_id: int) -> dict:
    return next(n for n in view.tree_out(db, Model) if n["id"] == node_id)


@router.get("/cost-code-catalog")
def list_catalog(include_inactive: bool = Query(True), db: Session = Depends(get_db),
                 ctx: PermittedContext = Depends(editor)) -> dict:
    return {"items": view.tree_out(db, Model, include_inactive=include_inactive), "units": list(UNITS)}


@router.post("/cost-code-catalog")
def create_node(body: NodeCreateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    row = ct.create_node(db, ctx.auth.user, Model, project_id=None, parent_id=body.parent_id, code=body.code,
                         name=body.name, unit=body.unit, sort_order=body.sort_order, ip=_ip(request),
                         allow_out_of_range=_allow_out_of_range(body.allow_out_of_range, ctx))
    return {"node": _node(db, row.id)}


@router.patch("/cost-code-catalog/{node_id}")
def update_node(node_id: int, body: NodeUpdateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    sent = body.model_fields_set - {"version", "allow_out_of_range"}
    changes = {k: getattr(body, k) for k in sent}
    row = ct.update_node(db, ctx.auth.user, Model, node_id, project_id=None, version=body.version, ip=_ip(request),
                         allow_out_of_range=_allow_out_of_range(body.allow_out_of_range, ctx), **changes)
    return {"node": _node(db, row.id)}


@router.post("/cost-code-catalog/{node_id}/deactivate")
def deactivate(node_id: int, body: VersionIn, request: Request, db: Session = Depends(get_db),
               ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_active(db, ctx.auth.user, Model, node_id, False, project_id=None, version=body.version, ip=_ip(request))
    return {"node": _node(db, node_id)}


@router.post("/cost-code-catalog/{node_id}/activate")
def activate(node_id: int, body: VersionIn, request: Request, db: Session = Depends(get_db),
             ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_active(db, ctx.auth.user, Model, node_id, True, project_id=None, version=body.version, ip=_ip(request))
    return {"node": _node(db, node_id)}


@router.post("/cost-code-catalog/{node_id}/trash")
def move_to_trash(node_id: int, body: TrashIn, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(editor)) -> dict:
    ct.get_row(db, Model, node_id)                                  # 404 nếu không có
    trash.soft_delete(db, ctx.auth.user, "catalog_code", node_id, body.reason, _ip(request))
    return {"ok": True}


@router.put("/cost-code-catalog/{node_id}/departments")
def set_departments(node_id: int, body: DepartmentsIn, request: Request, db: Session = Depends(get_db),
                    ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_departments(db, ctx.auth.user, Model, node_id, body.department_ids, project_id=None, ip=_ip(request))
    return {"node": _node(db, node_id)}
