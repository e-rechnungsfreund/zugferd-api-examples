// ZUGFeRD per API: Rechnung anlegen, PDF/A-3 erzeugen, Ergebnis prüfen. Node.js 18+, ohne Abhängigkeiten.
//   API_KEY=... [API_BASE_URL=https://...] node zugferd.mjs
import { readFile, writeFile } from "node:fs/promises";

const BASE_URL = (process.env.API_BASE_URL || "https://www.e-rechnungsfreund.de").replace(/\/+$/, "");
const API_KEY = process.env.API_KEY || (console.error("API_KEY setzen"), process.exit(1));
const HEADERS = { Authorization: `Api-Key ${API_KEY}` };

async function call(path, expected, init = {}) {
  const response = await fetch(`${BASE_URL}${path}`, { method: "POST", ...init, headers: { ...HEADERS, ...init.headers } });
  if (response.status !== expected) {
    console.error(`${path}: HTTP ${response.status}\n${await response.text()}`);
    process.exit(1);
  }
  return response;
}

// 1. Rechnung aus invoice.json anlegen
const invoice = await readFile(new URL("./invoice.json", import.meta.url), "utf8");
const { id } = await (await call("/api/v1/invoices/", 201, { body: invoice, headers: { "Content-Type": "application/json" } })).json();

// 2. ZUGFeRD-PDF (PDF/A-3b mit eingebettetem XML) erzeugen
const pdf = Buffer.from(await (await call(`/api/v1/invoices/${id}/generate_zugferd_pdf/`, 200)).arrayBuffer());
await writeFile("invoice.pdf", pdf);

// 3. Erzeugte Datei prüfen lassen
const form = new FormData();
form.append("invoice_file", new Blob([pdf], { type: "application/pdf" }), "invoice.pdf");
const result = await (await call("/api/v1/validate/", 200, { body: form })).json();
console.log("invoice.pdf gespeichert, gültig:", result.is_valid, result.errors);
