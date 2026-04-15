# scrapers/lever.py

import httpx
from preferences import PREFERENCES


LEVER_COMPANIES = [
    "notionhq",
    "openai-gpt",
    "bumbleinc",
    "snowflake-computing",
    "cisco-meraki",
    "verkada-inc",
    "joinhandshake",
    "coursera-inc",
]


def fetch_lever_jobs(company_slug: str) -> list:
    """Fetch jobs from Lever for a given company slug."""
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    try:
        response = httpx.get(url, timeout=10)
        if response.status_code != 200:
            print(f"⚠️ Could not fetch jobs for {company_slug} (status {response.status_code})")
            return []
        return response.json()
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
        title = job.get("text", "").lower()
        categories = job.get("categories", {})
        location = categories.get("location", "").lower()
        commitment = categories.get("commitment", "").lower()

        # Check role match
        role_match = any(role in title for role in roles)

        # Check location match
        location_match = any(loc in location for loc in locations) or "remote" in location

        # Check exclusion keywords
        excluded = any(kw in title for kw in exclude)

        if role_match and location_match and not excluded:
            filtered.append({
                "title": job.get("text"),
                "company": company.capitalize(),
                "location": categories.get("location", "Unknown"),
                "url": job.get("hostedUrl", ""),
                "source": "Lever",
            })

    return filtered


def scrape_lever() -> list:
    """Scrape all configured Lever companies."""
    all_jobs = []
    print("🔍 Scraping Lever...\n")
    for company in LEVER_COMPANIES:
        jobs = fetch_lever_jobs(company)
        filtered = filter_jobs(jobs, company)
        if filtered:
            print(f"✅ {company.capitalize()}: {len(filtered)} matching jobs found")
        else:
            print(f"➖ {company.capitalize()}: no matches")
        all_jobs.extend(filtered)
    print(f"\n📦 Lever total: {len(all_jobs)} jobs\n")
    return all_jobs


if __name__ == "__main__":
    jobs = scrape_lever()
    print(f"Total matching jobs: {len(jobs)}")
