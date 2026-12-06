<?php
// 925law – Kontaktformular-Verarbeitung
// 1) sendet die Nachricht an die Kanzlei (Text)
// 2) sendet dem Absender eine kurze automatische Eingangsbestätigung (Deutsch + Englisch, HTML + Logo + Textfassung).
//    Der Nachrichtentext wird dabei bewusst NICHT wiederholt: sonst könnte jeder
//    über das Formular beliebige Texte als Mail von kontakt@925law.de an fremde
//    Adressen verschicken lassen (Spam-/Phishing-Relay).
// Antwort per JSON (AJAX) oder Redirect auf die Sprachseite (falls JavaScript aus ist).

$EMPFAENGER = 'kontakt@925law.de';   // Zieladresse (Kanzlei)
$ABSENDER   = 'kontakt@925law.de';   // Muss eine existierende Adresse deiner Domain sein

// Grenzen für die Eingaben
$MAX_NAME    = 100;
$MAX_EMAIL   = 254;
$MAX_MESSAGE = 5000;

// Rate-Limit: höchstens $RATE_MAX Nachrichten je Absender-IP innerhalb von $RATE_WINDOW Sekunden
$RATE_MAX    = 5;
$RATE_WINDOW = 3600;

// 925-Stempel (Koralle-Ringe #FF7A5C, "925" in #161616, weißer Grund) als PNG 192 × 192 (angezeigt 96 × 96),
// Base64, als Inline-Bild (CID) in der Bestätigungsmail. Bewusst kein SVG und keine Bild-URL (Mailclients, Passwortschutz).
$LOGO_B64 = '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';

$wantsJson = (
  (isset($_SERVER['HTTP_X_REQUESTED_WITH']) && strtolower($_SERVER['HTTP_X_REQUESTED_WITH']) === 'xmlhttprequest')
  || (isset($_SERVER['HTTP_ACCEPT']) && strpos($_SERVER['HTTP_ACCEPT'], 'application/json') !== false)
);

$lang = (($_POST['lang'] ?? 'en') === 'de') ? 'de' : 'en';
$back = ($lang === 'de') ? '/de/' : '/';   // Rücksprung ohne JavaScript: jeweilige Startseite …
// … oder, wenn bekannt, die Seite, auf der das Formular abgeschickt wurde (gleiche Domain, nur der Pfad).
$refHost = parse_url($_SERVER['HTTP_REFERER'] ?? '', PHP_URL_HOST);
$refPath = parse_url($_SERVER['HTTP_REFERER'] ?? '', PHP_URL_PATH);
if ($refHost === ($_SERVER['HTTP_HOST'] ?? '') && is_string($refPath)
    && preg_match('#^/[A-Za-z0-9/_.-]*$#', $refPath) && strpos($refPath, '//') === false && strpos($refPath, '..') === false) {
  $back = $refPath;
}

function antwort_ok($wantsJson, $back) {
  if ($wantsJson) {
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode(['ok' => true]);
  } else {
    header('Location: ' . $back . '?sent=1#form-thanks', true, 303);   // #form-thanks: ohne JavaScript per CSS :target sichtbar
  }
  exit;
}
function antwort_fehler($code, $wantsJson, $back, $status = 400) {
  if ($wantsJson) {
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode(['ok' => false, 'error' => $code]);
  } else {
    header('Location: ' . $back . '?error=' . rawurlencode($code) . '#form-status', true, 303);
  }
  exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
  antwort_fehler('method', $wantsJson, $back, 405);
}

// Spam-Falle: unsichtbares Feld, das nur Bots ausfüllen. Verdächtige Nachrichten werden
// trotzdem (markiert) zugestellt, damit keine echte Anfrage verloren geht – aber ohne
// automatische Antwort an die angegebene Adresse.
$spamVerdacht = !empty($_POST['fax_ref']);
// Zeit-Prüfung: Das Formular-Script schickt mit, wie lange die Seite bis zum Absenden offen war.
// Unter 3 Sekunden füllt kein Mensch Name, E-Mail und Nachricht aus. Ohne JavaScript fehlt
// das Feld; dann greift nur die Spam-Falle.
if (isset($_POST['fill_ms']) && ctype_digit((string)$_POST['fill_ms']) && (int)$_POST['fill_ms'] < 3000) {
  $spamVerdacht = true;
}

