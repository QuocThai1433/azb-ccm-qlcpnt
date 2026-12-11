"""B0: hợp đồng, BOQ, dự toán dự thầu, tệp, lưu ý, bàn giao (spec 003)."""
from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import get_db, get_settings
from ..config import Settings
from ..errors import AppError
from ..models import Attachment, ProjectCostCode
from ..services import b0 as svc
from ..services import b0_import, files, imports_common
from .pctx import PCtx, project_ctx

router = APIRouter()


class ContractIn(BaseModel):
    number: str | None = Field(default=None, max_length=100)
    name: str | None = Field(default=None, max_length=300)
    signed_date: date | None = None
    investor: str | None = Field(default=None, max_length=300)
    value: int | float | str | None = None
    vat: float | str | None = None
    duration_days: int | None = None
    completion_date: date | None = None
    payment_terms: str | None = Field(default=None, max_length=4000)
    notes: str | None = Field(default=None, max_length=4000)
    contract_end_date: date | None = None
    liquidation_date: date | None = None
    guarantee_end_date: date | None = None
    refund: float | str | None = None
    retention: float | str | None = None
    warranty_retention: float | str | None = None
    payment: float | str | None = None
    advance_value: int | float | str | None = None
    reason: str | None = Field(default=None, max_length=2000)
    version: int | None = None


class BoqIn(BaseModel):
    parent_id: int | None = None
    seq: str | None = Field(default=None, max_length=30)
    item: str | None = Field(default=None, max_length=500)
    is_group: bool | None = None
    unit: str | None = Field(default=None, max_length=30)
    qty: float | str | None = None
    unit_price: int | float | str | None = None
    reason: str | None = Field(default=None, max_length=2000)
    version: int | None = None


class BidIn(BaseModel):
    project_code_id: int
    amount: int | float | str
    note: str | None = Field(default=None, max_length=500)
    reason: str | None = Field(default=None, max_length=2000)
    version: int | None = None


class NoteIn(BaseModel):
    content: str = Field(max_length=2000)
    level: str = "TB"
    reason: str | None = Field(default=None, max_length=2000)


class LinkIn(BaseModel):
    kinds: list[str] = Field(max_length=10)
    url: str = Field(max_length=2000)
    reason: str | None = Field(default=None, max_length=2000)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class NoNotesIn(BaseModel):
    value: bool


def _fields(body: BaseModel, drop: tuple[str, ...] = ("version",)) -> dict:
    return {k: getattr(body, k) for k in body.model_fields_set if k not in drop}


def _view(c: PCtx) -> None:
    c.require("contract_value.view")


def _read_upload(file: UploadFile) -> bytes:
    return files.read_upload(file)


def _contract_out(c) -> dict | None:
    if c is None:
        return None
    return {"id": c.id, "number": c.number, "name": c.name, "signed_date": c.signed_date.isoformat(), "investor": c.investor,
            "value": c.value, "vat": (c.vat_bp / 100) if c.vat_bp is not None else None, "duration_days": c.duration_days,
            "completion_date": c.completion_date.isoformat() if c.completion_date else None, "payment_terms": c.payment_terms,
            "notes": c.notes, "version": c.version, "advance_value": c.advance_value, "schedule": svc.contract_schedule(c),
            **{k: (getattr(c, k).isoformat() if getattr(c, k) else None) for k in ("contract_end_date", "liquidation_date", "guarantee_end_date")},
            **{key: (getattr(c, column) / 100 if getattr(c, column) is not None else None)
               for key, (column, _label) in svc.RATE_FIELDS.items()}}


