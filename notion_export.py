# notion_export.py

import os
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

notion = Client(auth=os.getenv("NOTION_API_KEY"))
DATABASE_ID = os.getenv("NOTION_DATABASE_ID")


def export_job_to_notion(job: dict):
    """
    Exports a single job listing to Notion database.
    job dict should have: title, company, location, url, source, match_score, notes
    """
    try:
        notion.pages.create(
            parent={"database_id": DATABASE_ID},
            properties={
                "Title": {
                    "title": [{"text": {"content": job.get("title", "Unknown Role")}}]
                },
                "Company": {
                    "rich_text": [{"text": {"content": job.get("company", "")}}]
                },
                "Location": {
                    "rich_text": [{"text": {"content": job.get("location", "")}}]
                },
                "URL": {
                    "url": job.get("url", "")
                },
                "Source": {
                    "rich_text": [{"text": {"content": job.get("source", "")}}]
                },
                "Match Score": {
                    "number": job.get("match_score", 0)
                },
                "Notes": {
                    "rich_text": [{"text": {"content": job.get("notes", "")}}]
                },
                "Status": {
                    "select": {"name": "To Apply"}
                },
            },
        )
        print(f"✅ Exported: {job.get('title')} at {job.get('company')}")
    except Exception as e:
        print(f"❌ Failed to export {job.get('title')} at {job.get('company')}: {e}")


def export_jobs_to_notion(jobs: list):
    """Export a list of jobs to Notion."""
    print(f"\n📤 Exporting {len(jobs)} jobs to Notion...\n")
    for job in jobs:
        export_job_to_notion(job)
    print(f"\n✅ Done exporting to Notion.")

