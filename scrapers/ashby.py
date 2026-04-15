import httpx
from bs4 import BeautifulSoup
from preferences import PREFERENCES

ASHBY_COMPANIES = [
    "ramp", "replit", "Perplexity", "solace", "Crusoe",
    "harvey", "linear", "anyscale", "cohere", "benchling",
    "deel", "openai", "notion", "supabase", "vanta", "clerk",
]

def fetch_ashby_jobs(company_slug):
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company_slug}"
    try:
        response = httpx.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Could not fetch {company_slug}: {response.status_code}")
            return []
        return response.json().get("jobs", [])
    except Exception as e:
        print(f"Error fetching {company_slug}: {e}")
        return []

def filter_jobs(jobs, company):
    roles = [r.lower() for r in PREFERENCES["roles"]]
    locations = [l.lower() for l in PREFERENCES["locations"]]
    exclude = [k.lower() for k in PREFERENCES["exclude_keywords"]]
    filtered = []
    for job in jobs:
        title = job.get("title", "").lower()
        location = job.get("location", "") or ""
        secondary = job.get("secondaryLocations", []) or []
        all_locations = [location.lower()] + [s.get("location", "").lower() for s in secondary]
        is_remote = job.get("isRemote", False)
        role_match = any(role in title for role in roles)
        location_match = is_remote or any(loc in loc_str for loc in locations for loc_str in all_locations)
        excluded = any(kw in title for kw in exclude)
        if role_match and location_match and not excluded:
            desc_html = job.get("descriptionHtml", "") or ""
            desc_text = BeautifulSoup(desc_html, "html.parser").get_text(separator=" ", strip=True)[:2000]
            filtered.append({
                "title": job.get("title", "").strip(),
                "company": company.capitalize(),
                "location": job.get("location", "Unknown"),
                "url": job.get("jobUrl", ""),
                "source": "Ashby",
                "description": desc_text
            })
    return filtered

def scrape_ashby():
    all_jobs = []
    print("Scraping Ashby...")
    for company in ASHBY_COMPANIES:
        jobs = fetch_ashby_jobs(company)
        filtered = filter_jobs(jobs, company)
        if filtered:
            print(f"✅ {company.capitalize()}: {len(filtered)} matching jobs found")
        else:
            print(f"➖ {company.capitalize()}: no matches")
        all_jobs.extend(filtered)
    print(f"Ashby total: {len(all_jobs)} jobs")
    return all_jobs

if __name__ == "__main__":
    jobs = scrape_ashby()
    print(f"Total: {len(jobs)}")
