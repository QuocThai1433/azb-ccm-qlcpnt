"""Thư viện mẫu (spec 012): TC1–TC10 và TC12. TC11 (giao diện) nằm ở `test_001_static_ui.py`."""
import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.db import session_scope
from backend.errors import AppError
from backend.models import AuditLog, LibraryFile, LibraryFolder
from backend.services import files, library

# ---------- dữ liệu và hàm phụ ----------


def pdf(text="mau") -> bytes:
    return b"%PDF-1.4\n% " + text.encode() + b"\n%%EOF\n"


def zip_bytes(inner="xl/workbook.xml", text="<x/>") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<x/>")
        z.writestr(inner, text)
    return buf.getvalue()


@pytest.fixture()
def lib(app, make_user, make_project, grant, put_in_department, login_as):
    """Người dùng: admin (QT), dt (DT), ccm (phòng CCM, không vai trò), qs (QS), norole (không vai trò, không phòng)."""
    project = make_project("L-01", "Du an thu vien")

    def mk(name, role=None, dept=None):
        uid = make_user(f"{name}@azb.test", full_name=name)
        if role:
            grant(uid, role, None if role == "QT" else project)
        if dept:
            put_in_department(uid, dept)
        return uid

    ids = {"admin": mk("admin", "QT"), "dt": mk("dt", "DT"), "ccm": mk("ccm", dept="CCM"),
           "qs": mk("qs", "QS"), "norole": mk("norole")}
    return SimpleNamespace(app=app, ids=ids, project=project, login=lambda n: login_as(f"{n}@azb.test"))


def roots(c) -> dict[str, int]:
    items = c.get("/api/library/tree").json()["items"]
    return {i["step_code"]: i["id"] for i in items if i["step_code"]}


def mkdir(c, parent, name, expect=200):
    r = c.post("/api/library/folders", headers=c.csrf, json={"parent_id": parent, "name": name})
    assert r.status_code == expect, r.text
    return r.json()["folder"]["id"] if expect == 200 else r.json()


def put(c, folder, items, notes=None, confirm=False):
    """items: [(tên, byte)]"""
    data = {"confirm_duplicates": "true" if confirm else "false"}
    if notes:
        data["notes"] = notes
    r = c.post(f"/api/library/folders/{folder}/files", headers=c.csrf, data=data,
               files=[("files", (n, b, "application/octet-stream")) for n, b in items])
    assert r.status_code == 200, r.text
    return r.json()["results"]


def actions(app) -> list[str]:
    with session_scope(app.state.session_factory) as db:
        return list(db.scalars(select(AuditLog.action)))


# ---------- TC1: thư mục gốc ----------

def test_tc1_eight_root_folders_exist_and_ensure_is_idempotent(lib):
    c = lib.login("admin")
    items = c.get("/api/library/tree").json()["items"]
    top = [i for i in items if i["parent_id"] is None]
    assert [i["step_code"] for i in top] == [f"B{n}" for n in range(8)]
    assert top[0]["name"] == "B0 Hợp đồng & bàn giao" and all(i["is_root"] for i in top)
    with session_scope(lib.app.state.session_factory) as db:
        library.ensure_root_folders(db)
        library.ensure_root_folders(db)
        assert db.scalar(select(func.count()).select_from(LibraryFolder).where(LibraryFolder.step_code.is_not(None))) == 8


# ---------- TC2 và TC10: quyền ----------

def test_tc2_who_can_write_and_who_can_read(lib, client):
    b0 = roots(lib.login("admin"))["B0"]
    for who in ("admin", "dt", "ccm"):                         # QT, DT, phòng CCM: ghi được
        c = lib.login(who)
        assert c.get("/api/library/tree").status_code == 200
        assert mkdir(c, b0, f"Thu muc cua {who}")
    qs = lib.login("qs")                                       # vai trò khác: đọc được, ghi bị 403
    assert qs.get("/api/library/tree").status_code == 200
    assert qs.post("/api/library/folders", headers=qs.csrf, json={"parent_id": b0, "name": "X"}).status_code == 403
    assert qs.get(f"/api/library/folders/{b0}/impact").status_code == 403
    nr = lib.login("norole")                                   # không vai trò, không CCM: không đọc, không ghi
    assert nr.get("/api/library/tree").status_code == 403
    assert nr.post("/api/library/folders", headers=nr.csrf, json={"parent_id": b0, "name": "X"}).status_code == 403
    assert client.get("/api/library/tree").status_code == 401   # chưa đăng nhập


def test_tc10_me_flags_hide_write_buttons(lib):
    expect = {"admin": (True, True), "dt": (True, True), "ccm": (True, True), "qs": (True, False), "norole": (False, False)}
    for who, (view, edit) in expect.items():
        me = lib.login(who).get("/api/auth/me").json()
        assert (me["can_view_library"], me["can_edit_library"]) == (view, edit), who


