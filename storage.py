"""One SQLite database per workspace keeps each tenant's records separate."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
STATE = ROOT / ".state"


@contextmanager
def database(tenant):
    STATE.mkdir(exist_ok=True)
    db = sqlite3.connect(STATE / f"{tenant}.db", timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db
    finally:
        db.close()


def initialize(tenant):
    with database(tenant) as db:
        db.execute("PRAGMA journal_mode = WAL")
        for migration in sorted((ROOT / "migrations").glob("*.sql")):
            db.executescript(migration.read_text())
        # The documented server uses one worker process. Resume interrupted items.
        db.execute("UPDATE items SET state='queued' WHERE state='running'")
        db.execute("UPDATE calls SET status='interrupted' WHERE status='started'")


def new_job(db, kind, targets):
    job = db.execute("INSERT INTO jobs(kind) VALUES (?)", (kind,)).lastrowid
    db.executemany("INSERT INTO items(job,target) VALUES (?,?)",
                   [(job, str(target)) for target in targets])
    return job
