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
        CREATE TABLE IF NOT EXISTS review_config_history (
          id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id),
          actor TEXT NOT NULL, previous TEXT NOT NULL, current TEXT NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS task_publication_history (
          id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id), actor TEXT NOT NULL,
          action TEXT NOT NULL, revision INTEGER NOT NULL, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS task_files (
          id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id), name TEXT NOT NULL,
          mime TEXT NOT NULL, document BLOB NOT NULL, role TEXT NOT NULL,
          deleted INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS file_drafts (
          task_id TEXT NOT NULL REFERENCES tasks(id), user_id TEXT NOT NULL REFERENCES users(id),
          revision INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(task_id,user_id));
        CREATE TABLE IF NOT EXISTS user_files (
          id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES tasks(id), user_id TEXT NOT NULL REFERENCES users(id),
          name TEXT NOT NULL,mime TEXT NOT NULL,document BLOB NOT NULL,template_id TEXT REFERENCES task_files(id),
          deleted INTEGER NOT NULL DEFAULT 0,legacy INTEGER NOT NULL DEFAULT 0,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS version_files (
          submission_id TEXT NOT NULL,version INTEGER NOT NULL,file_id TEXT NOT NULL,name TEXT NOT NULL,
          mime TEXT NOT NULL,document BLOB NOT NULL,template_id TEXT,
          PRIMARY KEY(submission_id,version,file_id),
          FOREIGN KEY(submission_id,version) REFERENCES versions(submission_id,version));
        CREATE TABLE IF NOT EXISTS bundle_checks (
          id INTEGER PRIMARY KEY,task_id TEXT NOT NULL REFERENCES tasks(id),user_id TEXT NOT NULL REFERENCES users(id),
          result TEXT NOT NULL,created TEXT NOT NULL);
        """)
        db.execute("BEGIN IMMEDIATE")
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        for name in ("display_name", "group_name"):
            if name not in columns:
                db.execute(f"ALTER TABLE users ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
        if "account_revision" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN account_revision INTEGER NOT NULL DEFAULT 0")
        task_columns = {row["name"] for row in db.execute("PRAGMA table_info(tasks)")}
        for name, definition in (("review_mode", "TEXT NOT NULL DEFAULT 'admin'"),
                                 ("initial_reviewer_id", "TEXT REFERENCES users(id)"),
                                 ("final_reviewer_id", "TEXT REFERENCES users(id)"),
                                 ("review_revision", "INTEGER NOT NULL DEFAULT 0"),
                                 ("collection_mode", "TEXT NOT NULL DEFAULT 'structured'"),
                                 ("files_revision", "INTEGER NOT NULL DEFAULT 0"),
                                 ("withdrawn", "INTEGER NOT NULL DEFAULT 0"),
                                 ("archived", "INTEGER NOT NULL DEFAULT 0"),
                                 ("publication_revision", "INTEGER NOT NULL DEFAULT 0"),
                                 ("files_migrated", "INTEGER NOT NULL DEFAULT 0")):
            if name not in task_columns:
                db.execute(f"ALTER TABLE tasks ADD COLUMN {name} {definition}")
        file_columns = {row["name"] for row in db.execute("PRAGMA table_info(user_files)")}
        if "deleted_at" not in file_columns:
            db.execute("ALTER TABLE user_files ADD COLUMN deleted_at TEXT")
        if "review_mode" not in task_columns:
            db.execute("UPDATE submissions SET status='pending_admin' WHERE status IN ('pending_initial','pending_final')")
        from .file_migration import migrate_files
        migrate_files(db)


def decode_task(row):
    task = dict(row)
    task["mapping"] = json.loads(task["mapping"])
    task["roster"] = json.loads(task["roster"])
    return task
