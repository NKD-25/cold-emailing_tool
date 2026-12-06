"""Write the first draft of a cold email.

Rule we never break: the email can only mention things that are in the user's
profile or in our record of the founder/startup. The template path is grounded
by construction. If a local model rewrites it, we check every proper noun in
the output against the known facts and throw the rewrite away if it made
something up.
"""
import hashlib
import re

from . import llm
from .matcher import SECTOR_LABELS

VERB_STARTS = ("builds", "lets", "automates", "designs", "operates", "makes", "runs", "helps")


def first_name(full):
    return (full or "").split()[0] if full else "there"


def _lower_first(s):
    first_word = s.split()[0] if s.split() else ""
    if sum(c.isupper() for c in first_word) > 1:  # keep "UPI", "B2B", "AI"
        return s
    return s[:1].lower() + s[1:]


def product_clause(startup_name, about):
    clause = re.split(r"[.:;]", about or "", maxsplit=1)[0].strip()
    if not clause:
        return "I've been following {}.".format(startup_name)
    if clause.lower().startswith(VERB_STARTS):
        return "I've been following {} for a while, especially how it {}.".format(startup_name, _lower_first(clause))
    return "I've been following {} for a while ({}).".format(startup_name, _lower_first(clause))


def _pick(options, seed):
    h = int(hashlib.md5(str(seed).encode()).hexdigest(), 16)
    return options[h % len(options)]


def _about_me(profile):
    name = profile.get("name") or ""
    headline = (profile.get("headline") or "").strip().rstrip(".")
    if name and headline:
        line = "I'm {}, {}".format(name.split()[0], _lower_first(headline))
    elif headline:
        line = "I'm " + _lower_first(headline)
    else:
        line = "I'm " + (name.split()[0] if name else "a software engineer")
    skills = (profile.get("skills") or [])[:3]
    if skills:
        line += ", mostly working with " + ", ".join(skills)
    line += "."
    others = [c for c in profile.get("companies") or [] if c.lower() not in headline.lower()][:2]
    if others:
        line += " I've also worked at {}.".format(" and ".join(others))
    return line


def template_draft(profile, person, reasons):
    fname = first_name(person["name"])
    startup = person["startup_name"]
    seed = "{}-{}".format(person["id"], profile.get("name"))
    kinds = {r["kind"]: r for r in reasons}
    facts_used = []

    if "school" in kinds:
        school = kinds["school"]["value"]
        opener = _pick([
            "Fellow {} alum here.".format(school),
            "I'm also from {}, so I hope you don't mind a note out of the blue.".format(school),
        ], seed)
        facts_used.append(kinds["school"]["text"])
        subject = "{} alum, interested in {}".format(school, startup)
        if "company" in kinds:
            opener += " We have {} in common too.".format(kinds["company"]["value"])
            facts_used.append(kinds["company"]["text"])
    elif "company" in kinds:
        company = kinds["company"]["value"]
        opener = "I noticed you were at {} before {}. I've worked there too, so your path caught my eye.".format(company, startup)
        facts_used.append(kinds["company"]["text"])
        subject = "Ex-{}, interested in {}".format(company, startup)
    elif "sector" in kinds:
        label = SECTOR_LABELS.get(kinds["sector"]["value"], kinds["sector"]["value"])
        opener = "I've been spending a lot of my time on {}, and {} keeps coming up.".format(label, startup)
        facts_used.append(kinds["sector"]["text"])
        subject = "Interested in {}".format(startup)
    else:
        opener = ""
        subject = "Interested in {}".format(startup)

    product = product_clause(startup, person.get("about"))
    me = _about_me(profile)

    skills_reason = kinds.get("skills")
    if skills_reason:
        areas = skills_reason["value"]
        ask_area = " on the {} side".format(areas[0]) if areas else ""
        facts_used.append(skills_reason["text"])
    else:
        ask_area = ""

    looking = (profile.get("looking_for") or "").strip().rstrip(".")
    if looking:
        ask = "I'm looking for {} and would love to help{} at {}.".format(_lower_first(looking), ask_area, startup)
    else:
        ask = "I'd love to help{} at {}.".format(ask_area, startup)

    close = _pick([
        "Would you be open to a 15-minute call, or could you point me to the right person on the team?",
        "If there's a fit, could we do a quick 15-minute chat? Happy to work around your schedule.",
    ], seed)

    sign = "Thanks,\n{}".format(profile.get("name") or "")
    if profile.get("email"):
        sign += "\n" + profile["email"]

    paras = [p for p in [" ".join(x for x in [opener, product] if x), " ".join([me, ask]), close] if p]
    body = "Hi {},\n\n{}\n\n{}".format(fname, "\n\n".join(paras), sign)
    return {"subject": subject, "body": body, "facts_used": facts_used, "drafted_with": "template"}


