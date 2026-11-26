"""Cây mã chi phí của một dự án (spec 002 mục 4). Đọc theo phạm vi code của người xem; ghi cần `codes.edit`."""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..cost_codes import UNITS
from ..deps import get_db
from ..models import ProjectCostCode
from ..permissions import PermittedContext, load_access, require_permission, require_project_visible
from ..services import catalog as view
from ..services import code_tree as ct
from ..services import trash
from .catalog import DepartmentsIn, NodeCreateIn, NodeUpdateIn, TrashIn, VersionIn

router = APIRouter()
editor = require_permission("codes.edit", "project_id")
Model = ProjectCostCode


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _node(db: Session, project_id: int, node_id: int, access) -> dict:
    return next(n for n in view.tree_out(db, Model, project_id, access) if n["id"] == node_id)


@router.get("/projects/{project_id}/cost-codes")
def list_codes(project_id: int, include_inactive: bool = Query(True), db: Session = Depends(get_db),
               ctx: AuthContext = Depends(require_user)) -> dict:
    access = load_access(db, ctx.user)
    require_project_visible(db, access, project_id)
    return {"items": view.tree_out(db, Model, project_id, access, include_inactive=include_inactive), "units": list(UNITS)}


@router.get("/projects/{project_id}/cost-codes/pickable")
def pickable_codes(project_id: int, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Nút dùng được khi nhập dữ liệu mới: đang dùng thật và trong phạm vi của người này (TC6)."""
    access = load_access(db, ctx.user)
    require_project_visible(db, access, project_id)
    return {"items": view.pickable(db, project_id, access)}


@router.get("/projects/{project_id}/cost-codes/{node_id}")
def code_detail(project_id: int, node_id: int, db: Session = Depends(get_db),
                ctx: AuthContext = Depends(require_user)) -> dict:
    access = load_access(db, ctx.user)
    require_project_visible(db, access, project_id)
    return {"node": view.node_detail(db, project_id, node_id, access)}


@router.post("/projects/{project_id}/cost-codes")
def create_code(project_id: int, body: NodeCreateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    # Nút riêng của dự án chỉ ở cấp 2 đến 4 và không có mã cấp 1 ngoài dải (allow_level1=False).
    row = ct.create_node(db, ctx.auth.user, Model, project_id=project_id, parent_id=body.parent_id, code=body.code,
                         name=body.name, unit=body.unit, sort_order=body.sort_order, is_custom=True,
                         allow_level1=False, ip=_ip(request))
    return {"node": _node(db, project_id, row.id, ctx.access)}


@router.patch("/projects/{project_id}/cost-codes/{node_id}")
def update_code(project_id: int, node_id: int, body: NodeUpdateIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    sent = body.model_fields_set - {"version", "allow_out_of_range"}
    changes = {k: getattr(body, k) for k in sent}
    row = ct.update_node(db, ctx.auth.user, Model, node_id, project_id=project_id, version=body.version,
                         allow_level1=False, ip=_ip(request), **changes)
    return {"node": _node(db, project_id, row.id, ctx.access)}


@router.post("/projects/{project_id}/cost-codes/{node_id}/deactivate")
def deactivate(project_id: int, node_id: int, body: VersionIn, request: Request, db: Session = Depends(get_db),
               ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_active(db, ctx.auth.user, Model, node_id, False, project_id=project_id, version=body.version, ip=_ip(request))
    return {"node": _node(db, project_id, node_id, ctx.access)}


@router.post("/projects/{project_id}/cost-codes/{node_id}/activate")
def activate(project_id: int, node_id: int, body: VersionIn, request: Request, db: Session = Depends(get_db),
             ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_active(db, ctx.auth.user, Model, node_id, True, project_id=project_id, version=body.version, ip=_ip(request))
    return {"node": _node(db, project_id, node_id, ctx.access)}


@router.post("/projects/{project_id}/cost-codes/{node_id}/trash")
def move_to_trash(project_id: int, node_id: int, body: TrashIn, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(editor)) -> dict:
    ct.get_row(db, Model, node_id, project_id)                      # đúng dự án, nếu không thì 404
    trash.soft_delete(db, ctx.auth.user, "project_code", node_id, body.reason, _ip(request))
    return {"ok": True}


@router.put("/projects/{project_id}/cost-codes/{node_id}/departments")
def set_departments(project_id: int, node_id: int, body: DepartmentsIn, request: Request, db: Session = Depends(get_db),
                    ctx: PermittedContext = Depends(editor)) -> dict:
    ct.set_departments(db, ctx.auth.user, Model, node_id, body.department_ids, project_id=project_id, ip=_ip(request))
    return {"node": _node(db, project_id, node_id, ctx.access)}