// Nur Zeichenketten annehmen: name[]=… o. Ä. ergibt sonst in PHP 8 einen TypeError (Fehler 500)
$str     = function ($k) { return is_string($_POST[$k] ?? null) ? trim($_POST[$k]) : ''; };
$name    = $str('name');
$email   = $str('email');
$message = str_replace(["\r\n", "\r"], "\n", $str('message'));   // Zeilenumbruch = 1 Zeichen, wie maxlength im Browser
$consent = !empty($_POST['consent']);

if ($name === '' || $message === '' || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
  antwort_fehler('validation', $wantsJson, $back);
}
if (mb_strlen($name) > $MAX_NAME || strlen($email) > $MAX_EMAIL || mb_strlen($message) > $MAX_MESSAGE) {
  antwort_fehler('length', $wantsJson, $back);
}
if (!$consent) {
  antwort_fehler('consent', $wantsJson, $back);
}

// ---------------------------------------------------------------
// Rate-Limit je IP (IP nur als Tages-Hash). Der tägliche Cronjob (bearbeiten/server/logs_aufraeumen.php)
// löscht die Dateien nach 24 Stunden: so gilt die Frist "spätestens 48 Stunden" aus der Datenschutzerklärung.
// ---------------------------------------------------------------
// Speicherort auf Hetzner: public_html/.925law-rl/ (per .htaccess gesperrt). __DIR__ ist dort
// /usr/www/users/e3ersy (der Webroot), der erste Versuch dirname(__DIR__)/tmp/925law-rl ist daher
// nicht beschreibbar und greift nur auf anderen Servern. Der Cronjob räumt beide Ordner auf.
$RL_DIR = dirname(__DIR__) . '/tmp/925law-rl';
if (!is_dir($RL_DIR)) { @mkdir($RL_DIR, 0700, true); }
if (!is_dir($RL_DIR) || !is_writable($RL_DIR)) {
  $RL_DIR = __DIR__ . '/.925law-rl';
  if (!is_dir($RL_DIR)) { @mkdir($RL_DIR, 0700, true); }
  if (!is_dir($RL_DIR) || !is_writable($RL_DIR)) { $RL_DIR = sys_get_temp_dir(); }   // Notfall: Formular soll nie daran scheitern
}
$ip = $_SERVER['REMOTE_ADDR'] ?? '';
if ($ip !== '') {
  $rlFile = $RL_DIR . '/925law-rl-' . hash('sha256', $ip . '|' . gmdate('Y-m-d')) . '.json';
  $fh = @fopen($rlFile, 'c+');
  if ($fh && flock($fh, LOCK_EX)) {
    $raw   = stream_get_contents($fh);
    $times = $raw !== '' ? (json_decode($raw, true) ?: []) : [];
    $now   = time();
    $times = array_values(array_filter($times, function ($t) use ($now, $RATE_WINDOW) { return is_int($t) && $t > $now - $RATE_WINDOW; }));
    if (count($times) >= $RATE_MAX) {
      flock($fh, LOCK_UN); fclose($fh);
      antwort_fehler('ratelimit', $wantsJson, $back, 429);
    }
    $times[] = $now;
    ftruncate($fh, 0); rewind($fh); fwrite($fh, json_encode($times));
    flock($fh, LOCK_UN); fclose($fh);
  }
  // Alte Rate-Limit-Dateien (älter als 24 Stunden) löschen; zusätzlich räumt der tägliche Cronjob auf
  foreach (glob($RL_DIR . '/925law-rl-*.json') ?: [] as $old) {
    if (@filemtime($old) < time() - 86400) { @unlink($old); }
  }
}

