"""Guide "Check and import incoming invoices": check a received e-invoice, show the report and, if it is valid,
file it as an incoming invoice. With --approve, the invoice is set to approved afterwards.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python incoming_invoice.py supplier-invoice.xml [--approve]

One request checks and imports (one validation); an invalid invoice is not imported.
"""
import argparse
import os
import sys
from pathlib import Path

import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://www.e-rechnungsfreund.de").rstrip("/")
API_KEY = os.environ.get("API_KEY") or sys.exit("Set API_KEY")
HEADERS = {"Authorization": f"Api-Key {API_KEY}"}

parser = argparse.ArgumentParser()
parser.add_argument("file", type=Path, help="received e-invoice (.xml or .pdf)")
parser.add_argument("--approve", action="store_true", help="set the imported invoice to approved")
args = parser.parse_args()


def call(method, path, expected, **kwargs):
    response = requests.request(method, f"{BASE_URL}{path}", headers=HEADERS, timeout=120, **kwargs)
    if response.status_code != expected:
        sys.exit(f"{method} {path}: HTTP {response.status_code}\n{response.text}")
    return response


# 1.-3. Check the file, with explanations of the reported rules, and import it if it is valid
with args.file.open("rb") as f:
    result = call(
        "POST", "/api/v1/validate/", 200,
        params={"include_explanations": "true", "language": "en"},
        files={"invoice_file": (args.file.name, f)},
        data={"import_to_management": "true", "direction": "incoming"},
    ).json()

# 2. Evaluate the report
info = result["info"]
print(info.get("invoice_number"), (info.get("seller") or {}).get("name"),
      (info.get("totals") or {}).get("due_amount"), info.get("currency"))
print("validations left:", result["quota"]["remaining"])
if not result["is_valid"]:
    for validator in ("kosit", "mustang", "saxon"):
        for error in (result.get(validator) or {}).get("errors") or []:
            print(validator, error["message"] if isinstance(error, dict) else error)
    for rule in result.get("rule_explanations", []):
        print(f'{rule["rule_id"]}: {rule["title"]} {rule["rule_url"]}')
    sys.exit(f"Not imported: {result['import_error']}")
if not result["imported"]:
    sys.exit(result["import_error"])
managed_id = result["managed_invoice_id"]
print("Imported as managed invoice", managed_id)

# 4. Review and approve
managed = call("GET", f"/api/v1/managed-invoices/{managed_id}/", 200).json()
print(managed["status"], managed["direction"], managed["seller_name"], managed["open_amount"])
if args.approve:
    approved = call("POST", f"/api/v1/managed-invoices/{managed_id}/set-status/", 200,
                    json={"status": "approved"}).json()
    print(approved["status"])
