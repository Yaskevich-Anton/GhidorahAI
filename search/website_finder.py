import logging
import time
import requests

from urllib.parse import parse_qs, unquote, urlparse
from bs4 import BeautifulSoup

from scraping.company import CompanyList
from config.config import HARDCODED_COMPANY_WEBSITES
from config.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

DUCKDUCKGO_HTML_URL = "https://html.duckduckgo.com/html/"
USER_AGENT = "Mozilla/5.0"
SEARCH_DELAY_SECONDS = 2


def search_duckduckgo(company_name: str) -> str:
    """
    Searches DuckDuckGo for the official website of a company.
    """
    query = f"{company_name} IT company official website"
    url = f"{DUCKDUCKGO_HTML_URL}?q={query}"
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        result = soup.find("a", class_="result__a")
        if result and result.get("href"):
            return extract_real_url(result["href"])
        else:
            logger.warning("No link found in search results for %s", company_name)

    except Exception as e:
        logger.error("Search failed for %s: %s", company_name, e, exc_info=True)

    return "Not found"


def extract_real_url(duckduckgo_link: str) -> str:
    """
    Extracts the actual URL from DuckDuckGo redirect format.
    """
    parsed = urlparse(duckduckgo_link)
    query = parse_qs(parsed.query)
    real_url = query.get("uddg", [""])[0]
    return unquote(real_url)


def get_company_sites(company_list: CompanyList) -> list[tuple[str, str]]:
    """
    For each company, return either a hardcoded website or perform a DuckDuckGo search.
    """
    results = []

    for name in company_list.get_names():
        logger.info("Looking up website for: %s", name)

        site = HARDCODED_COMPANY_WEBSITES.get(name)
        if not site:
            site = search_duckduckgo(name)
            time.sleep(SEARCH_DELAY_SECONDS)

        results.append((name, site))

    logger.info("Website lookup completed for %d companies", len(results))
    return results
