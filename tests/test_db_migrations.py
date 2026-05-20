"""SQLite schema migration tests."""

import sqlite3
from pathlib import Path

from sqlalchemy import create_engine
from sqlmodel import Session

from app.models.db import _migrate_sqlite_columns, init_db
from app.models.portfolio import Portfolio
from app.models.recommendation import RecommendationItem, RecommendationRun


def test_migrate_adds_ai_risk_summary_column(tmp_path, monkeypatch):
    db_file = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE recommendationrun (
            id INTEGER PRIMARY KEY,
            portfolio_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            summary_text TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE recommendationitem (
            id INTEGER PRIMARY KEY,
            run_id INTEGER NOT NULL,
            ticker TEXT NOT NULL,
            action TEXT NOT NULL,
            rationale TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

    url = f"sqlite:///{db_file}"
    monkeypatch.setattr("app.models.db.settings.database_url", url)
    monkeypatch.setattr("app.models.db.engine", create_engine(url, echo=False))

    _migrate_sqlite_columns()

    conn = sqlite3.connect(db_file)
    cols = {row[1] for row in conn.execute("PRAGMA table_info(recommendationitem)")}
    conn.close()
    assert "ai_risk_summary" in cols


def test_init_db_allows_recommendation_insert_with_ai_risk_summary(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'app.db'}"
    test_engine = create_engine(url, echo=False)
    monkeypatch.setattr("app.models.db.settings.database_url", url)
    monkeypatch.setattr("app.models.db.engine", test_engine)

    init_db()

    with Session(test_engine) as session:
        p = Portfolio(name="test")
        session.add(p)
        session.commit()
        session.refresh(p)
        run = RecommendationRun(portfolio_id=p.id, summary_text="ok")
        session.add(run)
        session.commit()
        session.refresh(run)
        session.add(
            RecommendationItem(
                run_id=run.id,
                ticker="AAPL",
                action="Hold",
                rationale="test",
                ai_risk_summary="Headline risk stable.",
            )
        )
        session.commit()


def test_migrate_adds_portfolio_user_id_column(tmp_path, monkeypatch):
    db_file = tmp_path / "legacy_portfolio.db"
    conn = sqlite3.connect(db_file)
    conn.execute(
        """
        CREATE TABLE portfolio (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            is_active INTEGER NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()

    url = f"sqlite:///{db_file}"
    monkeypatch.setattr("app.models.db.settings.database_url", url)
    monkeypatch.setattr("app.models.db.engine", create_engine(url, echo=False))

    _migrate_sqlite_columns()

    conn = sqlite3.connect(db_file)
    cols = {row[1] for row in conn.execute("PRAGMA table_info(portfolio)")}
    conn.close()
    assert "user_id" in cols
