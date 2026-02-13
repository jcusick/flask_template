# app/database.py
import os
import logging
from pathlib import Path

from app.sqlwrapper import SQLWrapper

logger = logging.getLogger(__name__)

def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]  # project-root/

def _default_sqlite_path() -> str:
    instance_dir = _project_root() / "instance"
    instance_dir.mkdir(exist_ok=True)
    return str(instance_dir / "project.db")

def get_db_path() -> str:
    """
    Local default: instance/project.db
    Override with: DATABASE_PATH=/some/path.db
    """
    env_path = os.environ.get("DATABASE_PATH")
    if env_path:
        return env_path

    db_path = _default_sqlite_path()
    logger.warning(
        "DATABASE_PATH not set. Falling back to default SQLite path: %s",
        db_path
    )
    return db_path

def get_db() -> SQLWrapper:
    return SQLWrapper(get_db_path())

def _split_sql_statements(sql_text: str) -> list[str]:
    """
    Minimal SQL splitter:
    - removes full-line comments starting with --
    - splits on semicolons
    This is enough for simple schema migrations.
    """
    lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        lines.append(line)
    cleaned = "\n".join(lines)

    statements = [s.strip() for s in cleaned.split(";")]
    return [s for s in statements if s]

def apply_sqlite_migrations(db: SQLWrapper) -> None:
    """
    Runs migrations/sqlite/*.sql in filename order.
    Tracks applied versions in schema_migrations(version).
    Compatible with your SQLWrapper (single-statement execute).
    """
    mig_dir = _project_root() / "migrations" / "sqlite"

    # Ensure schema_migrations exists (single statement)
    db.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT DEFAULT (datetime('now'))
        )
    """)

    applied_rows = db.execute("SELECT version FROM schema_migrations")
    applied = {r["version"] for r in applied_rows} if applied_rows else set()

    if not mig_dir.exists():
        logger.warning("Migration dir not found: %s (skipping)", mig_dir)
        return

    for path in sorted(mig_dir.glob("*.sql")):
        version = path.stem.split("_")[0]  # "001" from "001_init.sql"
        if version in applied:
            continue

        sql_text = path.read_text(encoding="utf-8")
        statements = _split_sql_statements(sql_text)

        logger.info("Applying migration %s (%s)", version, path.name)
        for stmt in statements:
            db.execute(stmt)

        db.execute("INSERT INTO schema_migrations(version) VALUES (?)", version)
