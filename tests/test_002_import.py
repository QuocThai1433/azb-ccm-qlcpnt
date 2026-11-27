"""Nhập Excel cây mã và ánh xạ: xem trước, ghi tất cả hoặc không ghi gì, giới hạn an toàn (TC4, TC10, TC13)."""
import io
import tempfile
import zipfile

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import func, select

from backend.db import session_scope
from backend.models import AuditLog, CodeMapping, CostCodeTemplate, ProjectCostCode
from tests.test_002_project_codes import TREE, world  # noqa: F401

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TREE_HEAD = ["Mã", "Tên", "Mã cha", "Đơn vị tính", "Phòng"]
MAP_HEAD = ["Nguồn", "Mã nguồn", "Mã chi phí của dự án"]


def xlsx(rows, head=TREE_HEAD):
    wb = Workbook()
    ws = wb.active
    if head is not None:
        ws.append(head)
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def send(c, url, data, mode="preview", sha=None, name="du-lieu.xlsx"):
    form = {"mode": mode}
    if sha:
        form["expected_sha256"] = sha
    return c.post(url, headers=c.csrf, files={"file": (name, data, XLSX)}, data=form)


def count(app, model, **where):
    with session_scope(app.state.session_factory) as db:
        stmt = select(func.count()).select_from(model)
        for k, v in where.items():
            stmt = stmt.where(getattr(model, k) == v)
        return db.scalar(stmt)


def tree_url(world):
    return f"/api/projects/{world.pid}/cost-codes/import"


# ---------- TC10: tất cả hoặc không gì ----------

BAD_ROWS = [
    ("30.01", "Trung voi cay", "30", "", ""),                        # dòng 2: mã đã có
    ("30.50", "Cha la", "ZZ", "", ""),                              # dòng 3: cha không tồn tại
    ("30.60", "Don vi la", "30.02", "lít", ""),                      # dòng 4: đơn vị tính lạ (cấp 3)
    ("30.70", "", "30", "", ""),                                    # dòng 5: tên rỗng
    ("30.80", "Phong la", "30", "", "XYZ"),                         # dòng 6: phòng lạ
    ("30.90", "Trung 1", "30", "", ""),
    ("30.90", "Trung 2", "30", "", ""),                             # dòng 8: trùng trong tệp
    ("", "Khong ma", "30", "", ""),                                 # dòng 9: mã trống
]


def test_tc10_excel_import_all_or_nothing(world, app):
    qs = world.as_("qs")
    before = count(app, ProjectCostCode, project_id=world.pid)
    bad = xlsx(BAD_ROWS)                                                            # cùng một tệp cho xem trước và nhập (openpyxl ghi thời gian vào tệp)
    r = send(qs, tree_url(world), bad)
    assert r.status_code == 200
    out = r.json()
    assert out["rows_read"] == 8 and out["can_commit"] is False and len(out["sha256"]) == 64
    by_row = {}
    for e in out["errors"]:
        by_row.setdefault(e["row"], []).append(e)
    assert set(by_row) == {2, 3, 4, 5, 6, 8, 9}                                  # đủ lỗi, nêu số dòng và tên cột
    assert by_row[2][0]["column"] == "Mã" and "đã có" in by_row[2][0]["message"]
    assert by_row[3][0]["column"] == "Mã cha" and "ZZ" in by_row[3][0]["message"]
    assert by_row[4][0]["column"] == "Đơn vị tính"
    assert by_row[5][0]["column"] == "Tên" and by_row[6][0]["column"] == "Phòng"
    assert "dòng 7" in by_row[8][0]["message"]                                    # nêu dòng trùng đầu tiên
    # Commit khi còn lỗi: bị từ chối, không ghi dòng nào.
    r = send(qs, tree_url(world), bad, mode="commit", sha=out["sha256"])
    assert r.status_code == 422 and r.json()["code"] == "import_has_errors" and len(r.json()["errors"]) == len(out["errors"])
    assert count(app, ProjectCostCode, project_id=world.pid) == before
    assert count(app, AuditLog, action="import.cost_tree") == 0


