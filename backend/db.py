from contextlib import contextmanager
import json
import os
import sqlite3
from pathlib import Path

DATA_DIR = Path(os.environ.get("BANSHEN_DATA_DIR", "private-data"))


@contextmanager
def connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA_DIR / "app.sqlite", timeout=30)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize():
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY, role TEXT NOT NULL, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (
          token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
          expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS tasks (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, requirements TEXT NOT NULL,
          owner TEXT NOT NULL REFERENCES users(id), template BLOB NOT NULL,
          mapping TEXT NOT NULL, roster TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS submissions (
          id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id),
          student_id TEXT NOT NULL REFERENCES users(id), status TEXT NOT NULL,
          version INTEGER NOT NULL, UNIQUE(task_id, student_id));
        CREATE TABLE IF NOT EXISTS versions (
          submission_id TEXT NOT NULL REFERENCES submissions(id), version INTEGER NOT NULL,
          document BLOB NOT NULL, created TEXT NOT NULL,
          PRIMARY KEY(submission_id, version));
        CREATE TABLE IF NOT EXISTS drafts (
          task_id TEXT NOT NULL REFERENCES tasks(id),
          student_id TEXT NOT NULL REFERENCES users(id),
          document BLOB NOT NULL, revision INTEGER NOT NULL,
          reference BLOB, updated TEXT NOT NULL,
          PRIMARY KEY(task_id, student_id));
        CREATE TABLE IF NOT EXISTS ai_checks (
          id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id),
          user_id TEXT NOT NULL REFERENCES users(id), revision INTEGER NOT NULL,
          result TEXT NOT NULL, submission_id TEXT REFERENCES submissions(id),
          version INTEGER, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reviews (
          id INTEGER PRIMARY KEY, submission_id TEXT NOT NULL REFERENCES submissions(id),
          version INTEGER NOT NULL, actor TEXT NOT NULL, stage TEXT NOT NULL,
          decision TEXT NOT NULL, opinion TEXT NOT NULL, created TEXT NOT NULL);
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        for name in ("display_name", "group_name"):
            if name not in columns:
                db.execute(f"ALTER TABLE users ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")


def decode_task(row):
    task = dict(row)
    task["mapping"] = json.loads(task["mapping"])
    task["roster"] = json.loads(task["roster"])
    return task
