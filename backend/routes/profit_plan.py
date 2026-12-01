"""Kế hoạch doanh thu chi phí, BCTC (spec 015). Dùng chung quyền kế hoạch ký kết: `khkk.view`, `khkk.edit`, `khkk.submit` (CHT gửi duyệt), `khkk.attach` (phòng CCM)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..errors import AppError
from ..services import files, imports_common
from ..services import profit_plan as svc
from .pctx import PCtx, project_ctx

router = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class PlanIn(BaseModel):
    plan_date: str | None = None
    package: str | None = None
    item: str | None = None
    process_id: int | None = None
    note: str | None = None
    version: int | None = None


class LineIn(BaseModel):
    seq: str | None = None
    kind: str | None = None
    partner_id: int | None = None
    content: str | None = None
    value: str | int | None = None
    note: str | None = None
    version: int | None = None


class RemoveIn(BaseModel):
    reason: str | None = None


class SubmitIn(BaseModel):
    assignees: dict[int, int] = {}      # {số bước: id người duyệt}


def _data(body: BaseModel) -> dict:
    d = body.model_dump(exclude_unset=True)
    d.pop("version", None)
    return d


def _plan(db: Session, c: PCtx, plan_id: int) -> svc.ProfitPlan:
    return svc.get_plan(db, c.project.id, plan_id)


def _detail(db: Session, plan: svc.ProfitPlan) -> dict:
    return {"plan": svc.plan_out(db, plan, detail=True)}


@router.get("/projects/{project_id}/profit-plans")
def list_plans(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.view")
    return {"items": svc.list_plans(db, c.project.id), "can_edit": c.has("khkk.edit"), "can_submit": c.has("khkk.submit"),
            "can_attach": c.has("khkk.attach")}


@router.get("/projects/{project_id}/profit-plans/summary")
def summary(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    """BCTC có hiệu lực cạnh giá trị hợp đồng và Rev của B1 (đối chiếu, chỉ thông tin)."""
    c.require("khkk.view")
    return svc.summary(db, c.project)


@router.post("/projects/{project_id}/profit-plans")
def create_plan(body: PlanIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    return _detail(db, svc.create_plan(db, c.user, c.project, _data(body), c.ip))


@router.get("/projects/{project_id}/profit-plans/import-template")
def import_template(c: PCtx = Depends(project_ctx)) -> Response:
    c.require("khkk.view")
    spec = svc.lines_spec(svc.ProfitPlan(id=0))
    return Response(content=imports_common.build_template(spec), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="mau-ke-hoach-doanh-thu-chi-phi.xlsx"'})


@router.get("/projects/{project_id}/profit-plans/{plan_id}")
def get_plan(plan_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.view")
    return {**_detail(db, _plan(db, c, plan_id)), "can_edit": c.has("khkk.edit"), "can_submit": c.has("khkk.submit"),
            "can_attach": c.has("khkk.attach"), "me": c.user.id, "is_admin": c.access.is_admin}


@router.patch("/projects/{project_id}/profit-plans/{plan_id}")
def update_plan(plan_id: int, body: PlanIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    return _detail(db, svc.update_plan(db, c.user, c.access, c.project, plan_id, _data(body), body.version, c.ip))


@router.post("/projects/{project_id}/profit-plans/{plan_id}/remove")
def remove_plan(plan_id: int, body: RemoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    svc.remove_plan(db, c.user, c.access, c.project, plan_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/profit-plans/{plan_id}/lines")
def add_line(plan_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    svc.add_line(db, c.user, c.access, c.project, plan_id, _data(body), c.ip)
    return _detail(db, _plan(db, c, plan_id))


@router.patch("/projects/{project_id}/profit-plans/{plan_id}/lines/{line_id}")
def update_line(plan_id: int, line_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    svc.update_line(db, c.user, c.access, c.project, plan_id, line_id, _data(body), body.version, c.ip)
    return _detail(db, _plan(db, c, plan_id))


@router.post("/projects/{project_id}/profit-plans/{plan_id}/lines/{line_id}/remove")
def remove_line(plan_id: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    svc.remove_line(db, c.user, c.access, c.project, plan_id, line_id, c.ip)
    return _detail(db, _plan(db, c, plan_id))


@router.post("/projects/{project_id}/profit-plans/{plan_id}/import")
def import_lines(plan_id: int, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    c.require("khkk.edit")
    plan = _plan(db, c, plan_id)
    return imports_common.run(db, c.user, svc.lines_spec(plan), project_id=c.project.id, filename=file.filename,
                              data=files.read_upload(file), mode=mode, expected_sha256=expected_sha256,
                              files_dir=settings.files_dir, ip=c.ip, guard=svc.import_guard(db, c.user, c.access, c.project, plan))


@router.get("/projects/{project_id}/profit-plans/{plan_id}/approvers")
def approvers(plan_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.submit")
    return svc.approvers(db, c.project, _plan(db, c, plan_id))


@router.post("/projects/{project_id}/profit-plans/{plan_id}/submit")
def submit(plan_id: int, body: SubmitIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.submit")
    return _detail(db, svc.submit(db, c.user, c.project, plan_id, body.assignees, c.ip))


@router.post("/projects/{project_id}/profit-plans/{plan_id}/revise")
def revise(plan_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.edit")
    return _detail(db, svc.revise(db, c.user, c.project, plan_id, c.ip))


@router.get("/projects/{project_id}/profit-plans/{plan_id}/export")
def export(plan_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("khkk.view")
    plan = _plan(db, c, plan_id)
    return Response(content=svc.export_xlsx(db, c.user, plan), media_type=XLSX,
                    headers={"Content-Disposition": f'attachment; filename="{plan.plan_no}-ban-{plan.revision}.xlsx"'})


@router.post("/projects/{project_id}/profit-plans/{plan_id}/signed")
def add_signed(plan_id: int, file: UploadFile = File(...), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db),
               settings: Settings = Depends(get_settings)) -> dict:
    c.require("khkk.attach")
    svc.add_signed(db, c.user, c.project, plan_id, file.filename, files.read_upload(file), settings.files_dir, c.ip)
    return _detail(db, _plan(db, c, plan_id))


@router.get("/projects/{project_id}/profit-plans/{plan_id}/signed/{attachment_id}/download")
def download_signed(plan_id: int, attachment_id: int, view: bool = False, c: PCtx = Depends(project_ctx),
                    db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> FileResponse:
    c.require("khkk.view")
    a = svc.signed_for_download(db, c.project, plan_id, attachment_id)
    return files.serve(files.open_path(settings.files_dir, a.stored_name), a.original_name, view)


@router.post("/projects/{project_id}/profit-plans/{plan_id}/signed/{attachment_id}/remove")
def remove_signed(plan_id: int, attachment_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("khkk.attach")
    svc.remove_signed(db, c.user, c.project, plan_id, attachment_id, c.ip)
    return _detail(db, _plan(db, c, plan_id))