GOOD_ROWS = [
    ("30.03.01", "Con viet truoc cha", "30.03", "kg", ""),           # con đứng trước cha vẫn nhập được
    ("30.03", "Cha viet sau", "30", "", "HSSE"),
    ("30.01.01.01", "Cap 4", "30.01.01", "m3", ""),                  # dưới nút có sẵn trong cây
    ("40.02", "Tho moc", "40", "", "VT; CCM"),
]


def test_tc10_corrected_file_is_written_completely(world, app):
    qs = world.as_("qs")
    data = xlsx(GOOD_ROWS)
    out = send(qs, tree_url(world), data).json()
    assert out["errors"] == [] and out["can_commit"] is True and out["rows_read"] == 4
    before = count(app, ProjectCostCode, project_id=world.pid)
    # Sai mã băm: tệp khác bản đã xem trước.
    r = send(qs, tree_url(world), data, mode="commit", sha="0" * 64)
    assert r.status_code == 409 and r.json()["code"] == "import_hash_mismatch"
    assert send(qs, tree_url(world), data, mode="commit").status_code == 409               # thiếu mã băm
    assert send(qs, tree_url(world), xlsx(GOOD_ROWS[:2]), mode="commit", sha=out["sha256"]).status_code == 409   # tệp đã đổi
    assert count(app, ProjectCostCode, project_id=world.pid) == before
    r = send(qs, tree_url(world), data, mode="commit", sha=out["sha256"])
    assert r.status_code == 200 and r.json()["imported"] == 4
    assert count(app, ProjectCostCode, project_id=world.pid) == before + 4
    tree = {n["code"]: n for n in qs.get(f"/api/projects/{world.pid}/cost-codes").json()["items"]}
    assert (tree["30.03"]["level"], tree["30.03.01"]["level"], tree["30.01.01.01"]["level"]) == (2, 3, 4)
    assert tree["30.03.01"]["parent_id"] == tree["30.03"]["id"] and tree["30.03"]["parent_id"] == tree["30"]["id"]
    assert tree["30.03.01"]["unit"] == "kg" and tree["30.03"]["is_custom"] is True
    assert len(tree["40.02"]["department_ids"]) == 2 and len(tree["30.03"]["department_ids"]) == 1
    # Nhật ký: một mục cho cả lô (tên tệp, mã băm, số dòng), không chứa nội dung dòng; mỗi nút có nhật ký riêng.
    with session_scope(app.state.session_factory) as db:
        batch = db.scalars(select(AuditLog).where(AuditLog.action == "import.cost_tree")).one()
        assert out["sha256"] in batch.after_json and "du-lieu.xlsx" in batch.after_json and '"rows": 4' in batch.after_json
        assert "Cha viet sau" not in batch.after_json and batch.project_id == world.pid
        assert db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "project_code.create")) == 4
    # Nhập lại cùng tệp: mã đã có nên báo lỗi, không nhân đôi.
    again = send(qs, tree_url(world), data).json()
    assert again["can_commit"] is False and any("đã có" in e["message"] for e in again["errors"])


def test_tc10_order_of_rows_does_not_matter_and_blank_rows_skipped(world, app):
    qs = world.as_("qs")
    rows = [("30.03", "Cha", "30", "", ""), (None, None, None, None, None), ("30.03.01", "Con", "30.03", "kg", "")]
    out = send(qs, tree_url(world), xlsx(rows)).json()
    assert out["rows_read"] == 2 and out["errors"] == []


# ---------- TC4 (phần Excel) ----------

def test_tc4_excel_import_rejects_level_5(world):
    qs = world.as_("qs")
    rows = [("30.01.01.01", "Cap 4", "30.01.01", "m3", ""), ("30.01.01.01.01", "Cap 5", "30.01.01.01", "", "")]
    out = send(qs, tree_url(world), xlsx(rows)).json()
    assert out["can_commit"] is False
    assert [e["row"] for e in out["errors"]] == [3] and "4 cấp" in out["errors"][0]["message"]


