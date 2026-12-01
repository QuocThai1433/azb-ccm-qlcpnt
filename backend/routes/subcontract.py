"""Hợp đồng và phụ lục hợp đồng thầu phụ (spec 016). Quyền: `contract.view`, `.edit`, `.submit`, `.attach` (spec 000 mục 7)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..services import files, imports_common
from ..services import subcontract as svc
from .pctx import PCtx, project_ctx

router = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ScIn(BaseModel):
    parent_id: int | None = None
    doc_date: str | None = None
    package: str | None = None
    content: str | None = None
    fields: list[str] | None = None
    works: list[str] | None = None
    contract_type: str | None = None
    partner_id: int | None = None
    account_id: int | None = None
    signer_name: str | None = None
    signer_title: str | None = None
    auth_no: str | None = None
    auth_date: str | None = None
    currency: str | None = None
    by_actual: bool | None = None
    tax_code: str | None = None
    warranty_pct: str | float | int | None = None
    warranty_months: int | str | None = None
    adjustment: str | int | None = None
    can_pay: bool | None = None
    adjust_terms: bool | None = None
    process_id: int | None = None
    version: int | None = None


class CcmIn(BaseModel):
    handling_dept: str | None = None
    received_date: str | None = None
    from_date: str | None = None
    to_date: str | None = None
    hardcopy_note: str | None = None
    distribution: str | None = None
    distribution_date: str | None = None


class LineIn(BaseModel):
    seq: str | None = None
    item: str | None = None
    unit: str | None = None
    qty: str | int | float | None = None
    price: str | int | None = None
    formula: str | None = None
    version: int | None = None


class TermIn(BaseModel):
    method: str | None = None
    percent: str | int | float | None = None
    days: int | str | None = None
    guarantee: bool | None = None
    version: int | None = None


class RemoveIn(BaseModel):
    reason: str | None = None


class SubmitIn(BaseModel):
    assignees: dict[int, int] = {}


def _data(body: BaseModel) -> dict:
    d = body.model_dump(exclude_unset=True)
    d.pop("version", None)
    return d


def _detail(db: Session, c: PCtx, sc_id: int) -> dict:
    sc = svc.get_sc(db, c.project.id, sc_id)
    return {"item": svc.sc_out(db, sc, detail=True)}


@router.get("/projects/{project_id}/subcontracts")
def list_items(kind: str | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.view")
    return {"items": svc.list_items(db, c.project.id, kind), "can_edit": c.has("contract.edit"), "can_submit": c.has("contract.submit"),
            "can_attach": c.has("contract.attach")}


@router.get("/projects/{project_id}/subcontracts/partner-options")
def partner_options(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    return {"items": svc.partner_options(db, c.project.id)}


@router.get("/projects/{project_id}/subcontracts/import-template")
def import_template(c: PCtx = Depends(project_ctx)) -> Response:
    c.require("contract.view")
    return Response(content=imports_common.build_template(svc.lines_spec(None)), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="mau-bang-don-gia.xlsx"'})


@router.post("/projects/{project_id}/subcontracts")
def create(body: ScIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    sc = svc.create(db, c.user, c.access, c.project, _data(body), c.ip)
    return _detail(db, c, sc.id)


@router.get("/projects/{project_id}/subcontracts/{sc_id}")
def get_one(sc_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.view")
    return {**_detail(db, c, sc_id), "can_edit": c.has("contract.edit"), "can_submit": c.has("contract.submit"),
            "can_attach": c.has("contract.attach"), "me": c.user.id, "is_admin": c.access.is_admin}


@router.patch("/projects/{project_id}/subcontracts/{sc_id}")
def update(sc_id: int, body: ScIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.update(db, c.user, c.access, c.project, sc_id, _data(body), body.version, c.ip)
    return _detail(db, c, sc_id)


@router.patch("/projects/{project_id}/subcontracts/{sc_id}/ccm")
def update_ccm(sc_id: int, body: CcmIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.attach")
    svc.update_ccm(db, c.user, c.project, sc_id, _data(body), c.ip)
    return _detail(db, c, sc_id)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/remove")
def remove(sc_id: int, body: RemoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.remove(db, c.user, c.access, c.project, sc_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/subcontracts/{sc_id}/lines")
def add_line(sc_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.add_line(db, c.user, c.access, c.project, sc_id, _data(body), c.ip)
    return _detail(db, c, sc_id)


@router.patch("/projects/{project_id}/subcontracts/{sc_id}/lines/{line_id}")
def update_line(sc_id: int, line_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.update_line(db, c.user, c.access, c.project, sc_id, line_id, _data(body), body.version, c.ip)
    return _detail(db, c, sc_id)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/lines/{line_id}/remove")
def remove_line(sc_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.remove_line(db, c.user, c.access, c.project, sc_id, line_id, c.ip)
    return _detail(db, c, sc_id)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/import")
def import_lines(sc_id: int, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    c.require("contract.edit")
    sc = svc.get_sc(db, c.project.id, sc_id)
    return imports_common.run(db, c.user, svc.lines_spec(sc), project_id=c.project.id, filename=file.filename, data=files.read_upload(file),
                              mode=mode, expected_sha256=expected_sha256, files_dir=settings.files_dir, ip=c.ip,
                              guard=svc.import_guard(db, c.user, c.access, c.project, sc))


@router.post("/projects/{project_id}/subcontracts/{sc_id}/terms")
def add_term(sc_id: int, body: TermIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.add_term(db, c.user, c.access, c.project, sc_id, _data(body), c.ip)
    return _detail(db, c, sc_id)


@router.patch("/projects/{project_id}/subcontracts/{sc_id}/terms/{term_id}")
def update_term(sc_id: int, term_id: int, body: TermIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.update_term(db, c.user, c.access, c.project, sc_id, term_id, _data(body), body.version, c.ip)
    return _detail(db, c, sc_id)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/terms/{term_id}/remove")
def remove_term(sc_id: int, term_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.edit")
    svc.remove_term(db, c.user, c.access, c.project, sc_id, term_id, c.ip)
    return _detail(db, c, sc_id)


@router.get("/projects/{project_id}/subcontracts/{sc_id}/approvers")
def approvers(sc_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.submit")
    return svc.approvers(db, c.project, svc.get_sc(db, c.project.id, sc_id))


@router.post("/projects/{project_id}/subcontracts/{sc_id}/submit")
def submit(sc_id: int, body: SubmitIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("contract.submit")
    svc.submit(db, c.user, c.project, sc_id, body.assignees, c.ip)
    return _detail(db, c, sc_id)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/docs")
def add_doc(sc_id: int, file: UploadFile = File(...), kind: str = Form("TAI_LIEU"), c: PCtx = Depends(project_ctx),
            db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    c.require("contract.attach" if kind == "DA_KY" else "contract.edit")
    svc.add_doc(db, c.user, c.access, c.project, sc_id, kind, file.filename, files.read_upload(file), settings.files_dir, c.ip)
    return _detail(db, c, sc_id)


@router.get("/projects/{project_id}/subcontracts/{sc_id}/docs/{att_id}/download")
def download_doc(sc_id: int, att_id: int, view: bool = False, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
                 settings: Settings = Depends(get_settings)) -> FileResponse:
    c.require("contract.view")
    a = svc.doc_for_download(db, c.project, sc_id, att_id)
    return files.serve(files.open_path(settings.files_dir, a.stored_name), a.original_name, view)


@router.post("/projects/{project_id}/subcontracts/{sc_id}/docs/{att_id}/remove")
def remove_doc(sc_id: int, att_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _, a = svc._doc(db, c.project, sc_id, att_id)
    c.require("contract.attach" if a.kind == "DA_KY" else "contract.edit")
    svc.remove_doc(db, c.user, c.access, c.project, sc_id, att_id, c.ip)
    return _detail(db, c, sc_id)
