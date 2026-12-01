"""Quyết toán hợp đồng thầu phụ (spec 018). Dùng chung quyền thanh toán: `payment.view` (xem), `payment.edit` (lập, sửa),
`payment.submit` (gửi duyệt); bản quyết toán đã ký do phòng CCM đính kèm (`contract.attach`)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..services import contract_settlement as svc
from ..services import files
from .pctx import PCtx, project_ctx

router = APIRouter()


class QtIn(BaseModel):
    contract_id: int | None = None
    doc_date: str | None = None
    signer_name: str | None = None
    signer_title: str | None = None
    auth_no: str | None = None
    auth_date: str | None = None
    guarantee: bool | None = None
    warranty_start: str | None = None
    process_id: int | None = None
    note: str | None = None
    version: int | None = None


class LineIn(BaseModel):
    seq: str | None = None
    item: str | None = None
    unit: str | None = None
    cqty: str | int | float | None = None
    price: str | int | None = None
    wqty: str | int | float | None = None
    formula: str | None = None
    note: str | None = None
    version: int | None = None


class RemoveIn(BaseModel):
    reason: str | None = None


class SubmitIn(BaseModel):
    assignees: dict[int, int] = {}


def _data(body: BaseModel) -> dict:
    d = body.model_dump(exclude_unset=True)
    d.pop("version", None)
    return d


def _qt(db: Session, c: PCtx, qt_id: int) -> svc.ContractSettlement:
    return svc.get_qt(db, c.project.id, qt_id)


def _detail(db: Session, c: PCtx, qt_id: int) -> dict:
    return {"item": svc.qt_out(db, _qt(db, c, qt_id), detail=True)}


@router.get("/projects/{project_id}/settlements")
def list_items(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    return {"items": svc.list_items(db, c.project.id), "can_create": c.has("payment.edit")}


@router.get("/projects/{project_id}/settlements/options")
def options(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    return svc.options(db, c.project)


@router.post("/projects/{project_id}/settlements")
def create(body: QtIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    q = svc.create(db, c.user, c.access, c.project, _data(body), c.ip)
    return _detail(db, c, q.id)


@router.get("/projects/{project_id}/settlements/{qt_id}")
def get_one(qt_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    return {**_detail(db, c, qt_id), "can_edit": c.has("payment.edit"), "can_submit": c.has("payment.submit"), "can_attach": c.has("contract.attach"),
            "me": c.user.id, "is_admin": c.access.is_admin}


@router.patch("/projects/{project_id}/settlements/{qt_id}")
def update(qt_id: int, body: QtIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.update(db, c.user, c.access, c.project, qt_id, _data(body), body.version, c.ip)
    return _detail(db, c, qt_id)


@router.post("/projects/{project_id}/settlements/{qt_id}/remove")
def remove(qt_id: int, body: RemoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.remove(db, c.user, c.access, c.project, qt_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/settlements/{qt_id}/lines")
def add_line(qt_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.add_line(db, c.user, c.access, c.project, qt_id, _data(body), c.ip)
    return _detail(db, c, qt_id)


@router.patch("/projects/{project_id}/settlements/{qt_id}/lines/{line_id}")
def update_line(qt_id: int, line_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.update_line(db, c.user, c.access, c.project, qt_id, line_id, _data(body), body.version, c.ip)
    return _detail(db, c, qt_id)


@router.post("/projects/{project_id}/settlements/{qt_id}/lines/{line_id}/remove")
def remove_line(qt_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.remove_line(db, c.user, c.access, c.project, qt_id, line_id, c.ip)
    return _detail(db, c, qt_id)


@router.post("/projects/{project_id}/settlements/{qt_id}/load-bill")
def load_bill(qt_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.edit")
    svc.load_bill(db, c.user, c.access, c.project, qt_id, c.ip)
    return _detail(db, c, qt_id)


@router.get("/projects/{project_id}/settlements/{qt_id}/approvers")
def approvers(qt_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.submit")
    return svc.approvers(db, c.project, _qt(db, c, qt_id))


@router.post("/projects/{project_id}/settlements/{qt_id}/submit")
def submit(qt_id: int, body: SubmitIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.submit")
    svc.submit(db, c.user, c.project, qt_id, body.assignees, c.ip)
    return _detail(db, c, qt_id)


@router.post("/projects/{project_id}/settlements/{qt_id}/docs")
def add_doc(qt_id: int, file: UploadFile = File(...), kind: str = Form("TAI_LIEU"), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
            settings: Settings = Depends(get_settings)) -> dict:
    c.require("contract.attach" if kind == "DA_KY" else "payment.edit")
    svc.add_doc(db, c.user, c.access, c.project, qt_id, kind, file.filename, files.read_upload(file), settings.files_dir, c.ip)
    return _detail(db, c, qt_id)


@router.get("/projects/{project_id}/settlements/{qt_id}/docs/{att_id}/download")
def download_doc(qt_id: int, att_id: int, view: bool = False, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)) -> FileResponse:
    c.require("payment.view")
    a = svc.doc_for_download(db, c.project, qt_id, att_id)
    return files.serve(files.open_path(settings.files_dir, a.stored_name), a.original_name, view)


@router.post("/projects/{project_id}/settlements/{qt_id}/docs/{att_id}/remove")
def remove_doc(qt_id: int, att_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _, a = svc._doc(db, c.project, qt_id, att_id)
    c.require("contract.attach" if a.kind == "DA_KY" else "payment.edit")
    svc.remove_doc(db, c.user, c.access, c.project, qt_id, att_id, c.ip)
    return _detail(db, c, qt_id)
