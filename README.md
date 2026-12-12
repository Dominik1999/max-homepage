# 925law – Kanzlei-Homepage

Zweisprachige Website (Deutsch / Englisch) für Rechtsanwalt Max Englhard, Berlin.
Statisches HTML aus einem Python-Generator, selbst gehostete Schriften, ein PHP-Skript für das Kontaktformular.
Produktiv-Hosting: Hetzner Webhosting. Vorschau: GitHub Pages (siehe unten).
Englisch liegt unter `925law.de/`, Deutsch unter `925law.de/de/` (`.htaccess` leitet alte `/en/`-Adressen weiter).
Gestaltung: freigegebener Entwurf A, Farbe Koralle (Stand 30.11.2026).

## Seiten

| Deutsch | Englisch |
|---|---|
| `/de/` Startseite | `/` |
| `/de/wirtschafts-und-vertragsrecht.html` | `/business-and-contract-law.html` |
| `/de/arbeitsrecht-arbeitgeber.html` | `/employment-law-employers.html` |
| `/de/arbeitsrecht-beschaeftigte.html` | `/employment-law-employees.html` |
| `/de/beamtenrecht.html` | `/civil-service-law.html` |
| `/de/ratgeber/` (Leitfäden + 14 Faustregeln) | `/guides/` |
| `/de/ratgeber/kuendigung-erhalten.html` | `/guides/dismissal-first-steps.html` |
| `/de/ratgeber/kuendigung-probezeit.html` | `/guides/probation-dismissal.html` |
| (nur Englisch) | `/guides/german-employment-law-terms.html` |
| `/de/ratgeber/aufhebungsvertrag-pruefen.html` | `/guides/termination-agreement.html` |
| `/de/ratgeber/freelancer-vertrag-pruefen.html` | `/guides/freelance-contract-review.html` |
| `/de/ratgeber/kunde-zahlt-nicht.html` | `/guides/unpaid-invoice.html` |
| `/de/impressum.html`, `/de/datenschutz.html` | `/impressum.html`, `/datenschutz.html` |

Jede Seite außer Impressum, Datenschutz und `/404.html` endet mit dem Kontaktformular (`#kontakt`, `#contact`).
`/404.html` (zweisprachig, `noindex`, nicht in der Sitemap) zeigt der Server bei unbekannten Adressen (`ErrorDocument`).

Kontaktformular: Mit JavaScript sendet `script.js` per `fetch` und zeigt Lade-, Erfolgs- und Fehlerzustand.
Ohne JavaScript prüft der Browser die Pflichtfelder, `kontakt.php` leitet auf die Seite zurück, von der das Formular
kam (`?sent=1#form-thanks` bzw. `?error=…#form-status`), und das CSS blendet die Meldung über `:target` ein.
Längengrenzen: `maxlength` an den Feldern (Name 100, E-Mail 254, Nachricht 5.000 Zeichen) entspricht `$MAX_*` in `kontakt.php`; ist die Nachricht voll, erscheint ein Hinweis, und ein Serverfehler `length` bekommt einen eigenen Text (`f_msg_max`, `f_length` in `rahmen.json`).
Rate-Limit: `kontakt.php` speichert die gehashte IP in `~/tmp/925law-rl/` (ersatzweise im gesperrten Ordner
`public_html/.925law-rl/`); der tägliche Cronjob löscht Dateien älter als 24 Stunden. Daraus folgt die Frist
„spätestens 48 Stunden“ in der Datenschutzerklärung (Ziffer 5): Cronjob deshalb in der konsoleH täglich laufen lassen.
Eingangsbestätigung: `kontakt.php` schickt dem Absender eine Mail auf Deutsch und Englisch (zuerst die Sprache der
Formularseite, Feld `lang`), ohne den Nachrichtentext zu wiederholen. Die Texte stehen oben im Abschnitt 2 im Array `$T`.
Aufbau: `multipart/related` mit `multipart/alternative` (Text + HTML, beide Base64) und dem Logo als Inline-PNG
(`cid:logo925@925law.de`). Das PNG (925-Stempel, Koralle-Ringe, 192 × 192, angezeigt 96 × 96) steckt als Base64 in
`$LOGO_B64`, damit es ohne Bild-URL und trotz Passwortschutz der Seite angezeigt wird. Vorschau ohne Server:
`arbeitsstand/mail-vorschau.eml` (in Apple Mail öffnen) und `arbeitsstand/mail-vorschau.html`.