# --- optional rewrite by a local model, with a grounding check ---

COMMON_CAPS = set("""
Hi Hello Hey Thanks Thank Best Regards Cheers I I'm I've I'd I'll If Would Could Happy Also
Fellow Previously Interested Mostly The A An My We You Your It Its This That What Who When
Looking Love Quick Since Just Really Hope Hoping Glad Excited Recently Currently
""".split())


def _allowed_words(profile, person, reasons):
    pool = [
        profile.get("name"), profile.get("headline"), profile.get("looking_for"), profile.get("pitch"),
        profile.get("email"), person.get("name"), person.get("role"), person.get("startup_name"),
        person.get("about"), person.get("city"), person.get("bio"),
    ]
    for key in ("education", "companies", "skills", "interests", "cities"):
        pool.extend(profile.get(key) or [])
    pool.extend(person.get("schools") or [])
    pool.extend(person.get("past_companies") or [])
    pool.extend(r["text"] for r in reasons)
    words = set()
    for chunk in pool:
        words.update(re.findall(r"[A-Za-z][\w.&'+-]*", chunk or ""))
    return words


def grounded(text, profile, person, reasons):
    allowed = _allowed_words(profile, person, reasons) | COMMON_CAPS
    allowed_lower = {w.lower() for w in allowed}
    unknown = []
    for sentence in re.split(r"(?<=[.!?\n])\s+", text):
        words = re.findall(r"[A-Za-z][\w.&'+-]*", sentence)
        for i, w in enumerate(words):
            w = w.rstrip(".")
            if not w[:1].isupper() or i == 0:
                continue
            if w not in allowed and w.lower() not in allowed_lower:
                unknown.append(w)
    return unknown


def llm_draft(profile, person, reasons, base):
    prompt = (
        "Rewrite this cold email so it sounds natural and specific. Hard rules: under 120 words, "
        "keep the same facts, do not add any company, school, number, achievement or detail that is "
        "not already in the draft or the facts below, no flattery, no buzzwords. "
        "Reply with JSON: {\"subject\": ..., \"body\": ...}.\n\n"
        "Facts you may use:\n- " + "\n- ".join(r["text"] for r in reasons) +
        "\n- Founder bio: " + (person.get("bio") or "") +
        "\n\nDraft subject: " + base["subject"] + "\nDraft body:\n" + base["body"]
    )
    out = llm.generate(prompt, as_json=True)
    if not isinstance(out, dict) or not out.get("body"):
        return None
    body, subject = str(out["body"]).strip(), str(out.get("subject") or base["subject"]).strip()
    if len(body.split()) > 160 or grounded(subject + "\n" + body, profile, person, reasons):
        return None
    return dict(base, subject=subject, body=body, drafted_with=llm.model_name())


def draft_email(profile, person, reasons, use_llm=True):
    base = template_draft(profile, person, reasons)
    if use_llm and llm.is_up():
        better = llm_draft(profile, person, reasons, base)
        if better:
            return better
    return base
