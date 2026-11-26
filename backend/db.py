"""Kết nối cơ sở dữ liệu (SQLite khi phát triển, PostgreSQL khi chạy thật) bằng SQLAlchemy.

Chỉ dùng kiểu và hàm của SQLAlchemy, không viết SQL riêng của một CSDL, để cùng một mã chạy cả hai.
"""
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from .errors import AppError


def make_engine(url: str) -> Engine:
    parsed = make_url(url)
    if parsed.get_backend_name() == "sqlite":
        if parsed.database and parsed.database != ":memory:":
            Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_conn, _record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")   # SQLite mặc định không kiểm khoá ngoại
            cur.execute("PRAGMA journal_mode=WAL")  # đọc và ghi không chặn nhau
            cur.execute("PRAGMA busy_timeout=5000")  # chờ tối đa 5 giây khi DB đang bận
            cur.close()

        return engine
    return create_engine(url, pool_pre_ping=True)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, autoflush=True)


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Mở một phiên làm việc: thành công thì commit, lỗi thì rollback.

    Hai người cùng sửa một dòng (khoá lạc quan, R9): người lưu sau nhận lỗi 409 thay vì ghi đè.
    """
    session = factory()
    try:
        yield session
        session.commit()
    except StaleDataError:
        session.rollback()
        raise AppError.from_key("conflict", status=409) from None
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
