"""Static keyword lists, domain blocklists, and regex patterns."""

from __future__ import annotations

import re

BLOCKED_EMAIL_DOMAINS = {
    "sentry.io",
    "ingest.sentry.io",
    "cloudflare.com",
    "wix.com",
    "wixpress.com",
    "sentry.wixpress.com",
    "sentry-next.wixpress.com",
    "squarespace.com",
    "wordpress.com",
    "privacy-protection.com",
    "domainsbyproxy.com",
    "whoisprivacyservice.com",
    "example.com",
    "example.org",
    "example.net",
    "domain.com",
    "reddit.com",
    "error-tracking.reddit.com",
}

BLOCKED_DISCOVERY_DOMAINS = {
    "linkedin.com",
    "wikipedia.org",
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "twitter.com",
    "x.com",
    "reddit.com",
    "pitchfork.com",
    "newyorker.com",
    "rollingstone.com",
    "billboard.com",
    "variety.com",
    "hollywoodreporter.com",
    "complex.com",
    "tmz.com",
    "genius.com",
    "thefader.com",
}

BLOCKED_LIBRARY_DOMAINS = {
    "unitedmasters.com",
    "stage32.com",
    "rostr.cc",
    "reverbnation.com",
    "hotnewhiphop.com",
    "hypem.com",
    "musicconnection.com",
    "youtube.com",
    "millennialmind.co",
    "omarimc.com",
}

PLACEHOLDER_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "domain.com",
}

PLACEHOLDER_EMAIL_LOCALPARTS = {
    "user",
    "email",
    "emails",
    "filler",
    "test",
    "testing",
}

BLOCKED_EMAIL_DOMAIN_SUFFIXES = (
    ".before",
    ".having",
    ".facilitates",
    ".once",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".webp",
    ".pdf",
    ".zip",
)

BLOG_PATH_HINTS = (
    "/blog",
    "/news",
    "/press",
    "/article",
    "/interview",
    "/review",
    "/podcast",
    "/magazine",
)

LIBRARY_KEYWORDS = [
    "music library",
    "library music",
    "production music",
    "production library",
    "sync licensing",
    "music licensing",
    "royalty-free",
    "royalty free",
    "catalog",
    "music catalog",
    "library catalog",
    "license music",
]

BLOCKED_EMAIL_SUBSTRINGS = [
    ".ingest.",
    "noreply@",
    "no-reply@",
    "donotreply@",
    "do-not-reply@",
]

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)

OBFUSCATED_EMAIL_PATTERNS = [
    re.compile(
        r"([A-Z0-9._%+-]+)\s*(?:@|\(at\)|\[at\]|\sat\s)\s*([A-Z0-9.-]+)\s*(?:\.|\(dot\)|\[dot\]|\sdot\s)\s*([A-Z]{2,})",
        re.I,
    ),
]

ROLE_KEYWORDS = {
    "music_supervisor": ["music supervisor", "music supervision", "supervisor of music"],
    "publisher": ["publisher", "publishing", "licensing", "sync"],
    "producer": ["producer", "music producer", "beat maker", "composer"],
    "songwriter": ["songwriter"],
    "artist": ["artist", "rapper", "singer", "vocalist"],
}

PRIORITY_HINTS = [
    "contact",
    "about",
    "team",
    "staff",
    "directory",
    "people",
    "roster",
    "management",
    "agency",
    "bio",
    "speaker",
    "panel",
    "press",
    "epk",
    "booking",
    "licensing",
    "sync",
    "music-supervision",
    "submit",
    "submissions",
]

CONTACT_HINTS = (
    "contact",
    "about",
    "team",
    "staff",
    "directory",
    "people",
    "roster",
    "management",
    "agency",
    "licensing",
    "sync",
    "submit",
    "inquiry",
    "booking",
    "press",
    "epk",
)

COMMON_CONTACT_PATHS = (
    "/contact",
    "/contact-us",
    "/about",
    "/team",
    "/roster",
    "/artists",
    "/submit",
    "/submissions",
    "/licensing",
    "/sync",
    "/booking",
    "/management",
)
