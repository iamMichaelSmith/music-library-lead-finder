"""Email candidate validation and normalization."""

from __future__ import annotations

from leadfinder.constants import (
    BLOCKED_EMAIL_DOMAIN_SUFFIXES,
    BLOCKED_EMAIL_DOMAINS,
    BLOCKED_EMAIL_SUBSTRINGS,
    PLACEHOLDER_EMAIL_DOMAINS,
    PLACEHOLDER_EMAIL_LOCALPARTS,
)
from leadfinder.utils import host_in_set


def is_candidate_email(email: str) -> bool:
    e = (email or "").strip().lower()
    if "@" not in e:
        return False
    if any(ext in e for ext in (".wav", ".aif", ".mp3")):
        return False
    for s in BLOCKED_EMAIL_SUBSTRINGS:
        if s in e:
            return False
    domain = e.split("@", 1)[1]
    local = e.split("@", 1)[0]
    if host_in_set(domain, BLOCKED_EMAIL_DOMAINS):
        return False
    if local in PLACEHOLDER_EMAIL_LOCALPARTS:
        return False
    if domain in PLACEHOLDER_EMAIL_DOMAINS:
        return False
    if any(domain.endswith(sfx) for sfx in BLOCKED_EMAIL_DOMAIN_SUFFIXES):
        return False
    if domain.endswith(".sentry.io"):
        return False
    return True


def normalize_email(email: str) -> str:
    e = (email or "").strip().lower()
    if e.startswith("mailto:"):
        e = e[len("mailto:") :]
    return e
