"""Thư viện mẫu dùng chung (spec 012). Xem: `library.view`; tạo, sửa, xoá, tải lên: `library.edit`."""
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import get_db, get_settings
from ..permissions import PermittedContext, require_permission
from ..services import files
from ..services import library as svc

router = APIRouter()
viewer = require_permission("library.view")
editor = require_permission("library.edit")


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class FolderCreateIn(BaseModel):
    parent_id: int | None = None
    name: str = Field(max_length=200)


class FolderRenameIn(BaseModel):
    name: str = Field(max_length=200)
    version: int | None = None


class NoteIn(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
    version: int | None = None


@router.get("/library/tree")
def get_tree(db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer)) -> dict:
    return {"items": svc.tree(db)}


@router.get("/library/folders/{folder_id}/files")
def get_files(folder_id: int, sort: str = Query("name", pattern="^(name|uploaded)$"), db: Session = Depends(get_db),
              ctx: PermittedContext = Depends(viewer)) -> dict:
    return svc.list_files(db, folder_id, sort)


@router.post("/library/folders")
def create_folder(body: FolderCreateIn, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(editor)) -> dict:
    f = svc.create_folder(db, ctx.auth.user, body.parent_id, body.name, _ip(request))
    return {"folder": {"id": f.id, "parent_id": f.parent_id, "name": f.name, "version": f.version}}


@router.patch("/library/folders/{folder_id}")
def rename_folder(folder_id: int, body: FolderRenameIn, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(editor)) -> dict:
    f = svc.rename_folder(db, ctx.auth.user, folder_id, body.name, body.version, _ip(request))
    return {"folder": {"id": f.id, "name": f.name, "version": f.version}}


@router.get("/library/folders/{folder_id}/impact")
def folder_impact(folder_id: int, db: Session = Depends(get_db), ctx: PermittedContext = Depends(editor)) -> dict:
    return svc.impact(db, folder_id)


@router.post("/library/folders/{folder_id}/delete")
def delete_folder(folder_id: int, request: Request, db: Session = Depends(get_db),
                  ctx: PermittedContext = Depends(editor)) -> dict:
    return svc.delete_folder(db, ctx.auth.user, folder_id, _ip(request))


@router.post("/library/folders/{folder_id}/files")
def upload(folder_id: int, request: Request, upload_files: list[UploadFile] = File(..., alias="files"),
           notes: list[str] = Form(default_factory=list), confirm_duplicates: bool = Form(False),
           db: Session = Depends(get_db), ctx: PermittedContext = Depends(editor),
           settings: Settings = Depends(get_settings)) -> dict:
    svc.check_upload_count(len(upload_files))               # báo lỗi trước khi đọc nội dung nếu gửi quá nhiều file
    items = [(f.filename, files.read_upload(f), notes[i] if i < len(notes) else None) for i, f in enumerate(upload_files)]
    results = svc.upload(db, ctx.auth.user, folder_id, items, settings.files_dir, confirm_duplicates, _ip(request))
    return {"results": results}


@router.get("/library/files/{file_id}/download")
def download(file_id: int, db: Session = Depends(get_db), ctx: PermittedContext = Depends(viewer),
             settings: Settings = Depends(get_settings)) -> FileResponse:
    path, name, _ = svc.download(db, file_id, settings.files_dir)
    # Luôn tải về (attachment), không để trình duyệt tự mở/chạy; .xlsm có macro chỉ phát lại byte.
    return FileResponse(path, media_type="application/octet-stream", filename=name,
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


@router.patch("/library/files/{file_id}")
def update_note(file_id: int, body: NoteIn, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    f = svc.update_note(db, ctx.auth.user, file_id, body.note, body.version, _ip(request))
    return {"file": {"id": f.id, "note": f.note, "version": f.version}}


@router.post("/library/files/{file_id}/delete")
def delete_file(file_id: int, request: Request, db: Session = Depends(get_db),
                ctx: PermittedContext = Depends(editor)) -> dict:
    svc.delete_file(db, ctx.auth.user, file_id, _ip(request))
    return {"ok": True}
