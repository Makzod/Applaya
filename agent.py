# agent.py

import os
import httpx
from bs4 import BeautifulSoup
from anthropic import Anthropic
from dotenv import load_dotenv
from preferences import PREFERENCES

load_dotenv()

client = Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))


def fetch_job_description(url: str) -> str:
    """Fetch job description text from the job URL."""
    try:
        response = httpx.get(url, timeout=10, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        return text[:5000]
    except Exception as e:
        print(f"⚠️ Could not fetch JD from {url}: {e}")
        return "Job description not available."


def score_job(job: dict) -> dict:
    """Use Claude to score a job against user preferences."""

    if job.get("description"):
        jd_text = job["description"]
    else:
        jd_text = fetch_job_description(job.get("url", ""))

    prompt = f"""
You are a career advisor helping a recent graduate evaluate job opportunities.

Here is the candidate's profile:
- Graduating May 2026 from Indiana University with a BS in Informatics
- Minors in Data Science, Entrepreneurship, and Business Management
- GPA: 3.6
- Experience: Product Manager Intern at GElement (IoT/smart buildings, Singapore), Data Visualization Intern at IU Serve IT Clinic
- Projects: CertPath (full-stack PM + developer), Urban Mobility App (PM), EY SAP Capstone winner
- Skills: Python, SQL, Figma, Tableau, Power BI, A/B Testing, Agile, PRD Development, NLP
- Target roles: {", ".join(PREFERENCES["roles"])}
- Preferred locations: {", ".join(PREFERENCES["locations"])}
- Experience level: New grad / entry-level / 0-2 years experience max

Here is the job to evaluate:
- Title: {job.get("title")}
- Company: {job.get("company")}
- Location: {job.get("location")}
- URL: {job.get("url")}

Job Description:
{jd_text}

Evaluate this job and respond in this exact format:
SCORE: [0-100]
REASONS: [2-3 bullet points on why it's a good fit]
RED FLAGS: [any concerns about seniority, experience requirements, or misalignment]
VERDICT: [one sentence summary]

Scoring guide:
- 80-100: Strong fit, apply immediately
- 60-79: Good fit, worth applying
- 40-59: Partial fit, apply if time permits
- 0-39: Poor fit, skip

Penalize heavily if:
- Role requires 3+ years of experience
- Title suggests senior/mid-level seniority
"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.content[0].text.strip()

    score = 0
    for line in raw.split("\n"):
        if line.startswith("SCORE:"):
            try:
                score = int(line.replace("SCORE:", "").strip())
            except:
                score = 0

    job["match_score"] = score
    job["notes"] = raw
    return job


def score_all_jobs(jobs: list) -> list:
    """Score all jobs and filter by minimum match score."""
    print("🤖 Scoring jobs with Claude...\n")
    scored = []
    for i, job in enumerate(jobs):
        print(f"Scoring {i+1}/{len(jobs)}: {job.get('title')} at {job.get('company')}...")
        scored_job = score_job(job)
        if scored_job["match_score"] >= PREFERENCES["min_match_score"]:
            scored.append(scored_job)
            print(f"✅ Score: {scored_job['match_score']} — kept")
        else:
            print(f"➖ Score: {scored_job['match_score']} — filtered out")
    print(f"\n📊 {len(scored)}/{len(jobs)} jobs passed the threshold\n")
    return scored
