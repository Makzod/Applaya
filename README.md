# Applaya 🎯

An AI-powered job search agent that automatically scrapes, scores, and exports matching job opportunities to Notion — so you wake up with a curated shortlist ready to apply to.

## What It Does

Applaya runs a fully automated pipeline:

1. **Scrapes** job listings from Greenhouse and Ashby across dozens of companies
2. **Scores** each listing using Claude AI against your profile, experience level, and preferences
3. **Filters** out senior roles, poor location matches, and low-fit opportunities
4. **Deduplicates** across sources and previous runs
5. **Exports** only quality matches to your Notion database with scores, reasons, red flags, and a verdict

## Demo Output

Each job exported to Notion includes:
- **Match Score** (0–100)
- **Reasons** — why it's a good fit
- **Red Flags** — experience requirements or misalignment
- **Verdict** — one-sentence summary and recommended action

## Tech Stack

- **Python** — core pipeline
- **Claude API (Anthropic)** — AI scoring and job description analysis
- **Greenhouse API** — public job board scraper (no auth required)
- **Ashby API** — startup-focused job board scraper (no auth required)
- **Notion API** — structured output database
- **BeautifulSoup** — HTML parsing for job descriptions

## Project Structure

```
applaya/
├── main.py              # Entry point — runs the full pipeline
├── agent.py             # Claude AI scoring logic
├── notion_export.py     # Notion database integration
├── deduplicator.py      # Cross-run deduplication
├── preferences.py       # Your roles, locations, and filters
├── scrapers/
│   ├── greenhouse.py    # Greenhouse ATS scraper
│   ├── ashby.py         # Ashby ATS scraper
│   └── lever.py         # Lever ATS scraper (in progress)
├── .env                 # API keys (never commit this)
├── seen_jobs.json        # Deduplication tracking (auto-generated)
└── requirements.txt
```

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/applaya.git
cd applaya
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create a `.env` file in the root directory:

```
CLAUDE_API_KEY=your_claude_api_key
NOTION_API_KEY=your_notion_api_key
NOTION_DATABASE_ID=your_notion_database_id
```

- **Claude API key:** [console.anthropic.com](https://console.anthropic.com)
- **Notion API key:** [notion.so/profile/integrations](https://notion.so/profile/integrations)
- **Notion Database ID:** Open your Notion database in browser → copy the 32-character string from the URL

### 5. Set up your Notion database

Create a Notion database with these columns:

| Column | Type |
|--------|------|
| Title | Title |
| Company | Text |
| Location | Text |
| URL | URL |
| Source | Text |
| Match Score | Number |
| Notes | Text |
| Status | Select |

Then share the database with your Notion integration.

### 6. Configure your preferences

Edit `preferences.py` to match your target roles, locations, and companies:

```python
PREFERENCES = {
    "roles": ["Associate Product Manager", "APM", "Product Analyst", ...],
    "locations": ["New York", "San Francisco", "Remote", ...],
    "exclude_keywords": ["Senior", "Sr.", "Director", "VP", ...],
    "min_match_score": 30,
}
```

## Running Applaya

```bash
python main.py
```

The pipeline will:
1. Scrape jobs from all configured sources
2. Remove duplicates from previous runs
3. Score each job with Claude AI
4. Export matches above your threshold to Notion

A typical run processes ~100 jobs in 5–10 minutes and exports 20–30 quality matches.

## Customization

### Adding companies to Greenhouse

Open `scrapers/greenhouse.py` and add company slugs to `GREENHOUSE_COMPANIES`. Find a company's slug by visiting:
```
https://boards-api.greenhouse.io/v1/boards/{slug}/jobs
```

### Adding companies to Ashby

Open `scrapers/ashby.py` and add company slugs to `ASHBY_COMPANIES`. Find slugs at:
```
https://jobs.ashbyhq.com/{slug}
```

### Adjusting scoring sensitivity

Lower `min_match_score` in `preferences.py` to see more jobs, raise it for stricter filtering. Claude scores conservatively — a score of 30–40 often still means a legitimate match.

## Roadmap

- [x] Greenhouse scraper
- [x] Ashby scraper
- [x] Claude AI scoring with job description analysis
- [x] Notion export with structured data
- [x] Cross-run deduplication
- [ ] LinkedIn scraping via Apify
- [ ] n8n integration for auto-apply
- [ ] Tailored resume generation per job
- [ ] Scheduled daily runs
- [ ] Multi-user web interface

## Cost

- **Claude API:** ~$0.01–0.05 per full run (Haiku model)
- **Greenhouse/Ashby:** Free public APIs
- **Notion:** Free tier sufficient

## Contributing

Pull requests welcome. If you find a working Greenhouse or Ashby slug not in the current list, open a PR to add it.

## License

MIT
