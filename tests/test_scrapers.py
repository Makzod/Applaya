# tests/test_scrapers.py

from conftest import FakeResponse
from scrapers import ashby, greenhouse


# --- Greenhouse ------------------------------------------------------------

def gh_job(title, location):
    return {"title": title, "location": {"name": location}, "absolute_url": "https://example.com/x"}


def test_greenhouse_keeps_matching_role_and_location():
    kept = greenhouse.filter_jobs([gh_job("Product Analyst", "New York, NY")], "figma")

    assert len(kept) == 1
    assert kept[0]["title"] == "Product Analyst"
    assert kept[0]["company"] == "Figma"
    assert kept[0]["source"] == "Greenhouse"


def test_greenhouse_drops_unwanted_location():
    assert greenhouse.filter_jobs([gh_job("Product Analyst", "Berlin, Germany")], "figma") == []


def test_greenhouse_drops_excluded_seniority():
    assert greenhouse.filter_jobs([gh_job("Senior Product Analyst", "New York, NY")], "figma") == []


def test_greenhouse_keeps_remote_regardless_of_city():
    kept = greenhouse.filter_jobs([gh_job("Data Analyst", "Remote - Anywhere")], "figma")
    assert len(kept) == 1


def test_greenhouse_jobs_carry_no_description():
    """Greenhouse has no JD at scrape time — agent.py must fetch it later."""
    kept = greenhouse.filter_jobs([gh_job("Data Analyst", "Chicago, IL")], "figma")
    assert "description" not in kept[0]


def test_greenhouse_fetch_returns_empty_list_on_error_status(monkeypatch):
    monkeypatch.setattr(greenhouse.httpx, "get", lambda *a, **k: FakeResponse(status_code=404))
    assert greenhouse.fetch_greenhouse_jobs("nope") == []


def test_greenhouse_fetch_survives_network_exception(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("connection reset")

    monkeypatch.setattr(greenhouse.httpx, "get", boom)
    assert greenhouse.fetch_greenhouse_jobs("figma") == []


# --- Ashby -----------------------------------------------------------------

def ashby_job(title, location="", is_remote=False, secondary=None, html=""):
    return {
        "title": title,
        "location": location,
        "isRemote": is_remote,
        "secondaryLocations": secondary or [],
        "jobUrl": "https://jobs.ashbyhq.com/linear/abc",
        "descriptionHtml": html,
    }


def test_ashby_keeps_matching_role_and_location():
    kept = ashby.filter_jobs([ashby_job("Product Analyst", location="New York")], "linear")

    assert len(kept) == 1
    assert kept[0]["company"] == "Linear"
    assert kept[0]["source"] == "Ashby"


def test_ashby_remote_flag_bypasses_location_match():
    kept = ashby.filter_jobs([ashby_job("Data Analyst", location="Reykjavik", is_remote=True)], "linear")
    assert len(kept) == 1


def test_ashby_considers_secondary_locations():
    job = ashby_job("Data Analyst", location="Reykjavik", secondary=[{"location": "Chicago, IL"}])
    assert len(ashby.filter_jobs([job], "linear")) == 1


def test_ashby_strips_html_from_description():
    job = ashby_job("Data Analyst", location="Remote", html="<p>Build <b>dashboards</b></p>")
    kept = ashby.filter_jobs([job], "linear")

    assert kept[0]["description"] == "Build dashboards"


def test_ashby_truncates_long_descriptions():
    job = ashby_job("Data Analyst", location="Remote", html="<p>" + ("x" * 5000) + "</p>")
    kept = ashby.filter_jobs([job], "linear")

    assert len(kept[0]["description"]) == 2000


def test_ashby_drops_excluded_seniority():
    assert ashby.filter_jobs([ashby_job("Staff Data Analyst", location="Remote")], "linear") == []


def test_ashby_fetch_returns_empty_list_on_error_status(monkeypatch):
    monkeypatch.setattr(ashby.httpx, "get", lambda *a, **k: FakeResponse(status_code=500))
    assert ashby.fetch_ashby_jobs("nope") == []
