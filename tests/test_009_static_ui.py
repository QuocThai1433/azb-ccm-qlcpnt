"""Giao diện tự đăng ký (spec 009, TC9): trang công khai, trang duyệt cho QT, khổ điện thoại, không hộp thoại gốc."""
import re

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.config import ROOT

FRONTEND = ROOT / "frontend"


def read(rel: str) -> str:
    return (FRONTEND / rel).read_text(encoding="utf-8")


@pytest.fixture()
def web(settings):
    with TestClient(create_app(settings)) as c:   # dùng thư mục frontend thật
        yield c


def test_tc9_register_page_static_ui():
    html = read("register.html")
    # Mỗi ô nhập nằm trong <label> có chữ nhãn (nhãn gắn với ô, đọc được bằng trình đọc màn hình).
    for name in ("full_name", "email", "password", "password_confirm"):
        match = re.search(rf'<label class="cb-field"><span>([^<]+)</span>\s*<input[^>]*name="{name}"', html)
        assert match, f"Ô {name} thiếu nhãn"
    assert 'id="reg-dept-slot"' in html            # ô phòng ban do JS dựng bằng control tuỳ biến (select.js)
    assert "<select" not in html and 'type="date"' not in html
    assert re.search(r'<button type="submit" class="cb-btn primary">Gửi yêu cầu đăng ký</button>', html)
    assert 'role="alert"' in html                  # lỗi chung được đọc ra
    assert "http://" not in html and "https://" not in html   # không gọi tài nguyên ngoài
    assert 'href="/login.html"' in html            # có đường quay về đăng nhập


def test_tc9_register_page_touch_targets_and_phone_layout():
    css = read("static/css/components.css")
    tokens = read("static/css/tokens.css")
    assert re.search(r"--tap-h:\s*(4[4-9]|[5-9]\d)px", tokens), "Nút bấm trên điện thoại phải cao từ 44px"
    # Quy tắc khổ điện thoại: nút và ô nhập dùng chiều cao chạm, chữ ô nhập 16px (iOS không tự phóng to).
    assert re.search(r"\.cb-btn,\s*\.cb-btn\.sm\s*\{\s*min-height:\s*var\(--tap-h\)", css)
    assert re.search(r'\.cb-field input[^{]*\{[^}]*min-height:\s*var\(--tap-h\)[^}]*font-size:\s*16px', css)
    assert 'name="viewport"' in read("register.html")
    layout = read("static/css/layout.css")
    assert re.search(r"\.auth-card\s*\{[^}]*max-width:\s*440px", layout) and "width: 100%" in layout


def test_tc9_login_links_to_register():
    assert 'href="/register.html"' in read("login.html")
    assert 'id="login-register"' in read("login.html")
    assert "/auth/register/options" in read("static/js/pages/login.js")


def test_tc9_registrations_page_static_ui():
    js = read("static/js/pages/registrations.js")
    assert not re.search(r"(?<![\w.])(alert|confirm|prompt)\(|window\.(alert|confirm|prompt)", js)
    assert "confirmBox(" in js and "await confirmBox" in js          # duyệt có hỏi xác nhận, có await
    assert "await ask(" in js and "required: false" in js            # lý do từ chối nhập trong hộp tuỳ biến, có thể bỏ trống
    assert "reason === null" in js                                   # bấm Huỷ thì không từ chối
    assert 'status === "pending"' in js                              # nút Duyệt/Từ chối chỉ hiện ở tab đang chờ
    shell = read("static/js/shell.js")
    assert '"/quan-tri/yeu-cau-dang-ky"' in shell and "adminOnly(() => import(\"./pages/registrations.js\"))" in shell
    assert 'state.isAdmin ? { path: "/quan-tri/yeu-cau-dang-ky"' in shell   # mục menu chỉ hiện với QT


def test_tc9_pages_are_served(web):
    assert web.get("/register.html").status_code == 200
    r = web.get("/quan-tri/yeu-cau-dang-ky")        # đường dẫn giao diện sạch trả index.html để JS tự định tuyến
    assert r.status_code == 200 and "<html" in r.text
    assert web.get("/static/js/pages/register.js").status_code == 200
    assert web.get("/static/js/pages/registrations.js").status_code == 200
    csp = web.get("/register.html").headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp
