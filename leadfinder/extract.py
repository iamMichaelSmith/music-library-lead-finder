"""Contact signal extraction and outreach draft helpers."""

from __future__ import annotations

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from leadfinder.config import DISCO_PORTFOLIO_LINK
from leadfinder.constants import CONTACT_HINTS, EMAIL_RE, OBFUSCATED_EMAIL_PATTERNS
from leadfinder.email_filters import is_candidate_email
from leadfinder.utils import normalize_url


def find_mailtos(soup: BeautifulSoup) -> list[str]:
    emails = set()
    for a in soup.select("a[href^='mailto:']"):
        href = a.get("href", "")
        addr = href.replace("mailto:", "").split("?")[0].strip().lower()
        if addr and is_candidate_email(addr):
            emails.add(addr)
    return sorted(emails)


def extract_emails_from_soup(soup: BeautifulSoup) -> list[str]:
    emails = set()

    for e in find_mailtos(soup):
        emails.add(e)

    for e in EMAIL_RE.findall(str(soup)):
        e = (e or "").strip().lower()
        if is_candidate_email(e):
            emails.add(e)

    text = soup.get_text(" ", strip=True)
    for pat in OBFUSCATED_EMAIL_PATTERNS:
        for m in pat.findall(text):
            if len(m) == 3:
                e = f"{m[0]}@{m[1]}.{m[2]}".strip().lower()
                if is_candidate_email(e):
                    emails.add(e)

    return sorted(emails)


def pick_contact_link(base_url: str, soup: BeautifulSoup) -> str | None:
    for a in soup.select("a[href]"):
        href = (a.get("href") or "").strip()
        if not href:
            continue
        url = urljoin(base_url, href)
        path = urlparse(url).path.lower()
        if any(h in path for h in CONTACT_HINTS):
            return normalize_url(url)
    return None


def build_draft(role: str | None) -> str:
    if role in ("music_supervisor", "publisher"):
        disco_line = "Our DISCO portfolio link here: [DISCO PORTFOLIO LINK]\n\n"
        if DISCO_PORTFOLIO_LINK:
            disco_line = f"Our DISCO portfolio link here: {DISCO_PORTFOLIO_LINK}\n\n"
        return (
            "Hi\n\n"
            "I came across your profile online and wanted to reach out from Blak Marigold Studio.\n\n"
            "I know you are busy so I will keep it quick. We support sync teams with clean deliverables, fast turnarounds, and "
            "alternate mixes when you need options for picture. We also handle mixing, mastering, and production in house when a track "
            "needs finishing.\n\n"
            + disco_line
            + "If you can share what styles or briefs you are covering lately, I can send a short list of tracks that fit and the exact "
            "deliverables available.\n\n"
            "Best\n"
            "Blak Marigold Studio\n"
            "BlakMarigold.com\n"
        )

    return (
        "Hi\n\n"
        "I came across your music profile online and wanted to reach out from Blak Marigold Studio in Austin.\n\n"
        "I know you are busy so I will keep it quick. We help artists get release ready records with mixing, mastering, and full "
        "production when needed. We have 20 plus years of experience and over 1.4 billion streams across platforms, so we take "
        "quality and turnaround seriously.\n\n"
        "If you are working on a new release, reply with a link to your best track and what you want improved. I can tell you what "
        "I would change and what it would take to get it where you want.\n\n"
        "Best\n"
        "Blak Marigold Studio\n"
        "BlakMarigold.com\n"
    )
