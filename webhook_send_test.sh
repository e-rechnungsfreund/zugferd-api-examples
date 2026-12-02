#!/usr/bin/env bash
# Guide "Build a webhook receiver": send a signed test message to the local receiver, twice.
# Needs curl, openssl and uuidgen.
#   WEBHOOK_SECRET=whsec_... [RECEIVER_URL=http://localhost:8000/webhooks/e-invoice] ./webhook_send_test.sh
# Expected: 204 for both requests; the receiver processes the message only once (the second is a duplicate).
set -euo pipefail
SECRET="${WEBHOOK_SECRET:?Set WEBHOOK_SECRET}"
RECEIVER_URL="${RECEIVER_URL:-http://localhost:8000/webhooks/e-invoice}"

MESSAGE_ID=$(uuidgen)
BODY='{"id":"'"$MESSAGE_ID"'","event":"webhook.test","created_at":"2026-11-25T10:15:00+00:00","data":{"endpoint_id":42}}'
TIMESTAMP=$(date +%s)
SIGNATURE=$(printf '%s.%s' "$TIMESTAMP" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.*= //')

for ATTEMPT in 1 2; do  # the second request is a duplicate: answered, but not processed again
  STATUS=$(curl -sS -o /dev/null -w "%{http_code}" -X POST "$RECEIVER_URL" \
    -H "Content-Type: application/json" \
    -H "Webhook-Id: $MESSAGE_ID" \
    -H "Webhook-Event: webhook.test" \
    -H "Webhook-Timestamp: $TIMESTAMP" \
    -H "Webhook-Signature: v1=$SIGNATURE" \
    -d "$BODY")
  echo "$ATTEMPT $STATUS"
done