## Ordner und Quellen

| Ordner / Datei | Zweck |
|---|---|
| `bearbeiten/seiten/de/…`, `bearbeiten/seiten/en/…` | **Texte und Aufbau jeder Seite**, eine Datei je Seite. Der Pfad bestimmt die Adresse (siehe unten). |
| `bearbeiten/seiten/rahmen.json` | Texte des Seitenrahmens je Sprache: Kopfzeile, Menü, Kontaktformular, Fußzeile, Standardtext über dem Formular. |
| `bearbeiten/recht/` | **Einzige Quelle für Impressum und Datenschutzerklärung** (vier Textdateien, nur Inhalt ab `<h1>`). |
| `bearbeiten/build_site.py` | Generator: schreibt alle Seiten, `sitemap.xml`, `robots.txt`, `.htaccess` nach `website/` und prüft sie. Nur Python 3, keine Zusatzpakete. |
| `bearbeiten/build_legal.py` | Teil des Generators: liest die Rechtstexte und listet offene `TODO(Max)`-Punkte. |
| `bearbeiten/htaccess.template` | Vorlage für `website/.htaccess` (HTTPS, Sicherheits-Header, CSP, Caching). |
| `website/` | Die fertige Seite. Inhalt 1:1 in den Webroot (`public_html`) bei Hetzner laden. |
| `website/site.css` | **Einzige Quelle für die Gestaltung** aller Seiten. Wird direkt bearbeitet. |
| `website/script.js` | **Einziges Script**: Menü, Kontaktformular (Prüfung, Versand per `fetch`, Lade-/Erfolgs-/Fehlerzustand, `fill_ms`), Inhaltsverzeichnis, aufklappbare Blöcke. Wird direkt bearbeitet. |
| `website/fonts.css`, `website/fonts/` | Selbst gehostete Schriften (Archivo, IBM Plex Sans). |
| `website/portrait-sw.webp`, `website/portrait-klein.webp` | Porträt in „Über mich“ (am Handy zusätzlich im Hero der Startseite, `<picture class="hero-photo">`; am Desktop lädt dort nur das Favicon und bleibt ausgeblendet) und rundes Foto in der Autorzeile der Ratgeber (192 × 192). |
| `website/.well-known/security.txt` | Kontakt für Sicherheitsmeldungen (RFC 9116). Feld `Expires` (zurzeit 2027-12-06) vor Ablauf um ein Jahr verlängern. `.htaccess` gibt die Datei frei. |
| `website/kontakt.php` | Formular-Handler: Benachrichtigung an die Kanzlei + zweisprachige Eingangsbestätigung mit Logo. Eigenständig, direkt bearbeiten. |
| `bearbeiten/fetch_fonts.py` | Lädt die Schriftdateien nach und prüft ihre Prüfsummen. Nur nötig, falls `website/fonts/` je leer ist. |
| `bearbeiten/build_og.py` | Erzeugt die Vorschaubilder für geteilte Links (`website/og-925law-de.png`, `og-925law-en.png`, 1200 × 630) im Koralle-Design; Texte stehen oben im Skript, Farben kommen aus `site.css`. Braucht pillow, fonttools, brotli, uharfbuzz (Anleitung im Skript). Danach `build_site.py`. |
| `bearbeiten/server/logs_aufraeumen.php` | Cronjob (täglich, liegt auf dem Server in `~/cron/`): löscht Zugriffsprotokolle mit Dateidatum älter als 5 Tagen (damit kein Eintrag älter als 7 Tage ist, Datenschutz Ziffer 3) und die Rate-Limit-Dateien des Formulars nach 24 Stunden (auch Altlasten in `~/.tmp/`). |

### Quelldateien der Seiten

Adresse aus dem Pfad: `seiten/de/index.html` → `/de/`, `seiten/de/beamtenrecht.html` → `/de/beamtenrecht.html`,
`seiten/de/ratgeber/index.html` → `/de/ratgeber/`, `seiten/de/ratgeber/<name>.md` → `/de/ratgeber/<name>.html`;
unter `seiten/en/` dasselbe ohne `/de` (Englisch liegt im Wurzelverzeichnis).

**`.html`-Dateien** enthalten den Inhalt der Seite (alles innerhalb von `<main>`, ohne Kontaktbereich) und oben einen
Kommentar mit Angaben:

