from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import llm, mailer
from .config import SAFE_MODE, TEST_INBOX, WEB_DIST
from .cv_parser import extract_text, parse_cv
from .db import dumps, get_conn, init_db, row_to_dict
from .drafter import draft_email
from .matcher import rank, score_person
from .seed import seed_startups



@asynccontextmanager
async def lifespan(_app):
    init_db()
    seed_startups()
    yield


app = FastAPI(title="Nudge", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)

STATUSES = ["draft", "sent", "replied", "meeting", "not_interested", "no_reply"]
FOLLOW_UP_AFTER_DAYS = 5


def now():
    return datetime.now().isoformat(timespec="seconds")


# ---------- helpers ----------

PERSON_SQL = """
SELECT p.*, s.name AS startup_name, s.slug AS startup_slug, s.domain, s.website, s.city,
       s.sector, s.tags, s.areas, s.stage, s.founded, s.about, s.why, s.sources
FROM people p JOIN startups s ON s.id = p.startup_id
"""


def load_profile(conn):
    return row_to_dict(conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()) or {}


def load_people(conn, where="", args=()):
    rows = conn.execute(PERSON_SQL + where, args).fetchall()
    return [row_to_dict(r) for r in rows]


def load_person(conn, person_id):
    people = load_people(conn, "WHERE p.id = ?", (person_id,))
    if not people:
        raise HTTPException(404, "person not found")
    return people[0]


def add_event(conn, outreach_id, kind, note=None):
    conn.execute("INSERT INTO events (outreach_id, kind, note, at) VALUES (?, ?, ?, ?)",
                 (outreach_id, kind, note, now()))


def outreach_with_person(conn, outreach_id):
    row = row_to_dict(conn.execute("SELECT * FROM outreach WHERE id = ?", (outreach_id,)).fetchone())
    if not row:
        raise HTTPException(404, "outreach not found")
    row["person"] = load_person(conn, row["person_id"])
    row["events"] = [dict(e) for e in conn.execute(
        "SELECT * FROM events WHERE outreach_id = ? ORDER BY at, id", (outreach_id,))]
    row["follow_up_due"] = is_follow_up_due(row)
    return row


def is_follow_up_due(row):
    if row.get("status") != "sent" or not row.get("sent_at"):
        return False
    return datetime.fromisoformat(row["sent_at"]) < datetime.now() - timedelta(days=FOLLOW_UP_AFTER_DAYS)


# ---------- meta ----------

@app.get("/api/health")
def health():
    return {
        "ok": True,
        "llm": llm.is_up(),
        "llm_model": llm.model_name(),
        "smtp": mailer.smtp_ready(),
        "safe_mode": SAFE_MODE,
        "test_inbox": TEST_INBOX or None,
    }


# ---------- profile ----------

class ProfileIn(BaseModel):
    name: Optional[str] = ""
    email: Optional[str] = ""
    headline: Optional[str] = ""
    location: Optional[str] = ""
    looking_for: Optional[str] = ""
    pitch: Optional[str] = ""
    education: List[str] = []
    companies: List[str] = []
    skills: List[str] = []
    interests: List[str] = []
    cities: List[str] = []
    stages: List[str] = []
    cv_text: Optional[str] = None


@app.get("/api/profile")
def get_profile():
    with get_conn() as conn:
        profile = load_profile(conn)
    profile.pop("cv_text", None)
    return profile


