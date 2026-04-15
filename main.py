from scrapers.greenhouse import scrape_greenhouse
from scrapers.ashby import scrape_ashby
from agent import score_all_jobs
from notion_export import export_jobs_to_notion
from deduplicator import deduplicate


def run():
    print("Starting Applaya...\n")

    # Step 1: Scrape
    greenhouse_jobs = scrape_greenhouse()
    ashby_jobs = scrape_ashby()
    all_jobs = greenhouse_jobs + ashby_jobs
    print(f"Total jobs found: {len(all_jobs)}\n")

    # Step 2: Deduplicate
    unique_jobs = deduplicate(all_jobs)

    # Step 3: Score
    scored_jobs = score_all_jobs(unique_jobs)

    # Step 4: Export
    export_jobs_to_notion(scored_jobs)


if __name__ == "__main__":
    run()
