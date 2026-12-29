"""Page fetching, link extraction, contact detection, and per-URL crawl."""

from __future__ import annotations

import time
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from leadfinder.config import (
    ALLOW_EXTERNAL_DOMAINS,
    DEDUPE_BY_DOMAIN,
    DEDUPE_FOR_FORMS,
    DOMAIN_LAST_REQUEST,
    DOMAIN_PAGES,
    LIBRARIES_ONLY,
    MAX_LINKS_PER_PAGE,
    MAX_PAGES_PER_DOMAIN,
    MIN_LIBRARY_CONFIDENCE,
    MIN_ROLE_CONFIDENCE,
    REQUEST_TIMEOUT,
    REQUIRE_SAME_DOMAIN_FORM,
    SLEEP_BETWEEN_REQUESTS,
    session,
)
from leadfinder.constants import COMMON_CONTACT_PATHS
from leadfinder.email_filters import normalize_email
from leadfinder.extract import build_draft, extract_emails_from_soup, pick_contact_link
from leadfinder.scoring import derive_company_name, detect_role, library_confidence, score_link
from leadfinder.storage import (
    append_lead_export,
    is_lead_skipped,
    safe_put_pages,
    safe_upsert_lead,
    should_skip_cached,
)
from leadfinder.utils import (
    is_blocked_domain,
    is_blog_url,
    is_http_url,
    normalize_netloc,
    normalize_url,
    now_iso,
    sha_id,
)


def fetch(url: str) -> str | None:
    url = normalize_url(url)
    try:
        if should_skip_cached(url):
            return None
        netloc = normalize_netloc(urlparse(url).netloc)
        if MAX_PAGES_PER_DOMAIN > 0 and netloc:
            count = DOMAIN_PAGES.get(netloc, 0)
            if count >= MAX_PAGES_PER_DOMAIN:
                return None
            DOMAIN_PAGES[netloc] = count + 1

        last = DOMAIN_LAST_REQUEST.get(netloc, 0.0)
        elapsed = time.time() - last
        if elapsed < SLEEP_BETWEEN_REQUESTS:
            time.sleep(SLEEP_BETWEEN_REQUESTS - elapsed)
        DOMAIN_LAST_REQUEST[netloc] = time.time()

        r = session.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        safe_put_pages(
            {
                "page_url": url,
                "last_crawled": now_iso(),
                "status_code": int(r.status_code),
            }
        )
        if r.status_code != 200:
            return None
        return r.text
    except Exception as e:
        safe_put_pages(
            {
                "page_url": url,
                "last_crawled": now_iso(),
                "status_code": -1,
                "error": str(e)[:300],
            }
        )
        print(f"Fetch failed: {url} -> {e}")
        return None


def extract_links(base_url: str, soup: BeautifulSoup, seed_netloc: str) -> list[str]:
    links = []
    for a in soup.select("a[href]"):
        href = (a.get("href") or "").strip()
        if not href:
            continue
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue

        u = normalize_url(urljoin(base_url, href))
        if not is_http_url(u):
            continue
        if LIBRARIES_ONLY and is_blog_url(u):
            continue

        try:
            netloc = normalize_netloc(urlparse(u).netloc)
        except Exception:
            netloc = ""

        if not ALLOW_EXTERNAL_DOMAINS and seed_netloc and netloc and netloc != seed_netloc:
            continue

        if score_link(u) < -10:
            continue

        links.append(u)

    links = list(dict.fromkeys(links))
    links.sort(key=score_link, reverse=True)
    return links[:MAX_LINKS_PER_PAGE]


