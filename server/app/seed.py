import json

from .config import DATA_DIR
from .db import dumps, get_conn


def seed_startups(force=False):
    """Load data/startups.json into sqlite. Skips if already loaded unless force=True."""
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM startups").fetchone()[0]
        if count and not force:
            return count

        if force:
            # outreach/events point at people, so keep them and only refresh the pool
            # when there is nothing to lose
            has_outreach = conn.execute("SELECT COUNT(*) FROM outreach").fetchone()[0]
            if has_outreach:
                raise RuntimeError("outreach exists, refusing to wipe the startup pool")
            conn.execute("DELETE FROM people")
            conn.execute("DELETE FROM startups")

        startups = json.loads((DATA_DIR / "startups.json").read_text(encoding="utf-8"))
        for s in startups:
            cur = conn.execute(
                """INSERT INTO startups (slug, name, domain, website, city, sector, tags, areas,
                                         stage, founded, about, why, sources)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (s["slug"], s["name"], s.get("domain"), s.get("website"), s.get("city"),
                 s.get("sector"), dumps(s.get("tags")), dumps(s.get("areas")), s.get("stage"),
                 s.get("founded"), s.get("about"), s.get("why"), dumps(s.get("sources"))),
            )
            startup_id = cur.lastrowid
            for f in s.get("founders", []):
                conn.execute(
                    """INSERT INTO people (startup_id, name, role, location, schools,
                                           past_companies, bio, email, email_status)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (startup_id, f["name"], f.get("role"), f.get("location"),
                     dumps(f.get("schools")), dumps(f.get("past_companies")), f.get("bio"),
                     f.get("email"), f.get("email_status", "unknown")),
                )
        return len(startups)


if __name__ == "__main__":
    from .db import init_db

    init_db()
    print("startups loaded:", seed_startups(force=True))
