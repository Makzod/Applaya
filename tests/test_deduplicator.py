# tests/test_deduplicator.py

import json
import deduplicator


def use_temp_store(monkeypatch, tmp_path):
    """Point the dedup store at a temp file so the real seen_jobs.json is untouched."""
    store = tmp_path / "seen_jobs.json"
    monkeypatch.setattr(deduplicator, "SEEN_JOBS_FILE", str(store))
    return store


def test_first_run_keeps_every_job(monkeypatch, tmp_path):
    use_temp_store(monkeypatch, tmp_path)
    jobs = [
        {"title": "APM", "company": "Figma", "url": "https://example.com/1"},
        {"title": "Data Analyst", "company": "Ramp", "url": "https://example.com/2"},
    ]
    assert len(deduplicator.deduplicate(jobs)) == 2


def test_second_run_filters_everything_already_seen(monkeypatch, tmp_path):
    use_temp_store(monkeypatch, tmp_path)
    jobs = [{"title": "APM", "company": "Figma", "url": "https://example.com/1"}]

    deduplicator.deduplicate(jobs)
    assert deduplicator.deduplicate(jobs) == []


def test_jobs_without_url_fall_back_to_title_and_company(monkeypatch, tmp_path):
    use_temp_store(monkeypatch, tmp_path)
    a = {"title": "APM", "company": "Figma", "url": ""}
    b = {"title": "APM", "company": "Ramp", "url": ""}

    # Same title, different company — must be treated as two distinct jobs.
    assert len(deduplicator.deduplicate([a, b])) == 2
    # Re-running the identical pair filters both.
    assert deduplicator.deduplicate([a, b]) == []


def test_seen_keys_persist_to_disk(monkeypatch, tmp_path):
    store = use_temp_store(monkeypatch, tmp_path)
    deduplicator.deduplicate([{"title": "APM", "company": "Figma", "url": "https://example.com/1"}])

    assert json.loads(store.read_text()) == ["https://example.com/1"]
