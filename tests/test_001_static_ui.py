"""Quét tĩnh giao diện (spec 000: TC-G1, TC-G5, TC-G7; spec 001: TC16).

Các test này đọc mã nguồn trong `frontend/` để giữ vững những quy tắc dễ bị phá vỡ khi sửa nhanh:
không hộp thoại gốc, luôn `await` hộp thoại, không gọi ra ngoài, không style/script nội tuyến (CSP), tệp tham chiếu có thật.
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.config import ROOT

FRONTEND = ROOT / "frontend"
# Thư viện bên thứ ba (static/vendor/, hiện chỉ có Three.js, 03/12/2026) không phải mã của dự án: có ghi chú alert/URL trong chú thích của họ.
# Không quét ở đây; tính nguyên vẹn của thư viện do tests/test_home_hero_static.py giữ (kích thước, giấy phép, SHA-1 ghi ở NGUON.txt).
CODE_FILES = sorted(p for p in FRONTEND.rglob("*") if p.suffix in {".js", ".html", ".css"} and "vendor" not in p.relative_to(FRONTEND).parts)
JS_FILES = [p for p in CODE_FILES if p.suffix == ".js"]
HTML_FILES = [p for p in CODE_FILES if p.suffix == ".html"]


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def test_frontend_files_exist():
    assert FRONTEND.exists() and len(JS_FILES) >= 15 and len(HTML_FILES) == 4


# ---------- TC-G1: không hộp thoại gốc ----------

def test_no_native_dialogs():
    """Cấm alert/confirm/prompt gốc (kể cả window.confirm), và cấm đặt tên hàm cục bộ trùng ba tên này."""
    call = re.compile(r"(?<![\w$])(?:window\.|self\.|globalThis\.)?(alert|confirm|prompt)\s*\(")
    handler = re.compile(r"""on\w+\s*=\s*["'][^"']*\b(alert|confirm|prompt)\s*\(""", re.I)
    local = re.compile(r"""(?:function\s+(alert|confirm|prompt)\b|(?:const|let|var)\s+(alert|confirm|prompt)\b|\b(alert|confirm|prompt)\s*[:=]\s*(?:async\s*)?(?:function|\())""")
    offenders = []
    for path in CODE_FILES:
        text = path.read_text(encoding="utf-8")
        for pattern in (call, handler, local):
            for m in pattern.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                offenders.append(f"{rel(path)}:{line}: {m.group(0).strip()}")
    assert offenders == [], "Còn hộp thoại gốc hoặc hàm trùng tên:\n" + "\n".join(offenders)


# ---------- TC16: hộp thoại luôn được await ----------

def test_tc16_dialogs_are_awaited():
    """Hộp thoại trả về Promise; gọi mà thiếu await thì điều kiện `if (confirmBox(...))` luôn đúng.
    Mỗi lần gọi phải đứng sau await, return, mũi tên (trả Promise lên cho nơi gọi), hoặc là chính phần khai báo hàm."""
    name = re.compile(r"(?<![\w$.])(confirmBox|askChoice|ask|modal)\(")
    allowed_prefix = re.compile(r"(await\s*\(*!*\s*|return\s+|=>\s*|function\s+)$")
    offenders = []
    for path in JS_FILES:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith(("//", "*", "/*")):
                continue
            for m in name.finditer(line):
                prefix = line[:m.start()]
                if not allowed_prefix.search(prefix):
                    offenders.append(f"{rel(path)}:{number}: {stripped}")
    assert offenders == [], "Hộp thoại gọi thiếu await:\n" + "\n".join(offenders)


def test_tc16_dialogs_are_async():
    text = (FRONTEND / "static/js/ui/dialogs.js").read_text(encoding="utf-8")
    for fn in ("confirmBox", "ask", "askChoice"):
        assert re.search(rf"export\s+async\s+function\s+{fn}\(", text), f"{fn} phải là hàm async"
    assert re.search(r"export\s+function\s+modal\(", text) and "return new Promise" in text


# ---------- TC-G5: không gọi ra ngoài ----------

def test_no_external_requests():
    """Không tham chiếu tới máy chủ ngoài (CDN, font, phân tích...). Ngoại lệ duy nhất: tên miền XML trong SVG nhúng."""
    allowed_hosts = {"www.w3.org"}
    url = re.compile(r"https?://([\w.-]+)", re.I)
    offenders = []
    for path in CODE_FILES:
        text = path.read_text(encoding="utf-8")
        for m in url.finditer(text):
            if m.group(1).lower() not in allowed_hosts:
                line = text.count("\n", 0, m.start()) + 1
                offenders.append(f"{rel(path)}:{line}: {m.group(0)}")
    assert offenders == [], "Có tham chiếu ra ngoài:\n" + "\n".join(offenders)


def test_no_inline_script_or_style_for_csp():
    """CSP chỉ cho 'self': cấm <script> nội tuyến, thuộc tính style="" và sự kiện onclick="" trong HTML."""
    for path in HTML_FILES:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text), f"{rel(path)} có script nội tuyến"
        assert not re.search(r"\sstyle\s*=", text), f"{rel(path)} có style nội tuyến"
        assert not re.search(r"\son[a-z]+\s*=", text, re.I), f"{rel(path)} có trình xử lý sự kiện nội tuyến"
        assert "<style" not in text
    for path in JS_FILES:
        text = path.read_text(encoding="utf-8")
        assert 'setAttribute("style"' not in text and "style=" not in text, f"{rel(path)} tạo style nội tuyến (CSP chặn)"
        assert "eval(" not in text and "new Function(" not in text, f"{rel(path)} dùng eval"


