"""Điểm vào khi chạy thật: `python -X utf8 -m uvicorn backend.main:app`.

Chỉ file này nạp `.env` (để test không bao giờ đọc cấu hình thật của máy).
"""
import logging

from .config import load_dotenv_file, load_settings

load_dotenv_file()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from .app import create_app  # noqa: E402  (phải import sau khi nạp .env)
from .schema_check import ensure_schema  # noqa: E402

_settings = load_settings()
ensure_schema(_settings)   # CSDL trống/cũ: SQLite tự nâng cấp, loại khác dừng và nói rõ (xem schema_check.py)
app = create_app(_settings)
