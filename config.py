import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    PORT = int(os.getenv("PORT", 5000))
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"

    META_VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN")
    META_APP_SECRET = os.getenv("META_APP_SECRET")
    META_PAGE_ACCESS_TOKEN = os.getenv("META_PAGE_ACCESS_TOKEN")

    META_GRAPH_API_VERSION = os.getenv("META_GRAPH_API_VERSION", "v26.0")

    CRM_API_URL = os.getenv("CRM_API_URL")
    CRM_API_KEY = os.getenv("CRM_API_KEY")
    CRM_API_KEY_HEADER = os.getenv("CRM_API_KEY_HEADER", "key")

    GOOGLE_SHEET_CSV_URL = os.getenv(
        "GOOGLE_SHEET_CSV_URL",
        "https://docs.google.com/spreadsheets/d/1mwg5FPQbbTz05aXEU6-c2_lPXD69HXP39ytKsmub3UI/export?format=csv"
    )
    GOOGLE_SHEET_POLL_SECONDS = int(os.getenv("GOOGLE_SHEET_POLL_SECONDS", 120))
    GOOGLE_ADS_SOURCE_ID = int(os.getenv("GOOGLE_ADS_SOURCE_ID", 6))