def test_no_native_form_controls_exposed():
    """Ô ngày và chọn tệp phải là control tuỳ biến. Ô file gốc chỉ được tạo (và ẩn) trong filepicker.js."""
    for path in (p for p in CODE_FILES if p.suffix != ".css"):   # CSS có selector :not([type="file"]) là hợp lệ
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"""type\s*[=:]\s*["']date["']""", text), f"{rel(path)} dùng ô ngày gốc"
        if path.name != "filepicker.js":
            assert not re.search(r"""type\s*[=:]\s*["']file["']""", text), f"{rel(path)} dùng ô chọn tệp gốc"
    assert not any("<select" in p.read_text(encoding="utf-8") for p in HTML_FILES), "HTML tĩnh không viết <select> trần"


def test_every_static_reference_exists():
    """Mọi đường dẫn /static/... trong HTML, CSS, JS phải trỏ tới tệp có thật."""
    ref = re.compile(r"/static/[\w./-]+")
    missing = []
    for path in CODE_FILES:
        for m in ref.finditer(path.read_text(encoding="utf-8")):
            target = FRONTEND / m.group(0).lstrip("/")
            if not target.is_file():
                missing.append(f"{rel(path)}: {m.group(0)}")
    assert missing == [], f"Tham chiếu tới tệp không có: {missing}"


def test_every_import_resolves():
    """Mọi import tương đối giữa các module JS phải tồn tại (lỗi này chỉ lộ khi mở trang trong trình duyệt)."""
    imp = re.compile(r"""(?:from|import)\s*\(?\s*["'](\.{1,2}/[^"']+)["']""")
    missing = []
    for path in JS_FILES:
        for m in imp.finditer(path.read_text(encoding="utf-8")):
            if not (path.parent / m.group(1)).resolve().is_file():
                missing.append(f"{rel(path)}: {m.group(1)}")
    assert missing == [], f"Import không tồn tại: {missing}"


