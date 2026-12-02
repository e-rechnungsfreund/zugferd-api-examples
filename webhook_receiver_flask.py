"""Webhook receiver for the account webhooks (Python 3.9+, Flask).

    pip install flask
    export WEBHOOK_SECRET="whsec_..."   # signing secret of the endpoint
    python webhook_receiver_flask.py    # listens on http://localhost:8000/webhooks/e-invoice

Verifies the signature, ignores duplicates, answers at once with 204 and processes the message afterwards
in a background thread.
"""
import hashlib
import hmac
import json
import os
import queue
import threading
import time

from flask import Flask, request

SECRET = os.environ.get("WEBHOOK_SECRET", "")
TOLERANCE_SECONDS = 300  # reject older messages (replay protection)

app = Flask(__name__)
jobs = queue.Queue()
# IDs of messages already received. In production, store them in your database with a unique key,
# so that duplicates are also recognised after a restart and with several processes.
seen_ids = set()
seen_lock = threading.Lock()


def verify_signature(secret, timestamp, signature, body, now=None):
    """True if the header Webhook-Signature matches the raw body and the timestamp is recent."""
    try:
        sent = int(timestamp)
    except (TypeError, ValueError):
        return False
    now = time.time() if now is None else now
    if abs(now - sent) > TOLERANCE_SECONDS:
        return False
    expected = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    received = (signature or "").removeprefix("v1=")
    # compare bytes: a header with non-ASCII characters is simply wrong, not an error
    return hmac.compare_digest(expected.encode(), received.encode())


def first_time(message_id):
    """True the first time a message ID arrives, False for duplicates."""
    with seen_lock:
        if message_id in seen_ids:
            return False
        seen_ids.add(message_id)
        return True


@app.post("/webhooks/e-invoice")
def receive():
    body = request.get_data()  # the raw body: the signature covers exactly these bytes
    timestamp = request.headers.get("Webhook-Timestamp", "")
    signature = request.headers.get("Webhook-Signature", "")
    if not SECRET or not verify_signature(SECRET, timestamp, signature, body):
        return "invalid signature", 401
    message = json.loads(body)
    if first_time(message["id"]):
        jobs.put(message)  # process later, answer now
    return "", 204


def handle(message):
    """Your processing, outside the request. Ignore events you do not know."""
    event, data = message["event"], message["data"]
    if event == "webhook.test":
        print("test event for endpoint", data["endpoint_id"])
    elif event in ("invoice.paid", "invoice.overdue", "invoice.exported", "incoming_invoice.imported"):
        # e.g. GET /api/v1/managed-invoices/{managed_invoice_id}/ for the current state
        print(event, "invoice", data["managed_invoice_id"], "status", data["status"])


def worker():
    while True:
        message = jobs.get()
        try:
            handle(message)
        except Exception as exc:  # noqa: BLE001 - keep the worker running
            print("processing failed:", message["id"], exc)
        finally:
            jobs.task_done()


if __name__ == "__main__":
    threading.Thread(target=worker, daemon=True).start()
    app.run(port=8000)