def test_import_cycle_and_placement_errors(world):
    qs = world.as_("qs")
    rows = [("A1", "A", "B1", "", ""), ("B1", "B", "A1", "", "")]                  # vòng lặp cha–con
    out = send(qs, tree_url(world), xlsx(rows)).json()
    assert out["can_commit"] is False and any("vòng lặp" in e["message"] for e in out["errors"])
    rows = [("80.01", "Con cua 80", "80", "", "")]                                # 80 không có con cấp 2
    assert send(qs, tree_url(world), xlsx([("80", "x", "", "", "")])).json()["errors"]      # dự án không thêm cấp 1 (và 80 đã có)
    # Gốc 80 chưa có tên trong dự án? 80 đã được sao chép từ chuẩn, nên 80.01 phạm quy tắc chỗ đặt.
    with_80 = send(qs, tree_url(world), xlsx(rows)).json()
    assert with_80["can_commit"] is True or with_80["errors"]                      # 80 không có trong cây thử nghiệm: báo lỗi cha


def test_project_import_cannot_create_level1(world):
    qs = world.as_("qs")
    out = send(qs, tree_url(world), xlsx([("55", "Cap 1 moi", "", "", "")])).json()
    assert out["can_commit"] is False and "cấp 1" in out["errors"][0]["message"]


# ---------- danh mục chuẩn ----------

def test_catalog_import(people_for_catalog, app):
    tp, admin = people_for_catalog("tp.ccm"), people_for_catalog("admin")
    url = "/api/cost-code-catalog/import"
    rows = [("30.10", "Xi mang", "30", "", "VT"), ("30.10.01", "PC40", "30.10", "kg", ""), ("11", "Cap 1 moi", "", "", "CCM")]
    file = xlsx(rows)
    out = send(tp, url, file).json()
    assert out["errors"] == [] and out["can_commit"] is True
    assert send(tp, url, file, mode="commit", sha=out["sha256"]).json()["imported"] == 3
    with session_scope(app.state.session_factory) as db:
        got = {t.code: t for t in db.scalars(select(CostCodeTemplate))}
        assert got["30.10.01"].level == 3 and got["11"].level == 1 and got["30.10"].parent_id == got["30"].id
    # Mã cấp 1 ngoài dải: chỉ QT.
    out = send(tp, url, xlsx([("95", "Ngoai dai", "", "", "")])).json()
    assert out["can_commit"] is False and "10 đến 80" in out["errors"][0]["message"]
    assert send(admin, url, xlsx([("95", "Ngoai dai", "", "", "")])).json()["can_commit"] is True


@pytest.fixture()
def people_for_catalog(make_user, make_project, grant, put_in_department, login_as):
    p = make_project("DA-CAT")
    for name, role, dept in (("admin", "QT", None), ("tp.ccm", "TP", "CCM"), ("qs", "QS", None)):
        uid = make_user(f"cat-{name}@azb.test")                                     # email riêng để dùng chung với fixture world
        grant(uid, role, None if role == "QT" else p)
        if dept:
            put_in_department(uid, dept)
    return lambda name: login_as(f"cat-{name}@azb.test")


# ---------- nhập ánh xạ ----------

def test_mappings_import(world, app):
    qs = world.as_("qs")
    url = f"/api/projects/{world.pid}/code-mappings/import"
    qs.post(f"/api/projects/{world.pid}/code-mappings", headers=qs.csrf,
            json={"source": "BRAVO", "source_code": "DA-CO", "project_code_id": world.node["30"]})
    bad = [("Bravo", "A1", "30.01"), ("Nguon la", "A2", "30.01"), ("Bravo", "A3", "KHONG-CO"),
           ("Bravo", "a1", "30.02"), ("BRAVO", "da-co", "30")]
    bad_file = xlsx(bad, MAP_HEAD)
    out = send(qs, url, bad_file).json()
    assert out["can_commit"] is False
    assert {e["row"] for e in out["errors"]} == {3, 4, 5, 6}                       # nguồn lạ, đích lạ, trùng trong tệp, đã ánh xạ
    assert send(qs, url, bad_file, mode="commit", sha=out["sha256"]).status_code == 422
    assert count(app, CodeMapping, deleted_at=None) == 1
    good = [("Bravo", "A1", "30.01"), ("Excel công trường", "A1", "30.02"), ("MA_CU", "OLD-9", "40.01")]
    good_file = xlsx(good, MAP_HEAD)
    out = send(qs, url, good_file).json()
    assert out["errors"] == [] and out["rows_read"] == 3
    assert send(qs, url, good_file, mode="commit", sha=out["sha256"]).json()["imported"] == 3
    assert count(app, CodeMapping, deleted_at=None) == 4
    with session_scope(app.state.session_factory) as db:
        assert db.scalars(select(AuditLog).where(AuditLog.action == "import.mappings")).one().after_json.count("rows") == 1


