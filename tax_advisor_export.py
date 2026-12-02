"""Guide "Export for your tax advisor": request the export for a month and save the ZIP.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python tax_advisor_export.py [YYYY-MM]

Without an argument, the previous month is exported (e.g. monthly with cron).
"""
import datetime
import os
import sys
import zipfile
from pathlib import Path

import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://www.e-rechnungsfreund.de").rstrip("/")
API_KEY = os.environ.get("API_KEY") or sys.exit("Set API_KEY")
HEADERS = {"Authorization": f"Api-Key {API_KEY}"}


def call(method, path, expected, **kwargs):
    response = requests.request(method, f"{BASE_URL}{path}", headers=HEADERS, timeout=120, **kwargs)
    if response.status_code != expected:
        sys.exit(f"{method} {path}: HTTP {response.status_code}\n{response.text}")
    return response


if len(sys.argv) > 1:
    date_from = datetime.date.fromisoformat(f"{sys.argv[1]}-01")
else:
    date_from = (datetime.date.today().replace(day=1) - datetime.timedelta(days=1)).replace(day=1)
date_to = (date_from.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)

# 1. Check the plan
account = call("GET", "/api/v1/account/", 200).json()
if not account["permissions"]["tax_advisor_export"]:
    sys.exit("The plan does not include the export for the tax advisor.")

# 2. Request the export
link = call("POST", "/api/v1/exports/tax-advisor/", 200, json={
    "date_from": date_from.isoformat(),
    "date_to": date_to.isoformat(),
    "direction": "both",
}).json()
print(link["invoice_count"], "invoices from", link["date_from"], "to", link["date_to"])

# 3. Download the ZIP: no API key, the link can be used once
archive = requests.get(link["download_url"], timeout=300)
if archive.status_code != 200:
    sys.exit(f"Download: HTTP {archive.status_code}\n{archive.text}")
Path(link["filename"]).write_bytes(archive.content)

# 4. Check the contents
with zipfile.ZipFile(link["filename"]) as zf:
    for name in zf.namelist():
        print(name)