def detect_contact(page_url: str, html: str) -> tuple[str | None, str | None, str | None]:
    """
    Returns: (contact_type, email, contact_url)
    contact_type: "email" | "form" | None
    """
    soup = BeautifulSoup(html, "html.parser")

    emails = extract_emails_from_soup(soup)
    if emails:
        return "email", emails[0], page_url

    contact_url = pick_contact_link(page_url, soup)
    if contact_url:
        html2 = fetch(contact_url)
        if html2:
            soup2 = BeautifulSoup(html2, "html.parser")
            emails2 = extract_emails_from_soup(soup2)
            if emails2:
                return "email", emails2[0], contact_url
        return "form", None, contact_url

    base = f"{urlparse(page_url).scheme}://{urlparse(page_url).netloc}"
    for path in COMMON_CONTACT_PATHS:
        guess = normalize_url(base + path)
        html3 = fetch(guess)
        if not html3:
            continue
        soup3 = BeautifulSoup(html3, "html.parser")
        emails3 = extract_emails_from_soup(soup3)
        if emails3:
            return "email", emails3[0], guess
        return "form", None, guess

    return None, None, None


def crawl_one(
    url: str,
    seed_url: str,
    visited: set[str],
    leads_seen: set[str],
    enqueue_fn,
) -> tuple[int, int]:
    url = normalize_url(url)
    if not url:
        return 0, 0
    if url in visited:
        return 0, 0
    visited.add(url)

    seed_netloc = normalize_netloc(urlparse(seed_url).netloc)

    html = fetch(url)
    if not html:
        return 0, 0

    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    headings = " ".join(h.get_text(" ", strip=True) for h in soup.select("h1, h2, h3"))[:1000]
    page_text = soup.get_text(" ", strip=True)[:5000]
    role, role_conf = detect_role(title, headings, page_text, url)
    lib_conf = library_confidence(title, headings, page_text, url)

    contact_type, email, contact_url = detect_contact(url, html)
    company_name = derive_company_name(title, url)

    leads_saved = 0
    if contact_type in ("email", "form"):
        if email:
            lead_key = normalize_email(email)
        elif contact_url:
            lead_key = normalize_url(contact_url)
        else:
            lead_key = normalize_url(url)
        if email:
            lead_domain = normalize_netloc(email.split("@", 1)[1])
        else:
            lead_domain = normalize_netloc(urlparse(contact_url or url).netloc)
        if (DEDUPE_FOR_FORMS and contact_type == "form" and lead_domain) or (
            DEDUPE_BY_DOMAIN and lead_domain
        ):
            lead_id = sha_id(f"lead_domain:{lead_domain}")
        else:
            lead_id = sha_id(lead_key)
        if not is_lead_skipped(lead_id, lead_domain) and lead_id not in leads_seen:
            allowed = True
            if email:
                lead_host = lead_domain
            else:
                lead_host = lead_domain
            if is_blocked_domain(lead_host):
                allowed = False
            if contact_type == "form" and REQUIRE_SAME_DOMAIN_FORM:
                contact_host = normalize_netloc(urlparse(contact_url or url).netloc)
                source_host = normalize_netloc(urlparse(url).netloc)
                if contact_host and source_host and contact_host != source_host:
                    allowed = False
            if MIN_ROLE_CONFIDENCE > 0 and int(role_conf or 0) < MIN_ROLE_CONFIDENCE:
                allowed = False
            if LIBRARIES_ONLY and lib_conf < MIN_LIBRARY_CONFIDENCE:
                allowed = False
            if allowed:
                item = {
                    "lead_id": lead_id,
                    "email": email,
                    "contact_type": contact_type,
                    "contact_url": contact_url,
                    "lead_domain": lead_domain,
                    "company_name": company_name,
                    "role": role or "unknown",
                    "role_confidence": int(role_conf or 0),
                    "library_confidence": int(lib_conf or 0),
                    "source_url": url,
                    "status": "new",
                    "draft_message": build_draft(role),
                }
                safe_upsert_lead(item)
                append_lead_export(item)
                leads_seen.add(lead_id)
                leads_saved = 1
                if email:
                    print(f"Lead saved: {role} email {email}")
                else:
                    print(f"Lead saved: {role} form {contact_url}")

    links = extract_links(url, soup, seed_netloc)
    for nxt in links:
        if nxt not in visited:
            enqueue_fn(nxt, seed_url)

    return leads_saved, 1
