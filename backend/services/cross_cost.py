"""Ghi nhận và nhập chi phí thực tế cho nhiều dự án một lượt (spec 021, mục C và B).

Quy tắc: mỗi dòng đi qua đúng đường kiểm của một dự án (`b3.create_line`), nên quyền, kỳ đã chốt, mã hợp lệ,
ngày tương lai... y hệt nhập từng dự án. Khác biệt duy nhất: cả lượt là MỘT giao dịch, có lỗi ở bất kỳ dòng nào
thì không ghi dòng nào (dự án người này không thấy được coi như không tồn tại, cùng thông báo).
"""
from collections import Counter, defaultdict
from collections.abc import Callable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..errors import AppError
from ..models import CostLine, ImportBatch, ImportGroup, Project, User
from ..permissions import Access, can, require_project_visible, visible_project_ids
from . import audit, b3, excel_import, files, imports_common
from .excel_import import Parsed, RowError, _fold
from .imports_common import ImportSpec

MAX_ROWS = 200


def _err(index: int, field: str, message: str, how: str = "") -> dict:
    return {"index": index, "field": field, "message": message, "how_to_fix": how}


def _row_error(index: int, e: AppError) -> dict:
    field = next(iter(e.fields), "")
    return _err(index, field, e.message, e.how_to_fix)


def _key(project_id: int, data: dict, amount: Any) -> tuple:
    return (project_id, str(data.get("date")), (data.get("doc_no") or "").strip().lower(), str(amount))


def create_many(db: Session, actor: User, access: Access, lines: list[dict], *, dry_run: bool = False,
                allow_duplicates: bool = False, ip: str | None = None) -> dict:
    """Ghi nhiều dòng chi phí thủ công, mỗi dòng có `project_id`. Trả về {ok, created, projects, errors, warnings}."""
    if not lines:
        raise AppError("cross_empty", "Chưa có dòng nào để ghi.", "Nhập ít nhất một dòng.", 422)
    if len(lines) > MAX_ROWS:
        raise AppError("cross_too_many", f"Mỗi lượt chỉ ghi tối đa {MAX_ROWS} dòng (đang có {len(lines)}).", "Chia thành nhiều lượt.", 422)

    errors: list[dict] = []
    warnings: list[dict] = []
    created = 0
    per_project: Counter = Counter()
    seen: set[tuple] = set()
    cache: dict[int, Project | None] = {}
    sp = db.begin_nested()                                             # điểm lưu: lỗi hoặc chạy thử thì quay lại toàn bộ
    try:
        for i, raw in enumerate(lines):
            pid = raw.get("project_id")
            if not isinstance(pid, int):
                errors.append(_err(i, "project_id", "Chưa chọn dự án.", "Chọn dự án cho dòng này."))
                continue
            if pid not in cache:
                try:
                    cache[pid] = require_project_visible(db, access, pid)
                except AppError:
                    cache[pid] = None
            project = cache[pid]
            if project is None:
                errors.append(_err(i, "project_id", "Không tìm thấy dự án.", "Chọn lại dự án trong danh sách."))
                continue
            data = {k: v for k, v in raw.items() if k != "project_id"}
            try:
                line = b3.create_line(db, actor, access, project, data, ip, commit=False)
            except AppError as e:
                errors.append(_row_error(i, e))
                continue
            created += 1
            per_project[project.code] += 1
            if not allow_duplicates:
                k = _key(pid, data, line.amount)
                dup_in_batch = k in seen
                seen.add(k)
                dup_in_db = bool(line.doc_no) and db.scalar(
                    select(CostLine.id).where(CostLine.project_id == pid, CostLine.deleted_at.is_(None), CostLine.id != line.id,
                                              CostLine.date == line.date, CostLine.doc_no == line.doc_no, CostLine.amount == line.amount).limit(1)) is not None
                if dup_in_batch or dup_in_db:
                    warnings.append({"index": i, "code": "duplicate",
                                     "message": f"Dòng {i + 1} có vẻ trùng một chứng từ đã có (cùng ngày, số chứng từ và số tiền)."})
    except Exception:
        sp.rollback()
        raise
    blocked = bool(errors) or (bool(warnings) and not allow_duplicates and not dry_run)
    if dry_run or blocked:
        sp.rollback()
    else:
        sp.commit()
        db.commit()
    result = {"ok": not errors, "dry_run": dry_run, "created": 0 if (dry_run or blocked) else created, "would_create": created,
              "projects": [{"code": c, "count": n} for c, n in sorted(per_project.items())], "errors": errors, "warnings": warnings}
    if not dry_run and errors:
        raise AppError("cross_rows_invalid", f"Có {len(errors)} dòng chưa hợp lệ nên chưa ghi dòng nào.", "Sửa các dòng báo lỗi rồi ghi lại.", 422,
                       extra={"errors": errors})
    if not dry_run and warnings:
        raise AppError("cross_duplicates", f"Có {len(warnings)} dòng có vẻ trùng chứng từ đã có.", "Kiểm lại, hoặc chọn vẫn ghi nếu đúng là chứng từ khác.", 409,
                       extra={"warnings": warnings})
    return result


# ---------------------------------------------------------------- nhập Excel nhiều dự án (việc B)

PROJECT_COLUMN = ("project", "Công trình", True)
NOT_FOUND = "Không tìm thấy dự án '{x}' trong các dự án bạn được nhập chi phí."


