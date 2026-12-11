"""SQLite & SQLAlchemy connection management."""
from contextlib import contextmanager
import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

import config


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


def _configure_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.close()


def get_engine(db_path: Path | str | None = None):
    target_path = Path(db_path) if db_path else config.DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{target_path}",
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
    )
    event.listen(engine, "connect", _configure_sqlite_pragma)
    return engine


_ENGINE = None
_SessionLocal = None


def init_engine(db_path: Path | str | None = None):
    global _ENGINE, _SessionLocal
    _ENGINE = get_engine(db_path)
    _SessionLocal = sessionmaker(bind=_ENGINE, autoflush=False, autocommit=False, expire_on_commit=False)
    target_path = Path(db_path) if db_path else config.DB_PATH
    if target_path.exists():
        try:
            os.chmod(target_path, 0o600)
        except OSError:
            pass
    return _ENGINE


def get_session_factory():
    global _ENGINE, _SessionLocal
    if _SessionLocal is None:
        init_engine()
    return _SessionLocal


@contextmanager
def get_db() -> Generator[Session, None, None]:
    session_factory = get_session_factory()
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def enforce_db_permissions(db_path: Path | None = None) -> None:
    target = db_path or config.DB_PATH
    if target.exists():
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
