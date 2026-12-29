"""CLI entrypoint and compatibility facade for the leadfinder package.

Implementation lives in ``leadfinder/``. This module re-exports the public
symbols that tests and scripts historically imported from ``run``.
"""

from __future__ import annotations

from leadfinder.config import (  # noqa: F401
    ALLOW_EXTERNAL_DOMAINS,
    AWS_REGION,
    BRAVE_API_KEY,
    DEDUPE_BY_DOMAIN,
    DEDUPE_FOR_FORMS,
    DISCO_PORTFOLIO_LINK,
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
    DOMAIN_LAST_REQUEST,
    DOMAIN_PAGES,
    DYNAMODB_ENDPOINT_URL,
    EXPORT_LEADS_FILE,
    LEADS_TABLE,
    LIBRARIES_ONLY,
    MAX_LEADS_PER_RUN,
    MAX_LINKS_PER_PAGE,
    MAX_PAGES_PER_DOMAIN,
    MAX_PAGES_PER_RUN,
    MIN_LIBRARY_CONFIDENCE,
    MIN_ROLE_CONFIDENCE,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    OPENAI_SEARCH_MODEL,
    PAGES_TABLE,
    QUEUE_ENABLED,
    QUEUE_MODE,
    REQUEST_TIMEOUT,
    REQUIRE_SAME_DOMAIN_FORM,
    SERPER_API_KEY,
    SKIP_CONTACTED_DOMAINS,
    SLEEP_BETWEEN_REQUESTS,
    SQS_MAX_MESSAGES,
    SQS_MESSAGE_GROUP_ID,
    SQS_QUEUE_URL,
    SQS_VISIBILITY_TIMEOUT,
    SQS_WAIT_SECONDS,
    USER_AGENT,
    VISITED_CACHE_ENABLED,
    VISITED_CACHE_TABLE,
    VISITED_CACHE_TTL_HOURS,
    dynamodb,
    leads_table,
    pages_table,
    session,
    visited_table,
)
from leadfinder.constants import (  # noqa: F401
    BLOCKED_DISCOVERY_DOMAINS,
    BLOCKED_EMAIL_DOMAIN_SUFFIXES,
    BLOCKED_EMAIL_DOMAINS,
    BLOCKED_EMAIL_SUBSTRINGS,
    BLOCKED_LIBRARY_DOMAINS,
    BLOG_PATH_HINTS,
    COMMON_CONTACT_PATHS,
    CONTACT_HINTS,
    EMAIL_RE,
    LIBRARY_KEYWORDS,
    OBFUSCATED_EMAIL_PATTERNS,
    PLACEHOLDER_EMAIL_DOMAINS,
    PLACEHOLDER_EMAIL_LOCALPARTS,
    PRIORITY_HINTS,
    ROLE_KEYWORDS,
)
from leadfinder.crawl import crawl_one, detect_contact, extract_links, fetch  # noqa: F401
from leadfinder.discovery import (  # noqa: F401
    brave_search_urls,
    bump_provider_usage,
    discover_seed_urls,
    discovery_providers,
    extract_openai_output_text,
    extract_openai_urls,
    load_discovery_state,
    load_queries,
    openai_search_urls,
    provider_quota_available,
    save_discovery_state,
    serper_search_urls,
)
from leadfinder.email_filters import is_candidate_email, normalize_email  # noqa: F401
from leadfinder.extract import (  # noqa: F401
    build_draft,
    extract_emails_from_soup,
    find_mailtos,
    pick_contact_link,
)
from leadfinder.pipeline import load_seeds, main  # noqa: F401
from leadfinder.queue import SqsQueue, queue_enabled  # noqa: F401
from leadfinder.scoring import (  # noqa: F401
    derive_company_name,
    detect_role,
    library_confidence,
    score_link,
)
from leadfinder.storage import (  # noqa: F401
    append_lead_export,
    is_lead_skipped,
    safe_put_pages,
    safe_upsert_lead,
    should_skip_cached,
)
from leadfinder.utils import (  # noqa: F401
    domain_ok,
    host_in_set,
    is_blocked_domain,
    is_blog_url,
    is_http_url,
    normalize_netloc,
    normalize_url,
    now_iso,
    parse_iso,
    sha_id,
    strip_tracking_params,
    utc_now,
)

if __name__ == "__main__":
    main()
