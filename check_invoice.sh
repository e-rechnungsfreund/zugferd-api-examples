#!/usr/bin/env bash
# Guide "Understand and fix validation errors": check invoice data before creating the invoice. Needs curl and jq.
#   API_KEY=... [API_BASE_URL=https://...] ./check_invoice.sh [invoice.json]
# Prints field errors (HTTP 400) or broken business rules with their explanation; creates nothing.
# Exit code 1 if errors were found.
set -euo pipefail
cd "$(dirname "$0")"
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?Set API_KEY}"
FILE="${1:-invoice.json}"

# 1. + 2. Field errors and business rules, without saving anything
STATUS=$(curl -sS -o check.json -w "%{http_code}" -X POST "$BASE_URL/api/v1/invoices/validate_draft/" \
  -H "$AUTH" -H "Content-Type: application/json" -d @"$FILE")
if [ "$STATUS" = "400" ]; then
  jq -r '.validation_errors[] | "\(.field // "(whole request)"): \(.message)"' check.json
  exit 1
elif [ "$STATUS" != "200" ]; then
  echo "HTTP $STATUS" >&2; cat check.json >&2; exit 1
fi
MESSAGES=$(jq -r '[.kosit.errors[]?, .saxon.errors[]?] | map(.message? // .) | unique[]' check.json)
if [ -z "$MESSAGES" ]; then
  echo "no errors found"
  exit 0
fi

# 3. Look up each rule (the rule ID is at the start of the message in square brackets)
echo "$MESSAGES"
for RULE_ID in $(grep -o '^\[[A-Za-z0-9-]*\]' <<<"$MESSAGES" | tr -d '[]' | sort -u); do
  curl -sS "$BASE_URL/api/v1/validation-rules/$RULE_ID/?language=en" -H "$AUTH" \
    | jq -r '"\(.rule_id): \(.explanation.title // "") \(.rule_url // "")", (.explanation.fix_general[]? | "  - \(.)")'
done
exit 1
