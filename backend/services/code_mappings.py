"""Ánh xạ mã nguồn khác (Bravo, Excel công trường, mã cũ) sang nút mã chi phí của dự án (spec 002 mục 5).

Một mã nguồn (nguồn + mã, không phân biệt hoa thường) chỉ về một nút; nhiều mã nguồn cùng về một nút được (TC9).
Gỡ ánh xạ = đặt `deleted_at` (không xoá cứng); gỡ rồi thêm lại cùng mã nguồn được nhờ chỉ mục duy nhất từng phần.
"""
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock
from ..cost_codes import SOURCE_CODE_MAX, SOURCES
from ..errors import AppError
from ..models import CodeMapping, ProjectCostCode, User
from ..permissions import Access
from . import audit, catalog
from . import code_tree as ct

_UNSET: Any = object()


def validate_source(source: str | None) -> str:
    key = (source or "").strip().upper()
    if key not in SOURCES:
        err = AppError.from_key("source_invalid", status=422, source=(source or "").strip())
        err.fields = {"source": err.message}
        raise err
    return key


def validate_source_code(raw: str | None) -> str:
    code = (raw or "").strip()
    if not code or len(code) > SOURCE_CODE_MAX or any(ord(c) < 32 or ord(c) == 127 for c in code):
        raise AppError.from_key("validation", status=422,
                                fields={"source_code": f"Mã nguồn cần từ 1 đến {SOURCE_CODE_MAX} ký tự, không chứa ký tự điều khiển."})
    return code


def _target(db: Session, project_id: int, node_id: int | None) -> ProjectCostCode:
    """Nút đích: thuộc đúng dự án, chưa xoá và đang dùng thật (không nằm trong nhánh ngừng dùng)."""
    row = db.get(ProjectCostCode, node_id) if node_id is not None else None
    if row is not None and (row.project_id != project_id or row.deleted_at is not None):
        row = None
    if row is not None:
        by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, project_id))
        if row.id not in by_id or not ct.effective_active(by_id, row.id):
            row = None
    if row is None:
        err = AppError.from_key("target_invalid", status=422)
        err.fields = {"project_code_id": err.message}
        raise err
    return row


def _snapshot(m: CodeMapping, node: ProjectCostCode | None = None) -> dict:
    return {"source": m.source, "source_code": m.source_code, "project_code_id": m.project_code_id,
            "target": node.code if node else None}


def _existing(db: Session, project_id: int, source: str, key: str, exclude_id: int | None = None) -> CodeMapping | None:
    stmt = select(CodeMapping).where(CodeMapping.project_id == project_id, CodeMapping.source == source,
                                     CodeMapping.source_code_key == key, CodeMapping.deleted_at.is_(None))
    if exclude_id is not None:
        stmt = stmt.where(CodeMapping.id != exclude_id)
    return db.scalar(stmt)


def _duplicate(db: Session, source: str, code: str, found: CodeMapping) -> AppError:
    node = db.get(ProjectCostCode, found.project_code_id)
    err = AppError.from_key("mapping_duplicate", status=409, source=SOURCES[source], source_code=code)
    err.fields = {"source_code": f"{err.message} Đang trỏ tới {node.code if node else 'một mã khác'}."}
    return err


def list_mappings(db: Session, project_id: int, access: Access, source: str | None = None, q: str | None = None) -> list[dict]:
    """Chỉ trả ánh xạ có nút đích nằm trong phạm vi của người xem (nút chỉ làm đường dẫn không tính)."""
    visible = {n["id"]: n for n in catalog.tree_out(db, ProjectCostCode, project_id, access) if not n["context_only"]}
    stmt = select(CodeMapping).where(CodeMapping.project_id == project_id, CodeMapping.deleted_at.is_(None))
    if source:
        stmt = stmt.where(CodeMapping.source == source.strip().upper())
    out = []
    for m in db.scalars(stmt.order_by(CodeMapping.source, CodeMapping.source_code_key)):
        node = visible.get(m.project_code_id)
        if node is None:
            continue
        if q and q.strip():
            needle = q.strip().casefold()
            if needle not in m.source_code_key and needle not in node["code"].casefold() and needle not in node["name"].casefold():
                continue
        out.append({"id": m.id, "source": m.source, "source_name": SOURCES.get(m.source, m.source),
                    "source_code": m.source_code, "project_code_id": m.project_code_id, "target_code": node["code"],
                    "target_name": node["name"], "version": m.version})
    return out


