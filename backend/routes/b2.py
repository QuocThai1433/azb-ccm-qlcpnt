"""B2 và B6 tối giản: KH chi tiết, công cụ phân bổ, cung ứng, duyệt, phiên bản mới (spec 005, 008)."""
import io
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import clock, money
from ..config import Settings
from ..cost_codes import IMPORT_MAX_BYTES
from ..deps import get_db, get_settings
from ..errors import AppError
from ..models import User
from ..services import b2 as svc
from ..services import code_tree as ct
from ..services import imports_common
from ..services.budget_common import load_tree
from ..services.excel_import import Parsed, RowError
from ..services.imports_common import ImportSpec
from .pctx import PCtx, project_ctx

router = APIRouter()


class CellsIn(BaseModel):
    cells: list[dict] = Field(max_length=5000)
    dry_run: bool = False


class EvenIn(BaseModel):
    project_code_id: int
    from_week: date
    to_week: date
    amount: int | str | None = None


class PercentIn(BaseModel):
    project_code_id: int
    percents: list[dict]
    amount: int | str | None = None


class CopyIn(BaseModel):
    from_code_id: int
    to_code_id: int


class NodeIn(BaseModel):
    project_code_id: int


class WeeksIn(BaseModel):
    count: int


class SupplyIn(BaseModel):
    kind: str
    project_code_id: int
    description: str = Field(max_length=500)
    unit: str | None = Field(default=None, max_length=30)
    qty: int | float | str = 0
    week_start: date | None = None
    supplier: str | None = Field(default=None, max_length=300)
    note: str | None = Field(default=None, max_length=500)


class NextIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)
    link_note: str | None = Field(default=None, max_length=300)


class ApproveIn(BaseModel):
    comment: str | None = Field(default=None, max_length=2000)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


def _view(c: PCtx) -> None:
    c.require("reports.view")


def _ver(c: PCtx, db: Session, vid: int):
    _view(c)
    return svc.get_version(db, c.project.id, vid)


