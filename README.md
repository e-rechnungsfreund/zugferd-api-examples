# ZUGFeRD per API in 20 Zeilen

Beispiele für die Public API von [E-Rechnungsfreund](https://www.e-rechnungsfreund.de/de/api/?mtm_campaign=profil-github),
einem Online-Tool zum Erstellen, Prüfen und Empfangen von E-Rechnungen (ZUGFeRD, XRechnung).

Vier kleine Skripte (curl, Python, PHP, Node.js), die über die Public API (`/api/v1/`) dasselbe tun:

1. `POST /api/v1/invoices/` legt die Rechnung aus [`invoice.json`](invoice.json) an und
   liefert ihre `id`.
2. `POST /api/v1/invoices/{id}/generate_zugferd_pdf/` erzeugt daraus ein ZUGFeRD-PDF
   (PDF/A-3b mit eingebettetem XML, EN 16931) und speichert es als `invoice.pdf`.
3. `POST /api/v1/validate/` (Formularfeld `invoice_file`) prüft die erzeugte Datei und gibt
   `is_valid` und `errors` aus.

Endpunkte und Felder stammen aus dem OpenAPI-Schema:
<https://www.e-rechnungsfreund.de/api/v1/schema/>.

## Voraussetzungen

- Ein kostenloses Konto bei [E-Rechnungsfreund](https://www.e-rechnungsfreund.de/de/?mtm_campaign=profil-github)
  und ein API-Key (im Konto unter „API-Keys“ anlegen). Die API ist in allen Plänen enthalten, im Rahmen der
  Kontingente des Plans ([Preise und Limits](https://www.e-rechnungsfreund.de/de/pricing/?mtm_campaign=profil-github)).
- Der Key wird **nur** aus der Umgebungsvariable `API_KEY` gelesen – nie in den Code schreiben
  oder einchecken. Am besten per `read -rs` setzen (siehe unten), dann steht er nicht in der
  Shell-History.
- Optional `API_BASE_URL` (Standard: `https://www.e-rechnungsfreund.de`).

## Aufruf

```bash
read -rs API_KEY && export API_KEY  # Key eingeben, landet nicht in der Shell-History

./zugferd.sh        # curl + jq
python zugferd.py   # Python 3.9+ mit requests (pip install requests)
php zugferd.php     # PHP 8 mit ext-curl
node zugferd.mjs    # Node.js 18+ (ohne Abhängigkeiten)
```

Jedes Skript legt in Ihrem Konto eine neue Rechnung mit der Nummer aus `invoice.json` an (zählt in das
Rechnungskontingent Ihres Plans). Für weitere Läufe die `invoice_number` ändern.

## Anleitungen

Vollständige Skripte zu den Schritt-für-Schritt-Anleitungen im
[Entwicklerbereich](https://www.e-rechnungsfreund.de/de/api/?mtm_campaign=profil-github):

| Anleitung | Dateien |
|---|---|
| Erste E-Rechnung: Konto prüfen, Rechnung anlegen, ZUGFeRD-PDF und XRechnung-XML laden | `first_invoice.sh`, `first_invoice.py`, [`xrechnung-invoice.json`](xrechnung-invoice.json) |
| Prüffehler verstehen und beheben: Feldfehler, Geschäftsregeln mit `validate_draft`, Regel-Erklärung | `check_invoice.sh`, `check_invoice.py` |
| Webhook-Empfänger: Signatur prüfen, Duplikate erkennen, sofort mit 2xx antworten | `webhook_receiver_flask.py` (Python, Flask), `webhook_receiver_express.mjs` (Node.js, Express), `webhook_send_test.sh`/`.py` (signierte Testnachricht an den lokalen Empfänger), [`webhook_signature_example.json`](webhook_signature_example.json) (Testwerte für die eigene Signaturprüfung) |
| Ausgangsrechnung im Lebenszyklus: anlegen und exportieren, Status `issued`, Zahlung erfassen, bezahlte Rechnungen abfragen | `invoice_lifecycle.sh`, `invoice_lifecycle.py` |
| Eingangsrechnung prüfen und übernehmen: Prüfbericht auswerten, als Eingangsrechnung ablegen, optional freigeben | `incoming_invoice.sh`, `incoming_invoice.py` |
| Export für den Steuerberater: ZIP eines Monats anfordern und laden (Plan mit Steuerberater-Export nötig) | `tax_advisor_export.sh`, `tax_advisor_export.py` |

```bash
./first_invoice.sh                       # bzw. python first_invoice.py
./invoice_lifecycle.sh                   # bzw. python invoice_lifecycle.py
./incoming_invoice.sh rechnung.xml --approve   # bzw. python incoming_invoice.py rechnung.xml --approve
./tax_advisor_export.sh 2026-10          # ohne Monat: Vormonat; bzw. python tax_advisor_export.py
python check_invoice.py invoice.json     # --create legt die Rechnung an, wenn die Prüfung sauber ist
WEBHOOK_SECRET=... python webhook_receiver_flask.py   # bzw. node webhook_receiver_express.mjs
WEBHOOK_SECRET=... ./webhook_send_test.sh             # in einem zweiten Terminal
```

Die Webhook-Skripte brauchen kein `API_KEY`, sondern das Signatur-Geheimnis des Webhook-Ziels in `WEBHOOK_SECRET`.

## Rezepte für Sonderfälle

Rechnungsdaten zu den [Rezepten im Entwicklerbereich](https://www.e-rechnungsfreund.de/de/api/?mtm_campaign=profil-github), je Datei ein Sonderfall.
Aufruf wie `invoice.json`: zuerst `POST /api/v1/invoices/validate_draft/` (prüft, speichert nichts), dann
`POST /api/v1/invoices/`. Summen und Steuerbeträge rechnet der Server; `basis_amount` und `tax_amount` in
`tax_breakdowns` sind nur Platzhalter.

| Rezept | Datei |
|---|---|
| [Rundung und Summen](https://www.e-rechnungsfreund.de/de/api/recipes/rounding/?mtm_campaign=profil-github) (BR-CO-10, BR-CO-13, BR-CO-15, BR-CO-17) | [`recipes/rounding.json`](recipes/rounding.json) |
| [Mischsätze 19 % und 7 % mit Rabatt](https://www.e-rechnungsfreund.de/de/api/recipes/mixed-vat-rates/?mtm_campaign=profil-github) (BR-S-08) | [`recipes/mixed-vat-rates.json`](recipes/mixed-vat-rates.json) |
| [Kleinunternehmer nach § 19 UStG](https://www.e-rechnungsfreund.de/de/api/recipes/small-business/?mtm_campaign=profil-github), Kategorie E mit Befreiungsgrund (BR-E-10, BR-S-05) | [`recipes/small-business.json`](recipes/small-business.json) |
| [Reverse Charge nach § 13b UStG](https://www.e-rechnungsfreund.de/de/api/recipes/reverse-charge/?mtm_campaign=profil-github), Kategorie AE mit VATEX-EU-AE (BR-AE-02, BR-AE-10) | [`recipes/reverse-charge.json`](recipes/reverse-charge.json) |
| [Storno/Korrektur](https://www.e-rechnungsfreund.de/de/api/recipes/credit-note/?mtm_campaign=profil-github) mit Typcode 381 und Bezug auf die Ursprungsrechnung (BR-27, BR-55) | [`recipes/credit-note.json`](recipes/credit-note.json) |
| [Schlussrechnung nach einer Abschlagsrechnung](https://www.e-rechnungsfreund.de/de/api/recipes/final-invoice/?mtm_campaign=profil-github), gezahlter Betrag BT-113 (BR-CO-16) | [`recipes/final-invoice.json`](recipes/final-invoice.json) |
| [XRechnung an eine Behörde mit Leitweg-ID](https://www.e-rechnungsfreund.de/de/api/recipes/leitweg-id/?mtm_campaign=profil-github) (BR-DE-15) | [`xrechnung-invoice.json`](xrechnung-invoice.json) |

```bash
curl -sS -X POST "$API_BASE_URL/api/v1/invoices/validate_draft/" -H "Authorization: Api-Key $API_KEY" \
  -H "Content-Type: application/json" -d @recipes/small-business.json
```

## GitHub Action

[`validate-e-invoices.yml`](validate-e-invoices.yml) ist ein Beispiel-Workflow für die GitHub Action
[E-Rechnung prüfen](https://github.com/e-rechnungsfreund/validate-e-invoice-action): Er prüft bei jedem Push und
Pull Request die Rechnungsdateien des Repos über `POST /api/v1/validate/` und schreibt das Ergebnis je Datei in die
Job-Zusammenfassung. Datei nach `.github/workflows/` kopieren und den API-Key als Repository-Secret
`E_INVOICE_API_KEY` hinterlegen (Settings > Secrets and variables > Actions); ein Test-Key (Präfix `erf_test_`)
zählt nicht zum Kontingent des Plans.

## Bruno-Collection

[`bruno/`](bruno) ist eine fertige Collection für den API-Client [Bruno](https://www.usebruno.com/) (ab Version 3.1, Format
[OpenCollection YAML](https://docs.usebruno.com/opencollection-yaml/overview)). Alle Beispieldaten sind künstlich.

| Ordner | Aufrufe |
|---|---|
| (oben) | Konto ansehen, gut als Test des API-Keys |
| Rechnung prüfen | Rechnungsdaten prüfen, Datei prüfen, Regel nachschlagen |
| Rechnung anlegen | Rechnung anlegen, ZUGFeRD-PDF erzeugen, Datei laden |
| Rechnungsakten | Rechnungsakten suchen und lesen, Status setzen |

1. In Bruno „Open Collection“ wählen und den Ordner `bruno` öffnen.
2. Umgebung „Production“ wählen und dort als geheime Variable `apiKey` den API-Key eintragen. Bruno speichert den Wert
   verschlüsselt auf Ihrem Rechner, nicht in den Dateien der Collection.
3. „Konto ansehen“ senden, danach die Ordner der Reihe nach. Die Aufrufe übernehmen die IDs aus der vorigen Antwort.

Zum Ausprobieren einen Test-Key (beginnt mit `erf_test_`) nehmen: Er legt nur Test-Rechnungen an. Der Ordner
„Rechnungsakten“ braucht einen Live-Key, Test-Keys lehnt die API dort mit `403` ab. **Dauerhafte Änderungen** machen nur
„Rechnung anlegen“, „ZUGFeRD-PDF erzeugen“ und „Status setzen“; sie tragen den Tag `changes-data`.

Ohne Oberfläche läuft die Collection mit der Bruno-CLI, aufgerufen im Ordner `bruno`:

```bash
npx @usebruno/cli@4.4.0 run -r --env production --env-var "apiKey=$API_KEY"
```

Mit einem Live-Key legt der Lauf eine Rechnung an und stellt sie endgültig aus. Mit `--exclude-tags=changes-data` legt
er nichts an und ändert keine Rechnung; „Datei prüfen“ zählt weiter zum Prüfkontingent. Dann schlagen „Datei laden“ und
„Rechnungsakte lesen“ mangels ID mit `404` fehl. Mit einem Test-Key schlagen die drei Aufrufe unter „Rechnungsakten“
fehl (`403`, danach zweimal `404`).

## Postman, Insomnia

Postman und Insomnia importieren das OpenAPI-Schema direkt: „Import“ → URL
`https://www.e-rechnungsfreund.de/api/v1/schema/`. Als Authentifizierung einen Header
`Authorization: Api-Key <Ihr Key>` setzen. So ist die Sammlung immer auf dem Stand der API.

## Fehler

Alle Fehler kommen nach RFC 7807 als JSON mit `type`, `title`, `status` und `detail`
(lesbare Meldung); die Skripte geben bei einem Fehler Status und Antwort aus.

- `401`/`403`: Key fehlt, ist ungültig oder die Rechnung gehört zu einem anderen Konto.
- `400` bei `/invoices/`: Feldfehler (`errors`, `validation_errors`).
- `400` bei `generate_zugferd_pdf`: Die Rechnung ist unvollständig oder besteht die Prüfung
  nicht; `detail` beschreibt den Grund, `details` nennt bei Prüffehlern die verletzten Regeln.
- `402`: Kontingent des Plans für diesen Monat erreicht.
- `413`/`503`/`504` bei `generate_zugferd_pdf` und `validate`: Größenlimit überschritten bzw.
  Prüfdienst ausgelastet oder zu langsam; `code` nennt den Grund, `503`/`504` später wiederholen.
- `429`: Rate-Limit erreicht; die Grenzen stehen auf der
  [API-Seite](https://www.e-rechnungsfreund.de/de/api/?mtm_campaign=profil-github).

Alle Felder, das XRechnung-Format (`generate_xrechnung`) und die Download-Endpunkte beschreibt
die interaktive Dokumentation: <https://www.e-rechnungsfreund.de/api/v1/docs/>.

---

## English summary

Minimal examples (curl, Python, PHP, Node.js) for the public REST API of
[E-Rechnungsfreund](https://www.e-rechnungsfreund.de/en/api/?mtm_campaign=profil-github): create an invoice from
`invoice.json`, generate a ZUGFeRD PDF (PDF/A-3b, EN 16931) and validate it. Set your API key in the environment
variable `API_KEY` and run one of the scripts. OpenAPI schema: <https://www.e-rechnungsfreund.de/api/v1/schema/>,
interactive docs: <https://www.e-rechnungsfreund.de/api/v1/docs/>. A ready-made [Bruno](https://www.usebruno.com/)
collection is in `bruno/` (descriptions in German). To validate e-invoices in GitHub Actions, see
`validate-e-invoices.yml` and the action [Validate e-invoice](https://github.com/e-rechnungsfreund/validate-e-invoice-action).

## Lizenz / License

MIT, siehe [LICENSE](LICENSE).
