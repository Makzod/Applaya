from scrapers.greenhouse import scrape_greenhouse
from scrapers.ashby import scrape_ashby
from agent import score_all_jobs
from notion_export import export_jobs_to_notion
from deduplicator import deduplicate
from preferences import PREFERENCES


def filter_jobs(jobs: list) -> list:
    """Hard-reject jobs whose title or description contain any excluded keyword."""
    keywords = [kw.lower() for kw in PREFERENCES["exclude_keywords"]]
    filtered = []
    for job in jobs:
        text = f"{job.get('title', '')} {job.get('description', '')}".lower()
        if any(kw in text for kw in keywords):
            print(f"⛔ Excluded: {job.get('title')} at {job.get('company')}")
        else:
            filtered.append(job)
    return filtered


def run():
    print("Starting Applaya...\n")

    # Step 1: Scrape
    greenhouse_jobs = scrape_greenhouse()
    ashby_jobs = scrape_ashby()
    all_jobs = greenhouse_jobs + ashby_jobs
    print(f"Total jobs found: {len(all_jobs)}\n")

    # Step 2: Deduplicate
    unique_jobs = deduplicate(all_jobs)

    # Step 3: Filter by excluded keywords
    filtered_jobs = filter_jobs(unique_jobs)
    print(f"{len(filtered_jobs)}/{len(unique_jobs)} jobs passed keyword filter\n")

    # Step 4: Score
    scored_jobs = score_all_jobs(filtered_jobs)

    # Step 5: Export
    export_jobs_to_notion(scored_jobs)


if __name__ == "__main__":
    run()
