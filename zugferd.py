"""ZUGFeRD per API: Rechnung anlegen, PDF/A-3 erzeugen, Ergebnis prüfen.

    pip install requests
    API_KEY=... [API_BASE_URL=https://...] python zugferd.py
"""
import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = os.environ.get("API_BASE_URL", "https://www.e-rechnungsfreund.de").rstrip("/")
API_KEY = os.environ.get("API_KEY") or sys.exit("API_KEY setzen")
HEADERS = {"Authorization": f"Api-Key {API_KEY}"}


def call(path, expected, **kwargs):
    response = requests.post(f"{BASE_URL}{path}", headers=HEADERS, timeout=120, **kwargs)
    if response.status_code != expected:
        sys.exit(f"{path}: HTTP {response.status_code}\n{response.text}")
    return response


# 1. Rechnung aus invoice.json anlegen
invoice = json.loads((Path(__file__).parent / "invoice.json").read_text(encoding="utf-8"))
invoice_id = call("/api/v1/invoices/", 201, json=invoice).json()["id"]

# 2. ZUGFeRD-PDF (PDF/A-3b mit eingebettetem XML) erzeugen
pdf = call(f"/api/v1/invoices/{invoice_id}/generate_zugferd_pdf/", 200).content
Path("invoice.pdf").write_bytes(pdf)

# 3. Erzeugte Datei prüfen lassen
result = call("/api/v1/validate/", 200, files={"invoice_file": ("invoice.pdf", pdf, "application/pdf")}).json()
print("invoice.pdf gespeichert, gültig:", result["is_valid"], result["errors"])
