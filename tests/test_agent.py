# tests/test_agent.py

import agent
from conftest import FakeResponse


class FakeClient:
    """Stand-in for the Anthropic client — records the prompt, returns canned text."""

    def __init__(self, reply):
        self.reply = reply
        self.last_prompt = None
        self.messages = self

    def create(self, **kwargs):
        self.last_prompt = kwargs["messages"][0]["content"]
        block = type("Block", (), {"text": self.reply})()
        return type("Response", (), {"content": [block]})()


def scored_reply(score):
    return f"SCORE: {score}\nREASONS: fits well\nRED FLAGS: none\nVERDICT: apply"


def a_job(**overrides):
    job = {
        "title": "Product Analyst",
        "company": "Figma",
        "location": "New York",
        "url": "https://example.com/1",
        "description": "Analyze product metrics.",
    }
    job.update(overrides)
    return job


# --- JD fetching -----------------------------------------------------------

def test_fetch_job_description_extracts_visible_text(monkeypatch):
    html = "<html><body><nav>skip me</nav><p>Real job content</p></body></html>"
    monkeypatch.setattr(agent.httpx, "get", lambda *a, **k: FakeResponse(text=html))

    text = agent.fetch_job_description("https://example.com/job")

    assert "Real job content" in text
    assert "skip me" not in text


def test_fetch_job_description_reports_failure_instead_of_failing_silently(monkeypatch, capsys):
    monkeypatch.setattr(agent.httpx, "get", lambda *a, **k: FakeResponse(status_code=403))

    text = agent.fetch_job_description("https://blocked.example.com/job")

    assert text == "Job description not available."
    assert "⚠️" in capsys.readouterr().out


def test_fetch_job_description_truncates_at_5000_chars(monkeypatch):
    monkeypatch.setattr(agent.httpx, "get", lambda *a, **k: FakeResponse(text="<p>" + "x" * 9000 + "</p>"))
    assert len(agent.fetch_job_description("https://example.com/job")) == 5000


# --- Scoring ---------------------------------------------------------------

def test_score_job_parses_score_and_keeps_raw_notes(monkeypatch):
    monkeypatch.setattr(agent, "client", FakeClient(scored_reply(84)))

    job = agent.score_job(a_job())

    assert job["match_score"] == 84
    assert "VERDICT: apply" in job["notes"]


def test_score_job_defaults_to_zero_when_score_unparseable(monkeypatch):
    monkeypatch.setattr(agent, "client", FakeClient("SCORE: not-a-number\nVERDICT: unclear"))
    assert agent.score_job(a_job())["match_score"] == 0


def test_score_job_uses_existing_description_without_fetching(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("should not fetch when description is present")

    monkeypatch.setattr(agent.httpx, "get", fail)
    monkeypatch.setattr(agent, "client", FakeClient(scored_reply(70)))

    agent.score_job(a_job())


def test_score_job_fetches_jd_when_description_missing(monkeypatch):
    monkeypatch.setattr(agent.httpx, "get", lambda *a, **k: FakeResponse(text="<p>Fetched JD body</p>"))
    fake = FakeClient(scored_reply(70))
    monkeypatch.setattr(agent, "client", fake)

    job = a_job()
    del job["description"]
    agent.score_job(job)

    assert "Fetched JD body" in fake.last_prompt


def test_score_all_jobs_keeps_only_scores_at_or_above_threshold(monkeypatch):
    monkeypatch.setattr(agent, "PREFERENCES", {"min_match_score": 60})

    scores = iter([59, 60, 95])
    monkeypatch.setattr(agent, "score_job", lambda job: {**job, "match_score": next(scores)})

    kept = agent.score_all_jobs([a_job(), a_job(), a_job()])

    assert [j["match_score"] for j in kept] == [60, 95]
