"""Kế hoạch dòng tiền từ BOQ và tiến độ tổng (spec 023). Quyền: `cashflow.view` (xem), `cashflow.edit` (nhập, xoá bản).
Đường dẫn tĩnh đặt trước đường có `{number}` để không bị nuốt."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..services import cashflow as svc
from ..services import files
from .pctx import PCtx, project_ctx

router = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class RemoveIn(BaseModel):
    reason: str | None = None


@router.get("/projects/{project_id}/cashflow")
def get_cashflow(mode: str = "week", number: int | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("cashflow.view")
    return {**svc.view(db, c.project, number, mode), "can_edit": c.has("cashflow.edit")}


@router.get("/projects/{project_id}/cashflow/versions")
def list_versions(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("cashflow.view")
    return {"versions": svc.versions(db, c.project.id)}


@router.get("/projects/{project_id}/cashflow/import-template")
def import_template(c: PCtx = Depends(project_ctx)) -> Response:
    c.require("cashflow.view")
    return Response(content=svc.build_template(), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="mau-ke-hoach-dong-tien.xlsx"'})


@router.get("/projects/{project_id}/cashflow/export")
def export(number: int | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("cashflow.view")
    return Response(content=svc.export_xlsx(db, c.project, number), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="ke-hoach-dong-tien.xlsx"'})


@router.post("/projects/{project_id}/cashflow/import")
def import_file(file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    c.require("cashflow.edit")
    return svc.import_plan(db, c.user, c.project, filename=file.filename, data=files.read_upload(file), mode=mode,
                           expected_sha256=expected_sha256, files_dir=settings.files_dir, ip=c.ip)


@router.post("/projects/{project_id}/cashflow/{number}/remove")
def remove(number: int, body: RemoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("cashflow.edit")
    svc.remove_plan(db, c.user, c.project, number, body.reason, c.ip)
    return {"ok": True}
