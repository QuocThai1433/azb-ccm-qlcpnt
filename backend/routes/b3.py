"""B3: chi phí thực tế, kho, sản lượng, kiểm tra, điều chỉnh, kỳ (spec 006)."""
import io
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock, money
from ..config import Settings
from ..cost_codes import IMPORT_MAX_BYTES, SOURCES
from ..deps import get_db, get_settings
from ..models import CodeMapping, CostLine, User
from ..services import b3 as svc
from ..services import code_tree as ct
from ..services import imports_common, periods
from ..services.budget_common import load_tree
from ..services.common import rule
from ..services.excel_import import Parsed, RowError
from ..services.imports_common import ImportSpec
from .pctx import PCtx, project_ctx

router = APIRouter()


class LineIn(BaseModel):
    date: date | str | None = None
    project_code_id: int | None = None
    doc_type: str | None = None
    doc_no: str | None = Field(default=None, max_length=100)
    party: str | None = Field(default=None, max_length=300)
    amount: int | str | None = None
    description: str | None = Field(default=None, max_length=1000)
    work_days: int | float | str | None = None
    version: int | None = None


class VerifyIn(BaseModel):
    line_ids: list[int] = Field(max_length=2000)
    decision: str
    reason: str | None = Field(default=None, max_length=500)


class AdjustIn(BaseModel):
    amount: int | str | None = None
    reason: str | None = Field(default=None, max_length=500)
    move_to_code_id: int | None = None


class RuleIn(BaseModel):
    sources: list[str]


class MoveIn(BaseModel):
    date: date | str | None = None
    kind: str | None = None
    project_code_id: int | None = None
    qty: int | float | str | None = None
    unit_price: int | str | None = None
    doc_no: str | None = Field(default=None, max_length=100)
    note: str | None = Field(default=None, max_length=500)
    version: int | None = None


class OutputIn(BaseModel):
    date: date | str | None = None
    project_code_id: int | None = None
    party: str | None = Field(default=None, max_length=300)
    qty: int | float | str | None = None
    unit: str | None = Field(default=None, max_length=30)
    note: str | None = Field(default=None, max_length=500)


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class CloseIn(BaseModel):
    acknowledged: bool = False


def _body(m: BaseModel) -> dict:
    return m.model_dump(exclude={"version"}, exclude_unset=True)


def _read(c: PCtx) -> None:
    if not svc.can_read(c.access, c.project):
        c.require("b3.enter")


# ---------- dòng chi phí ----------