```
<!--
titel: Text für <title> und Vorschau (je Seite eindeutig)
beschreibung: Meta-Description (je Seite eindeutig, möglichst ≤ 155 Zeichen)
paar: gemeinsamer Name der deutschen und englischen Fassung (ergibt hreflang und Sprachumschalter);
      fehlt die Angabe, führt der Umschalter zur Startseite, bei Ratgeber-Artikeln zur Ratgeber-Übersicht
kontakt_text: Absatz 1 über dem Formular || Absatz 2   (fehlt die Angabe: Standardtext aus rahmen.json)
kontakt_hinweis: Satz unter den Kontaktdaten          (fehlt die Angabe: Standardtext aus rahmen.json)
kontakt: ohne-tint      (optional: Kontaktbereich ohne farbigen Grund; „keine“ = ohne Formular)
robots: noindex         (optional: nicht indexieren, nicht in der Sitemap)
nav: ratgeber           (optional: markiert den Menüpunkt als aktuelle Seite: ratgeber, rechtsgebiete oder kosten)
-->
```

Häufige Bausteine (Klassen stehen in `site.css`): `services` (Leistungsliste), `cases` (Typische Situationen),
`steps` (Ablauf; `steps-5` für fünf Schritte), `cost-note`, `faq` (Häufige Fragen als `<details>`), `numbered`.
Die Wertzeile unter der H1 der Startseite ist `<p class="hero-value">`, der Kasten rechts daneben `<aside class="certificate">`
(Stempel, Kanzleiangaben, Fotozeile `cert-person`); beides direkt in `seiten/de/index.html` bzw. `seiten/en/index.html` ändern.

**`.md`-Dateien** sind Ratgeber-Artikel in einfachem Markdown: Kopf zwischen `---` (`titel`, `beschreibung`, `paar`,
`rubrik`, `stand`), dann `# Überschrift`, Autorzeile, ein Kasten `> **Das Wichtigste in Kürze**` mit `> - Punkten`,
Absätze, `## Zwischenüberschriften`, Listen (`- …`, `1. …`), `**fett**`, `[Link](/pfad)`, `*kursiv*`
(ein ganzer kursiver Absatz am Ende wird zum Hinweis „ersetzt keine Beratung“) und `_Begriff_` für deutsche
Fachbegriffe im englischen Text (kursiv mit `lang="de"`). Das Inhaltsverzeichnis entsteht aus den `##`-Überschriften.

## Texte ändern

1. Die Quelldatei in `bearbeiten/seiten/` (oder `rahmen.json`, `recht/`) ändern. Deutsch und Englisch gemeinsam pflegen.
2. Neu erzeugen: `python3 bearbeiten/build_site.py`
3. `website/` hochladen.

Der Generator setzt automatisch: `<head>` mit Titel, Description, Canonical, hreflang (de/en/x-default), Open Graph,
strukturierte Daten (JSON-LD: `Attorney` auf den Startseiten, `FAQPage` auf Seiten mit sichtbaren Fragen und mit
genau deren Text, `BreadcrumbList` auf Unterseiten, `Article` bei Ratgeber-Artikeln), Kopfzeile, Kontaktbereich,
Fußzeile, typografische Anführungszeichen in englischen Artikeln, `<lastmod>` in der Sitemap (Angabe `stand`, sonst Datum des letzten Commits der Quelldatei), `datePublished` der Artikel (Angabe `veroeffentlicht`, sonst 2026-11-30), das Inhaltsverzeichnis als aufklappbaren Block (mobil zu, ab 1100 px Seitenleiste), geschützte Leerzeichen nach `§`, `Abs.`, `Nr.` und vor `€`, die Sitemap und `?v=`-Prüfsummen an CSS, JS
und Bildern (Cache-Busting).

Er **bricht ab**, wenn eine Seite Google Fonts, einen `<style>`-Block, ein `style`-Attribut, ein ausführbares
Inline-Script oder einen Inline-Event-Handler enthält, nicht genau eine `<h1>` hat, ungültiges JSON-LD erzeugt,
einen Gedankenstrich (—) im sichtbaren Text hat (Rechtstexte ausgenommen), einen toten internen Link oder eine
fehlende Sprungmarke enthält, das Kontaktformular unvollständig ist, zwei Seiten denselben Titel bzw. dieselbe
Description haben, ein Titel länger als 65 oder eine Description länger als 155 Zeichen ist.
Titel-Schema: „Thema in Berlin | 925law“.

