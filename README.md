# Music Library Lead Finder

Local-first Python crawler and review dashboard that finds music licensing library leads, extracts contact signals, and stores them in DynamoDB for human review — without sending outreach automatically.

## Problem

Manually hunting music libraries for licensing outreach is slow and inconsistent. This tool turns seed URLs (and optional search discovery) into structured lead records you can review, score, and act on from a small internal dashboard.

## Key features

- Seed-based crawl with optional Brave / Serper / OpenAI discovery
- Contact signal extraction (email, form, contact-page heuristics)
- Library-relevance and role scoring with domain/page dedupe
- DynamoDB persistence for leads and crawled pages
- Authenticated FastAPI review dashboard (status, notes, domain suppression)
- Optional SQS producer/worker mode for scale-out
- Environment-driven config via `.env`

## Tech stack

| Layer | Choice |
| --- | --- |
| Language | Python 3.10+ |
| Crawl / parse | requests, BeautifulSoup |
| Cloud | AWS DynamoDB, optional SQS (boto3) |
| Dashboard | FastAPI, Uvicorn, Jinja2 |
| Quality | pytest, ruff, black, GitHub Actions CI |

## Architecture

```mermaid
flowchart LR
  seeds[seeds.txt] --> crawler
  discovery[Discovery APIs] --> crawler
  crawler[Crawler + extract] --> score[Filters + scoring]
  score --> leads[(DynamoDB Leads)]
  score --> pages[(DynamoDB Pages)]
  score --> export[JSONL export]
  leads --> dash[Review dashboard]
  queue[SQS optional] -.-> crawler
```

![Architecture diagram](docs/images/architecture.png)

Source SVG: [`docs/images/architecture.svg`](docs/images/architecture.svg) · write-up: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## Screenshots

Login:

![Dashboard login](docs/images/dashboard-login.png)

Lead review queue (sample data):

![Dashboard leads](docs/images/dashboard-leads.png)

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
```

Set at least `AWS_REGION`, `LEADS_TABLE`, `PAGES_TABLE`, and (for the dashboard) `DASHBOARD_USERS` + `DASHBOARD_SESSION_SECRET`.

**Crawler (Raspberry Pi / Linux):**

```bash
python run.py
```

**Dashboard:**

```bash
uvicorn dashboard_app:app --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001`.

Windows helpers: `run-local.ps1`, `run-dashboard.ps1`.

### Optional DynamoDB Local

```env
DYNAMODB_ENDPOINT_URL=http://localhost:8000
```

### Optional discovery / queue

See `.env.example` for `DISCOVERY_*`, search API keys, and `QUEUE_*` / `SQS_*` settings.

## Usage

1. Put target library URLs in `seeds.txt` (one per line).
2. Tune crawl limits in `.env` (`MAX_PAGES_PER_RUN`, `SLEEP_BETWEEN_REQUESTS`, `LIBRARIES_ONLY`, etc.).
3. Run `python run.py` — leads land in DynamoDB (and optional JSONL export).
4. Review in the dashboard: mark **Reached out** or **Skip**, add notes.
5. Optional: enable discovery providers or SQS producer/worker mode for broader / distributed runs.

This is a research and qualification tool. Respect robots rules, site terms, and applicable law. Do not use it for spam or unauthorized scraping.

## Package layout

```
leadfinder/           # crawler modules (config, crawl, scoring, discovery, …)
run.py                # CLI entry + compatibility re-exports
dashboard_app.py      # FastAPI review UI
dashboard/            # templates + static assets
tests/                # pytest suite
docs/                 # architecture, runbook, images
samples/              # sample lead JSONL for demos
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
ruff check .
black --check .
```

CI runs the same lint/format/test gate on Python 3.10–3.12 (see `.github/workflows/ci.yml`).

## What I built / learned

- Split a monolithic crawler into focused modules (`config`, `crawl`, `scoring`, `discovery`, `storage`, `queue`) while keeping the same CLI and test surface via `run.py`
- Wired heuristic lead scoring and contact extraction into a DynamoDB-backed review loop
- Built a small authenticated ops dashboard for human-in-the-loop status and notes
- Practiced config-driven AWS tooling that can run locally (including DynamoDB Local) or on a Raspberry Pi

## Docs

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/PRODUCTION_RUNBOOK.md`](docs/PRODUCTION_RUNBOOK.md)

## License

MIT — see [`LICENSE`](LICENSE).