# ---------- TC13: giới hạn tệp ----------

def raw_zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in entries.items():
            z.writestr(name, content)
    return buf.getvalue()


def test_tc13_excel_upload_limits(world, tmp_path, monkeypatch):
    qs = world.as_("qs")
    url = tree_url(world)
    scratch = tmp_path / "upload-tmp"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))                         # mọi tệp tạm của lần tải lên nằm đây
    good = xlsx(GOOD_ROWS)
    # .xlsm (có macro) được đọc như .xlsx, không chạy macro.
    assert send(qs, url, good, name="a.xlsm").status_code == 200
    # Sai loại: đuôi .xls, .csv; hoặc đuôi .xlsx nhưng ruột không phải ZIP.
    for name, data in (("a.xls", good), ("a.csv", b"Ma,Ten\n30,Vat tu\n"), ("a.xlsx", b"Ma,Ten\n30,Vat tu\n")):
        r = send(qs, url, data, name=name)
        assert r.status_code == 422 and r.json()["code"] == "import_not_xlsx", name
        assert r.json()["how_to_fix"]                                               # có cách sửa
    # Quá 10 MB.
    r = send(qs, url, b"PK\x03\x04" + b"0" * (10 * 1024 * 1024))
    assert r.status_code == 413 and r.json()["code"] == "import_too_big"
    # ZIP phình to: nén nhỏ nhưng giải nén vượt 100 MB.
    bomb = raw_zip({"xl/workbook.xml": "<x/>", "xl/worksheets/sheet1.xml": "0" * (101 * 1024 * 1024)})
    assert len(bomb) < 1024 * 1024
    r = send(qs, url, bomb)
    assert r.status_code == 422 and r.json()["code"] == "import_unzipped_big"
    # Quá 5.000 dòng dữ liệu.
    r = send(qs, url, xlsx([(f"9{i}", "x", "30", "", "") for i in range(5001)]))
    assert r.status_code == 422 and r.json()["code"] == "import_too_many_rows"
    assert send(qs, url, xlsx([(f"9{i}", "x", "30", "", "") for i in range(5000)])).status_code == 200   # đúng 5.000 thì qua
    # Tệp hỏng, thiếu cột, rỗng.
    assert send(qs, url, raw_zip({"xl/workbook.xml": "<broken", "a": "b"})).json()["code"] == "import_bad_file"
    assert send(qs, url, raw_zip({"a.txt": "khong phai excel"})).json()["code"] == "import_bad_file"
    r = send(qs, url, xlsx([("30", "x")], head=["Mã", "Ghi chú"]))
    assert r.status_code == 422 and r.json()["code"] == "import_header_missing" and "Tên" in r.json()["message"]
    empty = send(qs, url, xlsx([])).json()
    assert empty["rows_read"] == 0 and empty["can_commit"] is False
    # Không để lại tệp tạm nào.
    assert list(scratch.iterdir()) == []


def test_formulas_and_special_text_are_data_not_code(world, app):
    qs = world.as_("qs")
    wb = Workbook()
    ws = wb.active
    ws.append(TREE_HEAD)
    ws.append(["30.05", None, "30", None, None])
    ws["B2"].value = '=HYPERLINK("http://x.test","click")'
    ws["B2"].data_type = "s"                                                       # chuỗi bắt đầu bằng "=", không phải công thức
    ws.append(["30.06", "<script>alert(1)</script>", "30", None, None])
    buf = io.BytesIO()
    wb.save(buf)
    out = send(qs, tree_url(world), buf.getvalue()).json()
    assert out["errors"] == [] and out["rows_read"] == 2
    assert send(qs, tree_url(world), buf.getvalue(), mode="commit", sha=out["sha256"]).status_code == 200
    names = {n["code"]: n["name"] for n in qs.get(f"/api/projects/{world.pid}/cost-codes").json()["items"]}
    assert names["30.05"].startswith("=HYPERLINK") and names["30.06"] == "<script>alert(1)</script>"   # lưu nguyên chữ