$safeName  = str_replace(["\r", "\n"], ' ', $name);
$safeEmail = str_replace(["\r", "\n"], '', $email);
// Anrede der Bestätigung: Namen nur übernehmen, wenn er wie reiner Text aussieht (kein "@", "http", "www.",
// höchstens 60 Zeichen). Sonst neutrale Anrede, damit niemand über das Namensfeld Links oder Adressen
// als Mail von kontakt@925law.de an fremde Empfänger schicken kann.
$greetName = (mb_strlen($safeName) <= 60 && !preg_match('#(@|http|www\.)#i', $safeName)) ? $safeName : '';
$zeit      = gmdate('Y-m-d H:i') . ' UTC';

// ---------------------------------------------------------------
// 1) Benachrichtigung an die Kanzlei (Text)
// ---------------------------------------------------------------
$subject = ($spamVerdacht ? '[SPAM-VERDACHT] ' : '') . 'Neue Nachricht über 925law.de';
$body =
  "Neue Kontaktanfrage über die Website\n\n" .
  "Name:          " . $safeName . "\n" .
  "E-Mail:        " . $safeEmail . "\n" .
  "Sprache:       " . ($lang === 'en' ? 'Englisch' : 'Deutsch') . "\n" .
  "Datenschutz:   zur Kenntnis genommen (" . $zeit . ")\n" .
  ($spamVerdacht ? "Hinweis:       Spam-Falle ausgelöst – vermutlich automatisiert.\n" : '') .
  "\nNachricht:\n" . wordwrap($message, 990, "\n", true) . "\n";

$headers  = 'From: 925law Website <' . $ABSENDER . ">\r\n";
$headers .= 'Reply-To: <' . $safeEmail . ">\r\n";
$headers .= "MIME-Version: 1.0\r\n";
$headers .= "Content-Type: text/plain; charset=UTF-8\r\n";
$headers .= "Content-Transfer-Encoding: 8bit\r\n";

$sent = mail($EMPFAENGER, '=?UTF-8?B?' . base64_encode($subject) . '?=', $body, $headers, '-f ' . $ABSENDER);

if (!$sent) {
  error_log('925law kontakt.php: mail() an die Kanzlei fehlgeschlagen');   // keine personenbezogenen Daten ins Log
  antwort_fehler('mail', $wantsJson, $back, 500);
}

if ($spamVerdacht) {
  antwort_ok($wantsJson, $back);
}

