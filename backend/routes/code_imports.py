"""Nhập Excel cây mã và ánh xạ (spec 002 mục 6): xem trước rồi mới nhập, gửi lại đúng tệp ở bước nhập."""
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..auth_deps import AuthContext, require_user
from ..cost_codes import IMPORT_MAX_BYTES
from ..deps import get_db
from ..errors import AppError
from ..permissions import PermittedContext, can, load_access, require_permission
from ..services import excel_import

router = APIRouter()


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _read(file: UploadFile) -> bytes:
    """Đọc tối đa giới hạn + 1 byte để biết tệp có quá lớn không mà không nạp cả tệp khổng lồ vào bộ nhớ."""
    try:
        return file.file.read(IMPORT_MAX_BYTES + 1)
    finally:
        file.file.close()


def _do(db: Session, ctx: PermittedContext, kind: str, project_id: int | None, file: UploadFile, mode: str,
        expected_sha256: str | None, request: Request) -> dict:
    data = _read(file)
    return excel_import.run_import(db, ctx.auth.user, kind, project_id=project_id, filename=file.filename, data=data,
                                   mode=mode, expected_sha256=expected_sha256, is_admin=ctx.access.is_admin,
                                   ip=_ip(request))


@router.post("/cost-code-catalog/import")
def import_catalog(request: Request, file: UploadFile = File(...), mode: str = Form("preview"),
                   expected_sha256: str | None = Form(None), db: Session = Depends(get_db),
                   ctx: PermittedContext = Depends(require_permission("catalog.edit"))) -> dict:
    return _do(db, ctx, "catalog_tree", None, file, mode, expected_sha256, request)


@router.post("/projects/{project_id}/cost-codes/import")
def import_project_tree(project_id: int, request: Request, file: UploadFile = File(...), mode: str = Form("preview"),
                        expected_sha256: str | None = Form(None), db: Session = Depends(get_db),
                        ctx: PermittedContext = Depends(require_permission("codes.edit", "project_id"))) -> dict:
    return _do(db, ctx, "project_tree", project_id, file, mode, expected_sha256, request)


@router.post("/projects/{project_id}/code-mappings/import")
def import_mappings(project_id: int, request: Request, file: UploadFile = File(...), mode: str = Form("preview"),
                    expected_sha256: str | None = Form(None), db: Session = Depends(get_db),
                    ctx: PermittedContext = Depends(require_permission("codes.edit", "project_id"))) -> dict:
    return _do(db, ctx, "mappings", project_id, file, mode, expected_sha256, request)


@router.get("/cost-codes/import-template")
def import_template(kind: str = Query(..., max_length=30), db: Session = Depends(get_db),
                    ctx: AuthContext = Depends(require_user)) -> Response:
    """Tệp mẫu do máy chủ tự sinh (không tải gì từ ngoài). Ai có quyền sửa loại mã tương ứng thì tải được."""
    access = load_access(db, ctx.user)
    allowed = can(access, "catalog.edit") if kind == "catalog_tree" else any(
        can(access, "codes.edit", pid) for pid in access.project_roles) or access.is_admin
    if not allowed:
        raise AppError.from_key("forbidden", status=403)
    body = excel_import.build_template(kind)
    return Response(content=body, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="mau-{kind}.xlsx"'})
