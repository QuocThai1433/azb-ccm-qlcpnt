"""In (Word) và xuất (Excel) hồ sơ QLTC, báo cáo hợp đồng (spec 019). Chỉ đọc nên không ghi nhật ký.
Quyền theo hồ sơ gốc: `contract.view`, `payment.view`; báo cáo hợp đồng cần `profit.view`."""
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..deps import get_db
from ..services import contract_settlement as qt_svc
from ..services import payment as pay_svc
from ..services import qltc_print as pr
from ..services import subcontract as sc_svc
from ..services.common import rule
from .pctx import PCtx, project_ctx

router = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _file(content: bytes, media: str, name: str) -> Response:
    return Response(content=content, media_type=media, headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/projects/{project_id}/subcontracts/{sc_id}/print")
def print_contract(sc_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("contract.view")
    sc = sc_svc.get_sc(db, c.project.id, sc_id)
    return _file(pr.contract_doc(db, c.project, sc, c.user.full_name), DOCX, f"chap-thuan-{sc.number}.docx")


@router.get("/projects/{project_id}/subcontracts/{sc_id}/export")
def export_contract(sc_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("contract.view")
    sc = sc_svc.get_sc(db, c.project.id, sc_id)
    return _file(pr.contract_xlsx(db, sc, c.user.full_name), XLSX, f"bang-don-gia-{sc.number}.xlsx")


@router.get("/projects/{project_id}/payments/{pay_id}/print")
def print_payment(pay_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("payment.view")
    p = pay_svc.get_pay(db, c.project.id, pay_id)
    if p.kind != "NTP":
        raise rule("print_kind", "Thông báo thanh toán chỉ có cho thanh toán thầu phụ, nhà cung cấp, đội nhóm.", "Dùng Xuất Excel cho loại thanh toán này.", 409)
    return _file(pr.payment_notice_doc(db, c.project, p, c.user.full_name), DOCX, f"thong-bao-thanh-toan-{p.number}.docx")


@router.get("/projects/{project_id}/payments/{pay_id}/export")
def export_payment(pay_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("payment.view")
    p = pay_svc.get_pay(db, c.project.id, pay_id)
    return _file(pr.payment_xlsx(db, p, c.user.full_name), XLSX, f"thanh-toan-{p.number}.xlsx")


@router.get("/projects/{project_id}/settlements/{qt_id}/print")
def print_settlement(qt_id: int, doc: str = "notice", c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("payment.view")
    if doc not in ("notice", "minutes"):
        raise rule("print_doc", "Chọn Thông báo quyết toán hoặc Biên bản quyết toán.", "Dùng doc=notice hoặc doc=minutes.", 422)
    q = qt_svc.get_qt(db, c.project.id, qt_id)
    name = "bien-ban-quyet-toan" if doc == "minutes" else "thong-bao-quyet-toan"
    return _file(pr.settlement_doc(db, c.project, q, doc, c.user.full_name), DOCX, f"{name}-{q.number}.docx")


@router.get("/projects/{project_id}/settlements/{qt_id}/export")
def export_settlement(qt_id: int, c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("payment.view")
    q = qt_svc.get_qt(db, c.project.id, qt_id)
    return _file(pr.settlement_xlsx(db, q, c.user.full_name), XLSX, f"quyet-toan-{q.number}.xlsx")


@router.get("/projects/{project_id}/reports/contracts")
def report(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> dict:
    c.require("profit.view")
    return pr.contract_report(db, c.project)


@router.get("/projects/{project_id}/reports/contracts/export")
def report_export(c: PCtx = Depends(project_ctx), db: Session = Depends(get_db)) -> Response:
    c.require("profit.view")
    return _file(pr.report_xlsx(db, c.project, c.user.full_name), XLSX, f"bao-cao-hop-dong-{c.project.code}.xlsx")
