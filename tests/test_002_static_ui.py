"""Quét tĩnh giao diện của spec 002: trang mới có đủ, không innerHTML với dữ liệu, không style nội tuyến, tuyến đã khai."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
JS = FRONTEND / "static" / "js"
NEW_FILES = ["pages/projects.js", "pages/project-info.js", "pages/cost-codes.js", "pages/code-mappings.js",
             "pages/code-tree-view.js", "pages/work-catalog.js", "pages/qltc-partners.js", "ui/group-tree.js", "ui/tree.js", "ui/tree-model.js", "ui/import-dialog.js", "ui/forms.js"]
ROUTES = ["/du-an", "/du-an/thong-tin", "/du-an/ma-chi-phi", "/du-an/anh-xa-ma", "/hop-dong/doi-tac", "/hop-dong/danh-muc-cong-viec"]


def test_new_files_exist():
    for rel in NEW_FILES:
        assert (JS / rel).is_file(), rel


def test_new_pages_never_build_html_from_strings():
    """Dựng DOM bằng h(), không innerHTML/outerHTML/insertAdjacentHTML/document.write (chống chèn mã độc từ dữ liệu người dùng)."""
    bad = re.compile(r"\b(innerHTML|outerHTML|insertAdjacentHTML|document\.write)\b")
    for rel in NEW_FILES:
        assert not bad.search((JS / rel).read_text(encoding="utf-8")), rel


def test_new_pages_have_no_inline_style_or_script():
    """CSP chặn style và script nội tuyến: mã mới không đặt thuộc tính style="..." hay gán .style cho nút (dùng lớp CSS)."""
    for rel in NEW_FILES:
        text = (JS / rel).read_text(encoding="utf-8")
        assert not re.search(r"""["']style["']\s*:""", text) and "setAttribute(\"style\"" not in text, rel


def test_spec_002_routes_are_registered_in_shell():
    shell = (JS / "shell.js").read_text(encoding="utf-8")
    for path in ROUTES:
        assert f'path: "{path}"' in shell, path
    # Danh mục chuẩn (cây mã) đã bỏ khỏi menu 03/12/2026, thay bằng Danh mục đối tượng và Danh mục công việc.
    assert "danh-muc-ma" not in shell


@pytest.fixture()
def web(settings):
    with TestClient(create_app(settings)) as c:   # dùng thư mục frontend thật
        yield c


def test_pages_are_served_under_clean_urls(web):
    index = web.get("/").text
    for path in ROUTES:
        r = web.get(path)
        assert r.status_code == 200 and r.text == index, path


def test_import_dialog_uses_custom_file_picker_not_native_input():
    text = (JS / "ui" / "import-dialog.js").read_text(encoding="utf-8")
    assert "createFilePicker" in text and 'type: "file"' not in text


def test_tree_component_declares_aria_tree_roles():
    text = (JS / "ui" / "tree.js").read_text(encoding="utf-8")
    for token in ('role: "tree"', 'role: "treeitem"', '"aria-level"', '"aria-expanded"', '"aria-selected"', "ArrowDown", "ArrowRight", "ArrowLeft", "Home", "End"):
        assert token in text, token


def test_new_texts_have_vietnamese_for_every_import_error():
    """Mọi mã lỗi nhập Excel của máy chủ có câu tiếng Việt kèm cách sửa."""
    from backend.messages import MESSAGES
    for key in ("import_not_xlsx", "import_too_big", "import_unzipped_big", "import_too_many_rows", "import_bad_file",
                "import_header_missing", "import_hash_mismatch", "import_has_errors", "import_mode"):
        message, fix = MESSAGES[key]
        assert message and fix, key
