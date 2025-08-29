import json
import re
import openai
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from config.config import BOT_TOKEN, OPENAI_API_KEY

openai.api_key = OPENAI_API_KEY
conversation_histories = {}
chat_states = {}
collected_slots = {}
confirmed_slots_future = None


logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def get_chatgpt_response_with_context(chat_id: int, prompt: str, model: str = "gpt-4o") -> str:
    try:
        if chat_id not in conversation_histories:
            conversation_histories[chat_id] = [
                {
                    "role": "system",
                    "content": (
                        "You are a precise assistant designed to gather information about a client's project.\n"
                        "Then ask 5-6 questions to determine the slots:\n"
                        "1. Project type (e.g., mobile app, web service, online store -- convert specific mentions like 'online store' to project type 'web service').\n"
                        "2. Industry or domain (e.g., fintech, education, fashion).\n"
                        "3. Budget.\n"
                        "4. Region (where the project will be used).\n"
                        "5. Platforms (iOS, Android, desktop, etc.).\n"
                        "Explain terms if the user asks.\n"
                        "Operate within the company's scope; for off-topic questions, respond that it's beyond your capabilities.\n"
                        "Format slots as 'key: value'.\n"
                        "Once all slots are collected, MANDATORILY send them to the user for confirmation with the text: 'Please confirm that these slots are correct, or suggest changes. To confirm, write (confirm), and below, list all the data you collected, for example:'\n"
                        "Great, here are the slots based on your responses:\n"
                        "1. Project type: web service.\n"
                        "2. Industry: HR technologies -- platform for recruitment and employee evaluation.\n"
                        "3. Budget: approximately $15,000.\n"
                        "4. Region: USA and Canada.\n"
                        "5. Platforms: web (desktop + mobile browsers), mobile app (iOS, Android) planned later.\n"
                        "Please confirm that these slots are correct, or suggest changes.\n"
                        "If the user wants to change slots, assist them and request confirmation again with the text 'Please confirm that these slots are correct...' with updated data.\n"
                        "IMPORTANT: If the user confirms slots by writing anything like 'yes', 'confirm', '(confirm)', 'all correct', etc., RESPOND ONLY WITH THE SINGLE WORD 'confirm' WITHOUT ANY OTHER TEXT."
                    )
                }
            ]

        history = conversation_histories[chat_id]
        history.append({"role": "user", "content": prompt})

        if len(history) > 30:
            system_message = history[0]
            history = [system_message] + history[-29:]
            conversation_histories[chat_id] = history

        response = openai.chat.completions.create(
            model=model,
            messages=history
        )
        reply_content = response.choices[0].message.content
        history.append({"role": "assistant", "content": reply_content})
        logger.info(
            f"Received response from ChatGPT for chat_id={chat_id}: {reply_content[:100]}...")
        return reply_content
    except Exception as e:
        logger.error(f"Error during API request: {e}", exc_info=True)
        return "An error occurred while processing the request. Please try again later."


async def start_command(update: Update, context):
    chat_id = update.effective_chat.id
    user = update.effective_user

    chat_states[chat_id] = "collecting_slots"
    collected_slots[chat_id] = {}

    if chat_id in conversation_histories:
        conversation_histories.pop(chat_id)

    await context.bot.send_message(
        chat_id=chat_id,
        text=f"Hello, {user.first_name}! I'm a bot ready to help. Tell me what you want to create, and I'll ask clarifying questions!"
    )
    logger.info(f"New conversation started with user {user.id} in chat {chat_id}")


