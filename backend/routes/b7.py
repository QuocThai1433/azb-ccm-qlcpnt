"""B7: hồ sơ quyết toán và đóng dự án (spec 011). Xem cần `reports.view` hoặc quyền lập hồ sơ (`b7.draft`, kế toán)."""
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..deps import get_db
from ..errors import AppError
from ..services import b7 as svc
from ..services.common import not_found
from .pctx import PCtx, project_ctx

router = APIRouter()


class SettlementIn(BaseModel):
    settle_value: int | float | str | None = None
    settle_date: str | None = None
    lessons: str | None = Field(default=None, max_length=4000)
    note: str | None = Field(default=None, max_length=1000)
    version: int | None = None


class ApproveIn(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)
    loss_reason: str | None = Field(default=None, max_length=2000)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


def _view(c: PCtx) -> None:
    if not svc.can_view(c.access, c.project):
        raise AppError.from_key("forbidden", status=403)


def _get(c: PCtx, db: Session):
    _view(c)
    s = svc.get_settlement(db, c.project.id)
    if s is None:
        raise not_found()
    return s


@router.get("/projects/{project_id}/settlement")
def get_settlement(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    return svc.overview(db, c.project, c.access)


@router.post("/projects/{project_id}/settlement")
def create(body: SettlementIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    s = svc.create(db, c.user, c.access, c.project, body.model_dump(exclude={"version"}, exclude_unset=True), c.ip)
    return {"id": s.id}


@router.patch("/projects/{project_id}/settlement")
def patch(body: SettlementIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    s = svc.update(db, c.user, c.access, c.project, _get(c, db), body.model_dump(exclude={"version"}, exclude_unset=True), body.version, c.ip)
    return {"id": s.id, "version": s.version}


@router.post("/projects/{project_id}/settlement/submit")
def submit(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.submit(db, c.user, c.access, c.project, _get(c, db), c.ip).status}


@router.post("/projects/{project_id}/settlement/approve-pm")
def approve_pm(body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.approve_pm(db, c.user, c.access, c.project, _get(c, db), body.comment, body.loss_reason, c.ip).status}


@router.post("/projects/{project_id}/settlement/approve-final")
def approve_final(body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    s = svc.approve_final(db, c.user, c.access, c.project, _get(c, db), body.comment, body.loss_reason, c.ip)
    return {"status": s.status, "project_status": c.project.status}


@router.post("/projects/{project_id}/settlement/reject")
def reject(body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.reject(db, c.user, c.access, c.project, _get(c, db), body.reason, c.ip).status}


@router.get("/projects/{project_id}/settlement/export")
def export(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    s = _get(c, db)
    return Response(content=svc.export_xlsx(db, c.project, c.access, s, c.user),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="quyet-toan.xlsx"'})
