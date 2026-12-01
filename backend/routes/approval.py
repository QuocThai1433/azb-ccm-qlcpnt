"""Quy trình duyệt dùng chung của QLTC (spec 013).

Cấu hình quy trình: `approval.config` (xem: `qltc.view`). Xử lý hồ sơ: ai là người duyệt của bước hiện tại
(kiểm trong `services/approval.decide`). Việc **gửi duyệt** do từng loại hồ sơ (014–018) gọi `approval.start`.
"""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..permissions import PermittedContext, load_access, require_permission
from ..services import approval as svc

router = APIRouter()
viewer = require_permission("qltc.view")
config = require_permission("approval.config")


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class StepIn(BaseModel):
    department: str = ""
    level: str = ""
    role: str = ""
    days: int = 1
    can_return: bool = True
    return_to_seq: int = 0


class ProcessIn(BaseModel):
    code: str | None = None
    name: str | None = None
    doc_type: str | None = None
    package: str | None = None
    active: bool | None = None
    steps: list[StepIn] | None = None
    version: int | None = None


class RemoveIn(BaseModel):
    reason: str | None = None


class DecideIn(BaseModel):
    decision: str
    comment: str | None = Field(default=None, max_length=2000)


def _data(body: ProcessIn) -> dict:
    data = body.model_dump(exclude_unset=True)
    data.pop("version", None)
    if body.steps is not None:
        data["steps"] = [s.model_dump() for s in body.steps]
    return data


@router.get("/approval/meta")
def meta(ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"doc_types": [{"code": k, "name": v} for k, v in svc.DOC_TYPES.items()],
            "roles": [{"code": k, "name": v} for k, v in svc.R.ROLE_NAMES.items() if k in svc.STEP_ROLES]}


@router.get("/approval/processes")
def list_processes(doc_type: str | None = None, package: str | None = None, include_inactive: bool = True,
                   db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"items": svc.list_processes(db, doc_type, package, include_inactive)}


@router.get("/approval/processes/{process_id}")
def get_process(process_id: int, db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"process": svc.process_detail(db, process_id)}


@router.post("/approval/processes")
def create_process(body: ProcessIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(config)) -> dict:
    p = svc.save_process(db, ctx.auth.user, None, _data(body), None, _ip(request))
    return {"process": svc.process_detail(db, p.id)}


@router.put("/approval/processes/{process_id}")
def update_process(process_id: int, body: ProcessIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(config)) -> dict:
    p = svc.save_process(db, ctx.auth.user, process_id, _data(body), body.version, _ip(request))
    return {"process": svc.process_detail(db, p.id)}


@router.post("/approval/processes/{process_id}/remove")
def remove_process(process_id: int, body: RemoveIn, request: Request, db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(config)) -> dict:
    svc.remove_process(db, ctx.auth.user, process_id, body.reason, _ip(request))
    return {"ok": True}


@router.get("/approval/pending")
def pending(db: Session = Depends(get_db), auth: AuthContext = Depends(require_user)) -> dict:
    return {"items": svc.pending_for(db, load_access(db, auth.user), auth.user)}


@router.get("/approval/instances/{instance_id}")
def instance(instance_id: int, db: Session = Depends(get_db), auth: AuthContext = Depends(require_user)) -> dict:
    return {"instance": svc.timeline(db, load_access(db, auth.user), auth.user, instance_id)}


@router.post("/approval/instances/{instance_id}/decide")
def decide(instance_id: int, body: DecideIn, request: Request, db: Session = Depends(get_db),
           auth: AuthContext = Depends(require_user)) -> dict:
    access = load_access(db, auth.user)
    svc.timeline(db, access, auth.user, instance_id)         # người không liên quan nhận 404, không lộ hồ sơ
    svc.decide(db, auth.user, access, instance_id, body.decision, body.comment, _ip(request))
    return {"instance": svc.timeline(db, access, auth.user, instance_id)}
