"""Điểm vào khi chạy thật: `python -X utf8 -m uvicorn backend.main:app`.

Chỉ file này nạp `.env` (để test không bao giờ đọc cấu hình thật của máy).
"""
import logging

from .config import load_dotenv_file, load_settings

load_dotenv_file()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from .app import create_app  # noqa: E402  (phải import sau khi nạp .env)

app = create_app(load_settings())
