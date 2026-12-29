"""Heuristic scoring for links, roles, and music-library confidence."""

from __future__ import annotations

from leadfinder.constants import BLOG_PATH_HINTS, LIBRARY_KEYWORDS, PRIORITY_HINTS, ROLE_KEYWORDS


def score_link(u: str) -> int:
    u_low = u.lower()
    score = 0
    for hint in PRIORITY_HINTS:
        if hint in u_low:
            score += 10
    if u_low.endswith(
        (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".zip", ".mp3", ".wav", ".mov", ".mp4")
    ):
        score -= 50
    return score


def detect_role(title: str, headings: str, body: str, url: str) -> tuple[str | None, int]:
    t = (title or "").lower()
    h = (headings or "").lower()
    b = (body or "").lower()
    u = (url or "").lower()

    def score_for_keywords(kws: list[str]) -> int:
        score = 0
        if any(k in t for k in kws):
            score += 40
        if any(k in h for k in kws):
            score += 25
        if any(k in u for k in kws):
            score += 15
        body_hits = sum(1 for k in kws if k in b)
        score += min(body_hits, 3) * 8
        if any(p in u for p in ("/team", "/staff", "/about", "/contact", "/roster", "/management")):
            score += 5
        if any(p in u for p in ("/blog", "/news", "/press", "/article")):
            score -= 10
        if score < 0:
            score = 0
        if score > 100:
            score = 100
        return score

    best = None
    best_score = 0
    for role, kws in ROLE_KEYWORDS.items():
        score = score_for_keywords(kws)
        if score > best_score:
            best_score = score
            best = role
    if best_score == 0:
        return None, 0
    return best, best_score


def library_confidence(title: str, headings: str, body: str, url: str) -> int:
    t = (title or "").lower()
    h = (headings or "").lower()
    b = (body or "").lower()
    u = (url or "").lower()
    score = 0
    for kw in LIBRARY_KEYWORDS:
        if kw in t:
            score += 25
        if kw in h:
            score += 20
        if kw in u:
            score += 15
        if kw in b:
            score += 8
    if any(p in u for p in ("/catalog", "/library", "/licensing", "/production-music")):
        score += 10
    if any(p in u for p in BLOG_PATH_HINTS):
        score -= 30
    if not any(k in t for k in LIBRARY_KEYWORDS) and not any(k in h for k in LIBRARY_KEYWORDS):
        score = min(score, 40)
    if score < 0:
        score = 0
    if score > 100:
        score = 100
    return score


def derive_company_name(title: str, url: str) -> str | None:
    from urllib.parse import urlparse

    from leadfinder.utils import normalize_netloc

    try:
        host = normalize_netloc(urlparse(url).netloc)
        return host or None
    except Exception:
        return None
