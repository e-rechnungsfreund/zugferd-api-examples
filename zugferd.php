<?php
// ZUGFeRD per API: Rechnung anlegen, PDF/A-3 erzeugen, Ergebnis prüfen. Braucht ext-curl.
//   API_KEY=... [API_BASE_URL=https://...] php zugferd.php
$base = rtrim(getenv('API_BASE_URL') ?: 'https://www.e-rechnungsfreund.de', '/');
$key = getenv('API_KEY') ?: exit("API_KEY setzen\n");

function call(string $base, string $key, string $path, int $expected, $body, array $headers = []): string
{
    $ch = curl_init($base . $path);
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $body,
        CURLOPT_HTTPHEADER => array_merge(["Authorization: Api-Key $key"], $headers),
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 120,
    ]);
    $response = curl_exec($ch);
    $status = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    if ($response === false || $status !== $expected) {
        exit("$path: HTTP $status\n" . ($response === false ? curl_error($ch) : $response) . "\n");
    }
    return $response;
}

// 1. Rechnung aus invoice.json anlegen
$invoice = file_get_contents(__DIR__ . '/invoice.json');
$id = json_decode(call($base, $key, '/api/v1/invoices/', 201, $invoice, ['Content-Type: application/json']), true)['id'];

// 2. ZUGFeRD-PDF (PDF/A-3b mit eingebettetem XML) erzeugen
$pdf = call($base, $key, "/api/v1/invoices/$id/generate_zugferd_pdf/", 200, '');
file_put_contents('invoice.pdf', $pdf);

// 3. Erzeugte Datei prüfen lassen
$file = new CURLFile('invoice.pdf', 'application/pdf', 'invoice.pdf');
$result = json_decode(call($base, $key, '/api/v1/validate/', 200, ['invoice_file' => $file]), true);
echo 'invoice.pdf gespeichert, gültig: ', var_export($result['is_valid'], true), PHP_EOL;
print_r($result['errors']);
