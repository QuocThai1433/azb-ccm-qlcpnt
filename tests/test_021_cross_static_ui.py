"""Quét tĩnh giao diện xem gộp nhiều dự án (spec 021, TC11): chữ đủ, trang đã gắn công tắc, CSS có, ?v= đã tăng."""
import json
import re
import shutil
import subprocess

import pytest

from backend.config import ROOT

FRONTEND = ROOT / "frontend" / "static" / "js"
STEP_PAGES = {"b0": "b0", "b1": "b1", "b2": "b2", "b3": "b3", "b4": "b4", "b5": "b5", "b7": "b7", "ncr": "ncr"}
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="cần Node để nạp texts.js")

SCRIPT = """
import { TEXTS } from './frontend/static/js/texts.js';
import { STATUS_OPTIONS, LINE_STATUS_OPTIONS } from './frontend/static/js/ui/cross-model.js';
const out = { cross: TEXTS.cross, codes: [...new Set([...Object.values(STATUS_OPTIONS).flat(), ...LINE_STATUS_OPTIONS])] };
console.log(JSON.stringify(out));
"""


def _texts() -> dict:
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node
def test_every_static_cross_key_exists():
    data = _texts()
    cross = data["cross"]
    src = "".join((FRONTEND / "ui" / f).read_text(encoding="utf-8") for f in ("cross-view.js", "scope-toggle.js"))
    missing = []
    for key in sorted(set(re.findall(r't\(\s*"cross\.([\w.]+)"', src))):
        node = cross
        for part in key.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if not isinstance(node, str):
            missing.append(key)
    assert missing == [], f"Thiếu chữ nhóm cross: {missing}"
    for code in data["codes"]:                                  # mọi mã trạng thái lọc có nhãn
        assert code in cross["status_"], code
    for step in ("b0", "b4", "b7"):                             # NONE có nghĩa riêng theo bước
        assert step in cross["statusNone"]
    for kind in ("contract", "rev", "plan", "actual", "ac", "ncr_open", "delta", "real"):
        assert kind in cross["total"]


def test_step_pages_are_wired_and_no_inline_style():
    for name in STEP_PAGES:
        text = (FRONTEND / "pages" / f"{name}.js").read_text(encoding="utf-8")
        assert "scopeEntry(" in text and "scope-toggle.js" in text, name
    assert 'scopeEntry((b6 ? "b6" : "b2")' in (FRONTEND / "pages" / "b2.js").read_text(encoding="utf-8")   # B6 dùng lại trang B2
    for f in ("cross-view.js", "cross-model.js", "scope-toggle.js"):
        text = (FRONTEND / "ui" / f).read_text(encoding="utf-8")
        assert "style=" not in text and "innerHTML" not in text, f


def test_css_and_cache_version():
    css = (ROOT / "frontend" / "static" / "css" / "components.css").read_text(encoding="utf-8")
    for cls in (".xv-group", ".xv-head", ".xv-body", ".xv-pick-menu"):
        assert cls in css, cls
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert int(re.search(r"components\.css\?v=(\d+)", html).group(1)) >= 66
    assert int(re.search(r"main\.js\?v=(\d+)", html).group(1)) >= 64