# ---------- TC3: thư mục ----------

def test_tc3_root_locked_names_and_depth(lib):
    c = lib.login("dt")
    r = roots(c)
    b0 = r["B0"]
    assert c.patch(f"/api/library/folders/{b0}", headers=c.csrf, json={"name": "Moi"}).status_code == 403
    assert c.post(f"/api/library/folders/{b0}/delete", headers=c.csrf).status_code == 403
    assert mkdir(c, None, "Khong cha", expect=422)["code"] == "folder_parent_required"
    a = mkdir(c, b0, "Mau BOQ")
    assert mkdir(c, b0, "mau boq", expect=409)["code"] == "folder_name_dup"        # không phân biệt hoa thường
    assert mkdir(c, r["B1"], "Mau BOQ")                                              # cha khác thì được
    for bad in ("", "  ", "a/b", "a\\b", "x..y", 'a"b', "a" * 101):
        assert mkdir(c, b0, bad, expect=422)["code"] == "folder_name_bad", bad
    b = mkdir(c, a, "Cap 3")
    cc = mkdir(c, b, "Cap 4")                                                        # gốc(1) → a(2) → b(3) → cc(4)
    assert mkdir(c, cc, "Cap 5", expect=422)["code"] == "folder_depth"
    assert c.get("/api/library/folders/99999/files").status_code == 404


# ---------- TC4, TC5: tải lên ----------

def test_tc4_upload_valid_files_records_uploader(lib):
    c = lib.login("ccm")
    f = mkdir(c, roots(c)["B0"], "BOQ CDT")
    res = put(c, f, [("BOQ-CDT.xlsm", zip_bytes(text="a")), ("Dieu kien.pdf", pdf("dk")), ("HD.xlsx", zip_bytes(text="b"))],
              notes=["BOQ của chủ đầu tư", "", ""])
    assert [r["status"] for r in res] == ["ok", "ok", "ok"]
    items = c.get(f"/api/library/folders/{f}/files").json()["items"]
    assert [i["name"] for i in items] == ["BOQ-CDT.xlsm", "Dieu kien.pdf", "HD.xlsx"]
    boq = items[0]
    assert boq["ext"] == "xlsm" and boq["note"] == "BOQ của chủ đầu tư" and boq["uploaded_by"] == "ccm" and boq["size"] > 0
    assert [t["files"] for t in c.get("/api/library/tree").json()["items"] if t["id"] == f] == [3]
    sorted_new = c.get(f"/api/library/folders/{f}/files?sort=uploaded").json()["items"]
    assert len(sorted_new) == 3


def test_tc5_rejected_files(lib):
    c = lib.login("dt")
    f = mkdir(c, roots(c)["B0"], "Loi")
    res = put(c, f, [("gia.pdf", b"MZ\x90\x00not a pdf"),                 # đổi đuôi: nội dung không phải PDF
                     ("virus.exe", b"MZ\x90\x00"),                        # loại không được nhận
                     ("a..pdf", pdf()),                                   # tên có dấu ..
                     ("lon.pdf", b"%PDF-" + b"0" * (50 * 1024 * 1024 + 1)),   # quá 50 MB
                     ("rong.pdf", b"")])
    assert [r["status"] for r in res] == ["error"] * 5
    assert "50 MB" in res[3]["message"] and all(r["message"] for r in res)
    assert c.get(f"/api/library/folders/{f}/files").json()["items"] == []
    # xlsm chỉ là ngoại lệ của thư viện mẫu: R10 chung (tệp đính kèm B0...) vẫn không nhận
    with pytest.raises(AppError):
        files.validate_upload("BOQ.xlsm", zip_bytes())
    assert files.validate_upload("BOQ.xlsm", zip_bytes(), ("xlsm",))[0] == "BOQ.xlsm"
    over = [("f%d.pdf" % n, pdf(str(n))) for n in range(21)]
    r = c.post(f"/api/library/folders/{f}/files", headers=c.csrf, files=[("files", (n, b, "x")) for n, b in over])
    assert r.status_code == 422 and r.json()["code"] == "upload_too_many"


# ---------- TC6: trùng mã băm ----------

def test_tc6_duplicate_hash_warns_then_allows(lib):
    c = lib.login("dt")
    r = roots(c)
    a, b = mkdir(c, r["B0"], "A"), mkdir(c, r["B1"], "B")
    data = pdf("giong nhau")
    assert put(c, a, [("mau.pdf", data)])[0]["status"] == "ok"
    dup = put(c, b, [("ban-sao.pdf", data)])[0]
    assert dup["status"] == "duplicate" and dup["folder"] == "A" and "A" in dup["message"]
    assert c.get(f"/api/library/folders/{b}/files").json()["items"] == []         # chưa lưu
    assert put(c, b, [("ban-sao.pdf", data)], confirm=True)[0]["status"] == "ok"   # vẫn tải