def add_mapping(db: Session, actor: User, project_id: int, source: str, source_code: str, node_id: int,
                ip: str | None = None, commit: bool = True) -> CodeMapping:
    source = validate_source(source)
    code = validate_source_code(source_code)
    node = _target(db, project_id, node_id)
    key = ct.code_key(code)
    found = _existing(db, project_id, source, key)
    if found is not None:
        raise _duplicate(db, source, code, found)
    row = CodeMapping(project_id=project_id, source=source, source_code=code, source_code_key=key,
                      project_code_id=node.id, created_by=actor.id, updated_by=actor.id)
    db.add(row)
    try:
        db.flush()
    except IntegrityError:   # hai người thêm cùng lúc: chỉ mục duy nhất từng phần là chốt chặn cuối
        db.rollback()
        err = AppError.from_key("mapping_duplicate", status=409, source=SOURCES[source], source_code=code)
        err.fields = {"source_code": err.message}
        raise err from None
    audit.record(db, action="code_mapping.create", user_id=actor.id, email=actor.email, object_type="code_mapping",
                 object_id=row.id, project_id=project_id, after=_snapshot(row, node),
                 summary=f"Ánh xạ {SOURCES[source]} {code} → {node.code}", ip=ip)
    if commit:
        db.commit()
    return row


def get_mapping(db: Session, project_id: int, mapping_id: int) -> CodeMapping:
    row = db.get(CodeMapping, mapping_id)
    if row is None or row.deleted_at is not None or row.project_id != project_id:
        raise AppError.from_key("not_found", status=404)
    return row


def update_mapping(db: Session, actor: User, project_id: int, mapping_id: int, *, version: int | None,
                   source: Any = _UNSET, source_code: Any = _UNSET, project_code_id: Any = _UNSET,
                   ip: str | None = None) -> CodeMapping:
    row = get_mapping(db, project_id, mapping_id)
    ct.check_version(row, version)
    before_node = db.get(ProjectCostCode, row.project_code_id)
    before = _snapshot(row, before_node)
    new_source = validate_source(source) if source is not _UNSET else row.source
    new_code = validate_source_code(source_code) if source_code is not _UNSET else row.source_code
    node = _target(db, project_id, project_code_id) if project_code_id is not _UNSET else before_node
    key = ct.code_key(new_code)
    found = _existing(db, project_id, new_source, key, exclude_id=row.id)
    if found is not None:
        raise _duplicate(db, new_source, new_code, found)
    row.source, row.source_code, row.source_code_key, row.project_code_id = new_source, new_code, key, node.id
    row.updated_by = actor.id
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        err = AppError.from_key("mapping_duplicate", status=409, source=SOURCES[new_source], source_code=new_code)
        err.fields = {"source_code": err.message}
        raise err from None
    audit.record(db, action="code_mapping.update", user_id=actor.id, email=actor.email, object_type="code_mapping",
                 object_id=row.id, project_id=project_id, before=before, after=_snapshot(row, node),
                 summary=f"Sửa ánh xạ {SOURCES[new_source]} {new_code} → {node.code}", ip=ip)
    db.commit()
    return row


def remove_mapping(db: Session, actor: User, project_id: int, mapping_id: int, ip: str | None = None) -> None:
    row = get_mapping(db, project_id, mapping_id)
    node = db.get(ProjectCostCode, row.project_code_id)
    row.deleted_at = clock.now()
    row.deleted_by = actor.id
    audit.record(db, action="code_mapping.remove", user_id=actor.id, email=actor.email, object_type="code_mapping",
                 object_id=row.id, project_id=project_id, before=_snapshot(row, node),
                 summary=f"Gỡ ánh xạ {SOURCES.get(row.source, row.source)} {row.source_code}", ip=ip)
    db.commit()
