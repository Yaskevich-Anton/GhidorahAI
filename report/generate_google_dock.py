import logging
from datetime import datetime

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

from config.config import (
    SCOPES, DEFAULT_SHEET_NAME, HEADER_FONT_SIZE, BODY_FONT_SIZE,
    MIN_COLUMN_WIDTH, AUTO_RESIZE_COLUMNS, STATUS_COLOR_MAP,
    HEADER_BACKGROUND_COLOR, HEADER_TEXT_COLOR, SPREADSHEET_ID,
    EMAIL_SERVER, EMAIL_USER, EMAIL_PASSWORD, CREDENTIALS_PATH
)
from config.logging_config import setup_logging
from scraping.company import Company, FeedbackStatus
from mail.email_handler import (
    connect_to_email,
    process_emails,
    update_pending_feedback_status
)

setup_logging()
logger = logging.getLogger(__name__)

HEADERS = [
    "Name", "Location", "Employees", "Min Budget", "Avg Hourly Rate",
    "Services", "Feedback Status", "Feedback Message", "Form Sent At"
]


def load_companies_from_sheet(
    spreadsheet_id: str,
    sheet_name: str = DEFAULT_SHEET_NAME,
    credentials_path: str = CREDENTIALS_PATH
) -> list[Company]:
    logger.info("Loading companies from sheet: %s", spreadsheet_id)
    creds = Credentials.from_service_account_file(credentials_path, scopes=SCOPES)
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()

    data_range = f"{sheet_name}!A2:{chr(ord('A') + len(HEADERS) - 1)}"
    result = sheet.values().get(spreadsheetId=spreadsheet_id, range=data_range).execute()
    rows = result.get("values", [])

    companies = []
    for idx, row in enumerate(rows, start=2):
        values = row + [''] * (len(HEADERS) - len(row))
        name, location, emp, budget, rate, services, status, message, sent_at = values

        try:
            sent_dt = datetime.fromisoformat(sent_at) if sent_at else None
        except Exception:
            logger.warning("Invalid datetime in row %d: %s", idx, sent_at)
            sent_dt = None

        companies.append(Company(
            name=name,
            location=location,
            employees=int(emp) if emp.isdigit() else 0,
            min_budget=int(budget) if budget.isdigit() else 0,
            avg_hourly_rate=float(rate) if rate.replace('.', '', 1).isdigit() else 0.0,
            services=services.split(', ') if services else [],
            feedback_status=FeedbackStatus(status) if status in FeedbackStatus.__members__.values() else FeedbackStatus.pending,
            feedback_message=message,
            form_sent_at=sent_dt
        ))

    logger.info("Loaded %d companies", len(companies))
    return companies


