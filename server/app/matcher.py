"""Rank founders by how much they have in common with the user.

The score is a sum of explainable signals, not a black box. Every point a
founder gets comes with a sentence saying why, and those sentences are what the
UI shows and what the email drafter is allowed to use.
"""
import math
import re
from collections import Counter

from .vocab import CITY_REGION, COMPANY_ALIASES, SCHOOLS, SKILL_AREAS

WEIGHTS = {
    "school": 35,
    "company": 30,
    "sector": 15,
    "area": 4,       # per matching engineering area, capped below
    "area_cap": 12,
    "city": 8,
    "stage": 5,
    "role": 5,
    "text_cap": 10,
}

ENGINEERING_AREAS = {"backend", "frontend", "mobile", "data", "ml", "infra", "devtools", "security", "embedded"}


def canonical_school(name):
    low = (name or "").lower().strip()
    for canon, aliases in SCHOOLS.items():
        if low == canon.lower() or low in aliases:
            return canon
        if any(re.search(r"(?<![a-z])" + re.escape(a) + r"(?![a-z])", low) for a in aliases if len(a) > 4):
            return canon
    return name.strip()


def canonical_company(name):
    low = (name or "").lower().strip()
    return COMPANY_ALIASES.get(low, name.strip())


def _norm(values, fn):
    return {fn(v).lower(): fn(v) for v in values or [] if v and v.strip()}


def user_areas(skills):
    skills = set(skills or [])
    return {area for area, area_skills in SKILL_AREAS.items() if skills & set(area_skills)}


def _stage_bucket(text):
    t = (text or "").lower()
    if "public" in t:
        return "late"
    if "late" in t or "acquired" in t:
        return "late"
    if "early" in t:
        return "early"
    return "growth"


# --- tiny tf-idf, enough for "does their pitch sound like their product" ---

TOKEN_RE = re.compile(r"[a-z][a-z0-9+#.]{1,}")
STOP = set("the and for with from that this you your are was were have has into our their they them "
           "a an of to in on at by as is it be or we i my me".split())


def tokens(text):
    return [t for t in TOKEN_RE.findall((text or "").lower()) if t not in STOP]


class TextIndex:
    def __init__(self, docs):
        self.n = len(docs) or 1
        df = Counter()
        for d in docs:
            df.update(set(tokens(d)))
        self.idf = {t: math.log((1 + self.n) / (1 + c)) + 1 for t, c in df.items()}

    def vec(self, text):
        tf = Counter(tokens(text))
        v = {t: c * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    @staticmethod
    def cosine(a, b):
        if len(a) > len(b):
            a, b = b, a
        return sum(x * b.get(t, 0.0) for t, x in a.items())


def startup_text(p):
    return " ".join([p.get("about") or "", " ".join(p.get("tags") or []), p.get("sector") or ""])


def score_person(profile, person, index=None, profile_vec=None):
    reasons = []
    score = 0

    my_schools = _norm(profile.get("education"), canonical_school)
    their_schools = _norm(person.get("schools"), canonical_school)
    shared_schools = [my_schools[k] for k in my_schools if k in their_schools]
    if shared_schools:
        score += WEIGHTS["school"]
        reasons.append({"kind": "school", "value": shared_schools[0], "weight": WEIGHTS["school"],
                        "text": "You both studied at {}".format(shared_schools[0])})

    my_cos = _norm(profile.get("companies"), canonical_company)
    their_cos = _norm(person.get("past_companies"), canonical_company)
    shared_cos = [my_cos[k] for k in my_cos if k in their_cos]
    if shared_cos:
        score += WEIGHTS["company"]
        reasons.append({"kind": "company", "value": shared_cos[0], "weight": WEIGHTS["company"],
                        "text": "You both worked at {}".format(shared_cos[0])})

    interests = {i.lower() for i in profile.get("interests") or []}
    sector = (person.get("sector") or "").lower()
    if sector and sector in interests:
        score += WEIGHTS["sector"]
        reasons.append({"kind": "sector", "value": sector, "weight": WEIGHTS["sector"],
                        "text": "{} builds in {}, which you said you're interested in".format(
                            person["startup_name"], _sector_label(sector))})

    areas = user_areas(profile.get("skills")) & set(person.get("areas") or [])
    if areas:
        pts = min(len(areas) * WEIGHTS["area"], WEIGHTS["area_cap"])
        score += pts
        nice = sorted(areas)[:3]
        reasons.append({"kind": "skills", "value": nice, "weight": pts,
                        "text": "Your skills line up with their {} work".format(_join(nice))})

    city = person.get("city") or ""
    my_cities = set(profile.get("cities") or [])
    if profile.get("location"):
        my_cities.add(profile["location"])
    if city and (city in my_cities or (CITY_REGION.get(city) and CITY_REGION.get(city) in
                                       {CITY_REGION.get(c) for c in my_cities})):
        score += WEIGHTS["city"]
        reasons.append({"kind": "city", "value": city, "weight": WEIGHTS["city"],
                        "text": "Based in {}, where you want to work".format(city)})

    stages = {s.lower() for s in profile.get("stages") or []}
    if stages and _stage_bucket(person.get("stage")) in stages:
        score += WEIGHTS["stage"]
        reasons.append({"kind": "stage", "value": person.get("stage"), "weight": WEIGHTS["stage"],
                        "text": "{} stage, which matches what you're looking for".format(person.get("stage"))})

    role = (person.get("role") or "").lower()
    if "cto" in role and user_areas(profile.get("skills")) & ENGINEERING_AREAS:
        score += WEIGHTS["role"]
        reasons.append({"kind": "role", "value": person.get("role"), "weight": WEIGHTS["role"],
                        "text": "Runs engineering, so your technical background is directly relevant"})

    if index is not None and profile_vec:
        sim = TextIndex.cosine(profile_vec, index.vec(startup_text(person)))
        pts = round(min(sim * 40, WEIGHTS["text_cap"]))
        if pts >= 3:
            score += pts
            reasons.append({"kind": "text", "value": round(sim, 3), "weight": pts,
                            "text": "What they build overlaps with what you've written about yourself"})

    reasons.sort(key=lambda r: -r["weight"])
    return min(score, 100), reasons


def profile_text(profile):
    return " ".join([
        profile.get("headline") or "", profile.get("pitch") or "", profile.get("looking_for") or "",
        " ".join(profile.get("skills") or []), " ".join(profile.get("interests") or []),
    ])


def rank(profile, people):
    index = TextIndex([startup_text(p) for p in people])
    pvec = index.vec(profile_text(profile))
    ranked = []
    for person in people:
        score, reasons = score_person(profile, person, index, pvec)
        ranked.append(dict(person, score=score, reasons=reasons))
    ranked.sort(key=lambda p: (-p["score"], p["startup_name"], p["name"]))
    return ranked


SECTOR_LABELS = {
    "fintech": "fintech", "devtools": "developer tools", "saas": "B2B SaaS", "ai": "AI",
    "commerce": "commerce", "consumer": "consumer internet", "edtech": "edtech",
    "healthtech": "health tech", "mobility": "mobility", "climate": "climate / EVs",
    "spacetech": "space tech", "media": "media",
}


def _sector_label(sector):
    return SECTOR_LABELS.get(sector, sector)


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]
