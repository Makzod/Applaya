# Applaya — Claude Code Project Memory

## What this is
Agentic AI job search pipeline. Scrapes jobs, scores with Claude AI,
exports quality matches to Notion. Built by Maksat Sharshekeev.

Repo: https://github.com/Makzod/Applaya

## Code conventions (match these — the codebase is deliberately small and plain)
- **Plain functions only.** No classes, no dataclasses, no pydantic models, no type-heavy abstractions.
- **Config via `load_dotenv()` + `os.getenv()`.** Secrets and PII live in `.env` (gitignored), never in tracked files.
- **Search/filter config lives in `preferences.py`** as one plain dict. It is git-tracked, so it must never hold PII.
- **Progress is printed, not logged.** Emoji status markers are the house style: ✅ success, ⚠️ recoverable problem, ❌ fatal, ➖ skipped/filtered, 📦 totals, 🤖 model work, 📤 export, ⛔ hard-rejected.
- **One-line docstrings** on function defs. No module-level docstring blocks except where a file needs a safety note (see `apply.py`).
- **No frameworks.** Raw Anthropic SDK, raw httpx. No LangChain — this is a deliberate decision, see below.
- Small focused files at repo root; only scrapers get a subpackage.

## How to run
```
source venv/bin/activate
python main.py                 # full pipeline: scrape → dedup → filter → score → export
python apply.py <job_url>      # supervised auto-fill for one Greenhouse/Ashby posting
python -m pytest               # test suite (no API keys or network needed)
python scrapers/greenhouse.py  # scrape one source standalone
python scrapers/ashby.py
```

## Phase 1 — Complete and on GitHub
- `scrapers/greenhouse.py` — Greenhouse public API, ~44 jobs per run
- `scrapers/ashby.py` — Ashby public API, ~53 jobs per run
- `agent.py` — Claude scoring engine, fetches JD, outputs 0-100 score + reasons + red flags + verdict
- `notion_export.py` — exports to Notion database
- `deduplicator.py` — cross-run dedup via `seen_jobs.json`
- `preferences.py` — single source of truth for roles, locations, exclude keywords, preferred companies, min_match_score
- `main.py` — wires everything together
- Run: `python main.py` → ~97 jobs scraped → quality matches exported

## Phase 2 — In progress
1. **Written, NOT yet verified end-to-end** — `apply.py`: Playwright auto-fill for Greenhouse + Ashby application forms.
   - Verified so far: imports cleanly, `detect_ats()` correct on Greenhouse/Ashby/unsupported, both fail-fast paths (unsupported ATS, missing `.env` identity) exit before a browser opens, and `grep -in submit apply.py` confirms no submit-triggering code exists.
   - **Not yet verified: the actual field-fill selectors have never touched a live form.** Expect to tweak label strings on the first real run. Do not build features that assume auto-fill works until someone has watched it fill a real posting.
   - Supervised, not blind: headed (visible) browser only. Fills only first/last name, email, phone, resume — never freeform custom questions (incl. work-authorization/sponsorship), and never programmatically submits. Human reviews and clicks submit.
   - Greenhouse and Ashby differ in name-field shape: Greenhouse has separate `first_name`/`last_name`; Ashby has a single combined `Name`. Ashby's `Phone` is not a guaranteed system field — expect it skipped with ⚠️ on some companies' forms.
   - Setup beyond `pip install -r requirements.txt`: `playwright install chromium` (browser binary) **and** `sudo playwright install-deps chromium` (OS-level libs — Chromium will not launch without these; failure mode is `libnspr4.so: cannot open shared object file`).
2. Tailored resume generation per job using Claude API — next up. Once built, `RESUME_PATH` should point at the per-job generated resume rather than a static file.
3. Application log to Notion (track submitted applications)
4. Scheduling for automated overnight runs

## Architecture decisions already made
- Claude over OpenAI — better long context for full JD + profile in one call
- No LangChain — raw API for full control and understanding
- Greenhouse + Ashby — public APIs, no auth needed
- Notion over Sheets — kanban view for application tracking
- Scoring threshold: 60/100 — deliberately strict, optimizing for high-confidence matches over volume
- Dedup: URL-based JSON tracking via `seen_jobs.json`
- PII (name, email, phone, resume path) lives in `.env`, never `preferences.py`, because the latter is git-tracked and this repo is public

## Testing
`tests/` uses pytest with `monkeypatch` only — no `respx`, no `requests-mock`, no new HTTP-mocking dependency, consistent with the no-frameworks rule. Tests must not require API keys, network, or a browser. Run with `python -m pytest`.

Anything that talks to the outside world (httpx, Anthropic, Notion, Playwright) gets monkeypatched at its call site. `deduplicator.SEEN_JOBS_FILE` is a module-level constant — monkeypatch it to a `tmp_path` so tests never touch the real `seen_jobs.json`.

## Known issues to fix
- Greenhouse JD scraping works inconsistently — some URLs block scraping. Failures now print ⚠️ instead of failing silently, so the real rate is observable.
- **Description asymmetry:** Ashby jobs carry a `description` field from the API at scrape time; Greenhouse jobs do not, so they always fall through to the fragile `fetch_job_description()` scrape in `agent.py`. Fixing this matters more once tailored-resume generation depends on JD quality.
- **Profile is duplicated and divergent.** `agent.py`'s scoring prompt hardcodes a candidate profile that does not match the "Candidate profile" section in `CLAUDE.local.md` (gitignored) (it mentions minors, the EY SAP Capstone, and the Urban Mobility App; this file does not). Resume-driven scoring should collapse both into one parsed source.
- No progress bar during scoring runs (takes 5-10 min for ~97 jobs)
- `seen_jobs.json` must be manually deleted to reset dedup
- `prompts.py` exists but is empty and unused — `agent.py` inlines its prompt as an f-string. Decide whether Phase 2 prompts live there before `agent.py` grows further.

## Stack
Python 3.10, Claude API (`claude-sonnet-4-6`), Notion API, httpx, BeautifulSoup, Playwright, pytest

## Environment
`.env` contains: `CLAUDE_API_KEY`, `NOTION_API_KEY`, `NOTION_DATABASE_ID`, `FIRST_NAME`, `LAST_NAME`, `EMAIL`, `PHONE`, `RESUME_PATH`

`.gitignore` covers `.env`, `venv/`, `__pycache__/`, `*.pyc`, `seen_jobs.json`, `resume.pdf`, `*.pdf`. The resume must exist locally at `RESUME_PATH` but is never committed.

## v2 backlog (post Phase 2)
- Market intelligence agent — which industries/companies to target given sponsorship constraints and current market; feeds signals into scoring
- Refactor pipeline into a callable core (score a job, get today's matches, log an application) so a future orchestrator is an addition, not a rewrite
- LinkedIn scraping via Apify through n8n
- Auto-apply for high-scoring roles
- Alumni connections finder
- Multi-user web interface (would also be the trigger for Supabase and for Playwright-as-test-framework — neither is justified before a frontend exists)


# CLAUDE.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.
