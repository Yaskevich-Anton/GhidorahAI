import asyncio
import logging
import json
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot

from config.logging_config import setup_logging
from report.generate_google_dock import feedback_update_job
from core.orchestrator import run_pipeline
from config.config import MAX_RUN_HOURS, CHECK_INTERVAL_HOURS, BOT_TOKEN
from bot.ai_assistant import start_bot_and_collect_slots

async def main_async():
    setup_logging()
    logging.info("Launching Telegram bot to collect project slots...")

    chat_id, slots_json_str = await start_bot_and_collect_slots()
    try:
        slots = json.loads(slots_json_str)
        logging.info(f"Slots collected from bot: {slots}")
    except json.JSONDecodeError as e:
        logging.error(f"Error decoding slots JSON: {e}")
        return

    await run_pipeline(slots)

    bot = Bot(token=BOT_TOKEN)
    report_link = "https://docs.google.com/spreadsheets/d/1UM3Q3ctuxQ4sYBf6wsHWdLNd2y6Sox--PZprSNVCBrQ/edit?gid=0#gid=0"
    await bot.send_message(chat_id=chat_id, text=f"The report is ready: {report_link}")

    scheduler = AsyncIOScheduler()
    scheduler.add_job(feedback_update_job, 'interval', hours=CHECK_INTERVAL_HOURS)
    scheduler.start()

    start_time = datetime.now()
    try:
        while True:
            await asyncio.sleep(14400)
            if datetime.now() - start_time >= timedelta(hours=MAX_RUN_HOURS):
                logging.info("36 hours passed. Shutting down the system.")
                scheduler.shutdown()
                break
    except KeyboardInterrupt:
        logging.info("Interrupted by user. Shutting down.")
        scheduler.shutdown()

def main():
    asyncio.run(main_async())

if __name__ == "__main__":
    main()
