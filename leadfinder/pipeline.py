"""Crawler entrypoint: seed loading and local/SQS run modes."""

from __future__ import annotations

import json
import os

from leadfinder.config import MAX_LEADS_PER_RUN, MAX_PAGES_PER_RUN, QUEUE_MODE, SQS_QUEUE_URL
from leadfinder.crawl import crawl_one
from leadfinder.discovery import discover_seed_urls
from leadfinder.queue import SqsQueue, queue_enabled
from leadfinder.storage import should_skip_cached
from leadfinder.utils import normalize_url


def load_seeds(path: str = "seeds.txt") -> list[str]:
    if not os.path.exists(path):
        print("seeds.txt not found. Create it with one URL per line.")
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            out.append(s)
    return out


def main():
    seeds = load_seeds("seeds.txt")
    discovered = discover_seed_urls()
    if discovered:
        seed_set = {normalize_url(s) for s in seeds if s}
        for u in discovered:
            nu = normalize_url(u)
            if not nu:
                continue
            if nu not in seed_set:
                seeds.append(nu)
                seed_set.add(nu)
    if not seeds:
        return

    if queue_enabled() and QUEUE_MODE == "producer":
        sqs = SqsQueue(SQS_QUEUE_URL)
        sent = 0
        for s in seeds:
            u = normalize_url(s)
            if not u:
                continue
            sqs.send(u, s)
            sent += 1
        print(f"Queued {sent} seed urls to SQS.")
        return

    queue: list[tuple[str, str]] = []
    for s in seeds:
        queue.append((normalize_url(s), s))

    visited = set()
    pages_visited = 0
    leads_saved = 0
    leads_seen = set()

    max_pages_per_run = MAX_PAGES_PER_RUN if MAX_PAGES_PER_RUN > 0 else float("inf")
    if queue_enabled() and QUEUE_MODE == "worker":
        sqs = SqsQueue(SQS_QUEUE_URL)
        idle_rounds = 0
        while pages_visited < max_pages_per_run:
            msgs = sqs.receive()
            if not msgs:
                idle_rounds += 1
                if idle_rounds >= 3:
                    break
                continue
            idle_rounds = 0
            for msg in msgs:
                body = msg.get("Body") or ""
                receipt = msg.get("ReceiptHandle")
                try:
                    payload = json.loads(body)
                except Exception:
                    if receipt:
                        sqs.delete(receipt)
                    continue
                url = normalize_url(payload.get("url", ""))
                seed_url = payload.get("seed_url") or url
                if not url:
                    if receipt:
                        sqs.delete(receipt)
                    continue

                def enqueue_worker(nxt: str, seed: str):
                    if should_skip_cached(nxt):
                        return
                    sqs.send(nxt, seed)

                saved, visited_count = crawl_one(url, seed_url, visited, leads_seen, enqueue_worker)
                pages_visited += visited_count
                leads_saved += saved
                if receipt:
                    sqs.delete(receipt)
        print(f"Done. Visited {pages_visited} pages. Saved {leads_saved} leads.")
        return

    while queue and pages_visited < max_pages_per_run:
        if MAX_LEADS_PER_RUN > 0 and leads_saved >= MAX_LEADS_PER_RUN:
            break
        url, seed_url = queue.pop(0)

        def enqueue_local(nxt: str, seed: str):
            queue.append((nxt, seed))

        saved, visited_count = crawl_one(url, seed_url, visited, leads_seen, enqueue_local)
        pages_visited += visited_count
        leads_saved += saved

    print(f"Done. Visited {pages_visited} pages. Saved {leads_saved} leads.")