@router.get("/projects/{project_id}/plan")
def get_plan(mode: str = Query("week", pattern="^(week|period|month)$"), version_id: int | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    from sqlalchemy import select
    from ..models import PlanVersion
    versions = list(db.scalars(select(PlanVersion).where(PlanVersion.project_id == c.project.id, PlanVersion.deleted_at.is_(None)).order_by(PlanVersion.number)))
    v = svc.get_version(db, c.project.id, version_id) if version_id else svc.shown_version(db, c.project.id)
    out = {"versions": [{"id": x.id, "number": x.number, "status": x.status, "status_name": svc.STATUS_NAMES[x.status]} for x in versions],
           "current": None, "can_create_first": c.has("b2.edit") and c.project.status == "LAP_KE_HOACH" and not versions,
           "can_create_next": c.has("b2.edit") and c.project.status == "THUC_HIEN" and svc.open_version(db, c.project.id) is None and bool(versions)}
    if v is not None:
        out["current"] = svc.view(db, c.project, c.access, v, mode)
        out["current"]["warnings"] = svc.supply_warnings(db, c.project, v) if v.status in ("NHAP", "CHO_PM") else []
    return out


@router.post("/projects/{project_id}/plan")
def create_first(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    v = svc.create_first(db, c.user, c.access, c.project, c.ip)
    return {"id": v.id, "number": v.number}


@router.post("/projects/{project_id}/plan/next")
def create_next(body: NextIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    v = svc.create_next(db, c.user, c.access, c.project, body.reason, body.link_note, c.ip)
    return {"id": v.id, "number": v.number}


@router.get("/projects/{project_id}/plan/compare")
def compare(old: int, new: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _view(c)
    return svc.compare(db, c.project, c.access, svc.get_version(db, c.project.id, old), svc.get_version(db, c.project.id, new))


@router.put("/projects/{project_id}/plan/{vid}/cells")
def put_cells(vid: int, body: CellsIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.set_cells(db, c.user, c.access, c.project, _ver(c, db, vid), body.cells, body.dry_run, c.ip)


@router.post("/projects/{project_id}/plan/{vid}/tools/even")
def tool_even(vid: int, body: EvenIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.tool_even(db, c.user, c.access, c.project, _ver(c, db, vid), body.project_code_id, body.from_week, body.to_week, body.amount, c.ip)


@router.post("/projects/{project_id}/plan/{vid}/tools/percent")
def tool_percent(vid: int, body: PercentIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.tool_percent(db, c.user, c.access, c.project, _ver(c, db, vid), body.project_code_id, body.percents, body.amount, c.ip)


@router.post("/projects/{project_id}/plan/{vid}/tools/copy-row")
def tool_copy(vid: int, body: CopyIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.tool_copy_row(db, c.user, c.access, c.project, _ver(c, db, vid), body.from_code_id, body.to_code_id, c.ip)


@router.post("/projects/{project_id}/plan/{vid}/tools/rebalance")
def tool_rebalance(vid: int, body: NodeIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.tool_rebalance(db, c.user, c.access, c.project, _ver(c, db, vid), body.project_code_id, c.ip)


@router.post("/projects/{project_id}/plan/{vid}/add-weeks")
def add_weeks(vid: int, body: WeeksIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    v = svc.add_weeks(db, c.user, c.access, c.project, _ver(c, db, vid), body.count, c.ip)
    return {"extra_weeks": v.extra_weeks}


@router.post("/projects/{project_id}/plan/{vid}/remove-week")
def remove_week(vid: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    v = svc.remove_week(db, c.user, c.access, c.project, _ver(c, db, vid), c.ip)
    return {"extra_weeks": v.extra_weeks}


@router.post("/projects/{project_id}/plan/{vid}/supply")
def add_supply(vid: int, body: SupplyIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    s = svc.save_supply(db, c.user, c.access, c.project, _ver(c, db, vid), {**body.model_dump(), "qty": body.qty}, None, c.ip)
    return {"id": s.id}


@router.put("/projects/{project_id}/plan/{vid}/supply/{line_id}")
def edit_supply(vid: int, line_id: int, body: SupplyIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    s = svc.save_supply(db, c.user, c.access, c.project, _ver(c, db, vid), {**body.model_dump(), "qty": body.qty}, line_id, c.ip)
    return {"id": s.id}


@router.post("/projects/{project_id}/plan/{vid}/supply/{line_id}/remove")
def remove_supply(vid: int, line_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_supply(db, c.user, c.access, c.project, _ver(c, db, vid), line_id, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/plan/{vid}/submit")
def submit(vid: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.submit(db, c.user, c.access, c.project, _ver(c, db, vid), c.ip)


@router.post("/projects/{project_id}/plan/{vid}/approve")
def approve(vid: int, body: ApproveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.approve(db, c.user, c.access, c.project, _ver(c, db, vid), body.comment, c.ip).status}


@router.post("/projects/{project_id}/plan/{vid}/reject")
def reject(vid: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"status": svc.reject(db, c.user, c.access, c.project, _ver(c, db, vid), body.reason, c.ip).status}


@router.post("/projects/{project_id}/plan/{vid}/discard")
def discard(vid: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.discard_draft(db, c.user, c.access, c.project, _ver(c, db, vid), c.ip)
    return {"ok": True}


@router.get("/projects/{project_id}/plan/{vid}/export")
def export(vid: int, mode: str = Query("week", pattern="^(week|period|month)$"), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    v = _ver(c, db, vid)
    data = svc.view(db, c.project, c.access, v, mode)
    wb = Workbook()
    ws = wb.active
    ws.title = f"KH v{v.number}"
    ws.append(["Mã chi phí", "Tên", "Ngân sách lá (VND)"] + data["columns"])
    for r in data["rows"]:
        ws.append([r["code"], r["name"], r["budget"]] + [r["cells"].get(k, 0) for k in data["columns"]])
    ws.append([])
    ws.append([f"Xuất bởi {c.user.full_name}, lúc {clock.now().astimezone(clock.VN_TZ).strftime('%d/%m/%Y %H:%M')}"])
    buf = io.BytesIO()
    wb.save(buf)
    return Response(content=buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="ke-hoach-v{v.number}.xlsx"'})


# ---------- nhập Excel (cột tạm): Mã chi phí, Tuần (thứ Hai), Số tiền ----------

PLAN_COLUMNS = [("code", "Mã chi phí", True), ("week", "Tuần", True), ("amount", "Số tiền", True)]


def _parse_week(text: str) -> date | None:
    text = text.strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text.split(" ")[0], fmt).date()
        except ValueError:
            continue
    return None


def plan_spec(c: PCtx, db: Session, v) -> ImportSpec:
    def validate(db_: Session, parsed: Parsed):
        errors = list(parsed.errors)
        tree = load_tree(db_, c.project.id)
        by_code = {ct.code_key(n.code): n.id for n in tree.by_id.values()}
        cells = []
        for number, raw in parsed.rows:
            nid = by_code.get(ct.code_key(raw["code"]))
            w = _parse_week(raw["week"])
            row_err = False
            if nid is None:
                errors.append(RowError(number, "Mã chi phí", f"Mã '{raw['code'].strip()}' chưa có trong cây mã."))
                row_err = True
            if w is None:
                errors.append(RowError(number, "Tuần", "Tuần phải là ngày thứ Hai dạng dd/mm/yyyy."))
                row_err = True
            if row_err:
                continue
            cells.append({"row": number, "project_code_id": nid, "week_start": w, "amount": raw["amount"]})
        if cells:
            try:
                svc.set_cells(db_, c.user, c.access, c.project, v, [{k: x[k] for k in ("project_code_id", "week_start", "amount")} for x in cells], True)
            except AppError as e:
                for item in (e.extra or {}).get("errors", []):
                    row = cells[item["index"]]["row"] if item["index"] < len(cells) else 0
                    errors.append(RowError(row, "Dòng", item["message"]))
        return cells, errors, []

    def write(db_: Session, actor: User, items: list[dict], ip: str | None) -> int:
        svc.set_cells(db_, actor, c.access, c.project, v, [{k: x[k] for k in ("project_code_id", "week_start", "amount")} for x in items], False, ip, commit=False)
        return len(items)

    return ImportSpec(kind="plan", columns=PLAN_COLUMNS, validate=validate, write=write, label="ô kế hoạch",
                      guide=["Mỗi dòng là một ô kế hoạch: mã nút lá, tuần (ngày thứ Hai, dạng dd/mm/yyyy) và số tiền (VND).",
                             "Ô đã có thì được ghi đè. Tuần phải nằm trong lịch kế hoạch và không thuộc kỳ đã chốt."])


@router.post("/projects/{project_id}/plan/{vid}/import")
def import_cells(vid: int, file: UploadFile = File(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    v = _ver(c, db, vid)
    try:
        data = file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()
    return imports_common.run(db, c.user, plan_spec(c, db, v), project_id=c.project.id, filename=file.filename, data=data, mode=mode,
                              expected_sha256=expected_sha256, files_dir=settings.files_dir, ip=c.ip,
                              guard=lambda: svc._editable(c.project, c.access, v))


@router.get("/projects/{project_id}/plan-import-template")
def template(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    _view(c)
    return Response(content=imports_common.build_template(plan_spec(c, db, None)),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="mau-ke-hoach.xlsx"'})


_ = money
