from datetime import datetime, timedelta, timezone
from email.message import Message
import imaplib
import email

from typing import Optional
from scraping.company import Company, FeedbackStatus
from config.logging_config import setup_logging
import logging

setup_logging()
logger = logging.getLogger(__name__)

def update_pending_feedback_status(companies: list[Company], max_wait_hours: int = 48):
    now = datetime.now(timezone.utc)
    for company in companies:
        if (
            company.feedback_status == FeedbackStatus.pending
            and company.form_sent_at
            and (now - company.form_sent_at) > timedelta(hours=max_wait_hours)
        ):
            company.feedback_status = FeedbackStatus.ignored
            logger.info(
                "Feedback for company %s set to IGNORED after %d hours",
                company.name, max_wait_hours
            )


def connect_to_email(server: str, username: str, password: str) -> imaplib.IMAP4_SSL:
    logger.info("Connecting to IMAP server %s as user %s", server, username)
    mail = imaplib.IMAP4_SSL(server)
    mail.login(username, password)
    logger.info("IMAP login successful")
    return mail


def fetch_messages_from_folders(mail, folders: list[str], since_date: Optional[datetime] = None) -> list[email.message.Message]:
    all_messages = []
    imap_since = since_date.strftime("%d-%b-%Y") if since_date else None
    search_criteria = f'(SINCE "{imap_since}")' if imap_since else "ALL"

    for folder in folders:
        logger.debug("Selecting folder %s", folder)
        result, _ = mail.select(folder)
        if result != "OK":
            logger.warning("Failed to open folder %s", folder)
            continue

        logger.debug("Searching emails in %s with criteria %s", folder, search_criteria)
        result, data = mail.search(None, search_criteria)
        if result != "OK":
            logger.warning("Search error in folder %s", folder)
            continue

        email_ids = data[0].split()
        for eid in email_ids:
            res, msg_data = mail.fetch(eid, "(RFC822)")
            if res != "OK":
                logger.debug("Failed to fetch email ID %s", eid)
                continue
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
            all_messages.append(msg)

    logger.info("Fetched %d messages from folders %s", len(all_messages), folders)
    return all_messages


def get_email_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                logger.debug("Extracting text/plain part from multipart message")
                return part.get_payload(decode=True).decode(errors="ignore")
    else:
        logger.debug("Extracting body from non-multipart message")
        return msg.get_payload(decode=True).decode(errors="ignore")
    return ""


def match_company_from_email(body: str, companies: list[Company], msg: Optional[Message] = None) -> Optional[Company]:
    from_field = msg.get("From", "").lower() if msg else ""

    for company in companies:
        name_lower = company.name.lower()
        if name_lower in body.lower() or name_lower in from_field:
            logger.debug("Matched company %s by email content", company.name)
            return company
    return None


def process_emails(mail, companies: list[Company]):
    earliest = min(
        (c.form_sent_at for c in companies if c.form_sent_at),
        default=None
    )
    logger.info("Starting email processing since %s", earliest)

    folders_to_check = ["inbox", "[Gmail]/Spam"]
    messages = fetch_messages_from_folders(mail, folders_to_check, since_date=earliest)
    logger.info("Processing %d fetched messages", len(messages))

    for msg in messages:
        body = get_email_body(msg)
        matched = match_company_from_email(body, companies, msg)

        if matched:
            logger.info("Email from %s mapped to company %s", msg.get("From"), matched.name)
            matched.feedback_status = FeedbackStatus.received
            matched.feedback_message = clean_response_text(body)
        else:
            logger.warning("Could not match email. From: %s", msg.get("From"))

def clean_response_text(text: str) -> str:
    lines = text.splitlines()
    cleaned = []

    for line in lines:
        if line.strip().startswith(">"):
            continue
        if any(kw in line.lower() for kw in ["from:", "on ", "sent:", "wrote:"]):
            break
        cleaned.append(line)
    logger.debug("Cleaned response text, %d lines remain", len(cleaned))
    return "\n".join(cleaned).strip()
