"""
Database Connection, Session Management, and Safe Non-Destructive Migrations.
Supports SQLite locally (preserving existing data/traffic_project.db records)
and PostgreSQL via DATABASE_URL without modifying query code.
"""

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.config import DATABASE_URL

# Pass SQLite-only threading argument strictly when using SQLite
_engine_kwargs = {"echo": False}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Connection pool health checks for PostgreSQL / network databases
    _engine_kwargs["pool_pre_ping"] = True

engine = create_engine(DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency for yielding database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_safe_migrations():
    """
    Safely creates any missing SQLAlchemy tables without deleting, overwriting,
    or altering existing tables or records in data/traffic_project.db.
    Returns a summary of newly created vs existing tables.
    """
    inspector = inspect(engine)
    existing_before = set(inspector.get_table_names())

    # create_all only executes CREATE TABLE for tables absent in the database
    Base.metadata.create_all(bind=engine, checkfirst=True)

    inspector_after = inspect(engine)
    existing_after = set(inspector_after.get_table_names())
    created_tables = sorted(existing_after - existing_before)

    return {
        "existing_tables_preserved": sorted(existing_before),
        "newly_created_tables": created_tables,
    }