### Gestaltung und Verhalten ändern

`website/site.css` bzw. `website/script.js` direkt bearbeiten und danach `python3 bearbeiten/build_site.py`
ausführen (neue Prüfsumme an den Links, sonst sehen wiederkehrende Besucher bis zu einem Tag die alte Datei).

Die Content-Security-Policy erlaubt nur eigene Dateien (`script-src 'self'; style-src 'self'`): keine Inline-Scripts
(einzige Ausnahme: JSON-LD, das nicht ausgeführt wird), keine `<style>`-Blöcke, keine `style="…"`-Attribute.

## Impressum und Datenschutzerklärung ändern

Text in `bearbeiten/recht/` ändern (`impressum.de.html`, `impressum.en.html`, `datenschutz.de.html`,
`datenschutz.en.html`; deutsche Fassung maßgeblich, englische nachziehen), dann neu erzeugen. Kopf, Kopfzeile und
Fußzeile kommen aus demselben Rahmen wie alle Seiten. Die Rechtsseiten sind `noindex` und nicht in der Sitemap.

Offene Punkte stehen als Kommentar `<!-- TODO(Max): … -->` direkt an der betroffenen Stelle in den Textdateien. Sie
erscheinen nicht auf der Website, der Generator listet sie aber bei jedem Lauf auf. Vor dem Livegang mit
`python3 bearbeiten/build_site.py --final` bauen: dieser Aufruf bricht ab, solange noch ein solcher Punkt offen ist.

## Vorschau auf GitHub Pages

Jeder Push auf `main` baut eine Vorschau (`.github/workflows/pages.yml`). Sie unterscheidet
sich bewusst von der echten Seite:

- Das Kontaktformular sendet nichts (GitHub Pages kann kein PHP); es zeigt einen Vorschau-Hinweis.
- `.htaccess` greift dort nicht (keine Sicherheits-Header in der Vorschau).
- Pfade sind auf das Repo-Unterverzeichnis umgebogen.

## Hochladen zu Hetzner

`bearbeiten/deploy_hetzner.sh` lädt den Inhalt von `website/` per FTPS (verschlüsselt) nach
`public_html/` auf `www778.your-server.de`. Das FTP-Passwort steht nicht im Repo, sondern im
macOS-Schlüsselbund (einmalig: `security add-internet-password -s www778.your-server.de -a e3ersy -w`).
`--list` zeigt nur, was auf dem Server liegt. Dateien, die es in `website/` nicht mehr gibt,
löscht das Skript nicht.

Bis zum Livegang ist die Seite per Passwort geschützt (`PASSWORD_PROTECT = True` in
`bearbeiten/build_site.py`). Die Zugangsdaten liegen in `public_html/.htpasswd` (geprüft am 30.11.2026 mit
`--list`; `/usr/www/users/e3ersy/` in `.htaccess` ist bei Hetzner der Webroot `public_html`); `.htaccess` sperrt
den Abruf der Datei. Zum Livegang auf `False` setzen, neu generieren, hochladen.

Offen (bewusst nicht umgesetzt): Der Passwortdialog kann beim allerersten Aufruf über `http://` erscheinen, weil
Apache die Anmeldung vor der HTTPS-Weiterleitung prüft. Ein `<If "%{HTTPS} == 'on'">` um den Anmeldeblock würde in
Apache 2.4 nach den `<FilesMatch>`-Regeln ausgewertet und deren Sperren (z. B. `.json`, `.htpasswd`) für
angemeldete Nutzer aufheben; ohne Test auf dem Server deshalb nicht eingebaut. Betrifft nur die Zeit bis zum Livegang.

Auf dem Server liegen noch Dateien der alten Fassung, die nicht mehr verwendet werden (das Skript löscht nichts):
`legal.css`, `portrait.webp`, `og-image.png`, `og-image-en.png` sowie der Ordner `entwuerfe/` (Entwürfe, hinter dem
Passwort). Vor dem Livegang von Hand löschen.

## Vor dem Livegang

Stand 2026-11-23: Rechtstexte ohne offene `TODO(Max)`-Punkte, Telefonnummer gesetzt, Formular auf
Hetzner getestet, SPF/DKIM/DMARC eingerichtet (DMARC `p=quarantine`), tägliche Löschung der
Zugriffsprotokolle per Cronjob. Offen ist nur noch die Entscheidung, den Passwortschutz aufzuheben.
