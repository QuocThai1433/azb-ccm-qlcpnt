"""Hiệu ứng học từ cuongmeai.com (02/12/2026): giữ các ràng buộc tĩnh của CSS/JS động."""
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "frontend" / "static"


def test_motion_khong_chay_lap_va_ton_trong_giam_chuyen_dong():
    skin = (STATIC / "css" / "skin.css").read_text(encoding="utf-8")
    khoi = skin[skin.index("Hiệu ứng học từ cuongmeai.com"):]
    # Ngoại lệ duy nhất được phép chạy lặp: vòng sóng `ring` ở số việc chờ (thiet-ke-giao-dien.md)
    assert khoi.count("infinite") == 1 and "ring 2s" in khoi, "Không thêm chuyển động chạy lặp mãi"
    assert "prefers-reduced-motion: reduce" in khoi
    assert "style=" not in khoi


def test_motion_js_tat_khi_giam_chuyen_dong():
    js = (STATIC / "js" / "ui" / "motion.js").read_text(encoding="utf-8")
    thanh = js[js.index("export function initMotion"):]
    assert "if (reduced()" in thanh.split("\n", 1)[1][:200]
    assert 'removeProperty("transition-delay")' in thanh   # gỡ sạch để không giữ transform/độ trễ
