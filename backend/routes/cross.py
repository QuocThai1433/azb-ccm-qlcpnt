"""Thao tác nhiều dự án một lần (spec 021): xem gộp theo bước B0 đến B7; nhập và ghi nhận chi phí nhiều dự án."""
from datetime import date

from types import SimpleNamespace

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..config import Settings
from ..cost_codes import IMPORT_MAX_BYTES
from ..deps import get_db, get_settings
from ..errors import AppError
from ..permissions import load_access
from ..services import cross_cost, cross_view as svc, imports_common
from .b3 import cost_spec

router = APIRouter()


def _date(value: str | None, field: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise AppError.from_key("validation", status=422, fields={field: "Ngày chưa đúng (yyyy-mm-dd)."}) from None


@router.get("/cross/{step}")
def cross_view(step: str, after: str = Query("", max_length=60), limit: int = Query(svc.PAGE_DEFAULT, ge=1, le=svc.PAGE_MAX),
               q: str = Query("", max_length=100), projects: str = Query("", max_length=500), status: str = Query("", max_length=20),
               date_from: str | None = None, date_to: str | None = None, include_closed: bool = False, view: str = Query("", max_length=10),
               db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Danh sách gộp nhóm theo dự án của một bước; chỉ dự án người này thấy và có quyền xem bước đó."""
    ids = {int(x) for x in projects.split(",") if x.strip().isdigit()} if projects.strip() else None
    f = svc.Filters(q=q.strip(), project_ids=ids, status=status.strip(), date_from=_date(date_from, "date_from"), date_to=_date(date_to, "date_to"),
                    include_closed=include_closed, view=view)
    return svc.list_groups(db, load_access(db, ctx.user), step, after=after, limit=limit, f=f)


class CostRowIn(BaseModel):
    project_id: int | None = None
    date: date | str | None = None
    project_code_id: int | None = None
    doc_type: str | None = None
    doc_no: str | None = Field(default=None, max_length=100)
    party: str | None = Field(default=None, max_length=300)
    amount: int | str | None = None
    description: str | None = Field(default=None, max_length=1000)
    work_days: int | float | str | None = None


class CostsIn(BaseModel):
    lines: list[CostRowIn] = Field(max_length=cross_cost.MAX_ROWS + 50)
    dry_run: bool = False
    allow_duplicates: bool = False


@router.post("/cross/costs")
def create_costs(body: CostsIn, request: Request, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Ghi tay chi phí cho nhiều dự án một lượt (hoặc chạy thử `dry_run`): có lỗi thì không ghi dòng nào."""
    ip = request.client.host if request.client else None
    lines = [r.model_dump(exclude_unset=True) for r in body.lines]
    return cross_cost.create_many(db, ctx.user, load_access(db, ctx.user), lines, dry_run=body.dry_run,
                                  allow_duplicates=body.allow_duplicates, ip=ip)


@router.post("/cross/costs/import")
def import_costs(request: Request, file: UploadFile = File(...), source: str = Form(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 skip_projects: str = Form(""), db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user),
                 settings: Settings = Depends(get_settings)) -> dict:
    """Nhập một tệp Excel chi phí có cột Công trình vào nhiều dự án (xem trước hoặc nhập thật)."""
    try:
        data = file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()
    skip = [int(x) for x in skip_projects.split(",") if x.strip().isdigit()]
    ip = request.client.host if request.client else None
    return cross_cost.import_costs(db, ctx.user, load_access(db, ctx.user), filename=file.filename, data=data, source=source, mode=mode,
                                   expected_sha256=expected_sha256, skip_projects=skip, files_dir=settings.files_dir, ip=ip,
                                   spec_for=lambda project, batch_id: cost_spec(SimpleNamespace(project=project), db, source, batch_id))


@router.get("/cross/costs/import-template")
def import_template(ctx: AuthContext = Depends(require_user)) -> Response:
    return Response(content=imports_common.build_template(cross_cost.cross_cost_spec()),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="mau-chi-phi-nhieu-du-an.xlsx"'})
