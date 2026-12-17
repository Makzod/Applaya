# apply.py
# Supervised Playwright auto-fill for Greenhouse and Ashby job applications.
# NOTE: this file must never call .click() on a submit button, call form.submit()/
# request_submit(), or press Enter in a form field. It only fills known fields and
# then waits for a human to review and submit manually.

import os
import re
import sys
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv()


def load_identity() -> dict:
    """Load candidate identity fields from .env, failing loudly if incomplete."""
    identity = {
        "first_name": os.getenv("FIRST_NAME"),
        "last_name": os.getenv("LAST_NAME"),
        "email": os.getenv("EMAIL"),
        "phone": os.getenv("PHONE"),
        "resume_path": os.getenv("RESUME_PATH"),
    }
    missing = [k for k, v in identity.items() if not v]
    if missing:
        print(f"❌ Missing required .env fields: {', '.join(missing)}")
        sys.exit(1)
    if not os.path.isfile(identity["resume_path"]):
        print(f"❌ Resume file not found at {identity['resume_path']}")
        sys.exit(1)
    return identity


def detect_ats(url: str) -> str | None:
    """Identify which ATS a job URL belongs to, or None if unsupported."""
    if re.search(r"(boards|job-boards)\.greenhouse\.io", url):
        return "greenhouse"
    if "jobs.ashbyhq.com" in url:
        return "ashby"
    return None


def safe_fill(locator, value: str, field_name: str) -> bool:
    """Fill a single field if found within a short timeout; warn and continue if not."""
    try:
        locator.wait_for(state="visible", timeout=5000)
        locator.fill(value)
        print(f"✅ Filled {field_name}")
        return True
    except Exception:
        print(f"⚠️ Could not find/fill '{field_name}' — leaving blank for manual entry")
        return False


def safe_upload(locator, path: str, field_name: str) -> bool:
    """Upload the resume file if the input is found; warn and continue if not."""
    try:
        locator.wait_for(state="attached", timeout=5000)
        locator.set_input_files(path)
        print(f"✅ Uploaded resume for {field_name}")
        return True
    except Exception:
        print(f"⚠️ Could not find resume upload field — attach manually")
        return False


def fill_greenhouse_form(page, identity: dict) -> None:
    """Fill known Greenhouse fields: first/last name, email, phone, resume."""
    safe_fill(page.get_by_label("First Name", exact=True), identity["first_name"], "First Name")
    safe_fill(page.get_by_label("Last Name", exact=True), identity["last_name"], "Last Name")
    safe_fill(page.get_by_label("Email", exact=True), identity["email"], "Email")
    safe_fill(page.get_by_label("Phone", exact=True), identity["phone"], "Phone")
    safe_upload(page.locator('input[type="file"]').first, identity["resume_path"], "Resume")


def fill_ashby_form(page, identity: dict) -> None:
    """Fill known Ashby fields: combined name, email, phone (best-effort), resume."""
    full_name = f"{identity['first_name']} {identity['last_name']}"
    safe_fill(page.get_by_label("Name", exact=True), full_name, "Name")
    safe_fill(page.get_by_label("Email", exact=True), identity["email"], "Email")
    safe_fill(page.get_by_label(re.compile("phone", re.I)), identity["phone"], "Phone")
    safe_upload(page.locator('input[type="file"]').first, identity["resume_path"], "Resume")


def run_apply(url: str) -> None:
    """Open the job URL in a headed browser, auto-fill known fields, and pause for human review."""
    ats = detect_ats(url)
    if ats is None:
        print(f"❌ Unsupported ATS for URL: {url} (only Greenhouse and Ashby are supported)")
        sys.exit(1)

    identity = load_identity()
    print(f"📦 Detected ATS: {ats}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded")

        if page.locator("iframe").count() > 0:
            print("⚠️ This page contains an iframe — auto-fill is not supported for embedded application forms. Fill manually.")
        else:
            page.wait_for_load_state("networkidle", timeout=15000)
            if ats == "greenhouse":
                fill_greenhouse_form(page, identity)
            else:
                fill_ashby_form(page, identity)

        print("\n🤖 Auto-fill complete. Review all fields, answer custom questions, and submit manually.")
        input("Press Enter here once you're done (this will close the browser)... ")
        browser.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python apply.py <job_url>")
        sys.exit(1)
    run_apply(sys.argv[1])
