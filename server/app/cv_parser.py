"""Turn a CV into the handful of facts the rest of the app uses.

Two passes:
  1. rule-based extraction against the vocab lists (always runs, no deps)
  2. optional cleanup by a local model via Ollama, if it's running

The user always sees and edits the result before it's used, so pass 1 only has
to be decent, not perfect.
"""
import io
import re

from . import llm
from .vocab import CITIES, COMPANIES, COMPANY_ALIASES, SCHOOLS, SECTOR_WORDS, SKILLS

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
SECTION_RE = re.compile(
    r"^\s*(education|academics|experience|work experience|professional experience|employment|"
    r"internships?|projects|skills|technical skills|interests|achievements|certifications)\s*:?\s*$",
    re.I,
)


def extract_text(filename, data):
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if name.endswith(".docx"):
        import docx

        doc = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs)
    return data.decode("utf-8", errors="ignore")


def _contains(text_lower, alias):
    return re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", text_lower) is not None


def find_schools(text):
    low = text.lower()
    found = []
    for name, aliases in SCHOOLS.items():
        if any(_contains(low, a) for a in aliases):
            found.append(name)
    # an IIT match should not also produce "MIT" from "mit manipal" etc.
    return found


def find_companies(text):
    low = text.lower()
    found = []
    for company in COMPANIES:
        if _contains(low, company.lower()) and company not in found:
            found.append(company)
    for alias, company in COMPANY_ALIASES.items():
        if _contains(low, alias) and company not in found:
            found.append(company)
    return found


def find_skills(text):
    found = []
    for skill in SKILLS:
        if len(skill) <= 2:
            # "C", "Go" - too noisy lowercase, only trust exact casing
            if re.search(r"(?<![\w+#])" + re.escape(skill) + r"(?![\w+#])", text):
                found.append(skill)
        elif _contains(text.lower(), skill.lower()):
            found.append(skill)
    if "Golang" in found and "Go" not in found:
        found.append("Go")
    if "Spring Boot" in found and "Spring" in found:
        found.remove("Spring")
    found = [s for s in found if s != "Golang"]
    # keep the order the person wrote them in, it usually means something
    low = text.lower()
    return sorted(found, key=lambda s: low.find(s.lower()) if s.lower() in low else len(low))


def find_interests(text):
    low = text.lower()
    return [sector for sector, words in SECTOR_WORDS.items() if any(_contains(low, w) for w in words)]


def find_cities(text):
    low = text.lower()
    return [city for city, aliases in CITIES.items() if any(_contains(low, a) for a in aliases)]


def split_sections(text):
    sections, current = {}, "header"
    for line in text.splitlines():
        m = SECTION_RE.match(line)
        if m:
            current = m.group(1).lower()
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


def guess_name(text):
    for line in text.splitlines()[:5]:
        line = line.strip()
        if not line or EMAIL_RE.search(line) or any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 1 < len(words) <= 4 and all(w[:1].isupper() for w in words):
            return line.title() if line.isupper() else line
    return ""


def parse_cv(text):
    sections = split_sections(text)
    experience_text = "\n".join(
        v for k, v in sections.items() if "experience" in k or "employment" in k or "intern" in k
    ) or text
    interests_text = sections.get("interests", "")

    email = EMAIL_RE.search(text)
    facts = {
        "name": guess_name(text),
        "email": email.group(0) if email else "",
        "education": find_schools(text),
        "companies": find_companies(experience_text),
        "skills": find_skills(text),
        "interests": find_interests(interests_text or text),
        "cities": find_cities(sections.get("header", "") + "\n" + text[:600]),
    }

    refined = llm.refine_cv_facts(text, facts)
    if refined:
        facts.update({k: v for k, v in refined.items() if v})
        facts["parsed_with"] = "rules + " + llm.model_name()
    else:
        facts["parsed_with"] = "rules"
    return facts
