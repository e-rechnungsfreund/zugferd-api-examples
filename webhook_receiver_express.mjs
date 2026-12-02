// Webhook receiver for the account webhooks (Node.js 18+, Express).
//
//   npm install express
//   export WEBHOOK_SECRET="whsec_..."   # signing secret of the endpoint
//   node webhook_receiver_express.mjs   # listens on http://localhost:8000/webhooks/e-invoice
//
// Verifies the signature, ignores duplicates, answers at once with 204 and processes the message afterwards.
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
import express from "express";

const SECRET = process.env.WEBHOOK_SECRET ?? "";
const TOLERANCE_SECONDS = 300; // reject older messages (replay protection)

// IDs of messages already received. In production, store them in your database with a unique key,
// so that duplicates are also recognised after a restart and with several processes.
const seenIds = new Set();
const jobs = [];

export function verifySignature(secret, timestamp, signature, rawBody, now = Date.now() / 1000) {
  const sent = Number.parseInt(timestamp, 10);
  if (!Number.isFinite(sent) || Math.abs(now - sent) > TOLERANCE_SECONDS) return false;
  const expected = Buffer.from(
    crypto.createHmac("sha256", secret).update(`${timestamp}.`).update(rawBody).digest("hex"));
  const received = Buffer.from(String(signature ?? "").replace(/^v1=/, ""));
  // compare bytes: timingSafeEqual needs buffers of the same length (non-ASCII characters change the length)
  if (received.length !== expected.length) return false;
  return crypto.timingSafeEqual(expected, received);
}

export const app = express();

// express.raw keeps the raw body: the signature covers exactly these bytes
app.post("/webhooks/e-invoice", express.raw({ type: "application/json" }), (req, res) => {
  const body = Buffer.isBuffer(req.body) ? req.body : Buffer.alloc(0);
  const timestamp = req.get("Webhook-Timestamp");
  const signature = req.get("Webhook-Signature");
  if (!SECRET || !verifySignature(SECRET, timestamp, signature, body)) {
    return res.status(401).send("invalid signature");
  }
  const message = JSON.parse(body.toString("utf8"));
  if (!seenIds.has(message.id)) {
    seenIds.add(message.id);
    jobs.push(message); // process later, answer now
    setImmediate(processJobs);
  }
  return res.status(204).end();
});

// Your processing, outside the request. Ignore events you do not know.
async function handle(message) {
  const { event, data } = message;
  if (event === "webhook.test") {
    console.log("test event for endpoint", data.endpoint_id);
  } else if (["invoice.paid", "invoice.overdue", "invoice.exported", "incoming_invoice.imported"].includes(event)) {
    // e.g. GET /api/v1/managed-invoices/{managed_invoice_id}/ for the current state
    console.log(event, "invoice", data.managed_invoice_id, "status", data.status);
  }
}

async function processJobs() {
  while (jobs.length > 0) {
    const message = jobs.shift();
    try {
      await handle(message);
    } catch (error) {
      console.error("processing failed:", message.id, error); // keep processing the other messages
    }
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  app.listen(8000, () => console.log("listening on http://localhost:8000/webhooks/e-invoice"));
}
