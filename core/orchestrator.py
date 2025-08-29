import logging
import json
from search.search_companies import collect_results, collect_all_links, task_template
from search.website_finder import get_company_sites
from scraping.company import CompanyList, Company
from scraping.parallel_agent import ParallelAgent
from report.generate_google_dock import export_to_existing_sheet, feedback_update_job
from scraping.brouser_use_agent import BrowserUseAgent
from config.config import SPREADSHEET_ID, CREDENTIALS_PATH, TASK_TEMPLATE

browser_use_agent = BrowserUseAgent(
    llm_name="gpt-4.1",
)


async def run_pipeline(slots: dict):

    sender = {
        "name": "SIA",
        "company": "GhidorahAI",
        "email": "xyjiurah2004@gmail.com",
        "phone": "+12345678907",
    }
    normalized_slots = dict(slots)
    logging.info("Pipeline started...")

    search_data = collect_results(slots["industry"])
    links = collect_all_links(search_data)
    logging.info("Collected %d platform links", len(links))

    result = await browser_use_agent.run(
        f'go to "{links[0]}", slowly scroll down this web-site and get the info about the 1 company'
    )
    parsed_result = json.loads(result)

    company_list = CompanyList(
        companies=[Company(**c) for c in parsed_result["companies"]]
    )
    company_sites = get_company_sites(company_list)

    agent = ParallelAgent(llm_name="gpt-4.1")

    final_task_template = task_template(TASK_TEMPLATE, sender, normalized_slots)

    await agent.run(final_task_template, company_sites)

    export_to_existing_sheet(
        companies=company_list.companies,
        spreadsheet_id=SPREADSHEET_ID,
        credentials_path=CREDENTIALS_PATH
    )

    feedback_update_job()

    logging.info("Pipeline completed.")