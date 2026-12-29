"""Capture login + dashboard screenshots for README docs.

Starts the real FastAPI app against an in-memory DynamoDB mock, seeds sample
leads, then uses Playwright to save PNGs under docs/images/.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ["AWS_REGION"] = "us-east-1"
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["LEADS_TABLE"] = "MusicLibraryLeads"
os.environ["DASHBOARD_USERS"] = "admin:demo-password"
os.environ["DASHBOARD_SESSION_SECRET"] = "screenshot-session-secret"
os.environ["DASHBOARD_ROTATE_DAYS"] = "5"
os.environ["DASHBOARD_PAGE_LIMIT"] = "100"
os.environ["DASHBOARD_DISABLE_PROXY"] = "1"
os.environ["DYNAMODB_ENDPOINT_URL"] = ""

from moto import mock_aws  # noqa: E402


def _create_and_seed(leads_table_name: str) -> None:
    import boto3

    client = boto3.client("dynamodb", region_name="us-east-1")
    client.create_table(
        TableName=leads_table_name,
        KeySchema=[{"AttributeName": "lead_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "lead_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    table = boto3.resource("dynamodb", region_name="us-east-1").Table(leads_table_name)
    sample_path = ROOT / "samples" / "sample_leads.jsonl"
    now = "2026-03-20T12:00:00+00:00"
    with sample_path.open(encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            item.setdefault("status", "new")
            item.setdefault("last_seen", now)
            item.setdefault("first_seen", now)
            if not item.get("company_name") and item.get("source_url"):
                from urllib.parse import urlparse

                host = urlparse(item["source_url"]).netloc.lower()
                if host.startswith("www."):
                    host = host[4:]
                item["company_name"] = host or "sample-library"
            table.put_item(Item=item)

    # Extra demo rows so the grid looks fuller in screenshots
    extras = [
        {
            "lead_id": "demo3",
            "email": "sync@productionmusic.example",
            "contact_type": "email",
            "contact_url": "https://productionmusic.example/contact",
            "company_name": "productionmusic.example",
            "role": "music_supervisor",
            "role_confidence": 82,
            "library_confidence": 88,
            "source_url": "https://productionmusic.example/",
            "status": "new",
            "last_seen": now,
            "first_seen": now,
            "draft_message": "Sample only",
        },
        {
            "lead_id": "demo4",
            "email": None,
            "contact_type": "form",
            "contact_url": "https://catalogsounds.example/submit",
            "company_name": "catalogsounds.example",
            "role": "publisher",
            "role_confidence": 74,
            "library_confidence": 91,
            "source_url": "https://catalogsounds.example/catalog",
            "status": "new",
            "last_seen": now,
            "first_seen": now,
            "draft_message": "Sample only",
        },
    ]
    for item in extras:
        table.put_item(Item=item)


def main() -> None:
    out_dir = ROOT / "docs" / "images"
    out_dir.mkdir(parents=True, exist_ok=True)

    with mock_aws():
        _create_and_seed("MusicLibraryLeads")

        import uvicorn

        import dashboard_app

        config = uvicorn.Config(
            dashboard_app.app,
            host="127.0.0.1",
            port=8765,
            log_level="warning",
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

        for _ in range(50):
            if server.started:
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Dashboard server failed to start")

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto("http://127.0.0.1:8765/login", wait_until="networkidle")
            page.screenshot(path=str(out_dir / "dashboard-login.png"), full_page=True)

            page.fill('input[name="username"]', "admin")
            page.fill('input[name="password"]', "demo-password")
            page.click('button[type="submit"]')
            page.wait_for_url("http://127.0.0.1:8765/")
            page.wait_for_selector(".card, .count")
            page.screenshot(path=str(out_dir / "dashboard-leads.png"), full_page=True)
            browser.close()

        server.should_exit = True
        thread.join(timeout=5)

    print(f"Wrote screenshots to {out_dir}")


if __name__ == "__main__":
    main()
