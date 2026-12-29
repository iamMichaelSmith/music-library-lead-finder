"""URL, host, and time helpers used across the crawler."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlparse

from leadfinder.config import LIBRARIES_ONLY
from leadfinder.constants import (
    BLOCKED_DISCOVERY_DOMAINS,
    BLOCKED_EMAIL_DOMAINS,
    BLOCKED_LIBRARY_DOMAINS,
    BLOG_PATH_HINTS,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_netloc(netloc: str) -> str:
    netloc = (netloc or "").lower()
    if ":" in netloc:
        netloc = netloc.split(":", 1)[0]
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return netloc


def now_iso() -> str:
    return utc_now().isoformat()


def sha_id(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_url(u: str) -> str:
    try:
        p = urlparse(u)
        query = strip_tracking_params(p.query)
        u2 = p._replace(fragment="", query=query).geturl()
        return u2.strip()
    except Exception:
        return (u or "").strip()


def strip_tracking_params(query: str) -> str:
    if not query:
        return ""
    tracking = {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "gclid",
        "fbclid",
        "igshid",
        "ref",
        "ref_src",
        "mc_cid",
        "mc_eid",
        "mkt_tok",
        "_hsenc",
        "_hsmi",
        "ga_source",
        "ga_medium",
        "ga_campaign",
    }
    filtered = [(k, v) for k, v in parse_qsl(query, keep_blank_values=True) if k not in tracking]
    return urlencode(filtered, doseq=True)


def parse_iso(dt_str: str) -> datetime | None:
    if not dt_str:
        return None
    try:
        s = dt_str.replace("Z", "+00:00")
        return datetime.fromisoformat(s)
    except Exception:
        return None


def is_http_url(u: str) -> bool:
    try:
        p = urlparse(u)
        return p.scheme in ("http", "https")
    except Exception:
        return False


def host_in_set(host: str, domain_set: set[str]) -> bool:
    h = normalize_netloc(host)
    if not h:
        return False
    for d in domain_set:
        if h == d or h.endswith("." + d):
            return True
    return False


def is_blog_url(url: str) -> bool:
    try:
        path = urlparse(url).path.lower()
        return any(h in path for h in BLOG_PATH_HINTS)
    except Exception:
        return False


def domain_ok(url: str) -> bool:
    try:
        host = normalize_netloc(urlparse(url).netloc)
        if host.endswith(".edu"):
            return False
        if host_in_set(host, BLOCKED_DISCOVERY_DOMAINS):
            return False
        if host_in_set(host, BLOCKED_EMAIL_DOMAINS):
            return False
        if LIBRARIES_ONLY and host_in_set(host, BLOCKED_LIBRARY_DOMAINS):
            return False
        return True
    except Exception:
        return True


def is_blocked_domain(host: str) -> bool:
    h = normalize_netloc(host)
    if not h:
        return False
    if h.endswith(".edu"):
        return True
    if host_in_set(h, BLOCKED_DISCOVERY_DOMAINS):
        return True
    if host_in_set(h, BLOCKED_EMAIL_DOMAINS):
        return True
    if LIBRARIES_ONLY and host_in_set(h, BLOCKED_LIBRARY_DOMAINS):
        return True
    return False