def export_to_existing_sheet(
    companies: list[Company],
    spreadsheet_id: str,
    sheet_name: str = DEFAULT_SHEET_NAME,
    credentials_path: str = CREDENTIALS_PATH
) -> None:
    logger.info("Exporting companies to sheet: %s", spreadsheet_id)

    creds = Credentials.from_service_account_file(credentials_path, scopes=SCOPES)
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()

    rows = [[
        c.name, c.location, c.employees, c.min_budget, c.avg_hourly_rate,
        ", ".join(c.services), c.feedback_status.value, c.feedback_message or "",
        c.form_sent_at.isoformat() if c.form_sent_at else ""
    ] for c in companies]

    values = [HEADERS] + rows
    num_rows = len(values)
    num_cols = len(HEADERS)

    # Updating values
    sheet.values().update(
        spreadsheetId=spreadsheet_id,
        range=f"{sheet_name}!A1",
        valueInputOption="RAW",
        body={"values": values}
    ).execute()

    requests = [
        {
            'updateSheetProperties': {
                'properties': {'sheetId': 0, 'gridProperties': {'frozenRowCount': 1}},
                'fields': 'gridProperties.frozenRowCount'
            }
        },
        {
            'repeatCell': {
                'range': {
                    'sheetId': 0,
                    'startRowIndex': 0,
                    'endRowIndex': 1,
                    'startColumnIndex': 0,
                    'endColumnIndex': num_cols
                },
                'cell': {
                    'userEnteredFormat': {
                        'backgroundColor': HEADER_BACKGROUND_COLOR,
                        'horizontalAlignment': 'CENTER',
                        'textFormat': {
                            'bold': True,
                            'fontSize': HEADER_FONT_SIZE,
                            'foregroundColor': HEADER_TEXT_COLOR
                        }
                    }
                },
                'fields': 'userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)'
            }
        },
        {
            'updateDimensionProperties': {
                'range': {
                    'sheetId': 0,
                    'dimension': 'COLUMNS',
                    'startIndex': 0,
                    'endIndex': num_cols
                },
                'properties': {'pixelSize': MIN_COLUMN_WIDTH},
                'fields': 'pixelSize'
            }
        },
        {
            'repeatCell': {
                'range': {
                    'sheetId': 0,
                    'startRowIndex': 0,
                    'endRowIndex': num_rows,
                    'startColumnIndex': 0,
                    'endColumnIndex': num_cols
                },
                'cell': {'userEnteredFormat': {'textFormat': {'fontSize': BODY_FONT_SIZE}}},
                'fields': 'userEnteredFormat(textFormat)'
            }
        }
    ]

    for idx, header in enumerate(HEADERS):
        if header in AUTO_RESIZE_COLUMNS:
            requests.append({
                'autoResizeDimensions': {
                    'dimensions': {
                        'sheetId': 0,
                        'dimension': 'COLUMNS',
                        'startIndex': idx,
                        'endIndex': idx + 1
                    }
                }
            })

    status_col = HEADERS.index("Feedback Status")
    for status, fmt in STATUS_COLOR_MAP.items():
        requests.append({
            'addConditionalFormatRule': {
                'rule': {
                    'ranges': [{
                        'sheetId': 0,
                        'startRowIndex': 1,
                        'endRowIndex': num_rows,
                        'startColumnIndex': status_col,
                        'endColumnIndex': status_col + 1
                    }],
                    'booleanRule': {
                        'condition': {'type': 'TEXT_EQ', 'values': [{'userEnteredValue': status}]},
                        'format': fmt
                    }
                },
                'index': 0
            }
        })

    sheet.batchUpdate(spreadsheetId=spreadsheet_id, body={'requests': requests}).execute()
    logger.info("Export and formatting complete")


def update_feedback_in_sheet(
    companies: list[Company],
    spreadsheet_id: str,
    sheet_name: str = DEFAULT_SHEET_NAME,
    credentials_path: str = CREDENTIALS_PATH
) -> None:
    creds = Credentials.from_service_account_file(credentials_path, scopes=SCOPES)
    service = build("sheets", "v4", credentials=creds)
    sheet = service.spreadsheets()

    response = sheet.values().get(
        spreadsheetId=spreadsheet_id,
        range=f"{sheet_name}!A2:A"
    ).execute()

    name_to_row = {
        row[0]: idx + 2 for idx, row in enumerate(response.get("values", []))
    }

    data = []
    for company in companies:
        row = name_to_row.get(company.name)
        if not row:
            continue
        data.append({
            'range': f"{sheet_name}!G{row}",
            'values': [[company.feedback_status.value]]
        })
        data.append({
            'range': f"{sheet_name}!H{row}",
            'values': [[company.feedback_message or ""]]
        })

    if data:
        sheet.values().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"valueInputOption": "RAW", "data": data}
        ).execute()
        logger.info("Applied %d feedback updates", len(data) // 2)
    else:
        logger.info("No feedback updates to apply")


def feedback_update_job() -> None:
    companies = load_companies_from_sheet(
        spreadsheet_id=SPREADSHEET_ID,
        sheet_name=DEFAULT_SHEET_NAME,
        credentials_path=CREDENTIALS_PATH
    )

    mail = connect_to_email(EMAIL_SERVER, EMAIL_USER, EMAIL_PASSWORD)
    process_emails(mail, companies)
    update_pending_feedback_status(companies)

    update_feedback_in_sheet(
        companies=companies,
        spreadsheet_id=SPREADSHEET_ID,
        sheet_name=DEFAULT_SHEET_NAME,
        credentials_path=CREDENTIALS_PATH
    )