async def handle_message(update: Update, context):
    chat_id = update.effective_chat.id
    user_text = update.message.text.strip()

    if not user_text:
        await context.bot.send_message(chat_id=chat_id, text="Please write something.")
        return

    if len(user_text) > 1000:
        await context.bot.send_message(chat_id=chat_id,
                                       text="The message is too long. Please shorten it to 1000 characters.")
        return

    if chat_id not in chat_states:
        chat_states[chat_id] = "collecting_slots"
        collected_slots[chat_id] = {}

    current_state = chat_states[chat_id]
    logger.info(f"Processing message for chat_id={chat_id}, state={current_state}")

    if current_state == "transferred":
        await context.bot.send_message(
            chat_id=chat_id,
            text="Your request is already being processed. If you want to start a new request, please use the /start command."
        )
        return

    reply = get_chatgpt_response_with_context(chat_id, user_text)

    if reply.strip().lower() == "confirm" and current_state == "finished":
        chat_states[chat_id] = "transferred"
        slots_text = "\n".join(
            [f"{i}. {key.capitalize()}: {value}" for i, (key, value) in enumerate(collected_slots[chat_id].items(), 1)])
        final_reply = f"Thank you for confirmation! The slots have been forwarded to specialists, please wait for a response.\n\n{slots_text}"
        slots_json = json.dumps(collected_slots[chat_id], ensure_ascii=False, indent=4)
        logger.info(f"Slots confirmed for chat_id={chat_id}: {slots_json}")

        global confirmed_slots_future
        if confirmed_slots_future and not confirmed_slots_future.done():
            confirmed_slots_future.set_result((chat_id, slots_json))

        result = save_slots_json(chat_id, slots_json)
        await context.bot.send_message(chat_id=chat_id, text=final_reply)
        return

    slots = parse_slots(reply)

    if current_state == "collecting_slots" and slots:
        collected_slots[chat_id].update(slots)

        if len(collected_slots[chat_id]) >= 5:
            chat_states[chat_id] = "finished"

        slots_text = "\n".join(
            [f"{i}. {key.capitalize()}: {value}" for i, (key, value) in enumerate(collected_slots[chat_id].items(), 1)])
        additional_note = "\nSome data is still missing. Please provide more details." if len(
            collected_slots[chat_id]) < 5 else ""

        custom_reply = f"Here's what I've collected so far:\n\n{slots_text}{additional_note}\n\n"

        if chat_states[chat_id] == "finished":
            custom_reply += "Please confirm that these slots are correct  or specify what needs to be changed."
        else:
            await context.bot.send_message(chat_id=chat_id, text=reply)
            return

        await context.bot.send_message(chat_id=chat_id, text=custom_reply)
        return
    await context.bot.send_message(chat_id=chat_id, text=reply)


def parse_slots(reply: str) -> dict:
    slots = {}
    pattern = r"(?:^|\n)(?:\d+\.\s*)?(?:(project type|industry|budget|region|platforms|design and ux|unique features)\s*:\s*([^\n]+))"

    matches = re.findall(pattern, reply, re.IGNORECASE)
    for key, value in matches:
        key = key.strip().lower()
        value = value.strip().rstrip('.')
        slots[key] = value


    logger.info(f"Extracted slots: {slots}")
    return slots


def save_slots_json(chat_id: int, slots_json: str) -> bool:
    try:
        logger.info(f"Successfully saved slots for chat_id={chat_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to save slots for chat_id={chat_id}: {e}", exc_info=True)
        return False


async def start_bot_and_collect_slots():
    if not BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not found in environment variables")

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)

    global confirmed_slots_future
    confirmed_slots_future = asyncio.get_running_loop().create_future()

    await application.initialize()
    await application.start()
    await application.updater.start_polling()

    chat_id, slots_json = await confirmed_slots_future

    await application.updater.stop()
    await application.stop()
    await application.shutdown()

    return chat_id, slots_json


def main():
    try:
        if not BOT_TOKEN or BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
            raise ValueError("TELEGRAM_BOT_TOKEN not set or has default value")

        application = Application.builder().token(BOT_TOKEN).build()
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_error_handler(error_handler)

        logger.info("Bot started. Press Ctrl+C to stop.")
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    except Exception as e:
        logger.critical(f"Failed to start bot: {e}", exc_info=True)


async def error_handler(update, context):
    logger.error(f"Update {update} caused error: {context.error}", exc_info=True)

    if update and update.effective_chat:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Sorry, an error occurred while processing your request. Please try again later."
        )


if __name__ == "__main__":
    main()
