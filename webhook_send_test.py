"""Guide "Build a webhook receiver": send a signed test message to the local receiver, twice.

    pip install requests
    WEBHOOK_SECRET=whsec_... [RECEIVER_URL=http://localhost:8000/webhooks/e-invoice] python webhook_send_test.py

Expected: 204 for both requests; the receiver processes the message only once (the second is a duplicate).
"""
import hashlib
import hmac
import json
import os
import sys
import time
import uuid

import requests

SECRET = os.environ.get("WEBHOOK_SECRET") or sys.exit("Set WEBHOOK_SECRET")
RECEIVER_URL = os.environ.get("RECEIVER_URL", "http://localhost:8000/webhooks/e-invoice")

message_id = str(uuid.uuid4())
body = json.dumps({"id": message_id, "event": "webhook.test", "created_at": "2026-11-25T10:15:00+00:00",
                   "data": {"endpoint_id": 42}}, separators=(",", ":")).encode()
timestamp = str(int(time.time()))
signature = hmac.new(SECRET.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
headers = {
    "Content-Type": "application/json",
    "Webhook-Id": message_id,
    "Webhook-Event": "webhook.test",
    "Webhook-Timestamp": timestamp,
    "Webhook-Signature": f"v1={signature}",
}
for attempt in (1, 2):  # the second request is a duplicate: answered, but not processed again
    response = requests.post(RECEIVER_URL, data=body, headers=headers, timeout=10)
    print(attempt, response.status_code)
