#!/usr/bin/env bash
# ZUGFeRD per API: Rechnung anlegen, PDF/A-3 erzeugen, Ergebnis prüfen. Braucht curl und jq.
#   API_KEY=... [API_BASE_URL=https://...] ./zugferd.sh
set -euo pipefail
cd "$(dirname "$0")"
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?API_KEY setzen}"

# 1. Rechnung aus invoice.json anlegen
CREATED=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/" \
  -H "$AUTH" -H "Content-Type: application/json" -d @invoice.json) || { echo "$CREATED" >&2; exit 1; }
INVOICE_ID=$(jq -r .id <<<"$CREATED")

# 2. ZUGFeRD-PDF (PDF/A-3b mit eingebettetem XML) erzeugen
curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/$INVOICE_ID/generate_zugferd_pdf/" \
  -H "$AUTH" -o invoice.pdf || { cat invoice.pdf >&2; exit 1; }

# 3. Erzeugte Datei prüfen lassen
RESULT=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/validate/" \
  -H "$AUTH" -F "invoice_file=@invoice.pdf") || { echo "$RESULT" >&2; exit 1; }
jq '{is_valid, errors}' <<<"$RESULT"