def _match_projects(db: Session, access: Access, names: set[str]) -> tuple[dict[str, Project], dict[str, str]]:
    """Khớp tên ô "Công trình" với dự án người này thấy: mã trước, tên sau. Dự án không thấy giống như không có thật."""
    ids = visible_project_ids(db, access)
    stmt = select(Project).where(Project.deleted_at.is_(None))
    if ids is not None:
        stmt = stmt.where(Project.id.in_(ids or {-1}))
    projects = list(db.scalars(stmt))
    by_code, by_name = defaultdict(list), defaultdict(list)
    for p in projects:
        by_code[_fold(p.code)].append(p)
        by_name[_fold(p.name)].append(p)
    found: dict[str, Project] = {}
    bad: dict[str, str] = {}
    for raw in names:
        key = _fold(raw)
        hits = by_code.get(key) or by_name.get(key) or []
        if len(hits) == 1:
            found[raw] = hits[0]
        elif len(hits) > 1:
            bad[raw] = f"Tên '{raw}' trùng nhiều dự án ({', '.join(sorted(p.code for p in hits))}). Dùng mã dự án trong cột Công trình."
        else:
            bad[raw] = NOT_FOUND.format(x=raw)
    return found, bad


def cross_cost_spec() -> ImportSpec:
    """Khung để sinh tệp mẫu (cột Công trình đứng đầu); việc kiểm và ghi làm ở `import_costs`."""
    from ..routes.b3 import COST_COLUMNS
    return ImportSpec(kind="cost", columns=[PROJECT_COLUMN, *COST_COLUMNS], validate=lambda db, p: ([], [], []), write=lambda *a: 0, label="dòng chi phí",
                      guide=["Cột Công trình ghi mã dự án (ví dụ P-001) hoặc đúng tên dự án; mỗi dòng thuộc một dự án.",
                             "Các cột còn lại như tệp nhập chi phí một dự án: ngày dd/mm/yyyy, mã chi phí, loại chứng từ, số chứng từ, đối tượng, số tiền, diễn giải.",
                             "Một dòng lỗi ở dự án nào thì dự án đó chưa nhập được; bạn có thể bỏ các dự án có lỗi rồi nhập các dự án còn lại."])


def import_costs(db: Session, actor: User, access: Access, *, filename: str | None, data: bytes, source: str, mode: str,
                 expected_sha256: str | None, skip_projects: list[int] | None, files_dir: str, ip: str | None,
                 spec_for: Callable[[Project, int | None], ImportSpec]) -> dict:
    """Xem trước hoặc nhập MỘT tệp chi phí có nhiều dự án. `spec_for(project, batch_id)` trả khung nhập chi phí của một dự án.

    Mỗi dòng đi qua đúng bộ kiểm của nhập một dự án. Nhập thật chỉ chạy khi MỌI dự án (trừ dự án bị bỏ) hết lỗi và ghi trong một giao dịch.
    """
    if mode not in ("preview", "commit"):
        raise AppError.from_key("import_mode", status=422)
    if source not in ("BRAVO", "CONG_TRUONG"):
        raise AppError("source_invalid", "Nguồn nhập chưa đúng.", "Chọn Bravo hoặc Công trường (Excel).", 422, {"source": "Chọn nguồn."})
    template = cross_cost_spec()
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
    groups, items_by, warnings = [], {}, []
    for pid, rows in sorted(per_project.items(), key=lambda kv: projects[kv[0]].code_key):
        p = projects[pid]
        g = {"project_id": pid, "code": p.code, "name": p.name, "rows": len(rows), "total": None, "error_count": 0, "skipped": pid in skip}
        groups.append(g)
        if pid in skip:
            continue
        problem = None
        if not can(access, "b3.import", pid):
            problem = f"Bạn chưa có quyền nhập chi phí từ Excel ở dự án {p.code}."
        else:
            try:
                b3._running(p)
            except AppError as e:
                problem = f"Dự án {p.code}: {e.message}"
        if problem:
            errors.append({"row": rows[0][0], "column": "Công trình", "message": problem, "project": p.code})
            g["error_count"] += 1
            continue
        child = Parsed(sha256=parsed.sha256, rows=rows)
        spec = spec_for(p, None)
        items, errs, warns = spec.validate(db, child)
        for e in errs:
            errors.append({**e.as_dict(), "project": p.code})
        g["error_count"] += len(errs)
        g["total"] = sum(it["amount"] for it in items)
        items_by[pid] = items
        warnings += [f"{p.code}: {w}" for w in warns]
        prev = db.scalars(select(ImportBatch).where(ImportBatch.kind == "cost", ImportBatch.sha256 == parsed.sha256, ImportBatch.project_id == pid,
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
    group = ImportGroup(kind="cost", source=source, filename=(filename or "")[:300], sha256=parsed.sha256, rows=total_rows,
                        project_count=len(items_by), stored_name=stored, created_by=actor.id, updated_by=actor.id)
    db.add(group)
    db.flush()
    for pid, items in items_by.items():
        p = projects[pid]
        batch = ImportBatch(project_id=pid, kind="cost", source=source, filename=(filename or "")[:300], sha256=parsed.sha256, rows=len(items),
                            stored_name=stored, group_id=group.id, created_by=actor.id, updated_by=actor.id)
        db.add(batch)
        db.flush()
        count = spec_for(p, batch.id).write(db, actor, items, ip)
        audit.record(db, action="import.cost", user_id=actor.id, email=actor.email, object_type="import_batch", object_id=batch.id, project_id=pid,
                     after={"filename": (filename or "")[:200], "sha256": parsed.sha256, "rows": count, "source": source, "group_id": group.id},
                     summary=f"Nhập Excel nhiều dự án {filename or ''}: {count} dòng chi phí vào {p.code}", ip=ip)
    db.commit()
    return {**result, "imported": total_rows, "projects": len(items_by), "group_id": group.id}
