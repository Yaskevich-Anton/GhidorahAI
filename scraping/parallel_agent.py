import asyncio
import os
import logging
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel

from browser_use import Agent, BrowserSession, Controller
from scraping.brouser_use_agent import llms_list

load_dotenv()

logger = logging.getLogger(__name__)


class FormFilling(BaseModel):
    sucsess_status: bool
    missed_fields: bool
    comment: str


controller = Controller(output_model=FormFilling)


class ParallelAgent:
    def __init__(self, llm_name: str):
        if llm_name not in llms_list:
            raise ValueError(f"Invalid LLM name: {llm_name}")
        self.llm = llms_list[llm_name]

    async def run_single_agent_with_managed_session(self, task: str) -> Optional[FormFilling]:
        browser_session = None
        try:
            browser_session = BrowserSession(
                executable_path=os.getenv("BROWSER_PATH"),
                user_data_dir=None,
                headless=False,
                keep_alive=True,
            )
            await browser_session.start()

            agent = Agent(
                task=task,
                llm=self.llm,
                browser_session=browser_session,
                controller=controller,
                max_actions_per_step=1,
            )

            result = await agent.run()
            return result.final_result()

        except Exception as e:
            logger.error(f"Error during task execution '{task[:30]}...': {e}")
            return e

        finally:
            if browser_session:
                logger.info(f"Closing browser session for task '{task[:30]}...'")
                await browser_session.kill()

    async def run(self, task_template: str, companies: list[tuple[str, str]]) -> list[dict]:
        tasks = []
        for company_name, company_link in companies:
            task = task_template.format(link=company_link)
            tasks.append(self.run_single_agent_with_managed_session(task))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        final_results = []
        for i, res in enumerate(results):
            company_name = companies[i][0]
            if isinstance(res, Exception):
                logger.warning(f"Task for company '{company_name}' failed: {res}")
                final_results.append({"company": company_name, "result": f"ERROR: {res}"})
            else:
                final_results.append({"company": company_name, "result": res})

        return final_results
