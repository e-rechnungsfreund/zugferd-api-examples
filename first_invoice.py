"""Guide "Your first e-invoice": check the account, create invoices, save the ZUGFeRD PDF and the XRechnung XML.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python first_invoice.py

Each run creates two new invoices with the numbers from invoice.json and xrechnung-invoice.json.
"""
import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://www.e-rechnungsfreund.de").rstrip("/")
API_KEY = os.environ.get("API_KEY") or sys.exit("Set API_KEY")
HEADERS = {"Authorization": f"Api-Key {API_KEY}"}
HERE = Path(__file__).parent


def call(method, path, expected, **kwargs):
    response = requests.request(method, f"{BASE_URL}{path}", headers=HEADERS, timeout=120, **kwargs)
    if response.status_code != expected:
        sys.exit(f"{method} {path}: HTTP {response.status_code}\n{response.text}")
    return response


# 2. Check the account: plan, permissions, remaining quotas
account = call("GET", "/api/v1/account/", 200).json()
if not account["permissions"]["api_access"]:
    sys.exit("This account can only check and read via the API.")
invoices = account["quotas"]["invoices"]
print(f"{invoices['remaining']} of {invoices['limit']} invoices left until {invoices['reset_date']}")

# 3. Create the invoice from invoice.json
invoice = json.loads((HERE / "invoice.json").read_text(encoding="utf-8"))
invoice_id = call("POST", "/api/v1/invoices/", 201, json=invoice).json()["id"]

# 4. ZUGFeRD PDF (PDF/A-3 with embedded XML)
pdf = call("POST", f"/api/v1/invoices/{invoice_id}/generate_zugferd_pdf/", 200).content
Path("invoice.pdf").write_bytes(pdf)
print("invoice.pdf saved")

# 5. XRechnung XML from xrechnung-invoice.json
xrechnung = json.loads((HERE / "xrechnung-invoice.json").read_text(encoding="utf-8"))
xrechnung_id = call("POST", "/api/v1/invoices/", 201, json=xrechnung).json()["id"]
xml = call("POST", f"/api/v1/invoices/{xrechnung_id}/generate_xrechnung/", 200).content
Path("invoice.xml").write_bytes(xml)
print("invoice.xml saved")