@app.put("/api/profile")
def save_profile(body: ProfileIn):
    data = body.model_dump()
    with get_conn() as conn:
        existing = load_profile(conn)
        cv_text = data.pop("cv_text") or existing.get("cv_text")
        conn.execute(
            """INSERT OR REPLACE INTO profile (id, name, email, headline, location, looking_for, pitch,
                   education, companies, skills, interests, cities, stages, cv_text, updated_at)
               VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (data["name"], data["email"], data["headline"], data["location"], data["looking_for"],
             data["pitch"], dumps(data["education"]), dumps(data["companies"]), dumps(data["skills"]),
             dumps(data["interests"]), dumps(data["cities"]), dumps(data["stages"]), cv_text, now()),
        )
    return get_profile()


@app.post("/api/profile/parse")
async def parse_profile(file: Optional[UploadFile] = File(None), text: Optional[str] = Form(None)):
    if file is not None:
        raw = await file.read()
        if len(raw) > 5 * 1024 * 1024:
            raise HTTPException(413, "CV is too big, keep it under 5 MB")
        try:
            cv_text = extract_text(file.filename, raw)
        except Exception:
            raise HTTPException(400, "Couldn't read that file. Try a PDF, DOCX or paste the text.")
    else:
        cv_text = text or ""
    if len(cv_text.strip()) < 30:
        raise HTTPException(400, "Couldn't find much text in that CV. Paste it in instead?")
    facts = parse_cv(cv_text)
    facts["cv_text"] = cv_text
    return facts


# ---------- people & startups ----------

@app.get("/api/people")
def list_people(q: str = "", sector: str = "", city: str = "", min_score: int = 0, limit: int = 200):
    with get_conn() as conn:
        profile = load_profile(conn)
        people = load_people(conn)
        contacted = {r[0]: r[1] for r in conn.execute(
            "SELECT person_id, status FROM outreach ORDER BY updated_at")}

    ranked = rank(profile, people) if profile else [dict(p, score=0, reasons=[]) for p in people]

    q = q.lower().strip()
    out = []
    for p in ranked:
        if sector and p["sector"] != sector:
            continue
        if city and p["city"] != city:
            continue
        if p["score"] < min_score:
            continue
        if q and q not in " ".join([p["name"], p["startup_name"], p.get("role") or "",
                                     " ".join(p.get("tags") or [])]).lower():
            continue
        p["outreach_status"] = contacted.get(p["id"])
        out.append(p)
    return {"has_profile": bool(profile), "count": len(out), "people": out[:limit]}


@app.get("/api/people/{person_id}")
def get_person(person_id: int):
    with get_conn() as conn:
        profile = load_profile(conn)
        person = load_person(conn, person_id)
        teammates = load_people(conn, "WHERE p.startup_id = ? AND p.id != ?", (person["startup_id"], person_id))
        outreach = [row_to_dict(r) for r in conn.execute(
            "SELECT * FROM outreach WHERE person_id = ? ORDER BY id DESC", (person_id,))]
    score, reasons = score_person(profile, person) if profile else (0, [])
    person.update(score=score, reasons=reasons,
                  teammates=[{"id": t["id"], "name": t["name"], "role": t["role"]} for t in teammates],
                  outreach=outreach)
    return person


@app.get("/api/startups")
def list_startups():
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT s.*, COUNT(p.id) AS founder_count FROM startups s
               LEFT JOIN people p ON p.startup_id = s.id GROUP BY s.id ORDER BY s.name""").fetchall()
    return [row_to_dict(r) for r in rows]


# ---------- outreach ----------

class OutreachCreate(BaseModel):
    person_id: int


