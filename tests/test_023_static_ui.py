"""Trang Dòng tiền (spec 023): ràng buộc tĩnh của giao diện: không hộp thoại gốc, không style nội tuyến, không màu cứng."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "frontend" / "static"
FILES = [STATIC / "js" / "pages" / "cashflow.js", STATIC / "js" / "ui" / "cashflow-model.js"]


def _doc(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def test_khong_hop_thoai_goc_khong_style_noi_tuyen():
    for p in FILES:
        s = _doc(p)
        assert not re.search(r"(?<![\w.])(alert|confirm|prompt)\(", s), p.name
        assert "window.confirm" not in s
        assert "style=" not in s and "cssText" not in s, p.name
        assert ".innerHTML" not in s, p.name


def test_khong_mau_cung_trong_css_dong_tien():
    css = _doc(STATIC / "css" / "components.css")
    khoi = "\n".join(l for l in css.splitlines() if re.search(r"\.(cf|fc)-", l) and "--viz-" not in l)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", khoi), "Màu đi qua token (trừ khai báo --viz-1..3, đã kiểm tương phản)"


def test_tang_phien_ban_js_css_trong_html():
    html = _doc(ROOT / "frontend" / "index.html")
    assert re.search(r"components\.css\?v=\d+", html)