// ---------------------------------------------------------------
// 2) Automatische Eingangsbestätigung an den Absender
//    Eine Mail auf Deutsch UND Englisch: zuerst die Sprache der Formularseite ($lang),
//    darunter die andere. Aufbau: multipart/related { multipart/alternative { Text, HTML }, Logo-PNG (CID) }.
//    Kurz, ohne Wiederholung der Nachricht. Fehlversand bricht die Verarbeitung nicht ab.
// ---------------------------------------------------------------
$T = [
  'de' => [
    'label'   => 'Deutsch',
    'below'   => 'Deutsche Fassung unten.',
    'subject' => 'Ihre Nachricht an 925law',
    'greet'   => 'Guten Tag {NAME},',
    'greet0'  => 'Guten Tag,',
    'p1'      => 'vielen Dank für Ihre Nachricht, sie ist bei mir angekommen. Ich melde mich in der Regel innerhalb eines Arbeitstags unter dieser E-Mail-Adresse.',
    'p2'      => 'Läuft eine Frist, rufen Sie mich bitte an: {TEL}.',
    'p_docs'  => 'Damit ich Ihre Sache schnell einschätzen kann, schicken Sie mir bitte als Antwort auf diese E-Mail die wichtigsten Unterlagen, etwa die Kündigung, den Vertrag, die Rechnung oder das Schreiben der Gegenseite. Nennen Sie mir dabei jede Frist, die Sie kennen.',
    'p_fee'   => 'Das Erstgespräch kostet 225 € inkl. USt. Beauftragen Sie mich danach in derselben Sache, rechne ich den Betrag voll an.',
    'tel'     => '030 75003173',
    'p3'      => 'Bitte beachten Sie: Diese automatische Bestätigung ist noch keine Rechtsberatung. Eine rechtliche Einschätzung erhalten Sie erst, nachdem ich Ihr Anliegen persönlich geprüft habe.',
    'signoff' => 'Mit freundlichen Grüßen',
    'auto'    => 'Diese E-Mail wurde automatisch erzeugt. Falls Sie keine Nachricht über 925law.de gesendet haben, ignorieren Sie diese E-Mail bitte.',
    'phone'   => 'Telefon',
    'imprint' => 'Impressum',
    'impUrl'  => 'https://925law.de/de/impressum.html',
  ],
  'en' => [
    'label'   => 'English',
    'below'   => 'English version below.',
    'subject' => 'Your message to 925law',
    'greet'   => 'Dear {NAME},',
    'greet0'  => 'Hello,',
    'p1'      => 'Thank you for your enquiry. It has reached me, and I will usually reply to this email address within one business day.',
    'p2'      => 'If a deadline is running, please call me: {TEL}.',
    'p_docs'  => 'To help me assess your matter quickly, please reply to this email with the key documents, such as the notice of dismissal, the contract, the invoice or the other side’s letter, and tell me about any deadline you know of.',
    'p_fee'   => 'The first consultation costs €225 incl. VAT and is credited in full if you then instruct me in the same matter.',
    'tel'     => '+49 30 75003173',
    'p3'      => 'Please note: this automated confirmation is not legal advice. You will only receive a legal assessment once I have personally reviewed your matter.',
    'signoff' => 'Kind regards',
    'auto'    => 'This is an automated confirmation. If you did not submit a message via 925law.de, please ignore this email.',
    'phone'   => 'Phone',
    'imprint' => 'Legal notice (Impressum)',
    'impUrl'  => 'https://925law.de/impressum.html',
  ],
];
$order = ($lang === 'de') ? ['de', 'en'] : ['en', 'de'];
$first = $T[$order[0]];
$other = $T[$order[1]];

$replySubject = $first['subject'] . ' / ' . $other['subject'];

// ---- Textfassung ----
$line = str_repeat('-', 60);
$replyText = $other['below'] . "\n\n";
foreach ($order as $i => $l) {
  $t = $T[$l];
  if ($i > 0) { $replyText .= "\n" . $line . "\n\n"; }
  $replyText .=
    strtoupper($t['label']) . "\n\n" .
    ($greetName !== '' ? str_replace('{NAME}', $greetName, $t['greet']) : $t['greet0']) . "\n\n" .
    $t['p1'] . "\n\n" .
    str_replace('{TEL}', $t['tel'], $t['p2']) . "\n\n" .
    $t['p_docs'] . "\n\n" .
    $t['p_fee'] . "\n\n" .
    $t['p3'] . "\n\n" .
    $t['signoff'] . "\nMax Englhard\nRechtsanwalt\n\n" .
    $t['auto'] . "\n";
}
$replyText .=
  "\n" . $line . "\n" .
  "925law · Max Englhard, Rechtsanwalt\n" .
  "Kaiserkorso 2, 12101 Berlin\n" .
  $T['de']['phone'] . ' / ' . $T['en']['phone'] . ": +49 30 75003173\n" .
  "E-Mail / Email: kontakt@925law.de\n" .
  $first['imprint'] . ': ' . $first['impUrl'] . "\n" .
  $other['imprint'] . ': ' . $other['impUrl'] . "\n";
$replyText = wordwrap($replyText, 76, "\n", false);

// ---- HTML-Fassung (Tabellenlayout, nur Inline-Styles, keine externen Ressourcen) ----
$nameHtml = htmlspecialchars($greetName, ENT_QUOTES, 'UTF-8');
$font     = "Arial, Helvetica, sans-serif";
$pStyle   = 'margin:0 0 14px 0;font-family:' . $font . ';font-size:15px;line-height:1.6;color:#161616;';
$smallP   = 'margin:0;font-family:' . $font . ';font-size:12px;line-height:1.5;color:#6b6b6b;';
$linkSt   = 'color:#161616;text-decoration:underline;';