@router.get("/projects/{project_id}/costs")
def list_costs(period: int | None = None, code_id: int | None = None, source: str | None = None, check: str | None = None,
               c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.list_lines(db, c.project, c.access, period=period, code_id=code_id, source=source, check=check)


@router.post("/projects/{project_id}/costs")
def create_cost(body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    l = svc.create_line(db, c.user, c.access, c.project, _body(body), c.ip)
    return {"id": l.id, "period": periods.period_of(c.project, l.date)}


@router.post("/projects/{project_id}/costs/verify")
def verify_costs(body: VerifyIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.verify(db, c.user, c.access, c.project, body.line_ids, body.decision, body.reason, c.ip)


@router.patch("/projects/{project_id}/costs/{line_id}")
def update_cost(line_id: int, body: LineIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    l = svc.update_line(db, c.user, c.access, c.project, line_id, _body(body), body.version, c.ip)
    return {"id": l.id, "version": l.version}


@router.post("/projects/{project_id}/costs/{line_id}/remove")
def remove_cost(line_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_line(db, c.user, c.access, c.project, line_id, body.reason, c.ip)
    return {"ok": True}


@router.post("/projects/{project_id}/costs/{line_id}/adjust")
def adjust_cost(line_id: int, body: AdjustIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    out = svc.adjust(db, c.user, c.access, c.project, line_id, body.amount, body.reason, body.move_to_code_id, c.ip)
    return {"ids": [l.id for l in out]}


@router.get("/projects/{project_id}/costs-export")
def export_costs(period: int | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    data = svc.list_lines(db, c.project, c.access, period=period)
    wb = Workbook()
    ws = wb.active
    ws.title = "Chi phi"
    ws.append(["Ngày", "Kỳ", "Mã", "Loại chứng từ", "Số chứng từ", "Đối tượng", "Số tiền (VND)", "Nguồn", "Tính vào chi phí", "Kiểm tra"])
    for x in data["lines"]:
        ws.append([x["date"], x["period"], x["code"], x["doc_type_name"], x["doc_no"], x["party"], x["amount"], x["source_name"], "Có" if x["counted"] else "Đối chiếu", x["check_name"]])
    ws.append([])
    ws.append([f"Xuất bởi {c.user.full_name}, lúc {clock.now().astimezone(clock.VN_TZ).strftime('%d/%m/%Y %H:%M')}"])
    buf = io.BytesIO()
    wb.save(buf)
    return Response(content=buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="chi-phi-thuc-te.xlsx"'})


# ---------- nguồn tính, đối chiếu ----------

@router.get("/projects/{project_id}/cost-reconciliation")
def reconciliation(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.reconciliation(db, c.project, c.access)


@router.put("/projects/{project_id}/cost-source-rules/{root_id}")
def put_rule(root_id: int, body: RuleIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.set_source_rule(db, c.user, c.access, c.project, root_id, body.sources, c.ip)


# ---------- kho ----------

@router.get("/projects/{project_id}/stock")
def stock(date_from: date | None = None, date_to: date | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.stock_report(db, c.project, c.access, date_from, date_to)


@router.post("/projects/{project_id}/stock-moves")
def add_move(body: MoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    m, warnings = svc.add_move(db, c.user, c.access, c.project, _body(body), c.ip)
    return {"id": m.id, "cost_line_id": m.cost_line_id, "warnings": warnings}


@router.patch("/projects/{project_id}/stock-moves/{move_id}")
def update_move(move_id: int, body: MoveIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    m, warnings = svc.update_move(db, c.user, c.access, c.project, move_id, _body(body), body.version, c.ip)
    return {"id": m.id, "version": m.version, "warnings": warnings}


@router.post("/projects/{project_id}/stock-moves/{move_id}/remove")
def remove_move(move_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_move(db, c.user, c.access, c.project, move_id, body.reason, c.ip)
    return {"ok": True}


# ---------- sản lượng ----------

@router.get("/projects/{project_id}/outputs")
def list_outputs(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.outputs(db, c.project, c.access)


@router.post("/projects/{project_id}/outputs")
def add_output(body: OutputIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return {"id": svc.add_output(db, c.user, c.access, c.project, _body(body), c.ip).id}


@router.post("/projects/{project_id}/outputs/{output_id}/remove")
def remove_output(output_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    svc.remove_output(db, c.user, c.access, c.project, output_id, c.ip)
    return {"ok": True}


# ---------- kỳ ----------

@router.get("/projects/{project_id}/periods")
def list_periods(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.periods_overview(db, c.project, c.access)


@router.get("/projects/{project_id}/periods/{k}/precheck")
def precheck(k: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    _read(c)
    return svc.precheck(db, c.project, k)


@router.post("/projects/{project_id}/periods/{k}/close")
def close_period(k: int, body: CloseIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    p = svc.close_period(db, c.user, c.access, c.project, k, body.acknowledged, c.ip)
    return {"number": p.number, "status": p.status}


# ---------- nhập Excel (cột tạm, chờ file mẫu Q4) ----------

COST_COLUMNS = [("date", "Ngày", True), ("code", "Mã chi phí", True), ("doc_type", "Loại chứng từ", False), ("doc_no", "Số chứng từ", False),
                ("party", "Đối tượng", False), ("amount", "Số tiền", True), ("description", "Diễn giải", False)]
IMPORT_MAX_ROWS = 20_000
_TYPE_LOOKUP = {**{k.casefold(): k for k in svc.MANUAL_DOC_TYPES}, **{v.casefold(): k for k, v in svc.DOC_TYPES.items() if k in svc.MANUAL_DOC_TYPES}}


def _parse_date(text: str) -> date | None:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text.strip().split(" ")[0], fmt).date()
        except ValueError:
            continue
    return None


def cost_spec(c: PCtx, db: Session, source: str, batch_id: int | None = None) -> ImportSpec:
    """`c` chỉ cần có `.project`. `batch_id`: lô nhập gắn vào từng dòng (nhập nhiều dự án, spec 021)."""
    def validate(db_: Session, parsed: Parsed):
        errors = list(parsed.errors)
        tree = load_tree(db_, c.project.id)
        leaves = svc.b2svc.leaf_budgets(db_, c.project)
        by_code = {ct.code_key(n.code): n.id for n in tree.by_id.values()}
        mapped = {m.source_code_key: m.project_code_id for m in db_.scalars(select(CodeMapping).where(
            CodeMapping.project_id == c.project.id, CodeMapping.source == source, CodeMapping.deleted_at.is_(None)))}
        closed = periods.closed_numbers(db_, c.project.id)
        existing = {(l.source, l.doc_no or "", l.project_code_id, l.date, l.amount) for l in svc.lines_of(db_, c.project.id)}
        seen: set = set()
        items = []
        for number, raw in parsed.rows:
            bad = False

            def err(col: str, msg: str) -> None:
                nonlocal bad
                bad = True
                errors.append(RowError(number, col, msg))

            d = _parse_date(raw["date"])
            if d is None:
                err("Ngày", "Ngày phải có dạng dd/mm/yyyy.")
            elif d > clock.today():
                err("Ngày", "Ngày ở tương lai, không nhập được.")
            elif c.project.period1_start and (periods.period_of(c.project, d) is None):
                err("Ngày", "Ngày trước kỳ 1 của dự án.")
            elif c.project.period1_start and periods.period_of(c.project, d) in closed:
                err("Ngày", f"Ngày thuộc kỳ {periods.period_of(c.project, d)} đã chốt. Dùng bút toán điều chỉnh ở kỳ đang mở.")
            key = ct.code_key(raw["code"])
            nid = by_code.get(key) or mapped.get(key)
            if nid is None:
                err("Mã chi phí", f"Mã '{raw['code'].strip()}' chưa có trong cây mã và chưa ánh xạ. Thêm vào ánh xạ (trang Ánh xạ mã, nguồn {SOURCES.get(source, source)}) rồi nhập lại.")
            else:
                try:
                    svc._clean_code(db_, c.project, tree, leaves, nid)
                except Exception as e:  # noqa: BLE001 - AppError mang câu tiếng Việt
                    err("Mã chi phí", getattr(e, "message", "Mã chưa hợp lệ."))
            doc_type = _TYPE_LOOKUP.get((raw.get("doc_type") or "").strip().casefold(), "HOA_DON" if not (raw.get("doc_type") or "").strip() else None)
            if doc_type is None:
                err("Loại chứng từ", "Loại chứng từ chưa đúng (Hoá đơn, Nghiệm thu thầu phụ, Chấm công, Khác).")
            doc_no = (raw.get("doc_no") or "").strip() or None
            if doc_type in svc.NEED_DOC_NO and not doc_no:
                err("Số chứng từ", "Loại chứng từ này cần số chứng từ.")
            amount = 0
            try:
                amount = money.parse_vnd(raw["amount"], "amount")
            except Exception as e:  # noqa: BLE001
                err("Số tiền", (getattr(e, "fields", {}) or {}).get("amount") or "Số tiền chưa đúng (số nguyên, không âm).")
            if bad:
                continue
            natural = (source, doc_no or "", nid, d, amount)
            if natural in existing or natural in seen:
                errors.append(RowError(number, "Dòng", "Dòng trùng (cùng nguồn, số chứng từ, mã, ngày, số tiền) với dòng đã có."))
                continue
            seen.add(natural)
            items.append({"date": d, "project_code_id": nid, "doc_type": doc_type, "doc_no": doc_no, "party": (raw.get("party") or "").strip() or None,
                          "amount": amount, "description": (raw.get("description") or "").strip()[:1000] or None})
        return items, errors, []

    def write(db_: Session, actor: User, items: list[dict], ip: str | None) -> int:
        for it in items:
            db_.add(CostLine(project_id=c.project.id, source=source, batch_id=batch_id, created_by=actor.id, updated_by=actor.id, **it))
        return len(items)

    return ImportSpec(kind="cost", columns=COST_COLUMNS, validate=validate, write=write, label="dòng chi phí", max_rows=IMPORT_MAX_ROWS, keep_original=True,
                      guide=["Mỗi dòng là một khoản chi phí: ngày (dd/mm/yyyy), mã chi phí (mã của dự án hoặc mã nguồn đã ánh xạ), loại chứng từ, số chứng từ, đối tượng, số tiền (VND), diễn giải.",
                             "Ngày không được ở tương lai hoặc thuộc kỳ đã chốt. Số tiền không âm (khoản âm dùng bút toán điều chỉnh)."])


@router.post("/projects/{project_id}/costs/import")
def import_costs(file: UploadFile = File(...), source: str = Form(...), mode: str = Form("preview"), expected_sha256: str | None = Form(None),
                 c: PCtx = Depends(project_ctx), db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict:
    c.require("b3.import")
    if source not in ("BRAVO", "CONG_TRUONG"):
        raise rule("source_invalid", "Nguồn nhập chưa đúng.", "Chọn Bravo hoặc Công trường (Excel).", 422, {"source": "Chọn nguồn."})
    try:
        data = file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()
    return imports_common.run(db, c.user, cost_spec(c, db, source), project_id=c.project.id, filename=file.filename, data=data, mode=mode,
                              expected_sha256=expected_sha256, files_dir=settings.files_dir, source=source, ip=c.ip, guard=lambda: svc._running(c.project))


@router.get("/projects/{project_id}/cost-import-template")
def template(source: str = Query("BRAVO"), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("b3.import")
    return Response(content=imports_common.build_template(cost_spec(c, db, source)),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="mau-chi-phi.xlsx"'})
