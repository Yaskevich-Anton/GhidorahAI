import os

from browser_use import Agent, BrowserSession, Controller
from scraping.company import CompanyShapeList
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from browser_use.llm.openai.chat import ChatOpenAI

load_dotenv()

llms_list = {
    "gemini": ChatGoogleGenerativeAI(model="gemini-2.5-flash"),
    "gemini-lite": ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite"),
    "gpt-4o-mini": ChatOpenAI(model="gpt-4o-mini"),
    "gpt-4o": ChatOpenAI(model="gpt-4o"),
    "gpt-4.1": ChatOpenAI(model="gpt-4.1"),
}


browser_session = BrowserSession(
    executable_path=os.getenv("BROWSER_PATH"),
    user_data_dir=None,
    headless=False,
    keep_alive=False,
)

controller = Controller(output_model=CompanyShapeList)

class BrowserUseAgent:
    def __init__(self, llm_name):
        self.llm = llms_list[llm_name]
        self.browser_session = browser_session
        self.controller=controller

    async def run(self, task):
        await self.browser_session.start()
        agent = Agent(
            task=task,
            llm=self.llm,
            browser_session=self.browser_session,
            controller=self.controller,
            max_actions_per_step=1
        )
        result = await agent.run()
        await self.browser_session.kill()
        return result.final_result()
    