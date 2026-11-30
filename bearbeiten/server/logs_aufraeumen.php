<?php
// 925law – Aufräumen (so steht es in der Datenschutzerklärung):
//   - Zugriffsprotokolle nach 7 Tagen löschen (Ziffer 3)
//   - Rate-Limit-Dateien des Kontaktformulars (~/tmp/925law-rl/925law-rl-*.json) nach 24 Stunden
//     löschen; bei täglichem Lauf sind sie damit nach spätestens 48 Stunden weg (Ziffer 5).
//
// Liegt auf dem Server unter ~/cron/logs_aufraeumen.php (NICHT in public_html) und läuft
// täglich über den Cronjob Manager der konsoleH. Hochgeladen wird es von bearbeiten/deploy_hetzner.sh.
// Hetzner legt die Protokolle als www_logs/<domain>/access.log.JJJJMMTT.gz ab und löscht sie selbst nicht.

$TAGE = 7;
$grenze = time() - $TAGE * 86400;
$basis = dirname(__DIR__) . '/www_logs';
$geloescht = 0;

foreach (glob($basis . '/*/*.log.*') ?: [] as $datei) {
    if (is_file($datei) && filemtime($datei) < $grenze && unlink($datei)) {
        $geloescht++;
    }
}
$rl = 0;
$rlDateien = array_merge(
    glob(dirname(__DIR__) . '/tmp/925law-rl/925law-rl-*.json') ?: [],
    glob(dirname(__DIR__) . '/public_html/.925law-rl/925law-rl-*.json') ?: []
);
foreach ($rlDateien as $datei) {
    if (is_file($datei) && filemtime($datei) < time() - 86400 && unlink($datei)) {
        $rl++;
    }
}
echo date('Y-m-d H:i') . " logs_aufraeumen: $geloescht Protokoll(e), $rl Rate-Limit-Datei(en) gelöscht\n";
