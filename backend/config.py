"""Cấu hình ứng dụng.

Mọi giá trị đọc từ biến môi trường `CCM_*` (xem `.env.example`) và có mặc định an toàn.

Quan trọng: file này **không tự đọc `.env`**. Chỉ `backend/main.py` (điểm vào chạy thật) gọi
`load_dotenv_file()`. Nhờ vậy test luôn truyền biến môi trường giả vào `load_settings()` và
không bao giờ vô tình dùng cấu hình thật của máy (spec 000, TC-G10).
"""
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent


def _default_database_url() -> str:
    return f"sqlite:///{(ROOT / 'data' / 'ccm.db').as_posix()}"


@dataclass(frozen=True)
class Settings:
    database_url: str
    host: str = "127.0.0.1"
    port: int = 8100
    cookie_secure: bool = False          # bật khi chạy sau HTTPS
    session_idle_minutes: int = 60       # hết phiên nếu không thao tác
    session_max_hours: int = 12          # hết phiên tuyệt đối
    login_max_failures: int = 5          # sai quá số lần này trong cửa sổ thì khoá
    login_window_minutes: int = 15       # cửa sổ đếm số lần sai
    login_lock_minutes: int = 15         # thời gian khoá
    password_min_length: int = 10
    register_enabled: bool = True        # cho phép tự đăng ký (spec 009)
    register_email_domain: str = "azb.com.vn"   # chỉ nhận email đúng tên miền này
    register_max_per_hour: int = 5       # số lần nộp đăng ký tối đa mỗi giờ cho một địa chỉ máy
    files_dir: str = ""                   # thư mục lưu tệp đính kèm (ngoài thư mục web); rỗng = data/files


def _read_int(env: Mapping[str, str], name: str, default: int, minimum: int = 1) -> int:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"Biến {name} phải là số nguyên, hiện là '{raw}'. Sửa trong file .env.") from None
    if value < minimum:
        raise ValueError(f"Biến {name} phải từ {minimum} trở lên, hiện là {value}. Sửa trong file .env.")
    return value


def _read_bool(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on", "co")


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Dựng Settings từ `env` (mặc định là os.environ). Test nên truyền dict riêng."""
    if env is None:
        env = os.environ
    url = (env.get("CCM_DATABASE_URL") or "").strip() or _default_database_url()
    return Settings(
        database_url=url,
        host=(env.get("CCM_HOST") or "127.0.0.1").strip(),
        port=_read_int(env, "CCM_PORT", 8100),
        cookie_secure=_read_bool(env, "CCM_COOKIE_SECURE", False),
        session_idle_minutes=_read_int(env, "CCM_SESSION_IDLE_MINUTES", 60),
        session_max_hours=_read_int(env, "CCM_SESSION_MAX_HOURS", 12),
        login_max_failures=_read_int(env, "CCM_LOGIN_MAX_FAILURES", 5),
        login_window_minutes=_read_int(env, "CCM_LOGIN_WINDOW_MINUTES", 15),
        login_lock_minutes=_read_int(env, "CCM_LOGIN_LOCK_MINUTES", 15),
        password_min_length=_read_int(env, "CCM_PASSWORD_MIN_LENGTH", 10, minimum=8),
        register_enabled=_read_bool(env, "CCM_SELF_REGISTER", True),
        register_email_domain=((env.get("CCM_REGISTER_EMAIL_DOMAIN") or "").strip().lstrip("@").lower()
                               or "azb.com.vn"),
        register_max_per_hour=_read_int(env, "CCM_REGISTER_MAX_PER_HOUR", 5),
        files_dir=(env.get("CCM_FILES_DIR") or "").strip() or str(ROOT / "data" / "files"),
    )


def load_dotenv_file(path: Path | None = None) -> None:
    """Nạp file `.env` vào os.environ. Chỉ gọi ở điểm vào chạy thật (backend/main.py, cli.py)."""
    from dotenv import load_dotenv  # import tại chỗ để import config không kéo theo dotenv

    load_dotenv(path or ROOT / ".env", override=False)
