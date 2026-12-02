#!/usr/bin/env bash
# Guide "Export for your tax advisor": request the export for a month and save the ZIP.
# Needs curl, jq and GNU or BSD date.
#   API_KEY=... [API_BASE_URL=https://...] ./tax_advisor_export.sh [YYYY-MM]
# Without an argument, the previous month is exported (e.g. monthly with cron).
set -euo pipefail
BASE_URL="${API_BASE_URL:-https://www.e-rechnungsfreund.de}"
BASE_URL="${BASE_URL%/}"
AUTH="Authorization: Api-Key ${API_KEY:?Set API_KEY}"

FIRST_OF_MONTH=$(date +%Y-%m-01)
MONTH="${1:-$(date -d "$FIRST_OF_MONTH -1 day" +%Y-%m 2>/dev/null || date -v1d -v-1d +%Y-%m)}"
DATE_FROM="$MONTH-01"
DATE_TO=$(date -d "$DATE_FROM +1 month -1 day" +%F 2>/dev/null || date -j -v+1m -v-1d -f %F "$DATE_FROM" +%F)

# 1. Check the plan
ACCOUNT=$(curl -sS --fail-with-body "$BASE_URL/api/v1/account/" -H "$AUTH") || { echo "$ACCOUNT" >&2; exit 1; }
if [ "$(jq -r .permissions.tax_advisor_export <<<"$ACCOUNT")" != "true" ]; then
  echo "The plan does not include the export for the tax advisor." >&2
  exit 1
fi

# 2. Request the export
BODY=$(jq -n --arg from "$DATE_FROM" --arg to "$DATE_TO" '{date_from: $from, date_to: $to, direction: "both"}')
LINK=$(curl -sS --fail-with-body -X POST "$BASE_URL/api/v1/exports/tax-advisor/" \
  -H "$AUTH" -H "Content-Type: application/json" -d "$BODY") || { echo "$LINK" >&2; exit 1; }
FILENAME=$(jq -r .filename <<<"$LINK")
echo "$(jq -r .invoice_count <<<"$LINK") invoices from $DATE_FROM to $DATE_TO"

# 3. Download the ZIP: no API key, the link can be used once
curl -sS --fail-with-body -o "$FILENAME" "$(jq -r .download_url <<<"$LINK")" || { cat "$FILENAME" >&2; exit 1; }

# 4. Check the contents
unzip -l "$FILENAME"
