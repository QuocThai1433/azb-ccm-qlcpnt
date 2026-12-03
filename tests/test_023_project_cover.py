"""Ảnh đại diện dự án (03/12/2026): tải lên, xem, thay, bỏ; ai được làm gì; kiểm loại ảnh theo nội dung.

Tiêu chí (ghi ở docs/quyet-dinh.md ngày 03/12/2026):
- TC-C1 QT và PM/SM của dự án đặt được ảnh PNG, JPG; thông tin dự án và bảng tổng ở Trang chủ có `cover_url`; tải ảnh về đúng byte, kiểu ảnh, `nosniff`.
- TC-C2 vai chỉ xem không đặt hay bỏ được (403) nhưng xem được ảnh; người không thấy dự án nhận 404.
- TC-C3 chỉ nhận PNG, JPG thật: đổi đuôi, tệp khác loại, quá 5 MB, quá 8000 điểm ảnh đều bị từ chối bằng lỗi tiếng Việt nêu cách sửa.
- TC-C4 thay ảnh đổi đường dẫn (`?v=`); ảnh cũ không bị xoá khỏi đĩa.
- TC-C5 bỏ ảnh: hết `cover_url`, xem trả 404; có nhật ký `project.cover_set` và `project.cover_remove`.
"""
import struct
import zlib
from pathlib import Path

from sqlalchemy import select

from backend.db import session_scope
from backend.models import AuditLog

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_bytes(w=32, h=16) -> bytes:
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    raw = b"".join(b"\x00" + b"\x20\x60\xa0" * w for _ in range(h))
    return PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def jpg_bytes(w=32, h=16) -> bytes:
    sof = b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", h, w) + b"\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01"
    return b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + sof + b"\xff\xd9"


def up(c, pid, name="anh.png", data=None):
    return c.post(f"/api/projects/{pid}/cover", headers=c.csrf, files={"file": (name, data if data is not None else png_bytes(), "application/octet-stream")})


def world(make_user, make_project, grant, login_as):
    admin = make_user("admin@azb.test"); grant(admin, "QT")
    pm = make_user("pm@azb.test"); pid = make_project("P1", "Du an A"); grant(pm, "PM", pid)
    qs = make_user("qs@azb.test"); grant(qs, "QS", pid)
    make_user("la@azb.test")
    return pid, login_as("admin@azb.test"), login_as("pm@azb.test"), login_as("qs@azb.test"), login_as("la@azb.test")


def test_tc_c1_qt_va_pm_dat_anh_va_xem_lai(make_user, make_project, grant, login_as):
    pid, admin, pm, qs, _ = world(make_user, make_project, grant, login_as)
    data = png_bytes()
    r = up(admin, pid, "mau.png", data)
    assert r.status_code == 200, r.text
    url = r.json()["project"]["cover_url"]
    assert url.startswith(f"/api/projects/{pid}/cover?v=")
    got = qs.get(url)                                                           # vai chỉ xem vẫn xem được
    assert got.status_code == 200 and got.content == data
    assert got.headers["content-type"] == "image/png" and got.headers["x-content-type-options"] == "nosniff"
    assert got.headers["content-disposition"].startswith("inline")
    assert up(pm, pid, "pm.jpg", jpg_bytes()).status_code == 200                # PM/SM của dự án cũng đặt được
    assert pm.get(f"/api/projects/{pid}/cover").headers["content-type"] == "image/jpeg"
    assert pm.get(f"/api/projects/{pid}").json()["project"]["cover_url"] is not None
    row = next(p for p in qs.get("/api/projects").json()["items"] if p["id"] == pid)
    assert row["cover_url"]