$sections = '';
foreach ($order as $i => $l) {
  $t   = $T[$l];
  $tel = '<a href="tel:+493075003173" style="' . $linkSt . 'white-space:nowrap;">' . htmlspecialchars($t['tel'], ENT_QUOTES, 'UTF-8') . '</a>';
  if ($i > 0) {
    $sections .= '<tr><td style="padding:14px 0 28px 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>' .
      '<td style="border-top:2px solid #FF7A5C;font-size:0;line-height:0;height:1px;">&nbsp;</td></tr></table></td></tr>';
  }
  $sections .=
    '<tr><td lang="' . $l . '" style="padding:0;">' .
    '<p style="margin:0 0 16px 0;font-family:' . $font . ';font-size:11px;line-height:1.4;letter-spacing:1.5px;text-transform:uppercase;font-weight:bold;color:#6b6b6b;">' . $t['label'] . '</p>' .
    '<p style="' . $pStyle . '">' . ($greetName !== '' ? str_replace('{NAME}', $nameHtml, htmlspecialchars($t['greet'], ENT_QUOTES, 'UTF-8')) : htmlspecialchars($t['greet0'], ENT_QUOTES, 'UTF-8')) . '</p>' .
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['p1'], ENT_QUOTES, 'UTF-8') . '</p>' .
    '<p style="' . $pStyle . 'font-weight:bold;">' . str_replace('{TEL}', $tel, htmlspecialchars($t['p2'], ENT_QUOTES, 'UTF-8')) . '</p>' .
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['p_docs'], ENT_QUOTES, 'UTF-8') . '</p>' .
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['p_fee'], ENT_QUOTES, 'UTF-8') . '</p>' .
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['p3'], ENT_QUOTES, 'UTF-8') . '</p>' .
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['signoff'], ENT_QUOTES, 'UTF-8') . '<br>Max Englhard<br>Rechtsanwalt</p>' .
    '<p style="' . $smallP . 'color:#888888;">' . htmlspecialchars($t['auto'], ENT_QUOTES, 'UTF-8') . '</p>' .
    '</td></tr>';
}

$replyHtml =
  '<!DOCTYPE html><html lang="' . $order[0] . '"><head><meta charset="utf-8">' .
  '<meta name="viewport" content="width=device-width, initial-scale=1">' .
  '<meta name="color-scheme" content="light"><meta name="supported-color-schemes" content="light">' .
  '<title>' . htmlspecialchars($replySubject, ENT_QUOTES, 'UTF-8') . '</title></head>' .
  '<body style="margin:0;padding:0;background:#ffffff;">' .
  '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;"><tr><td style="padding:28px 16px;">' .
  '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:560px;">' .
  '<tr><td style="padding:0 0 24px 0;"><img src="cid:logo925@925law.de" width="96" height="96" alt="925law" style="display:block;border:0;outline:none;width:96px;height:96px;"></td></tr>' .
  '<tr><td style="padding:0 0 20px 0;"><p style="' . $smallP . '">' . htmlspecialchars($other['below'], ENT_QUOTES, 'UTF-8') . '</p></td></tr>' .
  $sections .
  '<tr><td style="padding:28px 0 0 0;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>' .
  '<td style="border-top:1px solid #e3e3e3;padding:16px 0 0 0;">' .
  '<p style="' . $smallP . '"><strong style="color:#161616;">925law</strong> · Max Englhard, Rechtsanwalt<br>' .
  'Kaiserkorso 2, 12101 Berlin<br>' .
  $T['de']['phone'] . ' / ' . $T['en']['phone'] . ': <a href="tel:+493075003173" style="color:#6b6b6b;text-decoration:underline;white-space:nowrap;">+49 30 75003173</a><br>' .
  'E-Mail / Email: <a href="mailto:kontakt@925law.de" style="color:#6b6b6b;text-decoration:underline;">kontakt@925law.de</a><br>' .
  '<a href="' . $first['impUrl'] . '" style="color:#6b6b6b;text-decoration:underline;">' . htmlspecialchars($first['imprint'], ENT_QUOTES, 'UTF-8') . '</a> · ' .
  '<a href="' . $other['impUrl'] . '" style="color:#6b6b6b;text-decoration:underline;">' . htmlspecialchars($other['imprint'], ENT_QUOTES, 'UTF-8') . '</a></p>' .
  '</td></tr></table></td></tr>' .
  '</table></td></tr></table></body></html>';

