"""DynamoDB persistence helpers for pages and leads."""

from __future__ import annotations

import json

from leadfinder.config import (
    EXPORT_LEADS_FILE,
    SKIP_CONTACTED_DOMAINS,
    VISITED_CACHE_ENABLED,
    VISITED_CACHE_TTL_HOURS,
    leads_table,
    pages_table,
    visited_table,
)
from leadfinder.utils import now_iso, parse_iso, sha_id, utc_now


def safe_put_pages(item: dict):
    try:
        pages_table.put_item(Item=item)
    except Exception as e:
        print(f"DynamoDB pages_table write failed: {e}")


def safe_upsert_lead(item: dict):
    """
    Uses update_item so first_seen does not get overwritten.
    lead_id must exist.
    """
    item = {k: v for k, v in item.items() if v is not None}
    lead_id = item["lead_id"]
    expr_names = {}
    expr_values = {":now": now_iso()}

    update_parts = []
    update_parts.append("last_seen = :now")
    update_parts.append("first_seen = if_not_exists(first_seen, :now)")

    for k, v in item.items():
        if k in ("lead_id", "first_seen", "last_seen"):
            continue
        name_key = f"#{k}"
        val_key = f":{k}"
        expr_names[name_key] = k
        expr_values[val_key] = v
        update_parts.append(f"{name_key} = {val_key}")

    try:
        leads_table.update_item(
            Key={"lead_id": lead_id},
            UpdateExpression="SET " + ", ".join(update_parts),
            ExpressionAttributeNames=expr_names if expr_names else None,
            ExpressionAttributeValues=expr_values,
        )
    except Exception as e:
        print(f"DynamoDB leads_table upsert failed: {e}")


def append_lead_export(item: dict):
    if not EXPORT_LEADS_FILE:
        return
    try:
        with open(EXPORT_LEADS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"Lead export failed: {e}")


def is_lead_skipped(lead_id: str, lead_domain: str | None = None) -> bool:
    try:
        resp = leads_table.get_item(
            Key={"lead_id": lead_id},
            ProjectionExpression="lead_id,#s",
            ExpressionAttributeNames={"#s": "status"},
        )
        item = resp.get("Item")
        if item and item.get("status") in ("skipped", "contacted"):
            return True
    except Exception:
        return False
    if SKIP_CONTACTED_DOMAINS and lead_domain:
        try:
            domain_id = sha_id(f"domain:{lead_domain}")
            resp = leads_table.get_item(
                Key={"lead_id": domain_id},
                ProjectionExpression="lead_id,#s",
                ExpressionAttributeNames={"#s": "status"},
            )
            item = resp.get("Item")
            return bool(item and item.get("status") == "contacted")
        except Exception:
            return False
    return False


def should_skip_cached(url: str) -> bool:
    if not VISITED_CACHE_ENABLED:
        return False
    try:
        resp = visited_table.get_item(
            Key={"page_url": url},
            ProjectionExpression="page_url,last_crawled",
        )
        item = resp.get("Item")
        if not item:
            return False
        if VISITED_CACHE_TTL_HOURS <= 0:
            return True
        last = parse_iso(item.get("last_crawled", ""))
        if not last:
            return False
        age = (utc_now() - last).total_seconds() / 3600.0
        return age < VISITED_CACHE_TTL_HOURS
    except Exception:
        return False
