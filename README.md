
---

# Autonomous Agent for Competitive Quoting and Market Analysis

[![Python Version](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Browser Use](https://img.shields.io/badge/Powered%20by-Browser%20Use-purple.svg)](https://docs.browser-use.com/introduction)
[![OpenAI](https://img.shields.io/badge/Uses-OpenAI%20API-green.svg)](https://openai.com/)

An intelligent agent that automates market research, competitive quoting, and competitor analysis.

## 📜 Project Description

This project addresses a critical challenge for agencies and service-based companies: how to accurately price their work in a competitive market. Manually gathering data on competitor pricing is a tedious and time-consuming process. This agent automates this task from start to finish.

It begins by collecting data on relevant companies to generate an initial list of outreach targets. From there, the agent autonomously visits each company's website, intelligently locates and fills out contact forms (even solving complex CAPTCHAs), manages a dedicated email account to send inquiries, and parses the replies to extract key pricing information.

---

## 🚀 Key Features

-   🤖 **Autonomous Web Navigation:** An LLM-powered Browser Use agent controls a web browser to identify competitor websites and locate their contact forms.
-   📊 **Data Collection & Reporting:** Gathers information about companies from various platforms and generates initial reports.
-   📝 **Intelligent Form Filling:** Parses various contact form structures, correctly maps fields (e.g., "Name," "Email," "Project Details"), and populates them with dynamically generated, contextually relevant information.
-   🧩 **CAPTCHA Solving Integration:** Includes capabilities to bypass CAPTCHA security measures.
-   📧 **Automated Email Outreach & Response Parsing:** Manages a dedicated email account to send inquiries and uses an LLM to parse the natural language of replies, extracting key data like price quotes, hourly rates, and proposed timelines.

---

## 🛠️ Tech Stack

-   **Core:** Python
-   **AI & LLMs:** LangChain, OpenAI, Google Gemini
-   **Web Automation & Scraping:** Browser Use
-   **Email Handling:** IMAP, Email-Validator
-   **APIs & Networking:** Google API Client, Requests
-   **Communication with the agent:** Python-Telegram-Bot
-   **Configuration & Logging:** Pydantic, python-dotenv, Loguru

---

## 🗂️ Project Structure

The project is organized for modularity and scalability.

```
.
├── bot/                # Logic for Telegram bot integration and for data analysis
├── config/             # Application configuration files
├── core/               # Core agent logic and key components
├── mail/               # Directory for storing fetched emails (if needed)
├── report/             # Report generation and storage
├── scraping/           # Modules for scraping data from websites
├── search/             # Logic for searching target companies
├── .gitignore          # Git ignore file
├── README.md           # This file
├── creds.json          # Credentials (e.g., for Google API)
├── pyproject.toml      # Python project configuration (PEP 621)
└── requirements.txt    # Project dependencies
```

---

## ⚙️ Getting Started

Follow these steps to get the project running on your local machine.

### Prerequisites

-   Python 3.9+
-   `pip` package manager
-   API access for services like OpenAI, Google, etc.

### Installation

1.  **Clone the repository:**
    ```sh
    git clone https://github.com/your_username/your_repository_name.git
    cd your_repository_name
    ```

2.  **Create and activate a virtual environment:**
    ```sh
    # For Windows
    python -m venv venv
    .\venv\Scripts\activate

    # For macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install the dependencies:**
    ```sh
    pip install -r requirements.txt
    ```
    *Note: Playwright requires browsers to be installed:*
    ```sh
    playwright install
    ```

4.  **Set up your configuration:**
    -   Create a `.env` file in the root directory. You can copy `.env.example` if one exists.
    -   Fill the `.env` file with your API keys (OpenAI, Telegram Bot Token, etc.).
      ```env
      OPENAI_API_KEY="sk-..."
      TELEGRAM_BOT_TOKEN="..."
      AGENT_EMAIL_ADDRESS="..."
      AGENT_EMAIL_PASSWORD="..."
      ```
    -   Fill in the `creds.json` file with necessary credentials, such as for a Google Service Account.

### Usage

To run the agent, execute the main script.

```sh
python main.py
```

Monitor the console logs or the log file configured via `Loguru` to track the agent's activity.

---