# ---------- TC7: tải về ----------

def test_tc7_download_is_permission_checked_and_not_in_web_dir(lib, client):
    c = lib.login("dt")
    f = mkdir(c, roots(c)["B0"], "TV")
    data = zip_bytes(text="du lieu mau")
    fid = put(c, f, [("BOQ.xlsm", data)])[0]["id"]
    r = c.get(f"/api/library/files/{fid}/download")
    assert r.status_code == 200 and r.content == data
    assert "attachment" in r.headers["content-disposition"] and r.headers["x-content-type-options"] == "nosniff"
    # ?view=1 chỉ mở xem PDF/ảnh; .xlsm (có thể có macro) vẫn bị ép tải về
    assert "attachment" in c.get(f"/api/library/files/{fid}/download?view=1").headers["content-disposition"]
    assert lib.login("qs").get(f"/api/library/files/{fid}/download").status_code == 200       # có vai trò: tải được
    assert lib.login("norole").get(f"/api/library/files/{fid}/download").status_code == 403
    assert client.get(f"/api/library/files/{fid}/download").status_code == 401
    assert c.get("/api/library/files/99999/download").status_code == 404
    with session_scope(lib.app.state.session_factory) as db:
        row = db.get(LibraryFile, fid)
        stored, files_dir = row.stored_name, lib.app.state.settings.files_dir
    assert stored != "BOQ.xlsm" and len(stored) == 48                          # tên ngẫu nhiên, không phải tên gốc
    assert (Path(files_dir) / stored).is_file()
    assert not str(Path(files_dir).resolve()).startswith(str((Path(__file__).parent.parent / "frontend").resolve()))
    c.post(f"/api/library/files/{fid}/delete", headers=c.csrf)
    assert c.get(f"/api/library/files/{fid}/download").status_code == 404      # xoá rồi thì không tải được


# ---------- TC8: xoá mềm và khôi phục ----------

def trash_items(c):
    return c.get("/api/trash").json()["items"]


def test_tc8_delete_cascade_goes_to_trash_and_restores_whole_tree(lib):
    c = lib.login("dt")
    top = mkdir(c, roots(c)["B0"], "A")
    child = mkdir(c, top, "B")
    put(c, top, [("a.pdf", pdf("a"))])
    put(c, child, [("b.pdf", pdf("b")), ("c.pdf", pdf("c"))])
    info = c.get(f"/api/library/folders/{top}/impact").json()
    assert (info["folders"], info["files"]) == (1, 3)
    assert c.post(f"/api/library/folders/{top}/delete", headers=c.csrf).json()["files"] == 3
    assert {t["id"] for t in c.get("/api/library/tree").json()["items"]} .isdisjoint({top, child})
    with session_scope(lib.app.state.session_factory) as db:                   # không xoá cứng
        assert db.get(LibraryFolder, top).deleted_at is not None and db.get(LibraryFolder, child).deleted_at is not None
        assert db.scalar(select(func.count()).select_from(LibraryFile).where(LibraryFile.deleted_at.is_not(None))) == 3
    assert [(t["type"], t["label"]) for t in trash_items(c)] == [("library_folder", "A")]    # chỉ thư mục gốc của lần xoá
    qs = lib.login("qs")
    assert qs.get("/api/trash").status_code == 422          # không có quyền sửa thư viện: không xem được Thùng rác chung
    assert qs.post(f"/api/trash/library_folder/{top}/restore", headers=qs.csrf).status_code == 403
    assert c.post(f"/api/trash/library_folder/{top}/restore", headers=c.csrf).status_code == 200
    tree = {t["id"]: t for t in c.get("/api/library/tree").json()["items"]}
    assert tree[top]["total_files"] == 3 and tree[child]["files"] == 2 and tree[child]["parent_id"] == top
    assert trash_items(c) == []


