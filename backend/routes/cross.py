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
from ..services import b1 as b1svc, b1_extra, b2 as b2svc, cross_bulk, cross_cost, cross_plan_import, cross_view as svc, imports_common
from .b2 import plan_spec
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


# ---------------------------------------------------------------- nhập Excel nhiều dự án cho B1 và B2 (spec 022 việc D)
# Đường dẫn nhiều đoạn (`/cross/rev/import`) để không bị `/cross/{step}` nuốt.

def _draft_resolver(kind: str, db: Session, user, access):
    """Tìm bản nháp của từng dự án; không có hoặc không sửa được thì ném AppError (lý do hiện cho người dùng)."""
    def resolve(project):
        if kind == "rev":
            rev = b1svc.open_rev(db, project.id)
            if rev is None:
                raise AppError("no_draft", "Dự án chưa có Rev nháp.", "Lập Rev nháp ở bước B1 của dự án rồi nhập lại.", 409)
            b1svc._editable_draft(db, access, project, rev)
            return cross_plan_import.Target(spec=b1_extra.rev_spec(project.id, rev.id))
        v = b2svc.open_version(db, project.id)
        if v is None:
            raise AppError("no_draft", "Dự án chưa có kế hoạch nháp.", "Lập kế hoạch ở bước B2 của dự án rồi nhập lại.", 409)
        b2svc._editable(project, access, v)
        return cross_plan_import.Target(spec=plan_spec(SimpleNamespace(user=user, access=access, project=project), db, v))
    return resolve


def _kind(kind: str) -> str:
    if kind not in cross_plan_import.KINDS:
        raise AppError.from_key("not_found", status=404)
    return kind


def _inner(kind: str, db: Session, user, access):
    if kind == "rev":
        return b1_extra.rev_spec(0, 0)
    return plan_spec(SimpleNamespace(user=user, access=access, project=None), db, None)


@router.post("/cross/{kind}/import")
def import_drafts(kind: str, request: Request, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                  skip_projects: str = Form(""), db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user),
                  settings: Settings = Depends(get_settings)) -> dict:
    """Nhập một tệp Excel có cột Công trình vào Rev nháp (B1) hoặc kế hoạch nháp (B2) của nhiều dự án."""
    kind = _kind(kind)
    try:
        data = file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()
    access = load_access(db, ctx.user)
    skip = [int(x) for x in skip_projects.split(",") if x.strip().isdigit()]
    ip = request.client.host if request.client else None
    return cross_plan_import.import_drafts(db, ctx.user, access, kind=kind, filename=file.filename, data=data, mode=mode, expected_sha256=expected_sha256,
                                           skip_projects=skip, files_dir=settings.files_dir, ip=ip, inner=_inner(kind, db, ctx.user, access),
                                           resolve=_draft_resolver(kind, db, ctx.user, access))


@router.get("/cross/{kind}/import-template")
def import_drafts_template(kind: str, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> Response:
    kind = _kind(kind)
    spec = cross_plan_import.template_spec(kind, _inner(kind, db, ctx.user, load_access(db, ctx.user)))
    name = "mau-rev-nhieu-du-an.xlsx" if kind == "rev" else "mau-ke-hoach-nhieu-du-an.xlsx"
    return Response(content=imports_common.build_template(spec), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


# ---------------------------------------------------------------- duyệt / trả lại hàng loạt (spec 022 việc B)

class BulkItemIn(BaseModel):
    project_id: int
    object_id: int | None = None


class BulkIn(BaseModel):
    items: list[BulkItemIn] = Field(max_length=cross_bulk.MAX_BULK + 50)
    reason: str | None = Field(default=None, max_length=2000)
    comment: str | None = Field(default=None, max_length=2000)
    loss_reason: str | None = Field(default=None, max_length=2000)
    confirm_count: int | None = None
    acknowledged: list[int] = Field(default_factory=list, max_length=cross_bulk.MAX_BULK + 50)   # dự án đã tick "đã xem cảnh báo" (chốt kỳ)


@router.post("/cross/bulk/b3/close_period/precheck")
def close_precheck(body: BulkIn, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Bảng kiểm chốt kỳ của từng dự án được chọn (không ghi gì)."""
    return {"items": cross_bulk.precheck_close(db, load_access(db, ctx.user), [i.model_dump() for i in body.items])}


@router.post("/cross/bulk/{step}/{action}")
def bulk_action(step: str, action: str, body: BulkIn, request: Request, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Duyệt, trả lại... nhiều dòng của nhiều dự án một lượt. Mỗi dự án một giao dịch; dòng không đủ điều kiện bị bỏ qua kèm lý do."""
    ip = request.client.host if request.client else None
    return cross_bulk.run_bulk(db, ctx.user, load_access(db, ctx.user), step, action, [i.model_dump() for i in body.items], reason=body.reason,
                               comment=body.comment, loss_reason=body.loss_reason, confirm_count=body.confirm_count, acknowledged=body.acknowledged, ip=ip)


@router.get("/cross/bulk/{bulk_id}")
def bulk_result(bulk_id: int, db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    return cross_bulk.get_bulk(db, ctx.user, load_access(db, ctx.user), bulk_id)
