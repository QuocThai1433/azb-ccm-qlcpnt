"""B5: phiếu đổi ngân sách và so sánh Rev (spec 010). Xem cần quyền `reports.view`."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..deps import get_db
from ..services import b5 as svc
from .pctx import PCtx, project_ctx

router = APIRouter()


class ChangeIn(BaseModel):
    kind: str | None = None
    title: str | None = Field(default=None, max_length=300)
    reason: str | None = Field(default=None, max_length=4000)
    contract_delta: int | float | str | None = None
    link_note: str | None = Field(default=None, max_length=500)
    version: int | None = None


class LineIn(BaseModel):
    project_code_id: int
    delta: int | float | str
    note: str | None = Field(default=None, max_length=500)
    version: int | None = None


class ApproveIn(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)
    loss_reason: str | None = Field(default=None, max_length=2000)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


def _change(c: PCtx, db: Session, change_id: int):
    c.require("reports.view")
    return svc.get_change(db, c.project.id, change_id)


@router.get("/projects/{project_id}/change-requests")
def list_changes(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("reports.view")
    return svc.list_view(db, c.project, c.access)


@router.post("/projects/{project_id}/change-requests")
def create(body: ChangeIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("reports.view")
    ch = svc.create(db, c.user, c.access, c.project, body.model_dump(), c.ip)
    return {"id": ch.id, "number": ch.number}


@router.get("/projects/{project_id}/change-requests/{change_id}")
def get_change(change_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"change": svc.view(db, c.project, c.access, _change(c, db, change_id))}


@router.patch("/projects/{project_id}/change-requests/{change_id}")
def patch_change(change_id: int, body: ChangeIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    ch = svc.update(db, c.user, c.access, c.project, _change(c, db, change_id), body.model_dump(exclude={"version"}, exclude_unset=True), body.version, c.ip)
    return {"id": ch.id, "version": ch.version}


@router.put("/projects/{project_id}/change-requests/{change_id}/lines")
def put_line(change_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    l = svc.set_line(db, c.user, c.access, c.project, _change(c, db, change_id), body.project_code_id, body.delta, body.note, body.version, c.ip)
    return {"id": l.id, "delta": l.delta, "version": l.version}


@router.post("/projects/{project_id}/change-requests/{change_id}/lines/{line_id}/remove")
def remove_line(change_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_line(db, c.user, c.access, c.project, _change(c, db, change_id), line_id, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/change-requests/{change_id}/discard")
def discard(change_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.discard(db, c.user, c.access, c.project, _change(c, db, change_id), c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/change-requests/{change_id}/submit")
def submit(change_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.submit(db, c.user, c.access, c.project, _change(c, db, change_id), c.ip).status}


@router.post("/projects/{project_id}/change-requests/{change_id}/approve-pm")
def approve_pm(change_id: int, body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.approve_pm(db, c.user, c.access, c.project, _change(c, db, change_id), body.comment, body.loss_reason, c.ip).status}


@router.post("/projects/{project_id}/change-requests/{change_id}/approve-final")
def approve_final(change_id: int, body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    ch = svc.approve_final(db, c.user, c.access, c.project, _change(c, db, change_id), body.comment, body.loss_reason, c.ip)
    return {"status": ch.status, "new_rev_id": ch.new_rev_id}


@router.post("/projects/{project_id}/change-requests/{change_id}/reject")
def reject(change_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.reject(db, c.user, c.access, c.project, _change(c, db, change_id), body.reason, c.ip).status}


@router.get("/projects/{project_id}/rev-compare")
def rev_compare(a: int, b: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("reports.view")
    return svc.compare_revs(db, c.project, c.access, a, b)
