#!/usr/bin/env python3
"""
925law – Impressum und Datenschutzerklärung (Deutsch + Englisch): Textquellen.

Wird von build_site.py aufgerufen. Die Texte stehen je Seite und Sprache in
bearbeiten/recht/ (nur der Inhalt ab <h1>, normales HTML):

  bearbeiten/recht/impressum.de.html       -> website/de/impressum.html
  bearbeiten/recht/impressum.en.html       -> website/impressum.html
  bearbeiten/recht/datenschutz.de.html     -> website/de/datenschutz.html
  bearbeiten/recht/datenschutz.en.html     -> website/datenschutz.html

Kopf, Kopfzeile und Fußzeile setzt build_site.py (derselbe Rahmen wie alle anderen Seiten).
Der Text wird unverändert übernommen; es wird nichts übersetzt oder umformuliert.

Offene Punkte stehen als HTML-Kommentar  <!-- TODO(Max): ... -->  in den Textdateien.
Sie werden NICHT in die fertigen Seiten geschrieben, aber bei jedem Lauf aufgelistet.
`build_site.py --final` bricht ab, solange noch einer offen ist.
"""
import pathlib, re

SRC = pathlib.Path(__file__).resolve().parent / "recht"
TODO_RE = re.compile(r"[ \t]*<!--\s*TODO\(Max\):(.*?)-->[ \t]*\n?", re.S)
PAGES = ("impressum", "datenschutz")


def path_of(page, lang):
    """Adresse der Rechtsseite: Deutsch unter /de/, Englisch im Wurzelverzeichnis."""
    return "%s%s.html" % ("/de/" if lang == "de" else "/", page)


def legal_sources():
    """Liefert je Rechtsseite (page, lang, inhalt_ohne_todos, offene_todos)."""
    out = []
    for lang in ("de", "en"):
        for page in PAGES:
            src = SRC / ("%s.%s.html" % (page, lang))
            content = src.read_text(encoding="utf-8")
            todos = ["%s: %s" % (src.name, " ".join(t.split())) for t in TODO_RE.findall(content)]
            content = TODO_RE.sub("", content).strip("\n")
            out.append((page, lang, content, todos))
    return out