def overview(db: Session, c: PCtx) -> dict:
    p = c.project
    rows = svc.boq_rows(db, p.id)
    totals = svc.boq_totals(rows)
    codes = {n.id: n for n in db.scalars(select(ProjectCostCode).where(ProjectCostCode.project_id == p.id))}
    h = svc.open_handover(db, p.id) or svc.latest_handover(db, p.id)
    contract = svc.get_contract(db, p.id)
    out = {
        "project": {"id": p.id, "code": p.code, "name": p.name, "status": p.status},
        "contract": _contract_out(contract),
        "boq": [{"id": r.id, "parent_id": r.parent_id, "level": r.level, "seq": r.seq, "item": r.item, "is_group": r.is_group,
                 "unit": r.unit, "qty_milli": r.qty_milli, "unit_price": r.unit_price, "amount": totals[r.id], "version": r.version}
                for r in rows],
        "boq_total": svc.boq_total(rows),
        "bid": [{"id": b.id, "project_code_id": b.project_code_id, "code": codes[b.project_code_id].code if b.project_code_id in codes else None,
                 "name": codes[b.project_code_id].name if b.project_code_id in codes else None, "amount": b.amount, "note": b.note,
                 "version": b.version} for b in svc.bid_rows(db, p.id)],
        "bid_total": svc.bid_total(db, p.id),
        "notes": [{"id": n.id, "content": n.content, "level": n.level, "level_name": svc.NOTE_LEVELS.get(n.level), "created_by": n.created_by,
                   "created_at": n.created_at.isoformat()} for n in svc.notes_of(db, p.id)],
        "attachments": [{"id": a.id, "kind": a.kind, "kinds": svc.kinds_of(a), "kind_name": ", ".join(svc.ATTACH_KINDS[k] for k in svc.kinds_of(a)), "name": a.original_name, "size": a.size,
                         "sha256": a.sha256, "url": a.url, "note": a.note, "created_at": a.created_at.isoformat()} for a in svc.attachments_of(db, p.id)],
        "handover": ({"id": h.id, "status": h.status, "no_notes": h.no_notes, "return_reason": h.return_reason,
                      "sent_at": h.sent_at.isoformat() if h.sent_at else None,
                      "decided_at": h.decided_at.isoformat() if h.decided_at else None} if h else
                     {"id": None, "status": "NHAP", "no_notes": False, "return_reason": None, "sent_at": None, "decided_at": None}),
        "checklist": svc.checklist(db, p), "warnings": svc.warnings(db, p),
    }
    try:
        mode = svc.edit_mode(db, p, c.access)
    except AppError:
        mode = None
    out["permissions"] = {"edit_mode": mode, "accept": c.has("b0.accept") and p.status == "BAN_GIAO",
                          "submit": mode == "draft"}
    return out