// ---- MIME-Aufbau ----
$rel   = '=_rel_' . bin2hex(random_bytes(12));
$alt   = '=_alt_' . bin2hex(random_bytes(12));
$msgId = '<' . bin2hex(random_bytes(16)) . '.' . time() . '@925law.de>';

// Kopfzeilen: nur feste Werte bzw. $ABSENDER; die Empfängeradresse ist geprüft und ohne CR/LF.
$replyHeaders  = 'From: 925law <' . $ABSENDER . ">\r\n";
$replyHeaders .= 'Reply-To: <' . $ABSENDER . ">\r\n";
$replyHeaders .= 'Date: ' . date('r') . "\r\n";
$replyHeaders .= 'Message-ID: ' . $msgId . "\r\n";
$replyHeaders .= "Auto-Submitted: auto-replied\r\n";
$replyHeaders .= "X-Auto-Response-Suppress: All\r\n";
$replyHeaders .= 'Content-Language: ' . $order[0] . ', ' . $order[1] . "\r\n";
$replyHeaders .= "MIME-Version: 1.0\r\n";
$replyHeaders .= "Content-Type: multipart/related; type=\"multipart/alternative\";\r\n\tboundary=\"" . $rel . '"';   // gefaltet: Zeile < 78 Zeichen

$b  = "This is a multi-part message in MIME format.\r\n\r\n";
$b .= '--' . $rel . "\r\n";
$b .= 'Content-Type: multipart/alternative; boundary="' . $alt . "\"\r\n\r\n";
$b .= '--' . $alt . "\r\n";
$b .= "Content-Type: text/plain; charset=UTF-8\r\n";
$b .= "Content-Transfer-Encoding: base64\r\n\r\n";
$b .= chunk_split(base64_encode($replyText), 76, "\r\n");
$b .= '--' . $alt . "\r\n";
$b .= "Content-Type: text/html; charset=UTF-8\r\n";
$b .= "Content-Transfer-Encoding: base64\r\n\r\n";
$b .= chunk_split(base64_encode($replyHtml), 76, "\r\n");
$b .= '--' . $alt . "--\r\n\r\n";
$b .= '--' . $rel . "\r\n";
$b .= "Content-Type: image/png; name=\"925law.png\"\r\n";
$b .= "Content-Transfer-Encoding: base64\r\n";
$b .= "Content-ID: <logo925@925law.de>\r\n";
$b .= "Content-Disposition: inline; filename=\"925law.png\"\r\n\r\n";
$b .= chunk_split($LOGO_B64, 76, "\r\n");
$b .= '--' . $rel . "--\r\n";

// Betreff als zwei Encoded-Words (je höchstens 75 Zeichen, RFC 2047); Leerraum dazwischen zeigen Mailclients nicht an.
$replySubjectHdr = '=?UTF-8?B?' . base64_encode($first['subject']) . '?= =?UTF-8?B?' . base64_encode(' / ' . $other['subject']) . '?=';

if (!mail($safeEmail, $replySubjectHdr, $b, $replyHeaders, '-f ' . $ABSENDER)) {
  error_log('925law kontakt.php: Eingangsbestätigung konnte nicht gesendet werden');
}

antwort_ok($wantsJson, $back);