class OutreachPatch(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


@app.post("/api/outreach")
def create_outreach(body: OutreachCreate):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM outreach WHERE person_id = ? ORDER BY id DESC LIMIT 1", (body.person_id,)).fetchone()
        if existing:
            return outreach_with_person(conn, existing["id"])

        profile = load_profile(conn)
        if not profile:
            raise HTTPException(400, "Add your background first so the email has something to say.")
        person = load_person(conn, body.person_id)
        _, reasons = score_person(profile, person)
        draft = draft_email(profile, person, reasons)
        ts = now()
        cur = conn.execute(
            """INSERT INTO outreach (person_id, subject, body, facts_used, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'draft', ?, ?)""",
            (body.person_id, draft["subject"], draft["body"], dumps(draft["facts_used"]), ts, ts))
        add_event(conn, cur.lastrowid, "drafted", "Drafted with " + draft["drafted_with"])
        return outreach_with_person(conn, cur.lastrowid)


@app.get("/api/outreach")
def list_outreach(status: str = ""):
    with get_conn() as conn:
        sql = "SELECT id FROM outreach"
        args = ()
        if status:
            sql += " WHERE status = ?"
            args = (status,)
        ids = [r[0] for r in conn.execute(sql + " ORDER BY updated_at DESC", args)]
        items = [outreach_with_person(conn, i) for i in ids]
    counts = {s: 0 for s in STATUSES}
    for item in items:
        counts[item["status"]] = counts.get(item["status"], 0) + 1
    counts["follow_up_due"] = sum(1 for i in items if i["follow_up_due"])
    return {"counts": counts, "items": items}


@app.get("/api/outreach/{outreach_id}")
def get_outreach(outreach_id: int):
    with get_conn() as conn:
        return outreach_with_person(conn, outreach_id)


@app.patch("/api/outreach/{outreach_id}")
def update_outreach(outreach_id: int, body: OutreachPatch):
    with get_conn() as conn:
        current = outreach_with_person(conn, outreach_id)
        fields, args = [], []
        for key in ("subject", "body", "notes"):
            value = getattr(body, key)
            if value is not None and value != current.get(key):
                fields.append(key + " = ?")
                args.append(value)
        if body.status and body.status != current["status"]:
            if body.status not in STATUSES:
                raise HTTPException(400, "unknown status")
            fields.append("status = ?")
            args.append(body.status)
            if body.status == "sent" and not current.get("sent_at"):
                fields.append("sent_at = ?")
                args.append(now())
            add_event(conn, outreach_id, "status", "{} -> {}".format(current["status"], body.status))
        if body.notes is not None and body.notes != current.get("notes"):
            add_event(conn, outreach_id, "note", body.notes[:200])
        if fields:
            fields.append("updated_at = ?")
            args.append(now())
            conn.execute("UPDATE outreach SET {} WHERE id = ?".format(", ".join(fields)), (*args, outreach_id))
        return outreach_with_person(conn, outreach_id)


@app.post("/api/outreach/{outreach_id}/redraft")
def redraft(outreach_id: int):
    with get_conn() as conn:
        current = outreach_with_person(conn, outreach_id)
        if current["status"] != "draft":
            raise HTTPException(400, "Already sent, can't redraft.")
        profile = load_profile(conn)
        person = current["person"]
        _, reasons = score_person(profile, person)
        draft = draft_email(profile, person, reasons)
        conn.execute("UPDATE outreach SET subject = ?, body = ?, facts_used = ?, updated_at = ? WHERE id = ?",
                     (draft["subject"], draft["body"], dumps(draft["facts_used"]), now(), outreach_id))
        add_event(conn, outreach_id, "drafted", "Redrafted with " + draft["drafted_with"])
        return outreach_with_person(conn, outreach_id)


@app.post("/api/outreach/{outreach_id}/send")
def send_outreach(outreach_id: int):
    with get_conn() as conn:
        item = outreach_with_person(conn, outreach_id)
        profile = load_profile(conn)
        try:
            to, is_test = mailer.resolve_recipient(item["person"].get("email"), profile.get("email"))
            subject = item["subject"]
            body = item["body"]
            if is_test:
                subject = "[TEST for {}] {}".format(item["person"]["name"], subject)
            mailer.send(to, subject, body, reply_to=profile.get("email"))
        except mailer.SendError as exc:
            fallback_to = TEST_INBOX or profile.get("email") or ""
            raise HTTPException(400, {
                "message": str(exc),
                "compose_url": mailer.gmail_compose_url(fallback_to, item["subject"], item["body"]),
            })
        ts = now()
        conn.execute("UPDATE outreach SET status = 'sent', sent_at = ?, sent_to = ?, updated_at = ? WHERE id = ?",
                     (ts, to, ts, outreach_id))
        add_event(conn, outreach_id, "sent", ("Test send to " if is_test else "Sent to ") + to)
        return outreach_with_person(conn, outreach_id)


# ---------- frontend ----------
# In production the built React app is served from here so there's one thing to deploy.

if WEB_DIST.exists():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "not found")
        file = (WEB_DIST / path).resolve()
        if path and file.is_file() and WEB_DIST.resolve() in file.parents:
            return FileResponse(file)
        return FileResponse(WEB_DIST / "index.html")
