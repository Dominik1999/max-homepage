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
    'p1'      => 'vielen Dank für Ihre Nachricht, sie ist bei mir angekommen. Eine Antwort erhalten Sie in der Regel innerhalb eines Arbeitstags an diese E-Mail-Adresse.',
    'p2'      => 'Läuft eine Frist, rufen Sie mich bitte an: {TEL}.',
    'p_docs'  => 'Damit ich Ihre Sache schnell einschätzen kann, schicken Sie mir bitte als Antwort auf diese E-Mail die wichtigsten Unterlagen, etwa die Kündigung, den Vertrag, die Rechnung oder das Schreiben der Gegenseite. Nennen Sie mir dabei jede Frist, die Sie kennen.',
    'p_fee'   => 'Das Erstgespräch kostet 225 € inkl. USt. Beauftragen Sie mich danach in derselben Sache, rechne ich den Betrag voll an.',
    'tel'     => '030 75003173',
    'p3'      => 'Bitte beachten Sie: Diese automatische Bestätigung ist noch keine Rechtsberatung. Eine rechtliche Einschätzung erhalten Sie erst, nachdem ich Ihr Anliegen persönlich geprüft habe.',
    'signoff' => 'Mit freundlichen Grüßen',
    'title'   => 'Rechtsanwalt',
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
    'p1'      => 'Thank you for your enquiry; it has reached me. I will usually reply to this email address within one working day.',
    'p2'      => 'If a deadline is running, please call me: {TEL}.',
    'p_docs'  => 'To help me assess your matter quickly, please reply to this email with the key documents, such as the notice of dismissal, the contract, the invoice or the other side’s letter, and tell me about any deadline you know of.',
    'p_fee'   => 'The first consultation costs €225 incl. VAT and is credited in full if you then instruct me in the same matter.',
    'tel'     => '+49 30 75003173',
    'p3'      => 'Please note: this automated confirmation is not legal advice. You will only receive a legal assessment once I have personally reviewed your matter.',
    'signoff' => 'Kind regards',
    'title'   => 'Lawyer',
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
    $t['signoff'] . "\nMax Englhard\n" . $t['title'] . "\n\n" .
    $t['auto'] . "\n";
}
$replyText .=
  "\n" . $line . "\n" .
  "925law · Max Englhard, " . $first['title'] . "\n" .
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
    '<p style="' . $pStyle . '">' . htmlspecialchars($t['signoff'], ENT_QUOTES, 'UTF-8') . '<br>Max Englhard<br>' . $t['title'] . '</p>' .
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
  '<p style="' . $smallP . '"><strong style="color:#161616;">925law</strong> · Max Englhard, ' . $first['title'] . '<br>' .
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
