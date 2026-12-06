# Nudge

A cold-emailing tool for people who want to work at Indian startups.

You add your background (CV upload or paste), it ranks founders from a hand-built database of Indian startups by what you actually have in common with them, writes a short email built only from those shared facts, and lets you review, test-send to yourself and track what happened next.

No API keys, no paid services. Runs on a laptop.

Full docs: **[docs/GUIDE.md](docs/GUIDE.md)** (running it, how each part works, tech stack, API, config, deploying, troubleshooting) and **[docs/METHODOLOGY.md](docs/METHODOLOGY.md)** (approach, data, founder emails, costs, trade-offs).

```
Your background  ->  People to contact  ->  Founder profile  ->  Review & send  ->  Outreach tracker
 (CV -> facts)       (ranked + reasons)     (bio, company)       (edit, test send)   (status, follow-ups)
```

## Setup

Needs Python 3.9+ and Node 18+.

```bash
# backend
cd server
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# frontend
cd ../web
npm install
npm run build                   # FastAPI serves web/dist
```

Run it from the repo root:

```bash
server/.venv/Scripts/python -m uvicorn app.main:app --app-dir server --port 8000
```

Open http://localhost:8000. The startup database is loaded into `server/nudge.db` on first boot.

For frontend work, run `npm run dev` in `web/` (port 5173, proxies `/api` to 8000).

A sample CV to try it with is in `server/data/sample_cv.txt`.

### Optional: test sends over SMTP

Copy `.env.example` to `.env` and set `SMTP_USER` / `SMTP_PASSWORD` (for Gmail, use an [App Password](https://myaccount.google.com/apppasswords)).

`SAFE_MODE=1` is the default. While it's on, every email goes to `TEST_INBOX` (or the email on your profile) with a `[TEST for <founder>]` subject, never to the founder. Without SMTP, the app gives you a Gmail compose link addressed to yourself and a button to mark it sent.

### Optional: local model

If [Ollama](https://ollama.com) is running with `qwen2.5:3b-instruct` (or whatever `OLLAMA_MODEL` says), it's used to clean up CV parsing and to rewrite drafts. Rewrites that mention a name not found in your profile or the founder's record are thrown away. Without Ollama everything still works on the rule-based path.

## Founder emails

```bash
cd server
.venv/Scripts/python scripts/find_emails.py --limit 10              # patterns + MX + public pages
.venv/Scripts/python scripts/find_emails.py --only zerodha --smtp   # + RCPT TO check (needs port 25)
.venv/Scripts/python scripts/find_emails.py --smtp --save           # write results to the local db
```

Output goes to `server/data/email_results.csv` (gitignored). See [docs/METHODOLOGY.md](docs/METHODOLOGY.md#email-finding-method) for how it works and what it costs.

## Tests

```bash
cd server
pip install -r requirements-dev.txt
python -m pytest
```

## Layout

```
server/
  app/
    main.py         API routes, serves the built frontend
    cv_parser.py    CV -> schools, companies, skills, interests
    matcher.py      scoring and the reasons behind each score
    drafter.py      email drafts + grounding check
    mailer.py       SMTP with safe mode
    llm.py          optional Ollama client
    vocab.py        school aliases, companies, skills, sectors
    seed.py         loads data/startups.json into sqlite
  data/
    startups.json   46 startups, 95 founders, with sources
  scripts/
    find_emails.py  email finding and verification
  tests/
web/
  src/pages/        Profile, People, Person, Compose, Tracker, Startups
docs/
  METHODOLOGY.md
```
