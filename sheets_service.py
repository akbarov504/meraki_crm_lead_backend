import csv
import hashlib
import io
import logging
import threading
import time

import requests

from config import Config
from crm_service import create_google_ads_payload, send_to_crm
from database import claim_lead, save_lead_status
from instagram_service import extract_phone_number

logger = logging.getLogger(__name__)

MARKER_COLUMN = "_marker"

def fetch_sheet_rows():
    if not Config.GOOGLE_SHEET_CSV_URL:
        raise ValueError("GOOGLE_SHEET_CSV_URL is not configured")

    response = requests.get(Config.GOOGLE_SHEET_CSV_URL, timeout=30)
    if not response.ok:
        raise Exception(f"Google Sheet error: {response.status_code} {response.text[:300]}")

    reader = csv.reader(io.StringIO(response.content.decode("utf-8")))
    rows = list(reader)
    if len(rows) < 2:
        return []

    header = [h.strip() or f"{MARKER_COLUMN}{i}" for i, h in enumerate(rows[0])]

    result = []
    for raw in rows[1:]:
        if not any(cell.strip() for cell in raw):
            continue
        raw = raw + [""] * (len(header) - len(raw))
        result.append(dict(zip(header, (c.strip() for c in raw))))

    return result

def row_unique_id(row, phone):
    request_id = row.get("requestid")
    if request_id:
        return f"gsheet:{request_id}"

    digest = hashlib.sha256(f"{row.get('sent', '')}|{phone}".encode("utf-8")).hexdigest()[:16]
    return f"gsheet:{digest}"

def is_test_row(row):
    return any(
        key.startswith(MARKER_COLUMN) and value.upper() == "TEST"
        for key, value in row.items()
    )

def process_sheet_rows():
    processed = skipped = 0
    errors = []

    for row in fetch_sheet_rows():
        if is_test_row(row):
            skipped += 1
            continue

        phone = extract_phone_number(row.get("Phone", ""))
        if not phone:
            logger.warning("Sheet qatorida telefon topilmadi: requestid=%s", row.get("requestid"))
            skipped += 1
            continue

        unique_id = row_unique_id(row, phone)
        try:
            if not claim_lead(unique_id):
                skipped += 1
                continue

            payload = create_google_ads_payload(row, phone, unique_id)
            crm_result = send_to_crm(payload)
            crm_id = crm_result.get("ID")

            save_lead_status(lead_id=unique_id, status="success", crm_id=crm_id)
            processed += 1
            logger.info("Google Ads lead sent to CRM. ID: %s, CRM ID: %s", unique_id, crm_id)

        except Exception as exc:
            logger.exception("Google Ads lead processing failed. ID: %s", unique_id)
            save_lead_status(lead_id=unique_id, status="failed", error=str(exc)[:1000])
            errors.append(unique_id)

    return processed, skipped, errors

def _poll_loop():
    while True:
        try:
            processed, skipped, errors = process_sheet_rows()
            if processed or errors:
                logger.info("Sheet sync: processed=%s skipped=%s failed=%s", processed, skipped, len(errors))
        except Exception:
            logger.exception("Sheet sync failed")

        time.sleep(Config.GOOGLE_SHEET_POLL_SECONDS)

def start_sheet_poller():
    if not Config.GOOGLE_SHEET_CSV_URL:
        logger.info("GOOGLE_SHEET_CSV_URL yo'q, sheet poller o'chirilgan")
        return

    thread = threading.Thread(target=_poll_loop, name="sheet-poller", daemon=True)
    thread.start()
    logger.info("Sheet poller started (har %s soniyada)", Config.GOOGLE_SHEET_POLL_SECONDS)
