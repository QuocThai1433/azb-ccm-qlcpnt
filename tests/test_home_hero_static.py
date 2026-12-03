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


# ---------------------------------------------------------------- nâng cấp Thông tin dự án, B4, B7, B5 (03/12/2026)

def _css_dot() -> str:
    css = (STATIC / "css" / "components.css").read_text(encoding="utf-8")
    return css[css.index("Nâng cấp Thông tin dự án, B4, B7, B5"):]


def test_dot_nang_cap_css_khong_chay_lap_va_dung_no_preference():
    khoi = _css_dot()
    assert "infinite" not in khoi and "transition: all" not in khoi
    assert "prefers-reduced-motion: no-preference" in khoi
    ngoai = khoi[:khoi.index("@media (prefers-reduced-motion: no-preference)")]
    assert not re.search(r"(^|[;{\s])animation\s*:", ngoai), "animation phải nằm trong @media no-preference"


def test_dot_nang_cap_js_khong_innerhtml_va_style_noi_tuyen():
    for ten in ("progress-ruler.js", "money-strip.js", "profit-compare.js"):
        js = (STATIC / "js" / "ui" / ten).read_text(encoding="utf-8")
        assert ".innerHTML" not in js, ten
        assert "style=" not in js and "cssText" not in js, ten


def test_trang_b4_b5_b7_khong_con_dung_cum_o_stat_cung_co():
    for ten in ("b4.js", "b5.js", "b7.js"):
        js = (STATIC / "js" / "pages" / ten).read_text(encoding="utf-8")
        assert "stat-grid" not in js and 'class: "stat' not in js, f"{ten} còn dùng cụm ô .stat"


def test_the_do_cu_da_go_bo_khoi_css_va_mot_cho_dung_thuoc():
    css = (STATIC / "css" / "components.css").read_text(encoding="utf-8")
    assert ".pm-card" not in css and ".pm-grid" not in css, "ba thẻ đo cũ đã được thước thay thế"
    portfolio = (STATIC / "js" / "ui" / "portfolio-progress.js").read_text(encoding="utf-8")
    assert "meterView" not in portfolio and "rulerBlock" in portfolio


# ---------------------------------------------------------------- cảnh 3D Three.js ở hero Trang chủ (03/12/2026)

def test_three_vendor_nguyen_ven_va_co_giay_phep():
    vendor = STATIC / "vendor" / "three"
    # kích thước đúng bản three@0.187.0 đã tải và kiểm SHA-1 (xem NGUON.txt): đổi là do ai đó sửa hoặc thay thư viện
    assert (vendor / "three.module.js").stat().st_size == 658900
    assert (vendor / "three.core.js").stat().st_size == 1474799
    assert "MIT License" in (vendor / "LICENSE").read_text(encoding="utf-8")
    nguon = (vendor / "NGUON.txt").read_text(encoding="utf-8")
    assert "face29ee2de9bcc31a1b573a76f224e35e0b2894" in nguon and "0.187.0" in nguon


def test_home_3d_chay_cuc_bo_ton_trong_giam_chuyen_dong_va_don_sach():
    js = (STATIC / "js" / "ui" / "home-3d.js").read_text(encoding="utf-8")
    assert "/static/vendor/three/three.module.js" in js
    assert "http://" not in js.replace("http://localhost", "") and "https://" not in js, "không gọi thư viện từ internet"
    assert ".innerHTML" not in js and "style=" not in js
    assert "prefers-reduced-motion: reduce" in js and "max-width: 768px" in js, "tắt 3D khi giảm chuyển động và khi màn hẹp"
    for dau_hieu in ("IntersectionObserver", "visibilitychange", "isConnected", "forceContextLoss", "disposeTree"):
        assert dau_hieu in js, f"thiếu {dau_hieu}: phải dừng khi ẩn và huỷ sạch khi rời trang"


def test_home_3d_co_nut_tat_va_ban_dich_chu():
    texts = (STATIC / "js" / "texts.js").read_text(encoding="utf-8")
    assert 'off3d: "Tắt 3D"' in texts and 'on3d: "Bật 3D"' in texts
    hero = (STATIC / "js" / "ui" / "home-hero.js").read_text(encoding="utf-8")
    assert "savePref" in hero and "prefersOn" in hero


# ---------------------------------------------------------------- băng chuyền hero và nền 3D (03/12/2026, thay thước 3D)

def test_thuoc_3d_da_go_ve_thuoc_phang_chi_con_nen():
    css = (STATIC / "css" / "components.css").read_text(encoding="utf-8")
    assert ".rl-3d" not in css and ".rl-canvas" not in css, "thước đã trả về dạng phẳng"
    assert ".hm-bg" in css and ".hm-has-bg" in css
    assert "rulerModel" not in (STATIC / "js" / "ui" / "progress-ruler.js").read_text(encoding="utf-8")
    js3d = (STATIC / "js" / "ui" / "home-3d.js").read_text(encoding="utf-8")
    assert "hero.prepend(canvas)" in js3d and "pointer-events" not in js3d   # canvas nằm dưới nội dung, không bắt chuột (CSS lo)
    assert "pointer-events: none" in css


def test_bang_chuyen_ton_trong_giam_chuyen_dong_va_co_nut_tam_dung():
    js = (STATIC / "js" / "ui" / "hero-slides.js").read_text(encoding="utf-8")
    assert "prefers-reduced-motion: reduce" in js, "máy bật giảm chuyển động thì không tự chạy"
    for dau_hieu in ("animationend", "aria-roledescription", "inert", "IntersectionObserver", "visibilitychange", "pointerenter", "focusin"):
        assert dau_hieu in js, f"thiếu {dau_hieu}"
    assert ".innerHTML" not in js and "style=" not in js.replace('style.setProperty', "")
    texts = (STATIC / "js" / "texts.js").read_text(encoding="utf-8")
    for khoa in ('pause: "Tạm dừng"', 'play: "Chạy tiếp"', "carousel:", "allProjects:"):
        assert khoa in texts


def test_bang_chuyen_animation_chi_trong_no_preference():
    css = (STATIC / "css" / "components.css").read_text(encoding="utf-8")
    khoi = css[css.index("Hero Trang chủ: băng chuyền từng dự án"):]
    assert "infinite" not in khoi
    ngoai = khoi[:khoi.index("@media (prefers-reduced-motion: no-preference)")]
    gia_tri = [m.group(2).strip() for m in re.finditer(r"(^|[;{\s])animation\s*:\s*([^;}]+)", ngoai)]
    assert all(v == "none" for v in gia_tri), f"animation (trừ none) phải nằm trong @media no-preference: {gia_tri}"
    assert ".hm-show.is-paused .hm-dot-bar::after { animation-play-state: paused; }" in khoi
