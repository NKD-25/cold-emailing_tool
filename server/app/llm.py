"""Optional local model through Ollama.

Everything here returns None when Ollama isn't reachable, and callers fall back
to the rule-based path. No API keys, no paid calls.
"""
import json
import time
import urllib.error
import urllib.request

from .config import OLLAMA_MODEL, OLLAMA_URL

_status = {"checked_at": 0.0, "up": False}


def model_name():
    return OLLAMA_MODEL


def is_up():
    # cache the check for a minute so we don't ping on every request
    if time.time() - _status["checked_at"] < 60:
        return _status["up"]
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=1.5) as resp:
            tags = json.loads(resp.read())
        names = {m.get("name", "") for m in tags.get("models", [])}
        up = any(n.startswith(OLLAMA_MODEL.split(":")[0]) for n in names)
    except (urllib.error.URLError, OSError, ValueError):
        up = False
    _status.update(checked_at=time.time(), up=up)
    return up


def generate(prompt, as_json=False, temperature=0.4):
    if not is_up():
        return None
    body = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    if as_json:
        body["format"] = "json"
    req = urllib.request.Request(
        OLLAMA_URL + "/api/generate",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            out = json.loads(resp.read()).get("response", "")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    if as_json:
        try:
            return json.loads(out)
        except ValueError:
            return None
    return out.strip()


def refine_cv_facts(cv_text, rough):
    prompt = (
        "Extract facts from this CV. Reply with JSON only, keys: name, email, education "
        "(list of institution names), companies (list of employers incl. internships), "
        "skills (list), interests (list of industries). Only include things written in the CV.\n\n"
        "Rough extraction to correct:\n" + json.dumps(rough) + "\n\nCV:\n" + cv_text[:6000]
    )
    out = generate(prompt, as_json=True, temperature=0)
    if not isinstance(out, dict):
        return None
    clean = {}
    for key in ("name", "email"):
        if isinstance(out.get(key), str):
            clean[key] = out[key].strip()
    for key in ("education", "companies", "skills", "interests"):
        if isinstance(out.get(key), list):
            clean[key] = [str(x).strip() for x in out[key] if str(x).strip()][:20]
    return clean
