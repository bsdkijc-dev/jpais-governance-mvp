"""Controlled schema initialization and migration tracking."""
from sqlalchemy import inspect

import config
from database.connection import Base, enforce_db_permissions, get_db, init_engine
from database.models import SystemSetting


def ensure_schema(db_path=None) -> str:
    """Create missing tables safely without destroying existing data."""
    engine = init_engine(db_path)
    Base.metadata.create_all(bind=engine)
    enforce_db_permissions(db_path)

    with get_db() as session:
        setting = session.query(SystemSetting).filter_by(setting_key="schema_version").first()
        if not setting:
            session.add(
                SystemSetting(
                    setting_key="schema_version",
                    setting_value=config.SCHEMA_VERSION,
                    description="Controlled SQLite schema version for JPAIS Governance MVP",
                )
            )
            return config.SCHEMA_VERSION
        return setting.setting_value


def get_schema_info(db_path=None) -> dict:
    engine = init_engine(db_path)
    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())
    with get_db() as session:
        setting = session.query(SystemSetting).filter_by(setting_key="schema_version").first()
        version = setting.setting_value if setting else "UNTRACKED"
    return {"schema_version": version, "table_count": len(tables), "tables": tables}
