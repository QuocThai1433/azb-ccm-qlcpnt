"""Kiểm tra cấu trúc CSDL đã đúng bản mới nhất chưa, và tự nâng cấp khi khởi động.

Vì sao có file này (27/11/2026): chạy mã mới trên CSDL trống hoặc cũ (ví dụ worktree mới có `data/` riêng,
hoặc quên `scripts\\migrate.bat` sau khi gộp nhánh) làm mọi API báo "no such table/column", người dùng chỉ
thấy màn "Hệ thống gặp sự cố" khó hiểu. Giờ máy chủ tự phát hiện lúc khởi động:
- SQLite (phát triển): sao lưu tệp (nếu đã có dữ liệu) rồi nâng cấp luôn, không cần nhớ chạy tay.
- CSDL khác (PostgreSQL chạy thật): không tự sửa cấu trúc, dừng và nói rõ phải chạy `scripts\\migrate.bat`.
"""
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Engine
from sqlalchemy.engine import make_url

from .config import ROOT, Settings
from .db import make_engine

log = logging.getLogger("ccm")


@dataclass(frozen=True)
class SchemaState:
    current: str | None   # bản CSDL đang ở (None = CSDL trống, chưa từng nâng cấp)
    head: str             # bản mới nhất mà mã này cần

    @property
    def up_to_date(self) -> bool:
        return self.current == self.head


def alembic_config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    cfg.attributes["configure_logger"] = False   # không để alembic cấu hình lại log của máy chủ
    return cfg


def read_state(engine: Engine, url: str) -> SchemaState:
    head = ScriptDirectory.from_config(alembic_config(url)).get_current_head()
    with engine.connect() as conn:
        current = MigrationContext.configure(conn).get_current_revision()
    return SchemaState(current=current, head=head)


def is_schema_error(exc: BaseException) -> bool:
    """Lỗi do CSDL thiếu bảng/cột (nghĩa là chưa nâng cấp), không phải lỗi mã."""
    from sqlalchemy.exc import OperationalError, ProgrammingError

    if not isinstance(exc, (OperationalError, ProgrammingError)):
        return False
    text = str(getattr(exc, "orig", exc)).lower()
    return any(s in text for s in ("no such table", "no such column", "does not exist", "undefinedtable",
                                   "undefinedcolumn"))


def ensure_schema(settings: Settings) -> SchemaState:
    """Gọi một lần lúc khởi động (backend/main.py). Trả về trạng thái sau khi đã xử lý."""
    url = settings.database_url
    engine = make_engine(url)
    try:
        state = read_state(engine, url)
    finally:
        engine.dispose()
    if state.up_to_date:
        return state

    parsed = make_url(url)
    if parsed.get_backend_name() != "sqlite":
        raise SystemExit(
            f"Cơ sở dữ liệu đang ở bản '{state.current or 'trống'}', mã cần bản '{state.head}'. "
            "Chạy scripts\\migrate.bat rồi khởi động lại máy chủ.")

    db_file = parsed.database
    if state.current is not None and db_file and db_file != ":memory:":
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = f"{db_file}.truoc-nang-cap-{stamp}.bak"
        shutil.copy2(db_file, backup)
        log.warning("Sao lưu CSDL trước khi nâng cấp: %s", backup)
    log.warning("CSDL đang ở bản '%s', mã cần '%s': tự nâng cấp.", state.current or "trống", state.head)
    command.upgrade(alembic_config(url), "head")
    return read_state_after(url)


def read_state_after(url: str) -> SchemaState:
    engine = make_engine(url)
    try:
        return read_state(engine, url)
    finally:
        engine.dispose()
