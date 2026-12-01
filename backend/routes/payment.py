"""Thanh toán (spec 017). Quyền: `payment.view`, `payment.edit`, `payment.submit`, `payment.mh` (mua hàng tập trung); spec 000 mục 7."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..errors import AppError
from ..services import files, imports_common
from ..services import payment as svc
from .pctx import PCtx, project_ctx

router = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class PayIn(BaseModel):
    kind: str | None = None
    pay_date: str | None = None
    package: str | None = None
    contract_id: int | None = None
    partner_id: int | None = None
    custodian_user_id: int | None = None
    works: list[str] | None = None
    pay_type: str | None = None
    process_id: int | None = None
    note: str | None = None
    advance: str | int | None = None
    recoup: str | int | None = None
    prev_total: str | int | None = None
    request_no: int | str | None = None
    version: int | None = None


class LineIn(BaseModel):
    seq: str | None = None
    item: str | None = None
    unit: str | None = None
    cqty: str | int | float | None = None
    price: str | int | None = None
    wqty: str | int | float | None = None
    formula: str | None = None
    amount: str | int | None = None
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


def _need_edit(c: PCtx, kind: str) -> None:
    c.require("payment.mh" if kind == "MH" else "payment.edit")


def _need_submit(c: PCtx, kind: str) -> None:
    c.require("payment.mh" if kind == "MH" else "payment.submit")


def _flags(c: PCtx, kind: str) -> dict:
    mh = kind == "MH"
    return {"can_edit": c.has("payment.mh" if mh else "payment.edit"), "can_submit": c.has("payment.mh" if mh else "payment.submit"),
            "can_notice": c.has("payment.submit")}


def _pay(db: Session, c: PCtx, pay_id: int) -> svc.Payment:
    return svc.get_pay(db, c.project.id, pay_id)


def _detail(db: Session, c: PCtx, pay_id: int) -> dict:
    return {"item": svc.pay_out(db, _pay(db, c, pay_id), detail=True)}


@router.get("/projects/{project_id}/payments")
def list_items(kind: str | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    return {"items": svc.list_items(db, c.project.id, kind), "can_create": {"NTP": c.has("payment.edit"), "BCH": c.has("payment.edit"), "MH": c.has("payment.mh")}}


@router.get("/projects/{project_id}/payments/options")
def options(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    return svc.options(db, c.project)


@router.get("/projects/{project_id}/payments/import-template")
def import_template(kind: str = "NTP", c: PCtx = Depends(project_ctx)) -> Response:
    c.require("payment.view")
    if kind not in svc.KIND_NAMES:
        raise AppError.from_key("not_found", status=404)
    return Response(content=imports_common.build_template(svc.lines_spec(None, kind)), media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="mau-thanh-toan-{kind.lower()}.xlsx"'})


@router.post("/projects/{project_id}/payments")
def create(body: PayIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, (body.kind or "NTP").upper())
    p = svc.create(db, c.user, c.access, c.project, _data(body), c.ip)
    return _detail(db, c, p.id)


@router.get("/projects/{project_id}/payments/{pay_id}")
def get_one(pay_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("payment.view")
    p = _pay(db, c, pay_id)
    return {**_detail(db, c, pay_id), **_flags(c, p.kind), "me": c.user.id, "is_admin": c.access.is_admin}


@router.patch("/projects/{project_id}/payments/{pay_id}")
def update(pay_id: int, body: PayIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.update(db, c.user, c.access, c.project, pay_id, _data(body), body.version, c.ip)
    return _detail(db, c, pay_id)


@router.post("/projects/{project_id}/payments/{pay_id}/remove")
def remove(pay_id: int, body: RemoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.remove(db, c.user, c.access, c.project, pay_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/payments/{pay_id}/lines")
def add_line(pay_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.add_line(db, c.user, c.access, c.project, pay_id, _data(body), c.ip)
    return _detail(db, c, pay_id)


@router.patch("/projects/{project_id}/payments/{pay_id}/lines/{line_id}")
def update_line(pay_id: int, line_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.update_line(db, c.user, c.access, c.project, pay_id, line_id, _data(body), body.version, c.ip)
    return _detail(db, c, pay_id)


@router.post("/projects/{project_id}/payments/{pay_id}/lines/{line_id}/remove")
def remove_line(pay_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.remove_line(db, c.user, c.access, c.project, pay_id, line_id, c.ip)
    return _detail(db, c, pay_id)


@router.post("/projects/{project_id}/payments/{pay_id}/load-bill")
def load_bill(pay_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_edit(c, _pay(db, c, pay_id).kind)
    svc.load_bill(db, c.user, c.access, c.project, pay_id, c.ip)
    return _detail(db, c, pay_id)


@router.post("/projects/{project_id}/payments/{pay_id}/import")
def import_lines(pay_id: int, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    p = _pay(db, c, pay_id)
    _need_edit(c, p.kind)
    return imports_common.run(db, c.user, svc.lines_spec(p, p.kind), project_id=c.project.id, filename=file.filename, data=files.read_upload(file),
                              mode=mode, expected_sha256=expected_sha256, files_dir=settings.files_dir, ip=c.ip,
                              guard=svc.import_guard(db, c.user, c.access, c.project, p))


@router.get("/projects/{project_id}/payments/{pay_id}/approvers")
def approvers(pay_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    p = _pay(db, c, pay_id)
    _need_submit(c, p.kind)
    return svc.approvers(db, c.project, p)


@router.post("/projects/{project_id}/payments/{pay_id}/submit")
def submit(pay_id: int, body: SubmitIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _need_submit(c, _pay(db, c, pay_id).kind)
    svc.submit(db, c.user, c.project, pay_id, body.assignees, c.ip)
    return _detail(db, c, pay_id)


@router.post("/projects/{project_id}/payments/{pay_id}/docs")
def add_doc(pay_id: int, file: UploadFile = File(...), kind: str = Form("TAI_LIEU"), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
            settings: Settings = Depends(get_settings)) -> dict:
    p = _pay(db, c, pay_id)
    c.require("payment.submit" if kind == "THONG_BAO" else ("payment.mh" if p.kind == "MH" else "payment.edit"))
    svc.add_doc(db, c.user, c.access, c.project, pay_id, kind, file.filename, files.read_upload(file), settings.files_dir, c.ip)
    return _detail(db, c, pay_id)


@router.get("/projects/{project_id}/payments/{pay_id}/docs/{att_id}/download")
def download_doc(pay_id: int, att_id: int, view: bool = False, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)) -> FileResponse:
    c.require("payment.view")
    a = svc.doc_for_download(db, c.project, pay_id, att_id)
    return files.serve(files.open_path(settings.files_dir, a.stored_name), a.original_name, view)


@router.post("/projects/{project_id}/payments/{pay_id}/docs/{att_id}/remove")
def remove_doc(pay_id: int, att_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    p, a = svc._doc(db, c.project, pay_id, att_id)
    c.require("payment.submit" if a.kind == "THONG_BAO" else ("payment.mh" if p.kind == "MH" else "payment.edit"))
    svc.remove_doc(db, c.user, c.access, c.project, pay_id, att_id, c.ip)
    return _detail(db, c, pay_id)
