"""Initialise the FitSignal database.  uv run python src/db/init_db.py"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.common import DB_PATH

SCHEMA = Path(__file__).parent / "schema.sql"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(DB_PATH)
conn.executescript(SCHEMA.read_text(encoding="utf-8"))
conn.commit()
tables = [r[0] for r in conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print(f"Database ready at {DB_PATH}")
print(f"Tables: {', '.join(tables)}")
conn.close()
