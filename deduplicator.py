import json
import os

SEEN_JOBS_FILE = "seen_jobs.json"

def load_seen_jobs():
    if not os.path.exists(SEEN_JOBS_FILE):
        return set()
    with open(SEEN_JOBS_FILE, "r") as f:
        return set(json.load(f))

def save_seen_jobs(seen):
    with open(SEEN_JOBS_FILE, "w") as f:
        json.dump(list(seen), f)

def deduplicate(jobs: list) -> list:
    seen = load_seen_jobs()
    unique = []
    duplicates = 0
    for job in jobs:
        url = job.get("url", "")
        title_company = f"{job.get('title', '')}|{job.get('company', '')}"
        key = url if url else title_company
        if key not in seen:
            seen.add(key)
            unique.append(job)
        else:
            duplicates += 1
    save_seen_jobs(seen)
    print(f"Deduplication: {len(unique)} unique jobs, {duplicates} duplicates removed")
    return unique
