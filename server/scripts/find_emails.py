"""Find and check founder emails without paid APIs.

Steps for each founder:
  1. guess candidates from common patterns (first@, first.last@, flast@ ...)
  2. check the domain has MX records (no MX = nobody gets mail there)
  3. look for real addresses on the company's own public pages (respecting
     robots.txt) and use them to learn the company's pattern
  4. optionally (--smtp) ask the mail server whether each candidate exists
     using RCPT TO, after first checking if the domain accepts everything
     (catch-all). Nothing is ever sent: we QUIT before DATA.

Usage:
  python scripts/find_emails.py --limit 10
  python scripts/find_emails.py --only razorpay,zerodha --smtp --save

--save writes the best guess and its status into your local sqlite db so the
app can show it. Results stay on your machine (the csv and db are gitignored).

Step 4 needs outbound port 25, which most home ISPs and cloud providers block.
Run it from a small VPS that allows it, and keep the volume low.
"""
import argparse
import csv
import json
import random
import re
import smtplib
import socket
import string
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import urllib.robotparser
from pathlib import Path

import dns.exception
import dns.resolver

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "startups.json"
OUT = ROOT / "data" / "email_results.csv"

UA = "Mozilla/5.0 (compatible; nudge-email-check/0.1; research project)"
PAGES = ["", "about", "about-us", "contact", "contact-us", "team", "company"]
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
GENERIC = {"info", "hello", "contact", "support", "help", "care", "careers", "jobs", "hr", "press",
           "media", "sales", "team", "admin", "noreply", "no-reply", "privacy", "legal", "grievance",
           "nodal", "partners", "partnerships", "billing", "security", "compliance", "investors"}


def clean(part):
    part = unicodedata.normalize("NFKD", part).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", part.lower())


def candidates(full_name, domain):
    parts = [clean(p) for p in full_name.split() if clean(p)]
    if not parts:
        return []
    first, last = parts[0], parts[-1] if len(parts) > 1 else ""
    patterns = [first]
    if last:
        patterns += [
            f"{first}.{last}", f"{first}{last}", f"{first[0]}{last}", f"{first}{last[0]}",
            f"{first}_{last}", f"{first[0]}.{last}", f"{last}.{first}", f"{last}",
        ]
    seen, out = set(), []
    for p in patterns:
        if p not in seen:
            seen.add(p)
            out.append(f"{p}@{domain}")
    return out


def mx_hosts(domain):
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=6)
    except (dns.exception.DNSException, OSError):
        return []
    return [str(r.exchange).rstrip(".") for r in sorted(answers, key=lambda r: r.preference)]


def mail_provider(mx):
    joined = " ".join(mx).lower()
    if "google" in joined:
        return "Google Workspace"
    if "outlook" in joined or "microsoft" in joined:
        return "Microsoft 365"
    if "zoho" in joined:
        return "Zoho Mail"
    return mx[0] if mx else "none"


