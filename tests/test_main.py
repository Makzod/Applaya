# tests/test_main.py

import main


def test_keeps_jobs_with_no_excluded_keywords():
    jobs = [{"title": "Product Analyst", "company": "Figma", "description": "Entry level role."}]
    assert main.filter_jobs(jobs) == jobs


def test_rejects_excluded_keyword_in_title():
    jobs = [{"title": "Senior Product Analyst", "company": "Figma", "description": ""}]
    assert main.filter_jobs(jobs) == []


def test_rejects_excluded_keyword_hidden_in_description():
    """A junior-sounding title with a 5+ years requirement in the body must not pass."""
    jobs = [{"title": "Product Analyst", "company": "Figma", "description": "Requires 5+ years experience."}]
    assert main.filter_jobs(jobs) == []


def test_handles_jobs_missing_a_description_key():
    jobs = [{"title": "Product Analyst", "company": "Figma"}]
    assert main.filter_jobs(jobs) == jobs


def test_filters_only_the_offending_jobs():
    jobs = [
        {"title": "Product Analyst", "company": "Figma", "description": ""},
        {"title": "Director of Product", "company": "Ramp", "description": ""},
        {"title": "Data Analyst", "company": "Linear", "description": ""},
    ]
    kept = main.filter_jobs(jobs)

    assert [j["title"] for j in kept] == ["Product Analyst", "Data Analyst"]
