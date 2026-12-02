"""Guide "Outgoing invoice lifecycle": create and export the invoice, set it to issued, record the payment and
list the outgoing invoices paid today.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python invoice_lifecycle.py

Each run creates a new invoice with the number from invoice.json.
"""
import datetime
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


# 1. Create the invoice and the ZUGFeRD PDF
invoice = json.loads((HERE / "invoice.json").read_text(encoding="utf-8"))
invoice_id = call("POST", "/api/v1/invoices/", 201, json=invoice).json()["id"]
pdf = call("POST", f"/api/v1/invoices/{invoice_id}/generate_zugferd_pdf/", 200).content
Path("invoice.pdf").write_bytes(pdf)
print("invoice.pdf saved")

# 2. Find the managed invoice
managed = call("GET", "/api/v1/managed-invoices/", 200, params={"invoice_id": invoice_id}).json()[0]
managed_id = managed["id"]

# 3. Set the status to issued
issued = call("POST", f"/api/v1/managed-invoices/{managed_id}/set-status/", 200, json={"status": "issued"}).json()
print(issued["status"], issued["issued_at"])

# 4. Record the payment of the open amount
today = datetime.date.today().isoformat()
payment = {"amount": managed["open_amount"], "payment_date": today, "method": "SEPA credit transfer"}
paid = call("POST", f"/api/v1/managed-invoices/{managed_id}/add-payment/", 200, json=payment).json()
print(paid["status"], paid["paid_amount"], paid["open_amount"], paid["payment_id"])

# 5. Outgoing invoices paid today (date of full payment), page by page
params = {"direction": "outgoing", "due_state": "paid", "paid_date_from": today, "paid_date_to": today,
          "limit": 50, "offset": 0}
while True:
    page = call("GET", "/api/v1/managed-invoices/", 200, params=params)
    for row in page.json():
        print(row["invoice_number"], row["buyer_name"], row["paid_amount"], row["paid_at"])
    params["offset"] += params["limit"]
    if params["offset"] >= int(page.headers["X-Total-Count"]):
        break
