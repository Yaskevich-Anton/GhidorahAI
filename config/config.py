"""Configuration module for API keys, services, and styling.

Handles:
- OpenAI
- Google APIs (Search, Sheets)
- Email credentials
- Styling constants
- Hardcoded company info
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# --- OpenAI Configuration ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# --- Google Search API ---
GOOGLE_SEARCH_API_KEY = os.getenv("GOOGLE_SEARCH_API_KEY")
GOOGLE_CX = os.getenv("GOOGLE_CX")

# --- Google Sheets API ---
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
DEFAULT_SHEET_NAME = 'Sheet1'
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
CREDENTIALS_PATH = os.getenv("CREDENTIALS_PATH", "creds.json")

# --- Email Credentials (used for IMAP access) ---
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_SERVER = os.getenv("EMAIL_SERVER", "imap.gmail.com")

# --- EMAIL_CHECK ---
CHECK_INTERVAL_HOURS = 5
MAX_RUN_HOURS = 36

# --- Telegram Bot ---
BOT_TOKEN = os.getenv("BOT_TOKEN")

# --- Platform file ---
#PLATFORM_FILE = os.getenv("PLATFORM_FILE", "platforms.txt")
PLATFORMS = [
    'clutch.co'
]
# --- Hardcoded company websites ---
HARDCODED_COMPANY_WEBSITES = {
    "EPAM Systems": "https://www.epam.com",
    "Globant": "https://www.globant.com",
    "Cognizant": "https://www.cognizant.com",
    "Tata Consultancy Services": "https://www.tcs.com",
    "Infosys": "https://www.infosys.com",
    "Wipro": "https://www.wipro.com",
    "Capgemini": "https://www.capgemini.com",
    "Accenture": "https://www.accenture.com",
    "HCL Technologies": "https://www.hcltech.com",
    "DXC Technology": "https://www.dxc.com",
    "SoftServe": "https://www.softserveinc.com",
    "Luxoft": "https://www.luxoft.com",
}

# --- Spreadsheet styling ---
HEADER_FONT_SIZE = 14
BODY_FONT_SIZE = 12
MIN_COLUMN_WIDTH = 150  # pixels

AUTO_RESIZE_COLUMNS = ['Services', 'Feedback Message']

STATUS_COLOR_MAP = {
    'pending':  {'backgroundColor': {'red': 1, 'green': 1, 'blue': 0}, 'textFormat': {'bold': True}},
    'ignored':  {'backgroundColor': {'red': 1, 'green': 0, 'blue': 0}, 'textFormat': {'bold': True}},
    'received': {'backgroundColor': {'red': 0, 'green': 1, 'blue': 0}, 'textFormat': {'bold': True}},
}

HEADER_BACKGROUND_COLOR = {'red': 0.2, 'green': 0.6, 'blue': 0.8}
HEADER_TEXT_COLOR       = {'red': 1,   'green': 1,    'blue': 1}

TASK_TEMPLATE = (
    "Fill out the contact form of this company {link}, "
    "Name: {name}, Company: {company}, Corporate Email: {email}, Phone: {phone}, "
    "Message: I'm interested in your services. "
    "Project Type: {project_type}; Industry: {industry}; Budget: {budget}; "
    "Region: {region}; Platforms: {platforms}."
)
DEFAULT_TEMPLATE = {
        "project_type": "Not specified",
        "industry": "General",
        "budget": "Not specified",
        "region": "Any",
        "platforms": "Any",
    }