"""Nhập cây mã chi phí và ánh xạ mã từ Excel (spec 002 mục 6; plan 002 mục 6).

Quy trình hai lần gọi, **máy chủ không giữ trạng thái và không ghi tệp ra đĩa**:
1. `preview`: đọc tệp, kiểm hết các dòng, trả danh sách lỗi theo dòng và mã băm SHA-256. Chưa ghi gì.
2. `commit`: người dùng gửi lại **đúng tệp đó** kèm mã băm của bước 1; máy chủ đọc và kiểm lại từ đầu rồi ghi
   **tất cả hoặc không ghi gì** trong một giao dịch.

Cột dưới đây là **cột tạm** vì công ty chưa gửi file mẫu (Q4): đổi cột chỉ cần sửa `TREE_COLUMNS` và `MAP_COLUMNS`.
Tệp được mở `read_only`, `data_only` (không chạy công thức, không đọc liên kết ngoài); giá trị luôn là chữ thường.
"""
import hashlib
import io
import unicodedata
import zipfile
from dataclasses import dataclass, field
from typing import Any

from openpyxl import Workbook, load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..cost_codes import (IMPORT_MAX_BYTES, IMPORT_MAX_ROWS, IMPORT_MAX_UNCOMPRESSED, MAX_LEVEL, SOURCES, UNITS)
from ..errors import AppError
from ..models import (CodeMapping, CostCodeTemplate, Department, ProjectCodeDepartment, ProjectCostCode,
                      TemplateCodeDepartment, User)
from . import audit, code_mappings
from . import code_tree as ct

# (khoá, tiêu đề cột, bắt buộc)
TREE_COLUMNS = [("code", "Mã", True), ("name", "Tên", True), ("parent", "Mã cha", False),
                ("unit", "Đơn vị tính", False), ("depts", "Phòng", False)]
MAP_COLUMNS = [("source", "Nguồn", True), ("source_code", "Mã nguồn", True), ("target", "Mã chi phí của dự án", True)]

KINDS = {"catalog_tree", "project_tree", "mappings"}


@dataclass
class RowError:
    row: int
    column: str
    message: str

    def as_dict(self) -> dict:
        return {"row": self.row, "column": self.column, "message": self.message}


@dataclass
class Parsed:
    sha256: str
    rows: list[tuple[int, dict[str, str]]] = field(default_factory=list)   # (số dòng trong tệp, giá trị theo khoá cột)
    errors: list[RowError] = field(default_factory=list)


# =====================================================================================
# Đọc tệp an toàn
# =====================================================================================

