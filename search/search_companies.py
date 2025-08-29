from googleapiclient.discovery import build
from config.config import GOOGLE_SEARCH_API_KEY, GOOGLE_CX, PLATFORMS, DEFAULT_TEMPLATE
from config.logging_config import setup_logging
import logging

setup_logging()
logger = logging.getLogger(__name__)


def load_platforms() -> list[str]:
    """Load the list of platforms from config.py."""
    try:
        platforms = [p.strip() for p in PLATFORMS if p.strip()]
        logger.info("Loaded %d platforms from config", len(platforms))
        return platforms
    except Exception as e:
        logger.error("Failed to load platforms: %s", e)
        return []


def build_google_query(domain: str, platform: str) -> str:
    """Build a Google search query for a given domain and platform."""
    return f"site:{platform} {domain} companies"


def google_cse_links(query: str, n: int = 5) -> list[str]:
    """Query Google Custom Search and return a list of links."""
    service = build("customsearch", "v1", developerKey=GOOGLE_SEARCH_API_KEY)
    try:
        res = service.cse().list(q=query, cx=GOOGLE_CX, num=n, gl="us").execute()
        links = [item["link"] for item in res.get("items", [])]
        logger.info("Query: %s → %d links", query, len(links))
        return links
    except Exception as e:
        logger.error("Google CSE query failed: %s", e)
        return []


def collect_results(domain: str) -> dict:
    """Collect links for a given domain across all platforms."""
    platforms = load_platforms()
    aggregated = {"domain": domain, "results": []}

    for platform in platforms:
        query = build_google_query(domain, platform)
        links = google_cse_links(query, 1)

        aggregated["results"].append({
            "platform": platform,
            "query": query,
            "links": links
        })

    return aggregated


def collect_all_links(data: dict) -> list[str]:
    """Extract and deduplicate all links from the aggregated result."""
    out: list[str] = []
    seen = set()
    for item in data.get("results", []):
        for url in item.get("links", []):
            if url not in seen:
                seen.add(url)
                out.append(url)
    return out

def task_template(base_template: str, sender: dict, slots: dict) -> str:
    merged = {**DEFAULT_TEMPLATE, **sender, **slots}

    safe_template = base_template.format(
        link="{link}",
        name=merged["name"],
        company=merged["company"],
        email=merged["email"],
        phone=merged["phone"],
        project_type=merged["project type"],
        industry=merged["industry"],
        budget=merged["budget"],
        region=merged["region"],
        platforms=merged["platforms"],
    )
    return safe_template
