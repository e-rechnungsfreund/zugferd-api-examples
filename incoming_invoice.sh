#!/usr/bin/env bash
# Guide "Check and import incoming invoices": check a received e-invoice, show the report and, if it is valid,
# file it as an incoming invoice. With --approve, the invoice is set to approved afterwards. Needs curl and jq.
#   API_KEY=... [API_BASE_URL=https://...] ./incoming_invoice.sh supplier-invoice.xml [--approve]
# One request checks and imports (one validation); an invalid invoice is not imported.
set -euo pipefail
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?Set API_KEY}"
FILE="${1:?Usage: ./incoming_invoice.sh FILE.xml|FILE.pdf [--approve]}"

# 1.-3. Check the file, with explanations of the reported rules, and import it if it is valid
RESULT=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/validate/?include_explanations=true&language=en" \
  -H "$AUTH" -F "invoice_file=@$FILE" -F "import_to_management=true" -F "direction=incoming") \
  || { echo "$RESULT" >&2; exit 1; }

# 2. Evaluate the report
jq '{is_valid, detected_format, invoice: .info.invoice_number, seller: .info.seller.name,
     total: .info.totals.due_amount, currency: .info.currency, validations_left: .quota.remaining}' <<<"$RESULT"
if [ "$(jq -r .is_valid <<<"$RESULT")" != "true" ]; then
  jq -r '[.kosit.errors[]?, .mustang.errors[]?, .saxon.errors[]?] | map(.message? // .) | unique[]' <<<"$RESULT"
  jq -r '.rule_explanations[]? | "\(.rule_id): \(.title) \(.rule_url)"' <<<"$RESULT"
  echo "Not imported: $(jq -r .import_error <<<"$RESULT")" >&2
  exit 1
fi
[ "$(jq -r .imported <<<"$RESULT")" = "true" ] || { jq -r .import_error <<<"$RESULT" >&2; exit 1; }
MANAGED_ID=$(jq -r .managed_invoice_id <<<"$RESULT")
echo "Imported as managed invoice $MANAGED_ID"

# 4. Review and approve
curl -sS --fail-with-body "$BASE_URL/api/v1/managed-invoices/$MANAGED_ID/" -H "$AUTH" \
  | jq '{status, direction, seller_name, open_amount}'
if [ "${2:-}" = "--approve" ]; then
  curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/managed-invoices/$MANAGED_ID/set-status/" \
    -H "$AUTH" -H "Content-Type: application/json" -d '{"status": "approved"}' | jq .status
fi
