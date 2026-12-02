"""Guide "Understand and fix validation errors": check invoice data before creating the invoice.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python check_invoice.py [invoice.json] [--create]

Prints field errors (HTTP 400) or broken business rules with their explanation. Creates nothing,
unless --create is given and the check finds no errors. Exit code 1 if errors were found.
"""
import json
import os
import re
import sys
from pathlib import Path

import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://www.e-rechnungsfreund.de").rstrip("/")
API_KEY = os.environ.get("API_KEY") or sys.exit("Set API_KEY")
HEADERS = {"Authorization": f"Api-Key {API_KEY}"}
RULE_ID = re.compile(r"^\[([A-Za-z0-9-]+)\]")
LANGUAGE = os.environ.get("RULE_LANGUAGE", "en")  # language of the rule explanations: de or en


def rule_errors(result):
    """Errors of all validators, one entry per rule: {rule ID: message}."""
    found = {}
    for validator in ("kosit", "saxon"):
        for error in (result.get(validator) or {}).get("errors", []):
            message = error["message"] if isinstance(error, dict) else str(error)
            match = RULE_ID.match(message)
            found.setdefault(match.group(1) if match else "?", message)
    return found


def explain(rule_id):
    response = requests.get(f"{BASE_URL}/api/v1/validation-rules/{rule_id}/", params={"language": LANGUAGE},
                            headers=HEADERS, timeout=30)
    if response.status_code == 404:
        return  # unknown rule ID
    response.raise_for_status()
    data = response.json()
    explanation = data["explanation"] or {}  # null if no explanation is published
    print("   ", explanation.get("title", ""), data["rule_url"])
    for step in explanation.get("fix_general", []):
        print("    -", step)


def main():
    args = [arg for arg in sys.argv[1:] if arg != "--create"]
    path = Path(args[0] if args else Path(__file__).parent / "invoice.json")
    invoice = json.loads(path.read_text(encoding="utf-8"))

    # 1. + 2. Field errors and business rules, without saving anything
    check = requests.post(f"{BASE_URL}/api/v1/invoices/validate_draft/", json=invoice, headers=HEADERS, timeout=120)
    if check.status_code == 400:
        for error in check.json().get("validation_errors", []):
            print(f'{error.get("field", "(whole request)")}: {error["message"]}')
        return 1
    check.raise_for_status()
    errors = rule_errors(check.json())

    # 3. Look up each rule
    for rule_id, message in errors.items():
        print(rule_id, message)
        if rule_id != "?":
            explain(rule_id)
    if errors:
        return 1
    print("no errors found")

    # 4. Create the invoice once the check is clean
    if "--create" in sys.argv:
        created = requests.post(f"{BASE_URL}/api/v1/invoices/", json=invoice, headers=HEADERS, timeout=30)
        created.raise_for_status()
        print("created", created.json()["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
