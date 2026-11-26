"""Môi trường chạy Alembic.

- URL CSDL: nếu mã gọi đã đặt `sqlalchemy.url` (test làm vậy) thì dùng nó; nếu không thì lấy từ
  biến môi trường `CCM_DATABASE_URL` (nạp `.env` khi chạy tay bằng scripts\\migrate.bat).
- `render_as_batch=True`: SQLite không sửa được cột trực tiếp, Alembic dựng lại bảng theo lô.
"""
from logging.config import fileConfig

from alembic import context

from backend import config as app_config
from backend.db import make_engine
from backend.models import Base

config = context.config
if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    app_config.load_dotenv_file()
    return app_config.load_settings().database_url


def render_item(type_, obj, autogen_context):
    """Khi tự sinh migration, viết kiểu UTCDateTime của ứng dụng thành sa.DateTime() chuẩn.

    Migration không được phụ thuộc mã ứng dụng (mã đổi thì migration cũ vẫn phải chạy được).
    """
    if type_ == "type" and obj.__class__.__name__ == "UTCDateTime":
        autogen_context.imports.add("import sqlalchemy as sa")
        return "sa.DateTime()"
    return False


def run_migrations_online() -> None:
    engine = make_engine(_database_url())
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            compare_type=True,
            render_item=render_item,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()  # đóng hẳn để SQLite ghi WAL vào file chính


if context.is_offline_mode():
    raise SystemExit("CCM chỉ hỗ trợ chạy di trú trực tiếp, không hỗ trợ chế độ offline.")
run_migrations_online()
