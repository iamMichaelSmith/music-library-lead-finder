"""Optional search-provider discovery of additional seed URLs."""

from __future__ import annotations

import json
import re
import time

import requests

from leadfinder.config import (
    BRAVE_API_KEY,
    DISCOVERY_BATCH_SIZE,
    DISCOVERY_DAILY_QUERY_LIMIT_BRAVE,
    DISCOVERY_DAILY_QUERY_LIMIT_OPENAI,
    DISCOVERY_DAILY_QUERY_LIMIT_SERPER,
    DISCOVERY_ENABLED,
    DISCOVERY_MAX_URLS,
    DISCOVERY_PER_QUERY,
    DISCOVERY_PROVIDER,
    DISCOVERY_PROVIDERS,
    DISCOVERY_QUERIES_FILE,
    DISCOVERY_STATE_FILE,
    LIBRARIES_ONLY,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_SEARCH_MODEL,
    REQUEST_TIMEOUT,
    SERPER_API_KEY,
    SLEEP_BETWEEN_REQUESTS,
    USER_AGENT,
)
from leadfinder.utils import domain_ok, is_blog_url, is_http_url, normalize_url, utc_now


def load_queries(path: str) -> list[str]:
    try:
        with open(path, encoding="utf-8") as f:
            out = []
            for line in f:
                s = line.strip()
                if not s:
                    continue
                if s.startswith("#"):
                    continue
                out.append(s)
            return out
    except FileNotFoundError:
        return []


def load_discovery_state() -> dict:
    try:
        with open(DISCOVERY_STATE_FILE, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


def save_discovery_state(state: dict):
    try:
        with open(DISCOVERY_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except Exception:
        pass


def discovery_providers() -> list[str]:
    if DISCOVERY_PROVIDERS:
        return [p.strip() for p in DISCOVERY_PROVIDERS.split(",") if p.strip()]
    return [DISCOVERY_PROVIDER or "brave"]


def provider_quota_available(provider: str, used: dict) -> bool:
    if provider == "brave":
        return used.get("brave", 0) < DISCOVERY_DAILY_QUERY_LIMIT_BRAVE
    if provider == "serper":
        return used.get("serper", 0) < DISCOVERY_DAILY_QUERY_LIMIT_SERPER
    if provider == "openai":
        return used.get("openai", 0) < DISCOVERY_DAILY_QUERY_LIMIT_OPENAI
    return False


def bump_provider_usage(provider: str, used: dict):
    used[provider] = used.get(provider, 0) + 1


def extract_openai_output_text(data: dict) -> str:
    if not isinstance(data, dict):
        return ""
    if isinstance(data.get("output_text"), str):
        return data.get("output_text", "")
    parts = []
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts)


def extract_openai_urls(data: dict) -> list[str]:
    urls = []
    if not isinstance(data, dict):
        return urls
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            for ann in content.get("annotations", []):
                url = ann.get("url")
                if url:
                    urls.append(url)
    text = extract_openai_output_text(data)
    if text:
        urls.extend(re.findall(r"https?://[^\s\)>\]\"']+", text))
    cleaned = []
    seen = set()
    for u in urls:
        nu = normalize_url(u)
        if not nu or not is_http_url(nu):
            continue
        if nu in seen:
            continue
        seen.add(nu)
        cleaned.append(nu)
    return cleaned


def openai_search_urls(query: str, count: int) -> list[str]:
    if not OPENAI_API_KEY:
        return []
    payload = {
        "model": OPENAI_SEARCH_MODEL,
        "tools": [{"type": "web_search"}],
        "input": (
            "Find official websites for music libraries or production music companies. "
            f"Query: {query}\n"
            f"Return up to {count} URLs."
        ),
    }
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    try:
        r = requests.post(
            f"{OPENAI_BASE_URL.rstrip('/')}/responses",
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
        if r.status_code != 200:
            return []
        data = r.json()
        urls = extract_openai_urls(data)
        return urls[:count]
    except Exception:
        return []


def brave_search_urls(query: str, count: int) -> list[str]:
    if not BRAVE_API_KEY:
        return []
    endpoint = "https://api.search.brave.com/res/v1/web/search"
    params = {"q": query, "count": str(min(count, 20))}
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_API_KEY,
        "User-Agent": USER_AGENT,
    }
    r = requests.get(endpoint, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
    if r.status_code != 200:
        return []
    data = r.json()
    results = ((data or {}).get("web") or {}).get("results") or []
    urls = []
    for item in results:
        u = (item or {}).get("url")
        if u:
            urls.append(u)
    return urls


def serper_search_urls(query: str, count: int) -> list[str]:
    if not SERPER_API_KEY:
        return []
    endpoint = "https://google.serper.dev/search"
    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {"q": query, "num": min(count, 20)}
    r = requests.post(endpoint, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
    if r.status_code != 200:
        return []
    data = r.json()
    organic = (data or {}).get("organic") or []
    urls = []
    for item in organic:
        u = (item or {}).get("link")
        if u:
            urls.append(u)
    return urls


def discover_seed_urls() -> list[str]:
    if not DISCOVERY_ENABLED:
        return []
    queries = load_queries(DISCOVERY_QUERIES_FILE)
    if not queries:
        return []

    state = load_discovery_state()
    today = utc_now().date().isoformat()
    if state.get("date") != today:
        state = {"date": today, "query_index": state.get("query_index", 0), "used": {}}
    used = state.get("used", {})

    providers = discovery_providers()
    if not providers:
        return []

    start = state.get("query_index", 0) % len(queries)
    batch = min(DISCOVERY_BATCH_SIZE, len(queries))

    found = []
    seen = set()

    for i in range(batch):
        if len(found) >= DISCOVERY_MAX_URLS:
            break
        q = queries[(start + i) % len(queries)]

        urls = []
        offset = (start + i) % len(providers)
        ordered = providers[offset:] + providers[:offset]
        for provider in ordered:
            if len(urls) >= DISCOVERY_PER_QUERY:
                break
            if provider == "brave" and not BRAVE_API_KEY:
                continue
            if provider == "serper" and not SERPER_API_KEY:
                continue
            if provider == "openai" and not OPENAI_API_KEY:
                continue
            if not provider_quota_available(provider, used):
                continue
            if provider == "brave":
                urls.extend(brave_search_urls(q, DISCOVERY_PER_QUERY - len(urls)))
            elif provider == "serper":
                urls.extend(serper_search_urls(q, DISCOVERY_PER_QUERY - len(urls)))
            elif provider == "openai":
                urls.extend(openai_search_urls(q, DISCOVERY_PER_QUERY - len(urls)))
            bump_provider_usage(provider, used)

        for u in urls:
            nu = normalize_url(u)
            if not nu:
                continue
            if nu in seen:
                continue
            if LIBRARIES_ONLY and is_blog_url(nu):
                continue
            if not domain_ok(nu):
                continue
            seen.add(nu)
            found.append(nu)
            if len(found) >= DISCOVERY_MAX_URLS:
                break

        time.sleep(SLEEP_BETWEEN_REQUESTS)

    state["query_index"] = (start + batch) % len(queries)
    state["used"] = used
    save_discovery_state(state)

    print(f"Discovery added {len(found)} seed urls")
    return found