def test_tc_c2_quyen(make_user, make_project, grant, login_as):
    pid, admin, pm, qs, la = world(make_user, make_project, grant, login_as)
    assert up(admin, pid).status_code == 200
    assert up(qs, pid).status_code == 403                                        # QS chỉ xem
    assert qs.post(f"/api/projects/{pid}/cover/remove", headers=qs.csrf).status_code == 403
    assert la.get(f"/api/projects/{pid}/cover").status_code == 404               # không thấy dự án: không phân biệt với không có ảnh
    assert up(la, pid).status_code in (403, 404)
    assert qs.get(f"/api/projects/{pid}/cover").status_code == 200


def test_tc_c2_can_dang_nhap(client, make_project):
    pid = make_project("P1", "A")
    assert client.get(f"/api/projects/{pid}/cover").status_code == 401
    assert client.post(f"/api/projects/{pid}/cover", files={"file": ("a.png", png_bytes(), "image/png")}).status_code in (401, 403)


def test_tc_c3_chi_nhan_anh_that(make_user, make_project, grant, login_as):
    pid, admin, *_ = world(make_user, make_project, grant, login_as)
    bad = up(admin, pid, "gia.png", b"MZ\x90\x00 day khong phai anh")             # đổi đuôi .exe thành .png
    assert bad.status_code == 422 and bad.json()["code"] == "file_content_bad" and bad.json()["how_to_fix"]
    assert up(admin, pid, "tai-lieu.pdf", b"%PDF-1.4 x").json()["code"] == "image_type_bad"
    assert up(admin, pid, "v.svg", b"<svg onload=alert(1)></svg>").json()["code"] == "image_type_bad"
    assert up(admin, pid, "x.png", b"").status_code == 422
    big = up(admin, pid, "lon.png", png_bytes() + b"\x00" * (5 * 1024 * 1024))
    assert big.status_code == 413 and big.json()["code"] == "image_too_big"
    wide = up(admin, pid, "rong.png", png_bytes(9000, 4))
    assert wide.status_code == 422 and wide.json()["code"] == "image_dims_bad"
    assert up(admin, pid, "te.png", PNG_SIG + b"\x00" * 30).status_code == 422   # tiêu đề hỏng, không đọc được kích thước
    assert admin.get(f"/api/projects/{pid}").json()["project"]["cover_url"] is None   # lần nào lỗi cũng không để lại ảnh


def test_tc_c4_thay_anh_doi_duong_dan_va_giu_anh_cu(make_user, make_project, grant, login_as, fake_clock, settings):
    pid, admin, *_ = world(make_user, make_project, grant, login_as)
    first = up(admin, pid, "a.png", png_bytes(20, 10)).json()["project"]["cover_url"]
    fake_clock.advance(minutes=5)
    second = up(admin, pid, "b.png", png_bytes(40, 20)).json()["project"]["cover_url"]
    assert first != second
    assert len(list(Path(settings.files_dir).iterdir())) == 2                    # ảnh cũ vẫn nằm trên đĩa (không xoá cứng dữ liệu người dùng)
    assert admin.get(second).content == png_bytes(40, 20)


def test_tc_c5_bo_anh_va_nhat_ky(make_user, make_project, grant, login_as, app):
    pid, admin, *_ = world(make_user, make_project, grant, login_as)
    assert admin.post(f"/api/projects/{pid}/cover/remove", headers=admin.csrf).status_code == 404   # chưa có ảnh thì không có gì để bỏ
    up(admin, pid)
    r = admin.post(f"/api/projects/{pid}/cover/remove", headers=admin.csrf)
    assert r.status_code == 200 and r.json()["project"]["cover_url"] is None
    assert admin.get(f"/api/projects/{pid}/cover").status_code == 404
    with session_scope(app.state.session_factory) as db:
        actions = [a.action for a in db.scalars(select(AuditLog).order_by(AuditLog.id))]
    assert "project.cover_set" in actions and "project.cover_remove" in actions
    with session_scope(app.state.session_factory) as db:
        log = db.scalars(select(AuditLog).where(AuditLog.action == "project.cover_set")).one()
        assert "sha256" in log.after_json and log.project_id == pid        # ghi dấu vân tay ảnh, không ghi nội dung ảnh