def test_tc8_restore_guards(lib):
    c = lib.login("ccm")                                                         # phòng CCM cũng khôi phục được
    b0 = roots(c)["B0"]
    a = mkdir(c, b0, "A")
    b = mkdir(c, a, "B")
    f1 = put(c, b, [("x.pdf", pdf("x"))])[0]["id"]
    c.post(f"/api/library/files/{f1}/delete", headers=c.csrf)                    # file xoá riêng: hiện trong Thùng rác
    assert [(t["type"], t["label"]) for t in trash_items(c)] == [("library_file", "x.pdf")]
    r = c.post(f"/api/trash/library_file/{f1}/restore", headers=c.csrf)
    assert r.status_code == 200
    c.post(f"/api/library/folders/{b}/delete", headers=c.csrf)                   # B xoá riêng
    c.post(f"/api/library/folders/{a}/delete", headers=c.csrf)                   # rồi A
    r = c.post(f"/api/trash/library_folder/{b}/restore", headers=c.csrf)
    assert r.status_code == 409 and r.json()["code"] == "restore_parent_trashed"  # cha còn trong thùng rác
    a2 = mkdir(c, b0, "a")                                                       # tên trùng "A" (không phân biệt hoa thường)
    r = c.post(f"/api/trash/library_folder/{a}/restore", headers=c.csrf)
    assert r.status_code == 409 and r.json()["code"] == "folder_name_dup"
    c.post(f"/api/library/folders/{a2}/delete", headers=c.csrf)
    assert c.post(f"/api/trash/library_folder/{a}/restore", headers=c.csrf).status_code == 200
    assert c.post(f"/api/trash/library_folder/{b}/restore", headers=c.csrf).status_code == 200


# ---------- TC9: nhật ký ----------

def test_tc9_audit_entries_without_file_content(lib):
    c = lib.login("dt")
    f = mkdir(c, roots(c)["B0"], "Nhat ky")
    c.patch(f"/api/library/folders/{f}", headers=c.csrf, json={"name": "Nhat ky 2"})
    secret = "NOI-DUNG-BI-MAT-12345"
    fid = put(c, f, [("bi-mat.pdf", pdf(secret))])[0]["id"]
    c.patch(f"/api/library/files/{fid}", headers=c.csrf, json={"note": "ghi chu"})
    c.post(f"/api/library/files/{fid}/delete", headers=c.csrf)
    c.post(f"/api/library/folders/{f}/delete", headers=c.csrf)
    got = set(actions(lib.app))
    assert {"library.folder.create", "library.folder.rename", "library.file.upload", "library.file.note",
            "library.file.delete", "library.folder.delete"} <= got
    with session_scope(lib.app.state.session_factory) as db:
        text = " ".join(f"{a.summary} {a.before_json} {a.after_json}" for a in db.scalars(select(AuditLog)))
        sha = db.scalar(select(LibraryFile.sha256))
    assert secret not in text and (sha or "x") not in text


# ---------- TC12: sửa đồng thời ----------

def test_tc12_stale_version_is_rejected(lib):
    c1, c2 = lib.login("dt"), lib.login("ccm")
    f = mkdir(c1, roots(c1)["B0"], "Goc")
    v = c1.get("/api/library/tree").json()["items"]
    version = next(t["version"] for t in v if t["id"] == f)
    assert c1.patch(f"/api/library/folders/{f}", headers=c1.csrf, json={"name": "Moi 1", "version": version}).status_code == 200
    r = c2.patch(f"/api/library/folders/{f}", headers=c2.csrf, json={"name": "Moi 2", "version": version})
    assert r.status_code == 409 and r.json()["code"] == "conflict"
    names = [t["name"] for t in c1.get("/api/library/tree").json()["items"] if t["id"] == f]
    assert names == ["Moi 1"]                                                   # người trước giữ nguyên, không mất dữ liệu


# ---------- TC11: giao diện ----------

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"


def test_tc11_library_page_follows_ui_rules(settings):
    page = (FRONTEND / "static" / "js" / "pages" / "library.js").read_text(encoding="utf8")
    for banned in ("alert(", "window.confirm(", "prompt(", "style=", 'setAttribute("style"'):
        assert banned not in page, banned                         # không hộp thoại gốc, không style nội tuyến (CSP)
    assert page.count("await confirmBox(") >= 2 and "danger: true" in page   # xoá thư mục và file: hộp xác nhận màu đỏ
    assert "state.canEditLibrary" in page                          # nút ghi chỉ dựng khi có quyền
    assert "/library/folders/${f.id}/impact" in page               # hộp xác nhận nêu số file bị ảnh hưởng
    shell = (FRONTEND / "static" / "js" / "shell.js").read_text(encoding="utf8")
    assert '"/thu-vien-mau"' in shell and "canViewLibrary" in shell
    css = (FRONTEND / "static" / "css" / "components.css").read_text(encoding="utf8")
    assert ".lib-pick" in css and "@media (max-width: 860px)" in css   # khổ điện thoại: cây gọn thành ô chọn
    from fastapi.testclient import TestClient
    from backend.app import create_app
    with TestClient(create_app(settings)) as web:                  # đường dẫn sạch của trang mở được (trả index.html)
        assert web.get("/thu-vien-mau").status_code == 200
