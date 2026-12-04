"""Quét tĩnh giao diện thao tác hàng loạt (spec 022, TC9): chữ đủ trong texts.js, không hộp thoại gốc, không style nội tuyến, ?v= đã tăng."""
import json
import re
import shutil
import subprocess

import pytest

from backend.config import ROOT

JS = ROOT / "frontend" / "static" / "js"
FILES = ("ui/bulk-dialog.js", "ui/bulk-close.js", "ui/cross-edit.js", "ui/cross-view.js", "ui/cross-model.js")
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="cần Node để nạp texts.js")
SCRIPT = "import { TEXTS } from './frontend/static/js/texts.js'; console.log(JSON.stringify(TEXTS));"


def _src() -> str:
    return "".join((JS / f).read_text(encoding="utf-8") for f in FILES)


@needs_node
def test_tc9_every_text_key_exists():
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    texts = json.loads(r.stdout)
    keys = set(re.findall(r't\(\s*"([\w.]+)"', _src())) | {k for k in re.findall(r't\(\s*`([\w.]+)\.\$\{', _src())}
    missing = []
    for key in sorted(k for k in keys if k.startswith(("cross.bulk", "cross.edit", "cross.close", "cross.imp"))):
        node = texts
        for part in key.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            missing.append(key)
    assert missing == [], f"Thiếu chữ: {missing}"
    for verb in ("accept", "return", "confirm", "approve_pm", "approve_final", "approve", "reject", "close_period"):
        assert verb in texts["cross"]["bulk"]["verb"], verb


def test_tc9_no_native_dialogs_or_inline_style():
    for f in FILES:
        text = (JS / f).read_text(encoding="utf-8")
        assert not re.search(r"(?<![\w.])(alert|confirm|prompt)\(|window\.(alert|confirm|prompt)\(", text), f
        assert "style=" not in text and ".style." not in text.replace(".style.setProperty", ""), f


def test_tc9_cache_version_bumped():
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert int(re.search(r"components\.css\?v=(\d+)", html).group(1)) >= 74
    assert int(re.search(r"main\.js\?v=(\d+)", html).group(1)) >= 71
