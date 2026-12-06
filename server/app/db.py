import json
import sqlite3
from contextlib import contextmanager

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id          INTEGER PRIMARY KEY CHECK (id = 1),
    name        TEXT,
    email       TEXT,
    headline    TEXT,
    location    TEXT,
    looking_for TEXT,
    education   TEXT DEFAULT '[]',
    companies   TEXT DEFAULT '[]',
    skills      TEXT DEFAULT '[]',
    interests   TEXT DEFAULT '[]',
    cities      TEXT DEFAULT '[]',
    stages      TEXT DEFAULT '[]',
    pitch       TEXT,
    cv_text     TEXT,
    updated_at  TEXT
);

CREATE TABLE IF NOT EXISTS startups (
    id          INTEGER PRIMARY KEY,
    slug        TEXT UNIQUE,
    name        TEXT NOT NULL,
    domain      TEXT,
    website     TEXT,
    city        TEXT,
    sector      TEXT,
    tags        TEXT DEFAULT '[]',
    areas       TEXT DEFAULT '[]',
    stage       TEXT,
    founded     INTEGER,
    about       TEXT,
    why         TEXT,
    sources     TEXT DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS people (
    id              INTEGER PRIMARY KEY,
    startup_id      INTEGER NOT NULL REFERENCES startups(id),
    name            TEXT NOT NULL,
    role            TEXT,
    location        TEXT,
    schools         TEXT DEFAULT '[]',
    past_companies  TEXT DEFAULT '[]',
    bio             TEXT,
    email           TEXT,
    email_status    TEXT DEFAULT 'unknown'
);

CREATE TABLE IF NOT EXISTS outreach (
    id          INTEGER PRIMARY KEY,
    person_id   INTEGER NOT NULL REFERENCES people(id),
    subject     TEXT,
    body        TEXT,
    facts_used  TEXT DEFAULT '[]',
    status      TEXT NOT NULL DEFAULT 'draft',
    sent_to     TEXT,
    sent_at     TEXT,
    notes       TEXT,
    created_at  TEXT,
    updated_at  TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY,
    outreach_id INTEGER NOT NULL REFERENCES outreach(id),
    kind        TEXT NOT NULL,
    note        TEXT,
    at          TEXT NOT NULL
);
"""

JSON_FIELDS = {
    "education", "companies", "skills", "interests", "cities", "stages",
    "tags", "areas", "sources", "schools", "past_companies", "facts_used",
}


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_conn():
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def row_to_dict(row):
    if row is None:
        return None
    out = dict(row)
    for key in JSON_FIELDS & out.keys():
        try:
            out[key] = json.loads(out[key] or "[]")
        except (TypeError, ValueError):
            out[key] = []
    return out


def dumps(value):
    return json.dumps(value or [], ensure_ascii=False)