def fetch(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if "text/html" not in resp.headers.get("Content-Type", ""):
            return ""
        return resp.read(400_000).decode("utf-8", errors="ignore")


def public_emails(website, domain):
    """Emails on the company's own domain that appear on its public pages."""
    base = website.rstrip("/") + "/"
    robots = urllib.robotparser.RobotFileParser()
    robots.set_url(base + "robots.txt")
    try:
        robots.read()
    except (urllib.error.URLError, OSError, UnicodeDecodeError):
        robots = None

    found = set()
    for page in PAGES:
        url = base + page
        if robots and not robots.can_fetch(UA, url):
            continue
        try:
            html = fetch(url)
        except (urllib.error.URLError, OSError, ValueError):
            continue
        for email in EMAIL_RE.findall(html):
            email = email.lower().strip(".")
            if email.endswith("@" + domain) or email.endswith("." + domain):
                found.add(email)
        time.sleep(1)  # be polite
    return sorted(found)


def learn_pattern(emails, founders):
    """If a public page lists a person's address, work out which pattern it follows."""
    for email in emails:
        local = email.split("@")[0]
        if local in GENERIC:
            continue
        for f in founders:
            for cand in candidates(f["name"], email.split("@")[1]):
                if cand.split("@")[0] == local:
                    return cand.split("@")[0].replace(clean(f["name"].split()[0]), "{first}").replace(
                        clean(f["name"].split()[-1]), "{last}")
    return None


class SmtpProbe:
    def __init__(self, mx, helo="mail.example.org", sender="probe@example.org"):
        self.mx, self.helo, self.sender = mx, helo, sender
        self.server = None

    def __enter__(self):
        self.server = smtplib.SMTP(self.mx, 25, timeout=10)
        self.server.ehlo(self.helo)
        if self.server.has_extn("starttls"):
            self.server.starttls()
            self.server.ehlo(self.helo)
        self.server.mail(self.sender)
        return self

    def check(self, address):
        code, _ = self.server.rcpt(address)
        return code

    def __exit__(self, *exc):
        try:
            self.server.quit()
        except Exception:
            pass


def smtp_check(mx, addresses):
    """Returns (catch_all, {address: status}). Status: valid / invalid / unknown."""
    if not mx:
        return False, {a: "invalid" for a in addresses}
    domain = addresses[0].split("@")[1]
    junk = "".join(random.choices(string.ascii_lowercase, k=14)) + "@" + domain
    try:
        with SmtpProbe(mx[0]) as probe:
            catch_all = probe.check(junk) in (250, 251)
            results = {}
            for a in addresses:
                code = probe.check(a)
                if catch_all:
                    results[a] = "catch_all"
                elif code in (250, 251):
                    results[a] = "valid"
                elif 500 <= code < 600:
                    results[a] = "invalid"
                else:
                    results[a] = "unknown"
                time.sleep(0.5)
            return catch_all, results
    except (smtplib.SMTPException, OSError, socket.timeout) as exc:
        return None, {a: "unknown ({})".format(type(exc).__name__) for a in addresses}


def save_to_db(rows):
    sys.path.insert(0, str(ROOT))
    from app.db import get_conn, init_db

    status_for = {"high": "valid", "medium": "catch_all", "low": "unverified", "none": "no_mx"}
    init_db()
    with get_conn() as conn:
        for r in rows:
            conn.execute(
                """UPDATE people SET email = ?, email_status = ?
                   WHERE name = ? AND startup_id = (SELECT id FROM startups WHERE domain = ?)""",
                (r["best_guess"], status_for[r["confidence"]], r["founder"], r["domain"]),
            )
    print("saved", len(rows), "results to the local db")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=10, help="number of startups to check")
    ap.add_argument("--only", default="", help="comma-separated startup slugs")
    ap.add_argument("--smtp", action="store_true", help="also run RCPT TO checks (needs port 25)")
    ap.add_argument("--no-web", action="store_true", help="skip scanning company pages")
    ap.add_argument("--save", action="store_true", help="store results in the local app database")
    args = ap.parse_args()

    startups = json.loads(DATA.read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        startups = [s for s in startups if s["slug"] in wanted]
    else:
        startups = startups[: args.limit]

    rows, summary = [], {"startups": 0, "founders": 0, "with_mx": 0, "public_emails": 0,
                         "pattern_learned": 0, "smtp_valid": 0, "catch_all": 0, "smtp_unknown": 0}
    for s in startups:
        domain = s["domain"]
        summary["startups"] += 1
        mx = mx_hosts(domain)
        summary["with_mx"] += bool(mx)
        provider = mail_provider(mx)
        emails = [] if args.no_web else public_emails(s["website"], domain)
        summary["public_emails"] += len(emails)
        pattern = learn_pattern(emails, s["founders"])
        summary["pattern_learned"] += bool(pattern)
        print(f"{s['name']:<22} MX: {provider:<18} public: {', '.join(emails[:3]) or '-'}"
              + (f"  pattern: {pattern}" if pattern else ""), flush=True)

        for f in s["founders"]:
            summary["founders"] += 1
            cands = candidates(f["name"], domain)
            if pattern:
                first, last = clean(f["name"].split()[0]), clean(f["name"].split()[-1])
                best = pattern.replace("{first}", first).replace("{last}", last) + "@" + domain
                cands = [best] + [c for c in cands if c != best]
            status = {c: "not checked" for c in cands}
            catch_all = None
            if args.smtp and mx:
                catch_all, status = smtp_check(mx, cands[:5])
                summary["catch_all"] += bool(catch_all)
                if any(v == "valid" for v in status.values()):
                    summary["smtp_valid"] += 1
                if any(v.startswith("unknown") for v in status.values()):
                    summary["smtp_unknown"] += 1
            best = next((c for c, v in status.items() if v == "valid"), cands[0] if cands else "")
            confidence = ("high" if status.get(best) == "valid" else
                          "medium" if pattern or catch_all else
                          "low" if mx else "none")
            rows.append({
                "startup": s["name"], "domain": domain, "founder": f["name"], "mail_provider": provider,
                "best_guess": best, "confidence": confidence,
                "catch_all": "" if catch_all is None else str(catch_all).lower(),
                "candidates": " | ".join(f"{c}:{status.get(c, 'not checked')}" for c in cands[:5]),
            })

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print("\nsummary:", json.dumps(summary))
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())
