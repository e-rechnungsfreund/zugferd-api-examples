#!/usr/bin/env bash
# Guide "Your first e-invoice": check the account, create invoices, save the ZUGFeRD PDF and the XRechnung XML.
# Needs curl and jq.
#   API_KEY=... [API_BASE_URL=https://...] ./first_invoice.sh
# Each run creates two new invoices with the numbers from invoice.json and xrechnung-invoice.json.
set -euo pipefail
cd "$(dirname "$0")"
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?Set API_KEY}"

# 2. Check the account: plan, permissions, remaining quotas
ACCOUNT=$(curl -sS --fail-with-body "$BASE_URL/api/v1/account/" -H "$AUTH") || { echo "$ACCOUNT" >&2; exit 1; }
jq '{plan: .plan.code, api_access: .permissions.api_access, invoices: .quotas.invoices}' <<<"$ACCOUNT"

# 3. Create the invoice from invoice.json
CREATED=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/" \
  -H "$AUTH" -H "Content-Type: application/json" -d @invoice.json) || { echo "$CREATED" >&2; exit 1; }
INVOICE_ID=$(jq -r .id <<<"$CREATED")

# 4. ZUGFeRD PDF (PDF/A-3 with embedded XML)
curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/$INVOICE_ID/generate_zugferd_pdf/" \
  -H "$AUTH" -o invoice.pdf || { cat invoice.pdf >&2; exit 1; }
echo "invoice.pdf saved"

# 5. XRechnung XML from xrechnung-invoice.json
CREATED=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/" \
  -H "$AUTH" -H "Content-Type: application/json" -d @xrechnung-invoice.json) || { echo "$CREATED" >&2; exit 1; }
XRECHNUNG_ID=$(jq -r .id <<<"$CREATED")
curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/$XRECHNUNG_ID/generate_xrechnung/" \
  -H "$AUTH" -o invoice.xml || { cat invoice.xml >&2; exit 1; }
echo "invoice.xml saved"
