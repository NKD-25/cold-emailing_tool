# Nudge: methodology

## Approach

**The problem as I understood it.** A cold email gets read when the founder can tell in the first line why *this* person is writing to *them*. Mapped does that for investment banking: it knows the user's background, knows the bankers, and leads with what they share. The brief asks for the same loop for Indian startups, with my own database:

1. turn a CV into a small set of facts,
2. find people worth writing to and rank them by real overlap,
3. show who they are,
4. draft an email from the overlap, let the user edit and send it,
5. keep track of what happened.

> _[Add 3–4 lines here from your own Mapped walkthrough: the onboarding questions it asks, how it shows "why this person", what the compose screen looks like, and one thing you'd do differently.]_

**What I built.** A small web app (FastAPI + SQLite + React) that runs the whole loop end to end on a real sample: 46 startups, 95 founders. Every screen in the brief exists: background, ranked people with reasons, founder profile, compose/review/test-send, and an outreach tracker with statuses, notes, a timeline and follow-up reminders.

**How I got from a minimal brief to a product.** I wrote down the one rule the product can't break: *an email must never say something untrue*. Most decisions came from that:

- The CV parser extracts facts, but the user confirms them on an editable screen before they're used.
- The match score is a sum of named signals (same school, same company, sector, skills, city, stage), so every point comes with a sentence. Those sentences are the only material the email is allowed to use.
- A local LLM is optional and can only rewrite. If its output mentions a capitalised name that isn't in the user's profile or the founder's record, it's discarded and the template draft stays.
- Sending is safe by default: in safe mode every email goes to the user's own inbox.

Then I built the thinnest version of each screen that works, tested the flow in a browser with a sample CV, and fixed what felt wrong (e.g. the first draft only used the strongest overlap, so a founder who shared both college and employer got a weaker email than they should have).

## Data sourcing

**What's in it.** `server/data/startups.json`: 46 Indian startups and 95 founders. Per startup: domain, city, sector, stage, founding year, a one-line description, tags, engineering areas, a short "why I'd want to work here" note and source links. Per founder: role, schools, past companies, location and a one-line bio.

**How I sourced it.** By hand, from public pages only: company About pages, YC company pages where relevant, and widely reported founder interviews and press. No scraping of LinkedIn or any site that forbids it. I'd rather have a small set that's right than a large one that's half guessed, so **where I wasn't sure of a founder's college or previous employer, I left it empty** rather than fill it in. That makes the matcher a little weaker on those founders and never makes an email wrong.

**How I chose them.** The pool is "startups I would want to work at", so I picked on:

- product- and engineering-led, with hard technical problems (payments at UPI scale, logistics, dev tools, AI for Indian languages, EVs, launch vehicles),
- real traction: profitable, or past Series A, or public,
- Indian HQ and hiring in Indian cities,
- a spread of sectors (fintech, dev tools, SaaS, AI, commerce, consumer, edtech, health, mobility, climate, space, media) and cities (Bengaluru, Mumbai, Delhi NCR, Hyderabad, Chennai), so the ranking has something to rank.

The `why` field on each startup records the reason it's in the list.

**How I'd grow it.** Seed lists from public, ToS-friendly sources: YC's public company directory filtered to India, startup India / DPIIT recognised lists, funding announcements in press, and job boards' public company pages. Enrich founders from company About pages and their own public posts. Keep a `sources` and `checked_at` field per record and re-check on a schedule, because founder roles change.

## Email-finding method

The script is `server/scripts/find_emails.py`. It never sends an email.

1. **Candidates from patterns.** For each founder: `first@`, `first.last@`, `firstlast@`, `flast@`, `firstl@`, `first_last@`, `f.last@`, `last.first@`, `last@`. Names are ASCII-normalised.
2. **MX lookup.** If the domain has no MX records nothing on it can receive mail. This also tells us the provider (Google Workspace, Microsoft 365, Zoho), which matters for step 4.
3. **The company's own public pages.** Fetch `/`, `/about`, `/contact`, `/team` etc. after checking `robots.txt`, with a delay between requests. Any personal address found on the company domain teaches the company's pattern, which then ranks first.
4. **SMTP check (`--smtp`).** Connect to the MX on port 25, `EHLO`, `MAIL FROM`, then:
   - `RCPT TO` a random address first. If the server accepts it, the domain is **catch-all** and individual checks mean nothing.
   - Otherwise `RCPT TO` each candidate: `250` = exists, `5xx` = doesn't.
   - `QUIT` before `DATA`, so nothing is delivered.
5. **Confidence.** `high` = SMTP-verified; `medium` = catch-all domain or learned pattern; `low` = MX only; `none` = no MX.

**Result on a real sample** (12 startups, 25 founders, run from my machine):

| | |
|---|---|
| Domains with MX | 12 / 12, all on Google Workspace |
| Personal addresses on public pages | 0 (only support@, press@, careers@ etc.) |
| Founders verified by SMTP | 14 / 25 (56%) |
| Founders on catch-all domains | 11 / 25 (44%), can't verify this way |
| Pattern that verified | `firstname@` in 13 of 14, `first.last@` in 1 |

So for Indian startups the first guess (`firstname@domain`) is right most of the time, and the hard part is catch-all domains. I don't publish the verified addresses; they stay in a gitignored CSV and the local database.

**For catch-all domains** I'd add, in order of cost: the founder's own public sources (personal site, GitHub commit emails on their public repos via the GitHub API, talks/podcast show notes), then a paid finder only for what's left.

**Keeping it working after the first check.** Re-verify before each send if the last check is older than ~30 days, and treat a hard bounce as a signal to mark the address invalid and try the next candidate.

**Cost per 1,000 founders** (rough, prices change, check before relying on them):

| Step | How | Cost / 1,000 founders |
|---|---|---|
| Patterns + MX + public pages | this script | ~$0 |
| SMTP verification (~5 probes each) | small VPS that allows port 25 (~$5/month; many clouds block 25, home ISPs often too) | ~$1–5 |
| Catch-all leftovers (~40%, ~400 founders) | paid finder/verifier credits (Hunter, Snov, Apollo free tier etc.) | ~$10–25 |
| **Total** | | **~$15–30** |

For comparison, running all 1,000 through a paid finder is roughly $50–100. The DIY path is cheaper but needs care: low volume per domain, a clean sending IP for the probes, and no probing of the same domain over and over, or the IP gets blocklisted.

## Matching and personalisation

**Ranking.** Each founder gets points for named signals, capped at 100:

| Signal | Points | Example reason shown to the user |
|---|---|---|
| Same school (alias-aware: "IIT KGP" = "IIT Kharagpur") | 35 | You both studied at IIT Kharagpur |
| Same past company | 30 | You both worked at Flipkart |
| Startup's sector is one you picked | 15 | Groww builds in fintech, which you said you're interested in |
| Your skills map to their engineering areas | 4 each, max 12 | Your skills line up with their backend and mobile work |
| Startup is in a city you'd work in | 8 | Based in Bengaluru, where you want to work |
| Stage you asked for | 5 | |
| Founder is CTO and you're an engineer | 5 | Runs engineering, so your technical background is directly relevant |
| Text overlap (small TF-IDF) between your write-up and what they build | up to 10 | |

School and company are weighted highest because they're the warmest reason to reply to a stranger. Sector and skills say whether you'd be useful. The weights are hand-set and sit in one dict in `matcher.py`; with real reply data I'd fit them (see "Beyond the product").

**Keeping each email true.** The draft is assembled from the reasons above plus the founder's record:

- opener from the strongest shared thing (school, then company, then sector), and a second line if there's another,
- one line on what the startup does, taken from our own description,
- one line about the user from their headline, skills and other companies,
- a specific, small ask (a 15-minute chat or a pointer to the right person),
- under ~120 words; the editor warns past 150.

The compose screen shows "What this email is built on", the list of facts used, so the user can check them at a glance. If a local model rewrites the draft, the grounding check compares every capitalised word in the new text against the words in the user's profile and the founder's record, and drops the rewrite if anything new shows up (e.g. a company the founder never worked at).

## Tools and AI used

- **Claude Code (Claude Opus)** as a pair programmer: scaffolding, writing most of the first-pass code, and clicking through the app in a browser to find layout bugs. I reviewed and steered the design choices (grounding rule, safe mode, scoring signals, what to leave out of the dataset).
- **Ollama + Qwen2.5 3B Instruct** (optional, open source, local) for CV clean-up and draft rewriting. The app runs fully without it.
- **Free libraries:** FastAPI, Uvicorn, pypdf, python-docx, dnspython, React, Vite, React Router.
- **No paid APIs, no API keys** anywhere in the repo.

## Tech stack and architecture

```
React (Vite)  --/api-->  FastAPI  -->  SQLite
                           |-- cv_parser  (rules, + Ollama if running)
                           |-- matcher    (explainable scoring, tiny TF-IDF)
                           |-- drafter    (templates, + Ollama rewrite with grounding check)
                           |-- mailer     (SMTP, safe mode, Gmail compose fallback)
scripts/find_emails.py  (offline: patterns, MX, public pages, SMTP RCPT)
```

- **FastAPI + SQLite**: one process, one file, nothing to provision. Tables: `profile`, `startups`, `people`, `outreach`, `events` (timeline).
- **React + plain CSS**: small bundle (~60 KB gzipped JS), no UI kit to fight.
- In production FastAPI serves the built frontend, so it deploys as one service (Render/Railway/Fly free tiers, or any $5 VPS).
- Matching runs in-process on every request. With 95 founders it's instant; at tens of thousands it would move to precomputed features and a candidate filter first.

## Costs

- **To run it now:** $0. Laptop, SQLite, no paid APIs. Optional Gmail SMTP is free for personal volumes.
- **Hosted, small:** ~$0–7/month (free tier or a small VPS). Add ~$5/month for a VPS that allows port 25 if you want SMTP verification from the server.
- **With a local model hosted:** a 3B model on CPU is slow but works on a ~$20–40/month VPS; a small GPU instance is faster but costs more. Templates alone are good enough for v1.
- **At scale (say 10,000 users, 20,000 founders):** Postgres (~$15–25/month managed), app servers (~$20–50/month), email verification ~$15–30 per 1,000 founders refreshed, and the main new cost: sending through each user's own Gmail/Outlook via OAuth so deliverability stays theirs (free per message, but needs Google/Microsoft app verification).

## Limitations and trade-offs

- **Small, hand-made database.** 46 startups / 95 founders. Chosen for accuracy over size. Some founders have empty school/company fields because I wasn't sure, which costs them a few points in ranking.
- **Rule-based CV parsing.** Works on clean, text-based PDFs and DOCX; scanned CVs and very unusual layouts need the paste box or manual edits. That's why the extracted facts are always shown and editable.
- **Template emails** are correct but can read a little similar across founders. The local-model rewrite helps when it's available; I chose "slightly plain but true" over "fluent but sometimes invented".
- **Single user, no auth.** Fine for a demo; a real product needs accounts.
- **No reply detection.** Status is updated by hand. Reading replies needs Gmail/Outlook OAuth, which I left out to avoid handling inbox access in an assignment.
- **No sending to founders.** Safe mode is on by default and the brief said not to email real founders. Verified addresses are kept local and out of the repo.
- **SMTP verification** depends on port 25 and doesn't work on catch-all domains (44% of my sample).
- **Weights are hand-tuned**, not learned.

## Beyond the product

**What I'd add first**

- **Send from the user's own inbox** (Gmail/Outlook OAuth), with reply detection that moves the tracker automatically and a polite, editable follow-up drafted on day 5.
- **Warm paths before cold ones.** If a founder shares a college with someone the user already knows (imported LinkedIn connections, alumni lists), suggest asking for an intro instead.
- **"Why now" signals.** Recent funding, a new job post, a launch, or a founder's recent post, so the email has a reason to arrive this week. Stored as dated facts with sources so they're still grounded.
- **Beyond founders.** For larger startups the right person is often the engineering manager or the hiring lead, not the CEO. Add team leads with the same fact model.
- **Learn the weights.** Log score components with outcomes (replied / meeting) and fit a simple logistic model per user segment. Keep it interpretable so the "why" text still makes sense.

**How I'd engineer it to scale**

- Postgres with a `facts` table (`subject`, `predicate`, `object`, `source`, `checked_at`) instead of JSON columns, so every claim in an email can point at its source.
- Background workers for enrichment and verification, with per-domain rate limits and a cache, so the same founder is verified once for all users.
- Precompute founder features; at request time filter candidates by hard constraints, then score.
- Per-user sending limits and warm-up to protect deliverability, and an unsubscribe/"don't contact me" list founders can add themselves to.

**How I'd shape its direction as the founder**

The risk with cold-email tools is that they make spam cheaper, founders stop reading cold email, and the tool stops working for everyone. So I'd make it *the* tool that founders are happy to receive email from: strict grounding, low volume per user, a cap on emails per founder per week across all users, and visible quality (short, specific, true). Over time that reputation becomes the moat. Founders could even opt in to say what they're hiring for and how they like to be contacted, which turns it into a two-sided product instead of a one-sided blast.