def test_all_text_keys_used_exist():
    """Mọi t("khoá") trong giao diện phải có trong texts.js (thiếu khoá thì người dùng thấy chính khoá)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("Không có Node")
    script = (
        "import { t } from './frontend/static/js/texts.js';"
        "import { readFileSync, readdirSync, statSync } from 'node:fs';"
        "import { join } from 'node:path';"
        "const files = []; const walk = d => { for (const f of readdirSync(d)) { const p = join(d, f); if (statSync(p).isDirectory()) walk(p); else if (p.endsWith('.js')) files.push(p); } };"
        "walk('frontend/static/js');"
        "const missing = [];"
        "for (const f of files) { const src = readFileSync(f, 'utf8'); for (const m of src.matchAll(/\\bt\\(\\s*[\"']([\\w.]+)[\"']/g)) { if (t(m[1]) === m[1]) missing.push(f + ': ' + m[1]); } }"
        "console.log(JSON.stringify(missing));"
    )
    out = subprocess.run([node, "--input-type=module", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]", f"Thiếu khoá chữ: {out.stdout.strip()}"


# ---------- phục vụ giao diện qua máy chủ ----------

@pytest.fixture()
def web(settings):
    with TestClient(create_app(settings)) as c:   # dùng thư mục frontend thật
        yield c


def test_pages_and_assets_are_served(web):
    for page in ("/", "/login.html", "/change-password.html"):
        r = web.get(page)
        assert r.status_code == 200 and "text/html" in r.headers["content-type"], page
        assert r.headers["cache-control"] == "no-cache"
        assert "default-src 'self'" in r.headers["content-security-policy"]
    css = web.get("/static/css/tokens.css")
    assert css.status_code == 200 and "text/css" in css.headers["content-type"]
    font = web.get("/static/fonts/roboto-normal-vietnamese.woff2")
    assert font.status_code == 200 and font.headers["content-type"].startswith("font/woff2")
    js = web.get("/static/js/main.js")
    assert js.status_code == 200 and "javascript" in js.headers["content-type"]
    assert web.get("/api/health").json() == {"status": "ok"}        # API không bị tệp tĩnh che
    assert web.get("/api/khong-co").json()["code"] == "not_found"


def test_login_page_never_exposes_a_default_account(web):
    for page in ("/login.html", "/change-password.html"):
        text = web.get(page).text.lower()
        assert "admin@" not in text and "mật khẩu mặc định" not in text and "password123" not in text


# ---------- TC-G7: định dạng số và ngày (chạy bằng Node) ----------

def test_fmt_js():
    node = shutil.which("node")
    if not node:
        pytest.skip("Không có Node")
    out = subprocess.run([node, "--test", "tests/js/*.test.mjs"], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_clean_urls_serve_index_without_hash(web):
    """Đường dẫn giao diện như /quan-tri/nhat-ky trả index.html để JS tự định tuyến; tệp thiếu và API thiếu vẫn 404."""
    index = web.get("/").text
    for page in ("/trang-chu", "/quan-tri/nhat-ky", "/thung-rac", "/quan-tri/nguoi-dung"):
        r = web.get(page)
        assert r.status_code == 200 and r.text == index, page
        assert r.headers["cache-control"] == "no-cache"
    assert web.get("/static/js/khong-co.js").status_code == 404
    assert web.get("/static/khong-co").status_code == 404
    assert web.get("/api/khong-co").status_code == 404


def test_router_has_no_hash_routing():
    """Giao diện không còn định tuyến bằng dấu # (hashchange, location.hash, href="#/...")."""
    import re
    from pathlib import Path
    for path in (Path(__file__).resolve().parents[1] / "frontend").rglob("*.js"):
        text = path.read_text(encoding="utf-8")
        assert "hashchange" not in text and "location.hash" not in text, path.name
        assert not re.search(r'["\']#/', text), path.name


def test_b0_ui_multi_file_and_no_boq_bid_panels():
    """B0 (27/11/2026): đính kèm nhiều tệp một lượt; không còn khối BOQ và dự toán dự thầu nhập tay."""
    b0 = (FRONTEND / "static/js/pages/b0.js").read_text(encoding="utf-8")
    assert "multiple: true" in b0 and "for (const f of files)" in b0
    assert "boqPanel" not in b0 and "bidPanel" not in b0 and "profitLine" not in b0
    assert "setFiles" in (FRONTEND / "static/js/ui/filepicker.js").read_text(encoding="utf-8")


def test_b0_ui_file_kind_checkboxes():
    """B0 (27/11/2026): mỗi tệp đính kèm tích một hoặc nhiều loại bằng ô tích (không còn ô chọn một loại); báo khi tệp chưa tích loại nào."""
    b0 = (FRONTEND / "static/js/pages/b0.js").read_text(encoding="utf-8")
    assert "guessKinds" in b0 and 'type: "checkbox", name: "kinds"' in b0 and 'pickedOf(f).join(",")' in b0
    assert "fileKindPick" in b0 and "selects" not in b0
    assert "fileKindPick" in (FRONTEND / "static/js/texts.js").read_text(encoding="utf-8")