@router.get("/projects/{project_id}/b0")
def get_b0(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    return overview(db, c)


@router.post("/projects/{project_id}/contract")
def create_contract(body: ContractIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    ct = svc.create_contract(db, c.user, c.access, c.project, _fields(body), c.ip)
    return {"contract": _contract_out(ct)}


@router.patch("/projects/{project_id}/contract")
def update_contract(body: ContractIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    ct = svc.update_contract(db, c.user, c.access, c.project, _fields(body), body.version, c.ip)
    return {"contract": _contract_out(ct)}


@router.post("/projects/{project_id}/boq-lines")
def add_boq(body: BoqIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    r = svc.add_boq_line(db, c.user, c.access, c.project, _fields(body), c.ip)
    return {"id": r.id, "amount": r.amount}


@router.patch("/projects/{project_id}/boq-lines/{line_id}")
def update_boq(line_id: int, body: BoqIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    r = svc.update_boq_line(db, c.user, c.access, c.project, line_id, _fields(body), body.version, c.ip)
    return {"id": r.id, "amount": r.amount, "version": r.version}


@router.post("/projects/{project_id}/boq-lines/{line_id}/remove")
def remove_boq(line_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    svc.remove_boq_line(db, c.user, c.access, c.project, line_id, body.reason, c.ip)
    return {"ok": True}


@router.put("/projects/{project_id}/bid-estimates")
def put_bid(body: BidIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    b = svc.upsert_bid(db, c.user, c.access, c.project, _fields(body, ()), c.ip)
    return {"id": b.id, "amount": b.amount, "version": b.version}


@router.post("/projects/{project_id}/bid-estimates/{bid_id}/remove")
def remove_bid(bid_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    svc.remove_bid(db, c.user, c.access, c.project, bid_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/handover-notes")
def add_note(body: NoteIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    n = svc.add_note(db, c.user, c.access, c.project, body.content, body.level, c.ip, body.reason)
    return {"id": n.id}


@router.post("/projects/{project_id}/handover-notes/{note_id}/remove")
def remove_note(note_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    svc.remove_note(db, c.user, c.access, c.project, note_id, body.reason, c.ip)
    return {"ok": True}


@router.put("/projects/{project_id}/handover/no-notes")
def no_notes(body: NoNotesIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    h = svc.set_no_notes(db, c.user, c.access, c.project, body.value, c.ip)
    return {"no_notes": h.no_notes}


@router.post("/projects/{project_id}/attachments")
def add_attachment(kind: str = Form(...), note: str | None = Form(None), reason: str | None = Form(None),
                   file: UploadFile = File(...), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
                   settings: Settings = Depends(get_settings)) -> dict:
    _view(c)
    data = _read_upload(file)
    a = svc.add_attachment(db, c.user, c.access, c.project, kind, file.filename, data, note, settings.files_dir, c.ip, reason)
    return {"id": a.id, "sha256": a.sha256}


@router.post("/projects/{project_id}/attachments/link")
def add_link(body: LinkIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    a = svc.add_link(db, c.user, c.access, c.project, body.kinds, body.url, c.ip, body.reason)
    return {"id": a.id}


@router.get("/projects/{project_id}/attachments/{attachment_id}/download")
def download(attachment_id: int, view: bool = False, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
             settings: Settings = Depends(get_settings)) -> FileResponse:
    _view(c)
    a = db.get(Attachment, attachment_id)
    if a is None or a.project_id != c.project.id or a.deleted_at is not None:
        raise AppError.from_key("not_found", status=404)
    path = files.open_path(settings.files_dir, a.stored_name)
    return files.serve(path, a.original_name, view)


@router.post("/projects/{project_id}/attachments/{attachment_id}/remove")
def remove_attachment(attachment_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    svc.remove_attachment(db, c.user, c.access, c.project, attachment_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/handover/submit")
def submit(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    h = svc.submit_handover(db, c.user, c.access, c.project, c.ip)
    return {"status": h.status}


@router.post("/projects/{project_id}/handover/accept")
def accept(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    h = svc.accept_handover(db, c.user, c.access, c.project, c.ip)
    return {"status": h.status}


@router.post("/projects/{project_id}/handover/return")
def return_back(body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    h = svc.return_handover(db, c.user, c.access, c.project, body.reason, c.ip)
    return {"status": h.status}


# ---------- nhập Excel ----------

def _import(kind: str, c: PCtx, db: Session, file: UploadFile, mode: str, sha: str | None, reason: str | None,
            settings: Settings) -> dict:
    _view(c)
    data = _read_upload(file)
    spec = b0_import.boq_spec(c.project.id) if kind == "boq" else b0_import.bid_spec(c.project.id)

    def guard():
        m = svc.edit_mode(db, c.project, c.access)
        if m == "fix":
            from ..services.common import require_reason
            require_reason(reason, 10)

    return imports_common.run(db, c.user, spec, project_id=c.project.id, filename=file.filename, data=data, mode=mode,
                              expected_sha256=sha, files_dir=settings.files_dir, ip=c.ip, guard=guard)


@router.post("/projects/{project_id}/boq/import")
def import_boq(file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
               reason: str | None = Form(None), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
               settings: Settings = Depends(get_settings)) -> dict:
    return _import("boq", c, db, file, mode, expected_sha256, reason, settings)


@router.post("/projects/{project_id}/bid-estimates/import")
def import_bid(file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
               reason: str | None = Form(None), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
               settings: Settings = Depends(get_settings)) -> dict:
    return _import("bid", c, db, file, mode, expected_sha256, reason, settings)


@router.get("/projects/{project_id}/b0/import-template")
def template(kind: str, c: PCtx = Depends(project_ctx)) -> Response:
    _view(c)
    if kind not in ("boq", "bid"):
        raise AppError.from_key("not_found", status=404)
    spec = b0_import.boq_spec(c.project.id) if kind == "boq" else b0_import.bid_spec(c.project.id)
    return Response(content=imports_common.build_template(spec),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="mau-{kind}.xlsx"'})