def _fold(text: str) -> str:
    """So khớp tiêu đề cột: không phân biệt hoa thường, dấu, khoảng trắng thừa (đ → d)."""
    t = unicodedata.normalize("NFD", str(text).strip().casefold().replace("đ", "d"))
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def check_upload(filename: str | None, data: bytes) -> None:
    """Chặn tệp sai loại, quá lớn, ZIP phình to trước khi mở bằng openpyxl."""
    if len(data) > IMPORT_MAX_BYTES:
        raise AppError.from_key("import_too_big", status=413, max_mb=IMPORT_MAX_BYTES // (1024 * 1024))
    name = (filename or "").strip().lower()
    # .xlsm (có macro) được đọc như .xlsx: openpyxl chỉ đọc số liệu, không bao giờ chạy macro (lão đại duyệt 27/11/2026).
    if not name.endswith((".xlsx", ".xlsm")) or not data.startswith(b"PK\x03\x04"):
        raise AppError.from_key("import_not_xlsx", status=422)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            infos = z.infolist()
            if len(infos) > 2000 or sum(i.file_size for i in infos) > IMPORT_MAX_UNCOMPRESSED:
                raise AppError.from_key("import_unzipped_big", status=422)
            if "xl/workbook.xml" not in {i.filename for i in infos}:
                raise AppError.from_key("import_bad_file", status=422)
    except zipfile.BadZipFile:
        raise AppError.from_key("import_bad_file", status=422) from None


def read_sheet(filename: str | None, data: bytes, columns: list[tuple[str, str, bool]], max_rows: int = IMPORT_MAX_ROWS,
               sheet: str | list[str] | None = None) -> Parsed:
    """Đọc một trang tính: hàng 1 là tiêu đề, các hàng sau là dữ liệu (bỏ hàng trống).

    Mặc định đọc trang đầu tiên. `sheet` (tên hoặc danh sách tên chấp nhận, so khớp không phân biệt hoa thường, dấu)
    chọn trang theo tên (spec 023: tệp có hai trang BOQ và Tiến độ tổng); không có trang nào khớp thì lỗi `import_sheet_missing`.
    """
    check_upload(filename, data)
    parsed = Parsed(sha256=hashlib.sha256(data).hexdigest())
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            if sheet is None:
                ws = wb.worksheets[0]
            else:
                wanted = {_fold(x) for x in ([sheet] if isinstance(sheet, str) else sheet)}
                found = [w for w in wb.worksheets if _fold(w.title) in wanted]
                if not found:
                    names = sheet if isinstance(sheet, str) else sheet[0]
                    raise AppError.from_key("import_sheet_missing", status=422, name=names)
                ws = found[0]
            rows_iter = ws.iter_rows(values_only=True)
            header = next(rows_iter, None)
            if header is None:
                raise AppError.from_key("import_header_missing", status=422, missing=", ".join(h for _, h, req in columns if req))
            positions = {_fold(v): i for i, v in enumerate(header) if v is not None and str(v).strip()}
            missing = [h for _, h, req in columns if req and _fold(h) not in positions]
            if missing:
                raise AppError.from_key("import_header_missing", status=422, missing=", ".join(missing))
            for number, values in enumerate(rows_iter, start=2):
                row = {key: (_cell(values[positions[_fold(h)]]) if _fold(h) in positions and positions[_fold(h)] < len(values) else "")
                       for key, h, _ in columns}
                if not any(row.values()):
                    continue                                             # hàng trống
                if len(parsed.rows) >= max_rows:
                    raise AppError.from_key("import_too_many_rows", status=422, max_rows=max_rows)
                parsed.rows.append((number, row))
        finally:
            wb.close()
    except AppError:
        raise
    except Exception:   # tệp hỏng hoặc cấu trúc lạ: không lộ chi tiết nội bộ
        raise AppError.from_key("import_bad_file", status=422) from None
    return parsed


# =====================================================================================
# Kiểm cây mã
# =====================================================================================

@dataclass
class TreeRow:
    row: int
    code: str
    name: str
    parent_code: str
    unit: str | None
    dept_ids: list[int]
    level: int = 0
    ok: bool = True


def _msg(err: AppError, field_name: str | None = None) -> str:
    if field_name and err.fields.get(field_name):
        return err.fields[field_name]
    return " ".join(x for x in (err.message, err.how_to_fix) if x)


def validate_tree(db: Session, parsed: Parsed, model: type, project_id: int | None, allow_out_of_range: bool,
                  allow_level1: bool) -> tuple[list[TreeRow], list[RowError]]:
    """Kiểm từng dòng và quan hệ cha–con, gom **mọi** lỗi (không dừng ở lỗi đầu tiên)."""
    errors = list(parsed.errors)
    existing_rows = ct.load_rows(db, model, project_id, include_deleted=True)
    existing_keys = {r.code_key: r for r in existing_rows}
    live = {r.code_key: ct.to_node(r) for r in existing_rows if r.deleted_at is None}
    depts = {d.code.casefold(): d for d in db.scalars(select(Department).where(
        Department.is_active.is_(True), Department.deleted_at.is_(None)))}
    h = {k: header for k, header, _ in TREE_COLUMNS}

    rows: list[TreeRow] = []
    seen: dict[str, int] = {}
    for number, raw in parsed.rows:
        row_ok = True
        try:
            code = ct.validate_code(raw["code"])
        except AppError as e:
            errors.append(RowError(number, h["code"], _msg(e, "code")))
            code, row_ok = raw["code"].strip(), False
        try:
            name = ct.validate_name(raw["name"])
        except AppError as e:
            errors.append(RowError(number, h["name"], _msg(e, "name")))
            name, row_ok = raw["name"].strip(), False
        key = ct.code_key(code)
        if row_ok:
            if key in seen:
                errors.append(RowError(number, h["code"], f"Mã '{code}' bị trùng với dòng {seen[key]} trong tệp."))
                row_ok = False
            else:
                seen[key] = number
            if key in existing_keys:
                state = "đã có trong cây" if key in live else "đang nằm trong thùng rác"
                errors.append(RowError(number, h["code"], f"Mã '{code}' {state}. Dùng mã khác hoặc bỏ dòng này."))
                row_ok = False
        dept_ids: list[int] = []
        for part in [p.strip() for p in raw["depts"].replace(",", ";").split(";") if p.strip()]:
            d = depts.get(part.casefold())
            if d is None:
                errors.append(RowError(number, h["depts"], f"Phòng '{part}' không có trong danh sách phòng ban đang dùng."))
                row_ok = False
            elif d.id not in dept_ids:
                dept_ids.append(d.id)
        rows.append(TreeRow(number, code, name, raw["parent"].strip(), raw["unit"].strip() or None, dept_ids, ok=row_ok))

    by_key = {ct.code_key(r.code): r for r in rows}

    # Quan hệ cha–con: tìm cha trong tệp trước, rồi trong cây hiện có; tính cấp; bắt vòng lặp và vượt cấp.
    live_index = ct.index(live.values())
    state: dict[str, int | None] = {}    # khoá mã dòng trong tệp -> cấp (None = đang tính / lỗi)
    root_of_row: dict[str, str] = {}

    def resolve(row: TreeRow) -> int | None:
        key = ct.code_key(row.code)
        if key in state:
            return state[key]
        state[key] = None                                # đánh dấu đang tính: gặp lại nghĩa là vòng lặp
        if not row.parent_code:
            if not allow_level1:
                errors.append(RowError(row.row, h["parent"], _msg(AppError.from_key("level1_fixed", status=422))))
                return None
            try:
                ct.check_level1_code(row.code, allow_out_of_range)
            except AppError as e:
                errors.append(RowError(row.row, h["code"], _msg(e, "code")))
                return None
            state[key] = 1
            root_of_row[key] = row.code
            return 1
        pkey = ct.code_key(row.parent_code)
        if pkey in by_key:
            parent_level = resolve(by_key[pkey])
            if parent_level is None:
                if state.get(pkey) is None and not _has_error(by_key[pkey]):
                    errors.append(RowError(row.row, h["parent"], f"Mã cha '{row.parent_code}' tạo thành vòng lặp với mã con."))
                return None
            root_code = root_of_row[pkey]
        elif pkey in live:
            parent_level = live[pkey].level
            root_code = ct.root_of(live_index, live[pkey].id).code
        else:
            errors.append(RowError(row.row, h["parent"], f"Mã cha '{row.parent_code}' không có trong tệp hay trong cây hiện tại."))
            return None
        level = parent_level + 1
        if level > MAX_LEVEL:
            errors.append(RowError(row.row, h["parent"], _msg(AppError.from_key("tree_depth", status=422))))
            return None
        try:
            ct.check_placement(root_code, level)
        except AppError as e:
            errors.append(RowError(row.row, h["parent"], _msg(e, "parent_id")))
            return None
        state[key] = level
        root_of_row[key] = root_code
        return level

    def _has_error(r: TreeRow) -> bool:
        return any(e.row == r.row for e in errors)

    for r in rows:
        if r.ok:
            level = resolve(r)
            if level is None:
                r.ok = False
            else:
                r.level = level
                try:
                    r.unit = ct.validate_unit(r.unit, level)
                except AppError as e:
                    errors.append(RowError(r.row, h["unit"], _msg(e, "unit")))
                    r.ok = False
    # Dòng có cha ở dòng lỗi thì không tính tiếp được: các lỗi gốc đã báo ở dòng cha.
    errors.sort(key=lambda e: (e.row, e.column))
    return rows, errors


def _write_tree(db: Session, actor: User, model: type, project_id: int | None, rows: list[TreeRow], ip: str | None) -> int:
    """Ghi theo từng cấp (cha trước con), nhật ký từng nút như tạo tay. Gọi trong giao dịch của người gọi."""
    existing = {r.code_key: r for r in ct.load_rows(db, model, project_id)}
    created: dict[str, Any] = {}
    next_order: dict[int | None, int] = {}
    for r in existing.values():
        next_order[r.parent_id] = max(next_order.get(r.parent_id, -1), r.sort_order)
    link_model, fk = (ProjectCodeDepartment, "project_code_id") if model is ProjectCostCode else (TemplateCodeDepartment, "template_id")
    kind_label = "mã chi phí" if model is ProjectCostCode else "mã chuẩn"
    kind_action = "project_code" if model is ProjectCostCode else "catalog_code"
    count = 0
    for level in range(1, MAX_LEVEL + 1):
        batch = [r for r in rows if r.level == level]
        for r in batch:
            key = ct.code_key(r.code)
            parent = None
            if r.parent_code:
                pkey = ct.code_key(r.parent_code)
                parent = created.get(pkey) or existing.get(pkey)
            order = next_order.get(parent.id if parent else None, -1) + 1
            next_order[parent.id if parent else None] = order
            kwargs: dict[str, Any] = dict(code=r.code, code_key=key, name=r.name, level=level,
                                          parent_id=parent.id if parent else None, unit=r.unit, is_active=True,
                                          sort_order=order, created_by=actor.id, updated_by=actor.id)
            if model is ProjectCostCode:
                kwargs.update(project_id=project_id, is_custom=True)
            node = model(**kwargs)
            db.add(node)
            created[key] = node
        db.flush()
        for r in batch:
            node = created[ct.code_key(r.code)]
            for did in r.dept_ids:
                db.add(link_model(**{fk: node.id, "department_id": did}))
            audit.record(db, action=f"{kind_action}.create", user_id=actor.id, email=actor.email, object_type=kind_action,
                         object_id=node.id, project_id=project_id, after={"code": node.code, "name": node.name, "level": node.level,
                                                                          "parent_id": node.parent_id, "unit": node.unit, "via": "excel"},
                         summary=f"Nhập Excel: thêm {kind_label} {node.code} – {node.name}", ip=ip)
            count += 1
    db.flush()
    return count


# =====================================================================================
# Kiểm ánh xạ
# =====================================================================================

@dataclass
class MapRow:
    row: int
    source: str
    source_code: str
    node_id: int | None
    ok: bool = True


def _source_key(text: str) -> str | None:
    f = _fold(text)
    for key, name in SOURCES.items():
        if f in (_fold(key), _fold(name)):
            return key
    return None


def validate_mappings(db: Session, parsed: Parsed, project_id: int) -> tuple[list[MapRow], list[RowError]]:
    errors = list(parsed.errors)
    h = {k: header for k, header, _ in MAP_COLUMNS}
    by_id = ct.index(ct.to_node(r) for r in ct.load_rows(db, ProjectCostCode, project_id))
    targets = {ct.code_key(n.code): n for n in by_id.values() if ct.effective_active(by_id, n.id)}
    out: list[MapRow] = []
    seen: dict[tuple[str, str], int] = {}
    for number, raw in parsed.rows:
        ok = True
        source = _source_key(raw["source"])
        if source is None:
            errors.append(RowError(number, h["source"], f"Nguồn '{raw['source']}' không có trong danh sách ({', '.join(SOURCES.values())})."))
            ok = False
        try:
            code = code_mappings.validate_source_code(raw["source_code"])
        except AppError as e:
            errors.append(RowError(number, h["source_code"], _msg(e, "source_code")))
            code, ok = raw["source_code"], False
        node = targets.get(ct.code_key(raw["target"]))
        if node is None:
            errors.append(RowError(number, h["target"], f"Mã chi phí '{raw['target']}' không có trong cây mã của dự án hoặc đã ngừng dùng."))
            ok = False
        if ok and source is not None:
            key = (source, ct.code_key(code))
            if key in seen:
                errors.append(RowError(number, h["source_code"], f"Mã nguồn '{code}' bị trùng với dòng {seen[key]} trong tệp. Một mã nguồn chỉ về một mã chi phí."))
                ok = False
            else:
                seen[key] = number
            found = code_mappings._existing(db, project_id, source, key[1])
            if found is not None:
                errors.append(RowError(number, h["source_code"], f"Mã nguồn '{code}' ({SOURCES[source]}) đã được ánh xạ. Sửa ánh xạ cũ hoặc bỏ dòng này."))
                ok = False
        out.append(MapRow(number, source or "", code, node.id if node else None, ok))
    errors.sort(key=lambda e: (e.row, e.column))
    return out, errors


def _write_mappings(db: Session, actor: User, project_id: int, rows: list[MapRow], ip: str | None) -> int:
    """Ghi hàng loạt (đã kiểm ở trên nên không kiểm lại từng dòng để khỏi đọc cây nhiều lần), nhật ký từng dòng."""
    codes = {r.id: r.code for r in ct.load_rows(db, ProjectCostCode, project_id)}
    for r in rows:
        m = CodeMapping(project_id=project_id, source=r.source, source_code=r.source_code,
                        source_code_key=ct.code_key(r.source_code), project_code_id=r.node_id,
                        created_by=actor.id, updated_by=actor.id)
        db.add(m)
        db.flush()
        audit.record(db, action="code_mapping.create", user_id=actor.id, email=actor.email, object_type="code_mapping",
                     object_id=m.id, project_id=project_id,
                     after={"source": m.source, "source_code": m.source_code, "target": codes.get(r.node_id), "via": "excel"},
                     summary=f"Nhập Excel: ánh xạ {SOURCES[m.source]} {m.source_code} → {codes.get(r.node_id)}", ip=ip)
    return len(rows)


# =====================================================================================
# Điểm vào: xem trước và nhập
# =====================================================================================

def _summary(parsed: Parsed, errors: list[RowError]) -> dict:
    return {"rows_read": len(parsed.rows), "errors": [e.as_dict() for e in errors], "sha256": parsed.sha256,
            "can_commit": bool(parsed.rows) and not errors}


def run_import(db: Session, actor: User, kind: str, *, project_id: int | None, filename: str | None, data: bytes,
               mode: str, expected_sha256: str | None, is_admin: bool, ip: str | None = None) -> dict:
    if kind not in KINDS:
        raise AppError.from_key("not_found", status=404)
    if mode not in ("preview", "commit"):
        raise AppError.from_key("import_mode", status=422)
    columns = MAP_COLUMNS if kind == "mappings" else TREE_COLUMNS
    parsed = read_sheet(filename, data, columns)
    if kind == "mappings":
        map_rows, errors = validate_mappings(db, parsed, project_id)
        tree_rows: list[TreeRow] = []
    else:
        model = CostCodeTemplate if kind == "catalog_tree" else ProjectCostCode
        tree_rows, errors = validate_tree(db, parsed, model, project_id, allow_out_of_range=is_admin and kind == "catalog_tree",
                                          allow_level1=kind == "catalog_tree")
        map_rows = []
    result = _summary(parsed, errors)
    if mode == "preview":
        return result
    # ---- commit
    if not expected_sha256 or expected_sha256.strip().lower() != parsed.sha256:
        raise AppError.from_key("import_hash_mismatch", status=409)
    if errors or not parsed.rows:
        err = AppError.from_key("import_has_errors", status=422, count=max(len(errors), 1), extra={"errors": result["errors"]})
        raise err
    if kind == "mappings":
        count = _write_mappings(db, actor, project_id, map_rows, ip)
        action, object_type = "import.mappings", "code_mapping"
    else:
        count = _write_tree(db, actor, CostCodeTemplate if kind == "catalog_tree" else ProjectCostCode, project_id, tree_rows, ip)
        action, object_type = "import.cost_tree", "catalog_code" if kind == "catalog_tree" else "project_code"
    # Một mục nhật ký cho cả lô: tên tệp, mã băm, số dòng, người nhập (không chứa nội dung từng dòng).
    audit.record(db, action=action, user_id=actor.id, email=actor.email, object_type=object_type, project_id=project_id,
                 after={"filename": (filename or "")[:200], "sha256": parsed.sha256, "rows": count},
                 summary=f"Nhập Excel {filename or ''}: {count} dòng", ip=ip)
    db.commit()
    return {**result, "imported": count}


# =====================================================================================
# Tệp mẫu do máy chủ tự sinh
# =====================================================================================

def build_template(kind: str) -> bytes:
    """Tệp mẫu: trang đầu chỉ có hàng tiêu đề (cột Mã định dạng chữ để Excel không bỏ số 0 cuối), trang hai là hướng dẫn."""
    if kind not in KINDS:
        raise AppError.from_key("not_found", status=404)
    columns = MAP_COLUMNS if kind == "mappings" else TREE_COLUMNS
    wb = Workbook()
    ws = wb.active
    ws.title = "Du lieu"
    ws.append([h for _, h, _ in columns])
    for col in range(1, len(columns) + 1):
        letter = ws.cell(row=1, column=col).column_letter
        ws.column_dimensions[letter].width = 26
        for row in range(2, 502):
            ws.cell(row=row, column=col).number_format = "@"          # định dạng chữ cho 500 dòng đầu
    guide = wb.create_sheet("Huong dan")
    if kind == "mappings":
        lines = ["Mỗi dòng ánh xạ một mã của nguồn khác về một mã chi phí của dự án.",
                 f"Nguồn: {', '.join(SOURCES.values())}.",
                 "Mã chi phí của dự án: phải có sẵn trong cây mã của dự án và đang dùng.",
                 "Một mã nguồn chỉ về một mã chi phí; nhiều mã nguồn cùng về một mã chi phí thì được.",
                 "Ví dụ: Bravo | A12 | 30.01"]
    else:
        lines = ["Mỗi dòng là một nút của cây mã (tối đa 4 cấp). Dòng cha có thể đứng sau dòng con.",
                 "Mã cha: để trống nếu là cấp 1" + (" (chỉ danh mục chuẩn có cấp 1, mã số từ 10 đến 80)." if kind == "catalog_tree"
                                                    else ". Dự án không thêm cấp 1: Mã cha phải là một mã có sẵn hoặc có trong tệp."),
                 f"Đơn vị tính: chỉ cấp 3 và 4, một trong: {', '.join(UNITS)}.",
                 "Phòng: mã phòng ban (ví dụ VT, CCM), nhiều phòng cách nhau dấu chấm phẩy; để trống là kế thừa từ nút cha.",
                 "Cột Mã nên giữ định dạng chữ để Excel không làm mất số 0 (ví dụ 30.10 thành 30.1).",
                 "Ví dụ: 30.01 | Xi măng | 30 | | VT"]
    for line in lines:
        guide.append([line])
    guide.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
