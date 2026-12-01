"""B4: báo cáo kỳ, dòng cấu thành, cờ VO, NCR, bảng điều khiển (spec 007)."""
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import clock
from ..auth_deps import AuthContext, require_user
from ..deps import get_db
from ..permissions import load_access
from ..services import b4 as svc
from .pctx import PCtx, project_ctx

router = APIRouter()


class VoIn(BaseModel):
    active: bool
    note: str | None = Field(default=None, max_length=500)


class ExplainIn(BaseModel):
    cause: str | None = Field(default=None, max_length=5000)
    action: str | None = Field(default=None, max_length=5000)


class CloseNcrIn(BaseModel):
    conclusion: str | None = None


class ReasonIn(BaseModel):
    reason: str | None = Field(default=None, max_length=2000)


class FlagIn(BaseModel):
    pass


@router.get("/projects/{project_id}/reports")
def list_reports(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("reports.view")
    return {"items": [{"period": r.period_number, "generated_at": r.generated_at.isoformat()} for r in svc.closed_reports(db, c.project.id)]}


@router.get("/projects/{project_id}/reports/current")
def current_report(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.report_view(db, c.project, c.access, None)


@router.get("/projects/{project_id}/reports/{k}")
def get_report(k: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.report_view(db, c.project, c.access, k)


@router.get("/projects/{project_id}/report-lines")
def report_lines(node_id: int, kind: str, k: int | None = None, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.drill(db, c.project, c.access, k, node_id, kind)


@router.get("/projects/{project_id}/reports/{k}/export")
def export_report(k: str, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    data = svc.report_view(db, c.project, c.access, None if k == "current" else int(k))
    wb = Workbook()
    ws = wb.active
    ws.title = "Bao cao"
    ws.append([data["label"]])
    ws.append(["Mã", "Tên", "Ngân sách", "KH luỹ kế", "Thực tế luỹ kế", "Trong đó chưa kiểm", "Chênh lệch", "Chênh lệch %", "Dự trù cuối", "Vượt dự trù %", "Mức"])
    for r in data["rows"]:
        ws.append([r["code"], r["name"], r["bac"], r["pv_cum"], r["ac_cum"], r["ac_unchecked_cum"], r["cv"], r["cv_pct"], r["fc"], r["ov_pct"], r["level_text"]])
    ws.append([])
    ws.append([data["assumption"]])
    ws.append([f"Xuất bởi {c.user.full_name}, lúc {clock.now().astimezone(clock.VN_TZ).strftime('%d/%m/%Y %H:%M')}"])
    buf = io.BytesIO()
    wb.save(buf)
    return Response(content=buf.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="bao-cao-ky-{k}.xlsx"'})


@router.put("/projects/{project_id}/vo-flags/{node_id}")
def vo_flag(node_id: int, body: VoIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.set_vo_flag(db, c.user, c.access, c.project, node_id, body.active, body.note, c.ip)


@router.get("/projects/{project_id}/dashboard")
def dashboard(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.dashboard(db, c.project, c.access)


@router.get("/projects/{project_id}/ncrs")
def ncrs(status: str | None = Query(None), c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.list_ncrs(db, c.project, c.access, status)


@router.get("/projects/{project_id}/ncrs/{ncr_id}")
def ncr(ncr_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.ncr_detail(db, c.project, c.access, ncr_id)


@router.post("/projects/{project_id}/ncrs/{ncr_id}/explain")
def explain(ncr_id: int, body: ExplainIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.explain(db, c.user, c.access, c.project, ncr_id, body.cause, body.action, c.ip)


@router.post("/projects/{project_id}/ncrs/{ncr_id}/close")
def close_ncr(ncr_id: int, body: CloseNcrIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.close_ncr(db, c.user, c.access, c.project, ncr_id, body.conclusion, c.ip)


@router.post("/projects/{project_id}/ncrs/{ncr_id}/return")
def return_ncr(ncr_id: int, body: ReasonIn, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    return svc.return_ncr(db, c.user, c.access, c.project, ncr_id, body.reason, c.ip)


@router.get("/dashboard/overview")
def overview(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    return svc.overview(db, load_access(db, ctx.user))


@router.get("/dashboard/portfolio")
def portfolio(db: Session = Depends(get_db), ctx: AuthContext = Depends(require_user)) -> dict:
    """Bảng tổng các dự án ở trang chủ (spec 020)."""
    return svc.portfolio(db, load_access(db, ctx.user))