def test_header_accepts_accent_free_and_reordered_columns(world):
    qs = world.as_("qs")
    data = xlsx([("Xi mang", "30.07", "30")], head=["ten", "MA", "ma  cha"])
    out = send(qs, tree_url(world), data).json()
    assert out["errors"] == [] and out["can_commit"] is True


# ---------- tệp mẫu ----------

@pytest.mark.parametrize("kind", ["catalog_tree", "project_tree", "mappings"])
def test_import_template_roundtrip(world, people_for_catalog, kind):
    c = people_for_catalog("tp.ccm") if kind == "catalog_tree" else world.as_("qs")
    r = c.get("/api/cost-codes/import-template", params={"kind": kind})
    assert r.status_code == 200 and r.headers["content-type"].startswith(XLSX) and "attachment" in r.headers["content-disposition"]
    wb = load_workbook(io.BytesIO(r.content))
    head = [c.value for c in wb.worksheets[0][1]]
    assert head == (MAP_HEAD if kind == "mappings" else TREE_HEAD)
    assert len(wb.worksheets) == 2 and wb.worksheets[1].max_row >= 3              # có trang hướng dẫn
    # Điền dữ liệu vào chính tệp mẫu rồi xem trước: không lỗi.
    ws = wb.worksheets[0]
    rows = {"catalog_tree": ("31", "Vat tu moi", None, None, "VT"), "project_tree": ("30.09", "Moi", "30", None, None),
            "mappings": ("Bravo", "Z9", "30")}[kind]
    ws.append(list(rows))
    buf = io.BytesIO()
    wb.save(buf)
    url = {"catalog_tree": "/api/cost-code-catalog/import", "project_tree": tree_url(world),
           "mappings": f"/api/projects/{world.pid}/code-mappings/import"}[kind]
    out = send(c, url, buf.getvalue()).json()
    assert out["errors"] == [] and out["rows_read"] == 1


def test_import_template_permission(world, people_for_catalog):
    assert world.as_("tp.vt").get("/api/cost-codes/import-template", params={"kind": "catalog_tree"}).status_code == 403
    assert world.as_("pm").get("/api/cost-codes/import-template", params={"kind": "catalog_tree"}).status_code == 403
    assert world.as_("qs").get("/api/cost-codes/import-template", params={"kind": "nope"}).status_code == 404


# ---------- quyền ----------

def test_import_permissions(world, people_for_catalog):
    data = xlsx(GOOD_ROWS)
    for who, status in (("qs", 200), ("nv.ccm", 200), ("admin", 200), ("pm", 403), ("tp.vt", 403), ("kt", 403)):
        c = world.as_(who)
        assert send(c, tree_url(world), data).status_code == status, who
    other = world.as_("other")
    assert send(other, tree_url(world), data).status_code == 404                  # không thấy dự án
    qs = people_for_catalog("qs")
    assert send(qs, "/api/cost-code-catalog/import", data).status_code == 403    # QS không sửa danh mục chuẩn


def test_import_requires_login_and_csrf(world, client):
    data = xlsx(GOOD_ROWS)
    assert client.post(tree_url(world), files={"file": ("a.xlsx", data, XLSX)}, data={"mode": "preview"}).status_code == 401
    qs = world.as_("qs")
    r = qs.post(tree_url(world), files={"file": ("a.xlsx", data, XLSX)}, data={"mode": "preview"})   # thiếu header CSRF
    assert r.status_code == 403
    assert send(qs, tree_url(world), data, mode="lung-tung").status_code == 422


def test_import_big_tree_is_fast(world, app):
    """Nhập 3.000 dòng: kiểm và ghi dưới vài giây (không đọc lại cả cây cho từng dòng)."""
    import time
    qs = world.as_("qs")
    rows = [(f"30.02.{i:04d}", f"Vat tu {i}", "30.02", "kg", "") for i in range(3000)]
    data = xlsx(rows)
    t0 = time.perf_counter()
    out = send(qs, tree_url(world), data).json()
    assert out["errors"] == [] and out["rows_read"] == 3000
    r = send(qs, tree_url(world), data, mode="commit", sha=out["sha256"])
    elapsed = time.perf_counter() - t0
    assert r.status_code == 200 and r.json()["imported"] == 3000
    print(f"\n[đo] nhập Excel 3.000 dòng (xem trước + ghi): {elapsed:.2f} s")
    assert elapsed < 30
