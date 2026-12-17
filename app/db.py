import json
import sqlite3
import time
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads(
  id INTEGER PRIMARY KEY, source TEXT, name TEXT, email TEXT, phone TEXT, handle TEXT,
  messages TEXT DEFAULT '[]', extracted TEXT, score TEXT, points INTEGER, reason TEXT,
  confidence REAL, status TEXT, owner TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, lead_id INTEGER, done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS outbox(key TEXT PRIMARY KEY, lead_id INTEGER, kind TEXT, body TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, lead_id INTEGER, at TEXT, action TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, lead_id INTEGER, at TEXT, input TEXT, output TEXT,
  decision TEXT, action TEXT, model TEXT, prompt_version TEXT);
CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY, at TEXT, lead_id INTEGER, stage TEXT, error TEXT, resolved INTEGER DEFAULT 0);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path):
    con = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def write(con, sql, args=(), retries=3):
    for attempt in range(retries):
        try:
            return con.execute(sql, args)
        except sqlite3.OperationalError:
            if attempt == retries - 1:
                raise
            time.sleep(0.2 * 2 ** attempt)


def history(con, lead_id, action, detail=""):
    write(con, "INSERT INTO history(lead_id,at,action,detail) VALUES(?,?,?,?)", (lead_id, now(), action, detail))


def lead(con, lead_id):
    row = con.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["messages"] = json.loads(d["messages"])
    d["extracted"] = json.loads(d["extracted"] or "null")
    return d
