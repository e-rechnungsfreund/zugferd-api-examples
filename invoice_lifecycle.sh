#!/usr/bin/env bash
# Guide "Outgoing invoice lifecycle": create and export the invoice, set it to issued, record the payment and
# list the outgoing invoices paid today. Needs curl and jq.
#   API_KEY=... [API_BASE_URL=https://...] ./invoice_lifecycle.sh
# Each run creates a new invoice with the number from invoice.json.
set -euo pipefail
cd "$(dirname "$0")"
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?Set API_KEY}"
JSON="Content-Type: application/json"

# 1. Create the invoice and the ZUGFeRD PDF
CREATED=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/" \
  -H "$AUTH" -H "$JSON" -d @invoice.json) || { echo "$CREATED" >&2; exit 1; }
INVOICE_ID=$(jq -r .id <<<"$CREATED")
curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/invoices/$INVOICE_ID/generate_zugferd_pdf/" \
  -H "$AUTH" -o invoice.pdf || { cat invoice.pdf >&2; exit 1; }
echo "invoice.pdf saved"

# 2. Find the managed invoice
FOUND=$(curl -sS --fail-with-body "$BASE_URL/api/v1/managed-invoices/?invoice_id=$INVOICE_ID" \
  -H "$AUTH") || { echo "$FOUND" >&2; exit 1; }
MANAGED_ID=$(jq -r '.[0].id' <<<"$FOUND")
OPEN_AMOUNT=$(jq -r '.[0].open_amount' <<<"$FOUND")

# 3. Set the status to issued
ISSUED=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/managed-invoices/$MANAGED_ID/set-status/" \
  -H "$AUTH" -H "$JSON" -d '{"status": "issued"}') || { echo "$ISSUED" >&2; exit 1; }
jq '{status, issued_at}' <<<"$ISSUED"

# 4. Record the payment of the open amount
TODAY=$(date +%F)
PAYMENT=$(jq -n --arg amount "$OPEN_AMOUNT" --arg date "$TODAY" \
  '{amount: $amount, payment_date: $date, method: "SEPA credit transfer"}')
PAID=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/managed-invoices/$MANAGED_ID/add-payment/" \
  -H "$AUTH" -H "$JSON" -d "$PAYMENT") || { echo "$PAID" >&2; exit 1; }
jq '{status, paid_amount, open_amount, payment_id}' <<<"$PAID"

# 5. Outgoing invoices paid today (date of full payment)
curl -sS --fail-with-body \
  "$BASE_URL/api/v1/managed-invoices/?direction=outgoing&due_state=paid&paid_date_from=$TODAY&paid_date_to=$TODAY&limit=50" \
  -H "$AUTH" | jq -r '.[] | [.invoice_number, .buyer_name, .paid_amount, .paid_at] | @tsv'
