# scrapers/greenhouse.py

import httpx
from preferences import PREFERENCES


GREENHOUSE_COMPANIES = [
    "bumble", "notionhq", "figma", "stripe", "openai", "anthropic",
    "snowflakecomputing", "databricks", "amplitude", "mixpanel", "coursera",
    "handshake", "verkada", "ciscosystems", "microsoft", "google", "meta",
    "hubspot", "airbnb", "shopify", "duolingo", "doordash",
    "coinbase", "robinhood", "brex", "carta", "gusto",
    "intercom", "zendesk", "twilio", "asana", "canva"
]


def fetch_greenhouse_jobs(company_slug: str) -> list:
    """Fetch jobs from Greenhouse for a given company slug."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs"
    try:
        response = httpx.get(url, timeout=10)
        if response.status_code != 200:
            print(f"⚠️ Could not fetch jobs for {company_slug} (status {response.status_code})")
            return []
        data = response.json()
        return data.get("jobs", [])
    except Exception as e:
        print(f"⚠️ Error fetching {company_slug}: {e}")
        return []


def filter_jobs(jobs: list, company: str) -> list:
    """Filter jobs based on preferences."""
    roles = [r.lower() for r in PREFERENCES["roles"]]
    locations = [l.lower() for l in PREFERENCES["locations"]]
    exclude = [k.lower() for k in PREFERENCES["exclude_keywords"]]
    filtered = []

    for job in jobs:
        title = job.get("title", "").lower()
        location = job.get("location", {}).get("name", "").lower()

        # Check if title matches any preferred role
        role_match = any(role in title for role in roles)

        # Check if location matches or is remote
        location_match = any(loc in location for loc in locations) or "remote" in location

        # Check exclusion keywords
        excluded = any(kw in title for kw in exclude)

        if role_match and location_match and not excluded:
            filtered.append({
                "title": job.get("title"),
                "company": company.capitalize(),
                "location": job.get("location", {}).get("name", "Unknown"),
                "url": job.get("absolute_url", ""),
                "source": "Greenhouse",
            })

    return filtered


def scrape_greenhouse() -> list:
    """Scrape all configured Greenhouse companies."""
    all_jobs = []
    print("🔍 Scraping Greenhouse...\n")
    for company in GREENHOUSE_COMPANIES:
        jobs = fetch_greenhouse_jobs(company)
        filtered = filter_jobs(jobs, company)
        if filtered:
            print(f"✅ {company.capitalize()}: {len(filtered)} matching jobs found")
        else:
            print(f"➖ {company.capitalize()}: no matches")
        all_jobs.extend(filtered)
    print(f"\n📦 Greenhouse total: {len(all_jobs)} jobs\n")
    return all_jobs


if __name__ == "__main__":
    jobs = scrape_greenhouse()
    print(f"Total matching jobs: {len(jobs)}")
