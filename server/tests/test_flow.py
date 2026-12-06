import os
import tempfile

import pytest

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SAFE_MODE"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.drafter import grounded  # noqa: E402
from app.matcher import canonical_school  # noqa: E402

SAMPLE_CV = os.path.join(os.path.dirname(__file__), "..", "data", "sample_cv.txt")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_parse_cv_picks_up_the_basics(client):
    with open(SAMPLE_CV, "rb") as fh:
        res = client.post("/api/profile/parse", files={"file": ("cv.txt", fh, "text/plain")})
    assert res.status_code == 200
    facts = res.json()
    assert facts["education"] == ["IIT Kharagpur"]
    assert "Flipkart" in facts["companies"]
    assert "Kafka" in facts["skills"]
    assert "fintech" in facts["interests"]


def test_ranking_and_reasons(client):
    client.put("/api/profile", json={
        "name": "Aarav Mehta", "email": "me@example.com", "education": ["IIT KGP"],
        "companies": ["Flipkart"], "skills": ["Java", "Kafka"], "interests": ["fintech"],
        "cities": ["Bengaluru"],
    })
    people = client.get("/api/people").json()["people"]
    top = people[0]
    assert top["score"] >= 60
    kinds = {r["kind"] for r in top["reasons"]}
    assert {"school", "company"} <= kinds


def test_draft_only_uses_known_facts(client):
    people = client.get("/api/people").json()["people"]
    item = client.post("/api/outreach", json={"person_id": people[0]["id"]}).json()
    assert item["status"] == "draft"
    assert people[0]["name"].split()[0] in item["body"]
    assert item["facts_used"]


def test_send_without_smtp_offers_compose_link(client):
    item = client.get("/api/outreach").json()["items"][0]
    res = client.post("/api/outreach/{}/send".format(item["id"]))
    assert res.status_code == 400
    assert "compose_url" in res.json()["detail"]


def test_status_changes_are_logged(client):
    item = client.get("/api/outreach").json()["items"][0]
    updated = client.patch("/api/outreach/{}".format(item["id"]), json={"status": "sent"}).json()
    assert updated["sent_at"]
    updated = client.patch("/api/outreach/{}".format(item["id"]), json={"status": "replied"}).json()
    assert [e["kind"] for e in updated["events"]].count("status") == 2


def test_grounding_check_flags_made_up_names():
    profile = {"name": "Aarav Mehta", "companies": ["Flipkart"]}
    person = {"name": "Amod Malviya", "startup_name": "Udaan", "about": "B2B e-commerce"}
    assert grounded("Hi Amod, I loved your time at Flipkart.", profile, person, []) == []
    assert "Google" in grounded("Hi Amod, we met at Google once.", profile, person, [])


def test_school_aliases():
    assert canonical_school("IIT KGP") == "IIT Kharagpur"
    assert canonical_school("Indian Institute of Technology, Bombay") == "IIT Bombay"
    assert canonical_school("IIIT Delhi") == "IIIT Delhi"
