"""Nhập Excel nhiều dự án cho B1 (Rev nháp) và B2 (kế hoạch nháp) – spec 022 việc D.

Cùng cách làm với `cross_cost.import_costs` (cột Công trình, xem trước nhóm theo dự án, "bỏ dự án có lỗi", một giao dịch,
lô chung `ImportGroup`). Khác biệt: ghi vào **bản nháp có sẵn** của từng dự án. Dự án chưa có bản nháp, hoặc bản đã gửi/đã duyệt,
thì báo lỗi dự án đó; không bao giờ tự tạo bản mới hay ghi đè bản đã duyệt (không sửa đè baseline).
"""
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import ImportBatch, ImportGroup, Project, User
from ..permissions import Access
from . import audit, excel_import, files
from .cross_cost import PROJECT_COLUMN, _match_projects
from .excel_import import Parsed
from .imports_common import ImportSpec

KINDS = ("rev", "plan")
LABELS = {"rev": "Rev nháp", "plan": "kế hoạch nháp"}


@dataclass
class Target:
    """Bản nháp của một dự án: khung nhập (`spec`) đã gắn với bản đó."""
    spec: ImportSpec


# resolve(project) -> Target; ném AppError nếu dự án không có bản nháp sửa được (thông điệp là lý do hiện cho người dùng)
Resolver = Callable[[Project], Target]


def template_spec(kind: str, inner: ImportSpec) -> ImportSpec:
    """Khung sinh tệp mẫu: thêm cột Công trình đứng đầu vào cột của một dự án."""
    return ImportSpec(kind=kind, columns=[PROJECT_COLUMN, *inner.columns], validate=lambda db, p: ([], [], []), write=lambda *a: 0,
                      label=inner.label,
                      guide=["Cột Công trình ghi mã dự án (ví dụ P-001) hoặc đúng tên dự án; mỗi dòng thuộc một dự án.",
                             *inner.guide,
                             f"Chỉ nhập được vào {LABELS[kind]} đã có của dự án; dự án chưa có bản nháp thì tạo bản nháp ở dự án đó trước.",
                             "Một dòng lỗi ở dự án nào thì dự án đó chưa nhập được; bạn có thể bỏ các dự án có lỗi rồi nhập các dự án còn lại."])


def import_drafts(db: Session, actor: User, access: Access, *, kind: str, filename: str | None, data: bytes, mode: str,
                  expected_sha256: str | None, skip_projects: list[int] | None, files_dir: str, ip: str | None,
                  inner: ImportSpec, resolve: Resolver) -> dict:
    """Xem trước hoặc nhập MỘT tệp Excel có nhiều dự án vào bản nháp của từng dự án."""
    if kind not in KINDS:
        raise AppError.from_key("import_mode", status=422)
    if mode not in ("preview", "commit"):
        raise AppError.from_key("import_mode", status=422)
    template = template_spec(kind, inner)
    parsed = excel_import.read_sheet(filename, data, template.columns, max_rows=20_000)
    skip = set(skip_projects or [])
    names = {raw["project"].strip() for _, raw in parsed.rows if raw["project"].strip()}
    found, bad = _match_projects(db, access, names)
    errors: list[dict] = []
    per_project: dict[int, list[tuple[int, dict]]] = defaultdict(list)
    for number, raw in parsed.rows:
        name = raw["project"].strip()
        if not name:
            errors.append({"row": number, "column": "Công trình", "message": "Chưa ghi công trình (mã hoặc tên dự án).", "project": None})
        elif name in bad:
            errors.append({"row": number, "column": "Công trình", "message": bad[name], "project": None})
        else:
            per_project[found[name].id].append((number, raw))
    projects = {p.id: p for p in found.values()}
    groups, targets, items_by, warnings = [], {}, {}, []
    for pid, rows in sorted(per_project.items(), key=lambda kv: projects[kv[0]].code_key):
        p = projects[pid]
        g = {"project_id": pid, "code": p.code, "name": p.name, "rows": len(rows), "total": None, "error_count": 0, "skipped": pid in skip}
        groups.append(g)
        if pid in skip:
            continue
        try:
            target = resolve(p)
        except AppError as e:
            errors.append({"row": rows[0][0], "column": "Công trình", "message": f"Dự án {p.code}: {e.message}", "project": p.code})
            g["error_count"] += 1
            continue
        child = Parsed(sha256=parsed.sha256, rows=rows)
        items, errs, warns = target.spec.validate(db, child)
        for e in errs:
            errors.append({**e.as_dict(), "project": p.code})
        g["error_count"] += len(errs)
        g["total"] = sum(it["amount"] for it in items) if items and all(isinstance(it.get("amount"), int) for it in items) else None   # kế hoạch giữ số chữ nên không có tổng
        targets[pid] = target
        items_by[pid] = items
        warnings += [f"{p.code}: {w}" for w in warns]
        prev = db.scalars(select(ImportBatch).where(ImportBatch.kind == kind, ImportBatch.sha256 == parsed.sha256, ImportBatch.project_id == pid,
                                                    ImportBatch.deleted_at.is_(None)).order_by(ImportBatch.id.desc())).first()
        if prev is not None:
            warnings.insert(0, f"Tệp này đã nhập vào dự án {p.code} ngày {prev.created_at.strftime('%d/%m/%Y')}. Chỉ nhập lại nếu bạn chắc chắn.")
    errors.sort(key=lambda e: (e["row"], e["column"]))
    has_rows = bool(items_by)
    result = {"rows_read": len(parsed.rows), "groups": groups, "errors": errors, "warnings": warnings, "sha256": parsed.sha256,
              "can_commit": has_rows and not errors}
    if mode == "preview":
        return result
    if not expected_sha256 or expected_sha256.strip().lower() != parsed.sha256:
        raise AppError.from_key("import_hash_mismatch", status=409)
    if errors or not has_rows:
        raise AppError.from_key("import_has_errors", status=422, count=max(len(errors), 1), extra={"errors": errors})
    stored = files.store_bytes(files_dir, data)[0] if files_dir else None
    total_rows = sum(len(v) for v in items_by.values())
    group = ImportGroup(kind=kind, source=None, filename=(filename or "")[:300], sha256=parsed.sha256, rows=total_rows,
                        project_count=len(items_by), stored_name=stored, created_by=actor.id, updated_by=actor.id)
    db.add(group)
    db.flush()
    try:
        for pid, items in items_by.items():
            p = projects[pid]
            batch = ImportBatch(project_id=pid, kind=kind, source=None, filename=(filename or "")[:300], sha256=parsed.sha256, rows=len(items),
                                stored_name=stored, group_id=group.id, created_by=actor.id, updated_by=actor.id)
            db.add(batch)
            db.flush()
            count = targets[pid].spec.write(db, actor, items, ip)
            audit.record(db, action=f"import.{kind}", user_id=actor.id, email=actor.email, object_type="import_batch", object_id=batch.id, project_id=pid,
                         after={"filename": (filename or "")[:200], "sha256": parsed.sha256, "rows": count, "group_id": group.id},
                         summary=f"Nhập Excel nhiều dự án {filename or ''}: {count} {inner.label} vào {p.code}", ip=ip)
    except Exception:
        db.rollback()                                              # một dự án hỏng giữa chừng thì không dự án nào được ghi
        raise
    db.commit()
    return {**result, "imported": total_rows, "projects": len(items_by), "group_id": group.id}
