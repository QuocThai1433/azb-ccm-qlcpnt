"""Trang chủ thiết kế lại 03/12/2026 (hero "Thước tiến độ" + "Cần chú ý"): giữ các ràng buộc tĩnh của CSS/JS."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "frontend" / "static"


def _khoi_css() -> str:
    css = (STATIC / "css" / "components.css").read_text(encoding="utf-8")
    return css[css.index("Trang chủ thiết kế lại 03/12/2026"):]


def test_hero_khong_chay_lap_khong_transition_all():
    khoi = _khoi_css()
    assert "infinite" not in khoi, "Không thêm chuyển động chạy lặp mãi"
    assert "transition: all" not in khoi
    assert "will-change: all" not in khoi


def test_hero_chuyen_dong_nam_trong_no_preference_va_co_nhanh_giam_chuyen_dong():
    khoi = _khoi_css()
    assert "prefers-reduced-motion: reduce" in khoi
    phan = khoi[khoi.index("@media (prefers-reduced-motion: no-preference)"):]
    for ten in ("rl-run", "rl-fade", "hm-in", "grow"):
        assert ten in phan
    # keyframes `animation:` chỉ được gọi bên trong khối no-preference (ngoài khối không có dòng nào chạy animation)
    ngoai = khoi[:khoi.index("@media (prefers-reduced-motion: no-preference)")]
    assert not re.search(r"(^|[;{\s])animation\s*:", ngoai), "animation phải nằm trong @media no-preference"


def test_hero_dung_scale_khi_an_chi_o_lien_ket():
    khoi = _khoi_css()
    assert "a.hm-row:active { scale: 0.97; }" in khoi


def test_hero_js_khong_dung_innerhtml_va_style_noi_tuyen():
    js = (STATIC / "js" / "ui" / "home-hero.js").read_text(encoding="utf-8")
    assert ".innerHTML" not in js
    assert "style=" not in js and "cssText" not in js   # biến CSS gán bằng style.setProperty thì CSP cho phép


def test_hero_co_ban_toi_va_ban_dich_chu():
    dark = (STATIC / "css" / "dark.css").read_text(encoding="utf-8")
    assert '[data-theme="dark"] .hm {' in dark
    texts = (STATIC / "js" / "texts.js").read_text(encoding="utf-8")
    for khoa in ("attnTitle", "healthTitle", "noCost", "noRight", "ncrLate"):
        assert khoa in texts
