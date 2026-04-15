# scrapers/ashby.py

import httpx
from preferences import PREFERENCES

ASHBY_COMPANIES = [
    "ramp",
    "replit",
    "Perplexity",
]


def fetch_ashby_jobs(company_slug: str) -> list:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug}"
    try:
        response = httpx.get(url, timeout=10)
        if response.status_code != 200:
            print(f"⚠️ Could not fetch jobs for {company_slug} (status {response.status_code})")
            return []
        data = response.json()
        jobs = data.get("jobs", [])
        if not jobs:
            print(f"  (API returned 0 jobs for {company_slug})")
        return jobs
    except Exception as e:
        print(f"⚠️ Error fetching {company_slug}: {e}")
        return []


def filter_jobs(jobs: list, company: str) -> list:
    roles = [r.lower() for r in PREFERENCES["roles"]]
    locations = [l.lower() for l in PREFERENCES["locations"]]
    exclude = [k.lower() for k in PREFERENCES["exclude_keywords"]]
    filtered = []

    for job in jobs:
        title = job.get("title", "").lower()
        location = job.get("locationName", "").lower()

        role_match = any(role in title for role in roles)
        location_match = any(loc in location for loc in locations) or "remote" in location
        excluded = any(kw in title for kw in exclude)

        if role_match and location_match and not excluded:
            filtered.append({
                "title": job.get("title"),
                "company": company.capitalize(),
                "location": job.get("locationName", "Unknown"),
                "url": job.get("jobUrl", ""),
                "source": "Ashby",
            })

    return filtered


def scrape_ashby() -> list:
    all_jobs = []
    print("🔍 Scraping Ashby...\n")
    for company in ASHBY_COMPANIES:
        jobs = fetch_ashby_jobs(company)
        filtered = filter_jobs(jobs, company)
        if filtered:
            print(f"✅ {company.capitalize()}: {len(filtered)} matching jobs found")
        else:
            print(f"➖ {company.capitalize()}: no matches")
        all_jobs.extend(filtered)
    print(f"\n📦 Ashby total: {len(all_jobs)} jobs\n")
    return all_jobs


if __name__ == "__main__":
    jobs = scrape_ashby()
    print(f"Total matching jobs: {len(jobs)}")