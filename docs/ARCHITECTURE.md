# Architecture Overview

## Purpose

Music Library Lead Finder is a local-first lead discovery and qualification pipeline for music licensing targets. It does not send outreach automatically.

## Main flow

1. Seed/discovery URLs are loaded (`seeds.txt`, optional discovery providers).
2. Crawler fetches pages and extracts contact signals.
3. Heuristic scoring classifies candidate lead quality.
4. Leads/pages are persisted to DynamoDB.
5. Dashboard supports human review and status updates.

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

![Architecture diagram](images/architecture.png)

## Core components

| Module | Role |
| --- | --- |
| `run.py` | CLI entrypoint; re-exports public API for tests/scripts |
| `leadfinder/config.py` | Env config, DynamoDB clients, HTTP session |
| `leadfinder/crawl.py` | Fetch, link extract, contact detect, per-URL crawl |
| `leadfinder/scoring.py` | Link, role, and library-confidence heuristics |
| `leadfinder/extract.py` | Email/form signals and outreach draft text |
| `leadfinder/discovery.py` | Brave / Serper / OpenAI seed discovery |
| `leadfinder/storage.py` | DynamoDB upsert/export helpers |
| `leadfinder/queue.py` | Optional SQS producer/worker helpers |
| `leadfinder/pipeline.py` | `main()` orchestration |
| `dashboard_app.py` | Review UI and lead workflow actions |
| `validate_seeds.py` | Seed quality checks |
| `dedupe_cleanup.py` / `delete_bad_emails.py` | Data maintenance utilities |

## Data stores

- `LEADS_TABLE` (DynamoDB)
- `PAGES_TABLE` (DynamoDB)

## Optional scale path

SQS queue mode (`QUEUE_ENABLED=1`) for producer/worker split.
