# Nudge: full guide

This is the long version of the README: how to run the project, how every part works, and why the stack looks the way it does. For the product reasoning (data sourcing, cost, trade-offs) see [METHODOLOGY.md](METHODOLOGY.md).

- [1. What it does](#1-what-it-does)
- [2. Running it](#2-running-it)
- [3. Using it, screen by screen](#3-using-it-screen-by-screen)
- [4. How it works inside](#4-how-it-works-inside)
- [5. Tech stack](#5-tech-stack)
- [6. API reference](#6-api-reference)
- [7. Data model](#7-data-model)
- [8. Configuration](#8-configuration)
- [9. Founder email script](#9-founder-email-script)
- [10. Deploying](#10-deploying)
- [11. Troubleshooting](#11-troubleshooting)

---

## 1. What it does

Nudge helps someone who wants to work at an Indian startup write good cold emails to founders.

1. **You add your background.** Upload a CV or paste it. The app pulls out your schools, companies, skills and interests. You check and edit them, then answer a few questions (what you're looking for, sectors, cities, company stage).
2. **It finds the right people.** Every founder in the database gets a score out of 100 based on what you have in common, and each point comes with a plain sentence ("You both studied at IIT Kharagpur").
3. **You look at a founder's profile.** Their background, their company, their co-founders, and why they're on your list.
4. **It drafts an email.** Short, built only from the facts you share. You edit it and send a test to yourself.
5. **You track what happened.** Draft, sent, replied, meeting, not interested, no reply. Notes, a timeline, and a reminder to follow up after 5 days.

It runs on your laptop with no API keys and no paid services.

---

## 2. Running it

### What you need

| Tool | Version | Check with |
|---|---|---|
| Python | 3.9 or newer | `python --version` |
| Node.js | 18 or newer | `node --version` |
| Git | any | `git --version` |

### Step 1: get the code

```bash
git clone <your-repo-url> cold-emailing_tool
cd cold-emailing_tool
```

### Step 2: set up the backend

```bash
cd server
python -m venv .venv
```

Activate the virtual environment:

| OS | Command |
|---|---|
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Windows (cmd) | `.venv\Scripts\activate.bat` |
| macOS / Linux | `source .venv/bin/activate` |

Then install packages:

```bash
pip install -r requirements.txt
cd ..
```

### Step 3: build the frontend

```bash
cd web
npm install
npm run build
cd ..
```

This creates `web/dist/`, which the backend serves.

### Step 4: start the app

From the repo root, with the virtual environment active:

```bash
python -m uvicorn app.main:app --app-dir server --port 8000
```

Open **http://localhost:8000**.

On first start the app creates `server/nudge.db` and loads the 46 startups and 95 founders from `server/data/startups.json`. You'll land on the "Your background" screen.

### Try it quickly

Use the sample CV in `server/data/sample_cv.txt`: drag it onto the upload box, fill in a headline, click **Save and find people**.

### Development mode (hot reload)

Run the backend and frontend separately so changes show up instantly.

Terminal 1, backend with auto-reload:

```bash
python -m uvicorn app.main:app --app-dir server --port 8000 --reload
```

Terminal 2, frontend dev server:

```bash
cd web
npm run dev
```

Open **http://localhost:5173**. Vite forwards every `/api/...` request to port 8000 (see `web/vite.config.js`).

### Running the tests

```bash
cd server
pip install -r requirements-dev.txt
python -m pytest
```

The tests use a temporary database, so they never touch your `nudge.db`. They cover CV parsing, ranking, drafting, the send fallback, status tracking, the grounding check and school name aliases.

### Resetting the data

Stop the server and delete `server/nudge.db`. It's rebuilt from `startups.json` on the next start. Your profile and outreach history go with it.

---

## 3. Using it, screen by screen

### Your background (`/profile`)

- **Upload box:** drop a PDF, DOCX or TXT CV (max 5 MB), or click "Paste text instead".
- **What we found in your CV:** education, companies and skills as editable tags. Press Enter or comma to add one, click × to remove.
- **A few questions:** what you're looking for, sectors (with suggestion chips), cities, company stage, and a free-text box used only for matching.
- **Save and find people** stores everything and takes you to the ranked list.

The hint under the upload box says what parsed the CV: `rules`, or `rules + <model>` if a local model is running.

### People to contact (`/people`)

- One row per founder: score, name, role, company, city, sector, and the top three reasons.
- Score colours: dark green 60+, light green 35–59, grey below 35.
- Filters: search (name, company, tags), sector, city, and **Hide weak matches** (hides anyone under 20).
- **Draft email** creates a draft and opens it. If you've already written to someone, the button becomes **Open email** and a status pill shows next to their name.

### Founder profile (`/people/:id`)

- **Why they're on your list:** every reason with its points.
- **Background:** bio, education, past companies, and email status (`unknown`, `valid`, `catch_all`, `unverified`).
- **Company card:** description, sector, stage, founding year, HQ, tags, why it's in the database, and co-founders.
- **Find on LinkedIn** opens a LinkedIn people search for the name and company (no profile URLs are stored).

### Review and send (`/outreach/:id`)

- Edit the subject and body. The word counter turns orange past 150 words.
- **Redraft** rebuilds the email from your current profile (only while it's a draft).
- **Save** keeps your edits.
- **Send test to me** (safe mode) sends it to your own inbox with `[TEST for <founder>]` in the subject.
  - If SMTP isn't set up you get **Open in Gmail (to yourself)** and **I sent it, mark as sent**.
- **What this email is built on** lists the facts the draft used.
- After sending, **What happened next?** lets you set Replied, Meeting booked, Not interested or No reply.
- **Notes** and a **Timeline** of every change.

### Outreach (`/outreach`)

- Totals: drafted, sent, replies (with reply rate), meetings, follow-ups due.
- Tabs by status, plus **Follow up** for anything sent more than 5 days ago with no update.

### Startup database (`/startups`)

The full pool, filterable by sector, with each startup's description, the reason it's included, and its website.

### Sidebar status

At the bottom left:

- **Safe mode:** whether emails are redirected to you.
- **SMTP:** whether real sending is set up.
- **Local model:** whether Ollama is running.

---

## 4. How it works inside

```
 Browser (React)
    |
    |  fetch /api/...
    v
 FastAPI  (server/app/main.py)
    |-- cv_parser.py   CV file -> text -> facts
    |-- matcher.py     profile + founders -> scores + reasons
    |-- drafter.py     reasons -> email (+ optional LLM rewrite, grounding check)
    |-- mailer.py      SMTP send, safe mode, Gmail link fallback
    |-- llm.py         optional Ollama client
    |-- seed.py        startups.json -> SQLite on first boot
    v
 SQLite (server/nudge.db)

 scripts/find_emails.py   runs on its own: patterns -> MX -> public pages -> SMTP check
```

### 4.1 CV parsing (`cv_parser.py`)

1. **Text extraction:** `pypdf` for PDFs, `python-docx` for DOCX, plain decode for TXT.
2. **Sections:** lines like "Education", "Experience", "Skills", "Interests" split the text, so companies are searched only in the experience part.
3. **Matching against vocab lists** (`vocab.py`):
   - Schools have aliases: "IIT KGP", "iitkgp" and "Indian Institute of Technology, Kharagpur" all become `IIT Kharagpur`. Word boundaries stop "IIIT Delhi" from matching "IIT Delhi".
   - Companies come from a list plus aliases ("BCG" → Boston Consulting Group).
   - Skills: short ones like `C` and `Go` only match with exact casing to avoid noise. Results keep the order they appear in the CV.
   - Interests map words to sectors ("payments", "UPI" → fintech).
4. **Name and email:** the email comes from a regex; the name is the first short, capitalised line without digits.
5. **Optional model pass:** if Ollama is running, a local model corrects the rough facts and returns JSON. If not, the rule-based result is used as is.

The parser doesn't have to be perfect, because the user sees and edits every fact before it's used.

### 4.2 Ranking (`matcher.py`)

Each founder's score is a sum of named signals, capped at 100:

| Signal | Points |
|---|---|
| Same school | 35 |
| Same past company | 30 |
| Startup's sector is one you picked | 15 |
| Your skills match their engineering areas | 4 each, max 12 |
| Startup is in a city you'd work in (Delhi, Gurugram and Noida count as one region) | 8 |
| Startup stage you asked for | 5 |
| Founder is a CTO and you have engineering skills | 5 |
| Text similarity between your write-up and their description | up to 10 |

- **Skills → areas:** `SKILL_AREAS` in `vocab.py` maps skills to areas (Kafka → backend and infra, Kotlin → mobile). Each startup lists its areas.
- **Text similarity:** a small TF-IDF built in plain Python over the startup descriptions, compared by cosine similarity with your headline, pitch, skills and interests.
- Every signal adds a `reason` with `kind`, `value`, `weight` and `text`. The UI shows the text; the drafter uses kind and value.

All weights live in the `WEIGHTS` dict at the top of `matcher.py`.

### 4.3 Drafting (`drafter.py`)

The template draft is built from the reasons:

1. **Subject** from the strongest overlap: "IIT Kharagpur alum, interested in Udaan", "Ex-Flipkart, interested in Groww", or "Interested in X".
2. **Opener:** shared school, then shared company, then sector. If you share both a school and a company, both are mentioned.
3. **Product line** from the startup's own description ("I've been following Udaan for a while (B2B e-commerce for…)").
4. **About you** from your first name, headline, top three skills and other companies.
5. **The ask:** what you're looking for, plus the first matching engineering area.
6. **Close:** a 15-minute chat or a pointer to the right person. Two phrasings, picked by a hash of the founder ID so drafts don't all read the same.

**Optional rewrite and grounding check.** If Ollama is up, the model rewrites the draft under strict rules (under 120 words, no new facts). Then `grounded()` takes every capitalised word that isn't at the start of a sentence and checks it against all words in your profile and the founder's record. If anything unknown shows up (say "Google" when neither of you worked there), the rewrite is thrown away and the template stays. Rewrites over 160 words are dropped too.

### 4.4 Sending (`mailer.py`)

- `resolve_recipient()` decides where the email goes. In **safe mode** (the default) it's always `TEST_INBOX`, then your profile email, then the SMTP user. Never the founder.
- `send()` uses Python's `smtplib` with STARTTLS. The reply-to is your profile email.
- If anything fails, the API returns the error and a Gmail compose link so you can still send it by hand.

### 4.5 Tracking (`main.py`)

- An `outreach` row per founder holds the subject, body, facts used, status, recipient and timestamps.
- Every status change, note and redraft adds a row to `events`, which becomes the timeline.
- `follow_up_due` is worked out on the fly: status is `sent` and `sent_at` is more than 5 days ago.

### 4.6 Seeding (`seed.py`)

On startup, if the `startups` table is empty, `startups.json` is loaded into `startups` and `people`. To reload after editing the JSON (only when there's no outreach yet):

```bash
cd server
python -m app.seed
```

---

## 5. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend | **FastAPI** (Python 3.9+) | Quick to write, typed request bodies with Pydantic, free docs at `/api/docs`. Python also suits the parsing and matching work. |
| Server | **Uvicorn** | Standard ASGI server for FastAPI. |
| Database | **SQLite** (Python's built-in `sqlite3`) | One file, nothing to install or host. Plenty for one user and a few hundred founders. |
| CV reading | **pypdf**, **python-docx** | Free, pure Python, no system dependencies. |
| DNS | **dnspython** | MX lookups for the email script. |
| Email | **smtplib** (built in) | Works with Gmail App Passwords or any SMTP server. |
| Optional AI | **Ollama** + **Qwen2.5 3B Instruct** | Open-source model running locally, no keys, no per-call cost. Called with plain `urllib`, so there's no extra package. |
| Frontend | **React 18** + **React Router 6** | Several screens that share state from the API; routing gives every founder and email its own URL. |
| Build tool | **Vite 5** | Fast dev server with an API proxy; small production build (about 62 KB gzipped JS). |
| Styling | **Plain CSS** with CSS variables | No UI kit to download or fight; one file, `web/src/styles.css`. |
| Font | **Inter** (Google Fonts) | Clean and readable. |
| Tests | **pytest** + FastAPI's **TestClient** (httpx) | Runs the real API against a throwaway database. |

What was left out on purpose: no ORM (the SQL is short and easy to read), no state library (each page loads what it needs), no CSS framework, no paid APIs.

### Folder structure

```
cold-emailing_tool/
├── .env.example            config template (copy to .env)
├── README.md               short version
├── docs/
│   ├── GUIDE.md            this file
│   └── METHODOLOGY.md      approach, data, emails, costs, trade-offs
├── server/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── main.py         API routes + serves web/dist
│   │   ├── config.py       reads .env
│   │   ├── db.py           schema, connection helpers
│   │   ├── seed.py         loads startups.json
│   │   ├── vocab.py        schools, companies, skills, sectors, cities
│   │   ├── cv_parser.py
│   │   ├── matcher.py
│   │   ├── drafter.py
│   │   ├── mailer.py
│   │   └── llm.py
│   ├── data/
│   │   ├── startups.json   46 startups, 95 founders
│   │   └── sample_cv.txt
│   ├── scripts/
│   │   └── find_emails.py
│   └── tests/
│       └── test_flow.py
└── web/
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── main.jsx        entry point
        ├── App.jsx         layout, sidebar, routes
        ├── api.js          all API calls
        ├── styles.css
        ├── components/bits.jsx   TagInput, Score, StatusPill, Avatar, Empty, timeAgo
        └── pages/          Profile, People, Person, Compose, Tracker, Startups
```

---

## 6. API reference

Interactive docs: **http://localhost:8000/api/docs**

| Method | Path | What it does |
|---|---|---|
| GET | `/api/health` | Whether the local model, SMTP and safe mode are on |
| GET | `/api/profile` | Your saved profile |
| PUT | `/api/profile` | Save your profile |
| POST | `/api/profile/parse` | Form data with `file` (CV) or `text`; returns extracted facts without saving |
| GET | `/api/people` | Ranked founders. Query: `q`, `sector`, `city`, `min_score`, `limit` |
| GET | `/api/people/{id}` | One founder with reasons, teammates and outreach |
| GET | `/api/startups` | All startups with founder counts |
| POST | `/api/outreach` | `{ "person_id": 1 }` creates a draft (or returns the existing one) |
| GET | `/api/outreach` | All outreach plus counts by status. Query: `status` |
| GET | `/api/outreach/{id}` | One email with founder, events and follow-up flag |
| PATCH | `/api/outreach/{id}` | Update `subject`, `body`, `status` or `notes` |
| POST | `/api/outreach/{id}/redraft` | Rebuild the draft (drafts only) |
| POST | `/api/outreach/{id}/send` | Send (to you in safe mode). On failure returns `detail.message` and `detail.compose_url` |

Statuses: `draft`, `sent`, `replied`, `meeting`, `not_interested`, `no_reply`.

---

## 7. Data model

```
profile (one row, id = 1)
  name, email, headline, location, looking_for, pitch,
  education[], companies[], skills[], interests[], cities[], stages[], cv_text

startups
  slug, name, domain, website, city, sector, tags[], areas[],
  stage, founded, about, why, sources[]

people                         (founders)
  startup_id -> startups
  name, role, location, schools[], past_companies[], bio,
  email, email_status

outreach                       (one email per founder)
  person_id -> people
  subject, body, facts_used[], status, sent_to, sent_at, notes,
  created_at, updated_at

events                         (timeline)
  outreach_id -> outreach
  kind (drafted | status | sent | note), note, at
```

Fields marked `[]` are JSON arrays stored as text and decoded in `db.row_to_dict()`.

### Adding a startup

Add an object to `server/data/startups.json`:

```json
{
  "slug": "example", "name": "Example", "domain": "example.com", "website": "https://example.com",
  "city": "Bengaluru", "sector": "fintech", "stage": "Growth", "founded": 2020,
  "tags": ["payments"], "areas": ["backend", "mobile"],
  "about": "One line on what they do.",
  "why": "Why you'd want to work there.",
  "sources": ["https://example.com/about"],
  "founders": [
    {"name": "Full Name", "role": "Co-founder & CEO", "location": "Bengaluru",
     "schools": ["IIT Delhi"], "past_companies": ["Flipkart"], "bio": "One line."}
  ]
}
```

Use names from `vocab.py` for schools so aliases match, and only fill in facts you can source. Then delete `nudge.db` or run `python -m app.seed`.

---

## 8. Configuration

Copy `.env.example` to `.env` in the repo root. Every setting is optional.

| Variable | Default | Meaning |
|---|---|---|
| `DB_PATH` | `nudge.db` | SQLite file, relative to `server/` |
| `SMTP_HOST` | `smtp.gmail.com` | SMTP server |
| `SMTP_PORT` | `587` | SMTP port (STARTTLS) |
| `SMTP_USER` | empty | Your email address |
| `SMTP_PASSWORD` | empty | For Gmail, an App Password, not your normal password |
| `SAFE_MODE` | `1` | Anything but `0` keeps emails going to you only |
| `TEST_INBOX` | empty | Where test sends go; falls back to your profile email |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server |
| `OLLAMA_MODEL` | `qwen2.5:3b-instruct` | Model to use |

`.env` is gitignored. Never commit it.

### Setting up Gmail test sends

1. Turn on 2-step verification for your Google account.
2. Create an App Password at https://myaccount.google.com/apppasswords.
3. Put your address in `SMTP_USER` and the 16-character password in `SMTP_PASSWORD`.
4. Restart the server. The sidebar should say "SMTP connected".

### Turning on the local model

1. Install Ollama from https://ollama.com.
2. Download the model:
   ```bash
   ollama pull qwen2.5:3b-instruct
   ```
3. Keep Ollama running and restart Nudge. The sidebar should show the model name. The app checks again every 60 seconds.

---

## 9. Founder email script

`server/scripts/find_emails.py` finds and checks founder emails. It never sends an email.

```bash
cd server
python scripts/find_emails.py --limit 10                  # first 10 startups: patterns, MX, public pages
python scripts/find_emails.py --only razorpay,zerodha     # pick startups by slug
python scripts/find_emails.py --only zerodha --smtp       # also ask the mail server
python scripts/find_emails.py --smtp --no-web --save      # skip page scan, save to local db
```

| Flag | Effect |
|---|---|
| `--limit N` | Check the first N startups (default 10) |
| `--only a,b` | Check these slugs only |
| `--smtp` | Run the RCPT TO check (needs outbound port 25) |
| `--no-web` | Skip scanning the company's pages |
| `--save` | Write the best guess and its status into `nudge.db` so the app shows it |

Output: `server/data/email_results.csv` (gitignored) with the best guess, confidence (`high`, `medium`, `low`, `none`), whether the domain is catch-all, and the status of the top 5 candidates.

How it decides is explained in [METHODOLOGY.md, Email-finding method](METHODOLOGY.md#email-finding-method).

---

## 10. Deploying

The backend serves the built frontend, so it's a single service.

**Render (free tier)**

1. Push the repo to GitHub.
2. Create a new **Web Service** from the repo.
3. Build command:
   ```bash
   pip install -r server/requirements.txt && cd web && npm install && npm run build
   ```
4. Start command:
   ```bash
   python -m uvicorn app.main:app --app-dir server --host 0.0.0.0 --port $PORT
   ```
5. Add any environment variables from section 8 in the dashboard (keep `SAFE_MODE=1`).

The free tier's disk is wiped on redeploy, so the SQLite file resets. That's fine for a demo; for real use, attach a persistent disk or move to Postgres.

**Any VPS:** run the same start command behind nginx or Caddy, using systemd to keep it alive.

---

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: fastapi` | The virtual environment isn't active. Activate it (section 2) and run `pip install -r server/requirements.txt`. |
| Blank page at `localhost:8000` | The frontend isn't built. Run `npm run build` in `web/`. |
| Sidebar says "API not reachable" | The backend isn't running, or you're on port 5173 without the backend on 8000. |
| "Couldn't find much text in that CV" | The PDF is probably scanned images. Use "Paste text instead". |
| Everyone scores 0 | Save your profile first. |
| Facts look wrong after upload | Edit the tags before saving. The parser is rule-based and that step is there for this. |
| "SMTP isn't configured" | Expected without `.env`. Use the Gmail link, or set up SMTP (section 8). |
| `SMTPAuthenticationError` | Use a Gmail App Password, not your normal password. |
| Changes to `startups.json` don't show | Delete `server/nudge.db` and restart, or run `python -m app.seed`. |
| `--smtp` results all say `unknown (timeout)` | Port 25 is blocked on your network. Run the script from a VPS that allows it. |
| `npm install` fails | Check `node --version` is 18 or newer. |
