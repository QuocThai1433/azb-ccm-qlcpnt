"""B1: Rev ngân sách (spec 004). Xem cần quyền `reports.view` (DT không thấy Rev)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import Settings
from ..cost_codes import IMPORT_MAX_BYTES
from ..deps import get_db, get_settings
from ..errors import AppError
from ..services import b1 as svc
from ..services import b1_extra, imports_common
from .pctx import PCtx, project_ctx

router = APIRouter()


class CreateIn(BaseModel):
    source: str = "blank"


class LineIn(BaseModel):
    project_code_id: int
    amount: int | float | str
    note: str | None = Field(default=None, max_length=500)
    version: int | None = None


class ConfirmIn(BaseModel):
    department_id: int
    decision: str
    comment: str | None = Field(default=None, max_length=2000)


class ApproveIn(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)
    loss_reason: str | None = Field(default=None, max_length=2000)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


def _view(c: PCtx) -> None:
    c.require("reports.view")


@router.get("/projects/{project_id}/revs")
def list_revs(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    from sqlalchemy import select
    from ..models import Rev
    revs = list(db.scalars(select(Rev).where(Rev.project_id == c.project.id, Rev.deleted_at.is_(None)).order_by(Rev.number)))
    cur = svc.shown_rev(db, c.project.id)
    # Lý do chưa lập được Rev, để giao diện nói rõ thay vì im lặng.
    if not c.has("b1.draft"):
        create_hint = "Tài khoản của bạn chưa có quyền lập Rev ở dự án này (chỉ QS lập)."
    elif c.project.status == "BAN_GIAO":
        create_hint = "Dự án đang ở bước Bàn giao. PM/SM cần nhận bàn giao ở B0 thì mới lập và tải ngân sách lên được."
    elif c.project.status != "LAP_NGAN_SACH":
        create_hint = "Dự án không còn ở bước Lập ngân sách. Thay đổi ngân sách sau khi duyệt đi qua B5 (đợt sau)."
    elif svc.open_rev(db, c.project.id) is not None:
        create_hint = "Dự án đang có một Rev chưa duyệt."
    else:
        create_hint = None
    return {"create_hint": create_hint, "project_status": c.project.status, "items": [{"id": r.id, "number": r.number, "status": r.status, "status_name": svc.STATUS_NAMES[r.status]} for r in revs],
            "current": svc.view(db, c.project, c.access, cur) if cur else None,
            "can_create": c.has("b1.draft") and c.project.status == "LAP_NGAN_SACH" and svc.open_rev(db, c.project.id) is None}


@router.post("/projects/{project_id}/revs")
def create(body: CreateIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    rev = svc.create_rev(db, c.user, c.access, c.project, body.source, c.ip)
    return {"id": rev.id, "number": rev.number}


def _rev(c: PCtx, db: Session, rev_id: int):
    _view(c)
    return svc.get_rev(db, c.project.id, rev_id)


@router.get("/projects/{project_id}/revs/{rev_id}")
def get_rev(rev_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"rev": svc.view(db, c.project, c.access, _rev(c, db, rev_id))}


@router.put("/projects/{project_id}/revs/{rev_id}/lines")
def put_line(rev_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    l = svc.set_line(db, c.user, c.access, c.project, _rev(c, db, rev_id), body.project_code_id, body.amount, body.note, body.version, c.ip)
    return {"id": l.id, "amount": l.amount, "version": l.version}


@router.post("/projects/{project_id}/revs/{rev_id}/lines/{line_id}/remove")
def remove_line(rev_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_line(db, c.user, c.access, c.project, _rev(c, db, rev_id), line_id, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/revs/{rev_id}/submit")
def submit(rev_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.submit(db, c.user, c.access, c.project, _rev(c, db, rev_id), c.ip).status}


@router.post("/projects/{project_id}/revs/{rev_id}/confirm")
def confirm(rev_id: int, body: ConfirmIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    r = svc.confirm(db, c.user, c.access, c.project, _rev(c, db, rev_id), body.department_id, body.decision, body.comment, c.ip)
    return {"status": r.status}


@router.post("/projects/{project_id}/revs/{rev_id}/approve-pm")
def approve_pm(rev_id: int, body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.approve_pm(db, c.user, c.access, c.project, _rev(c, db, rev_id), body.comment, body.loss_reason, c.ip).status}


@router.post("/projects/{project_id}/revs/{rev_id}/approve-final")
def approve_final(rev_id: int, body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.approve_final(db, c.user, c.access, c.project, _rev(c, db, rev_id), body.comment, body.loss_reason, c.ip).status}


@router.post("/projects/{project_id}/revs/{rev_id}/reject")
def reject(rev_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.reject(db, c.user, c.access, c.project, _rev(c, db, rev_id), body.reason, c.ip).status}


@router.get("/projects/{project_id}/revs/{rev_id}/export")
def export(rev_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    rev = _rev(c, db, rev_id)
    return Response(content=svc.export_xlsx(db, c.project, c.access, rev, c.user),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="rev{rev.number:02d}.xlsx"'})


@router.post("/projects/{project_id}/revs/{rev_id}/import")
def import_lines(rev_id: int, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    rev = _rev(c, db, rev_id)
    try:
        data = file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()

    def guard():
        svc._editable_draft(db, c.access, c.project, rev)

    return imports_common.run(db, c.user, b1_extra.rev_spec(c.project.id, rev.id), project_id=c.project.id, filename=file.filename, data=data,
                              mode=mode, expected_sha256=expected_sha256, files_dir=settings.files_dir, ip=c.ip, guard=guard)


@router.get("/projects/{project_id}/rev-import-template")
def template(c: PCtx = Depends(project_ctx)) -> Response:
    _view(c)
    return Response(content=imports_common.build_template(b1_extra.rev_spec(c.project.id, 0)),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="mau-rev.xlsx"'})


_ = AppError
