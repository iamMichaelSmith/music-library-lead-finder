"""Environment-driven configuration and shared AWS/HTTP clients."""

from __future__ import annotations

import os

import boto3
import requests
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
LEADS_TABLE = os.getenv("LEADS_TABLE", "MusicLibraryLeads")
PAGES_TABLE = os.getenv("PAGES_TABLE", "MusicLibraryPages")
DYNAMODB_ENDPOINT_URL = os.getenv("DYNAMODB_ENDPOINT_URL")

USER_AGENT = os.getenv("USER_AGENT", "MusicLibraryLeadFinder/1.0")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "20"))
SLEEP_BETWEEN_REQUESTS = float(os.getenv("SLEEP_BETWEEN_REQUESTS", "2.0"))
MAX_PAGES_PER_RUN = int(os.getenv("MAX_PAGES_PER_RUN", "60"))
MAX_LEADS_PER_RUN = int(os.getenv("MAX_LEADS_PER_RUN", "0"))
MAX_PAGES_PER_DOMAIN = int(os.getenv("MAX_PAGES_PER_DOMAIN", "10"))
MAX_LINKS_PER_PAGE = int(os.getenv("MAX_LINKS_PER_PAGE", "40"))
ALLOW_EXTERNAL_DOMAINS = os.getenv("ALLOW_EXTERNAL_DOMAINS", "false").lower() in (
    "1",
    "true",
    "yes",
)
EXPORT_LEADS_FILE = os.getenv("EXPORT_LEADS_FILE", "").strip()
REQUIRE_SAME_DOMAIN_FORM = os.getenv("REQUIRE_SAME_DOMAIN_FORM", "1").strip() == "1"
MIN_ROLE_CONFIDENCE = int(os.getenv("MIN_ROLE_CONFIDENCE", "0"))
LIBRARIES_ONLY = os.getenv("LIBRARIES_ONLY", "0").strip() == "1"
MIN_LIBRARY_CONFIDENCE = int(os.getenv("MIN_LIBRARY_CONFIDENCE", "60"))

VISITED_CACHE_ENABLED = os.getenv("VISITED_CACHE_ENABLED", "1").strip() == "1"
VISITED_CACHE_TABLE = os.getenv("VISITED_CACHE_TABLE", PAGES_TABLE)
VISITED_CACHE_TTL_HOURS = float(os.getenv("VISITED_CACHE_TTL_HOURS", "0"))

DISCOVERY_ENABLED = os.getenv("DISCOVERY_ENABLED", "0").strip() == "1"
DISCOVERY_PROVIDER = os.getenv("DISCOVERY_PROVIDER", "brave").strip().lower()
DISCOVERY_PROVIDERS = os.getenv("DISCOVERY_PROVIDERS", "").strip().lower()
DISCOVERY_QUERIES_FILE = os.getenv("DISCOVERY_QUERIES_FILE", "queries.txt")
DISCOVERY_MAX_URLS = int(os.getenv("DISCOVERY_MAX_URLS", "50"))
DISCOVERY_PER_QUERY = int(os.getenv("DISCOVERY_PER_QUERY", "10"))
DISCOVERY_BATCH_SIZE = int(os.getenv("DISCOVERY_BATCH_SIZE", "50"))
DISCOVERY_STATE_FILE = os.getenv("DISCOVERY_STATE_FILE", "discovery_state.json")
DISCOVERY_DAILY_QUERY_LIMIT_BRAVE = int(os.getenv("DISCOVERY_DAILY_QUERY_LIMIT_BRAVE", "2000"))
DISCOVERY_DAILY_QUERY_LIMIT_SERPER = int(os.getenv("DISCOVERY_DAILY_QUERY_LIMIT_SERPER", "2500"))
DISCOVERY_DAILY_QUERY_LIMIT_OPENAI = int(os.getenv("DISCOVERY_DAILY_QUERY_LIMIT_OPENAI", "500"))

BRAVE_API_KEY = os.getenv("BRAVE_API_KEY", "")
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_SEARCH_MODEL = os.getenv("OPENAI_SEARCH_MODEL", "gpt-4o-mini").strip()
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
DISCO_PORTFOLIO_LINK = os.getenv("DISCO_PORTFOLIO_LINK", "").strip()

QUEUE_ENABLED = os.getenv("QUEUE_ENABLED", "0").strip() == "1"
QUEUE_MODE = os.getenv("QUEUE_MODE", "local").strip().lower()
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL", "").strip()
SQS_MAX_MESSAGES = int(os.getenv("SQS_MAX_MESSAGES", "5"))
SQS_WAIT_SECONDS = int(os.getenv("SQS_WAIT_SECONDS", "10"))
SQS_VISIBILITY_TIMEOUT = int(os.getenv("SQS_VISIBILITY_TIMEOUT", "30"))
SQS_MESSAGE_GROUP_ID = os.getenv("SQS_MESSAGE_GROUP_ID", "leadbot").strip()
SKIP_CONTACTED_DOMAINS = os.getenv("SKIP_CONTACTED_DOMAINS", "1").strip() == "1"
DEDUPE_BY_DOMAIN = os.getenv("DEDUPE_BY_DOMAIN", "0").strip() == "1"
DEDUPE_FOR_FORMS = os.getenv("DEDUPE_FOR_FORMS", "1").strip() == "1"

dynamodb = boto3.resource(
    "dynamodb",
    region_name=AWS_REGION,
    endpoint_url=DYNAMODB_ENDPOINT_URL or None,
)
leads_table = dynamodb.Table(LEADS_TABLE)
pages_table = dynamodb.Table(PAGES_TABLE)
visited_table = dynamodb.Table(VISITED_CACHE_TABLE)

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})

DOMAIN_LAST_REQUEST: dict[str, float] = {}
DOMAIN_PAGES: dict[str, int] = {}
