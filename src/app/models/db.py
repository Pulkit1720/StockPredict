from collections.abc import Generator
from pathlib import Path

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

engine = create_engine(settings.database_url, echo=False)

# Lightweight SQLite upgrades for existing ``data/app.db`` files (``create_all`` is not enough).
_SQLITE_COLUMN_MIGRATIONS: tuple[tuple[str, str, str], ...] = (
    ("recommendationitem", "ai_risk_summary", "TEXT NOT NULL DEFAULT ''"),
    ("holding", "exchange", "TEXT"),
    ("holding", "currency", "TEXT"),
    ("portfolio", "user_id", "INTEGER"),
)


def _migrate_sqlite_columns() -> None:
    """Add columns introduced after the first app release."""
    url = settings.database_url
    if not url.startswith("sqlite:///"):
        return
    db_path = url.removeprefix("sqlite:///")
    if not db_path or db_path == ":memory:":
        return
    if not Path(db_path).expanduser().is_file():
        return

    insp = inspect(engine)
    with engine.begin() as conn:
        for table, column, ddl in _SQLITE_COLUMN_MIGRATIONS:
            if not insp.has_table(table):
                continue
            existing = {col["name"] for col in insp.get_columns(table)}
            if column in existing:
                continue
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))


def init_db() -> None:
    from app.models import portfolio, recommendation, user, user_history  # noqa: F401, PLC0415

    url = settings.database_url
    if url.startswith("sqlite:///"):
        db_path = url.removeprefix("sqlite:///")
        if db_path and db_path != ":memory:":
            Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)
    _migrate_sqlite_columns()


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
