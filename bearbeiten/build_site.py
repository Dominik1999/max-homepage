#!/usr/bin/env python3
"""
925law – Generator für die ganze Website (Deutsch unter /de/, Englisch unter /).

Quellen (alles in bearbeiten/):
  seiten/rahmen.json        Texte des Seitenrahmens je Sprache: Kopfzeile, Menü, Kontaktformular, Fußzeile
  seiten/de/…, seiten/en/…  eine Datei je Seite. Der Dateipfad bestimmt die Adresse:
                              seiten/de/index.html               -> /de/
                              seiten/de/beamtenrecht.html        -> /de/beamtenrecht.html
                              seiten/de/ratgeber/index.html      -> /de/ratgeber/
                              seiten/de/ratgeber/<name>.md       -> /de/ratgeber/<name>.html
                              seiten/en/index.html               -> /   (Englisch liegt im Wurzelverzeichnis)
                            .html-Dateien enthalten den Seiteninhalt (alles innerhalb von <main>, ohne
                            Kontaktbereich) und oben einen Kommentar mit Angaben (titel, beschreibung, …).
                            .md-Dateien sind Ratgeber-Artikel in einfachem Markdown mit Angaben im Kopf.
  recht/                    Impressum und Datenschutzerklärung (siehe build_legal.py)
  htaccess.template         Vorlage für website/.htaccess

Ausgabe nach website/: alle Seiten, sitemap.xml, robots.txt, .htaccess.
Die Gestaltung (website/site.css) und das Verhalten (website/script.js) werden direkt in website/
bearbeitet; der Generator hängt ihre Prüfsumme als ?v=… an die Links (Cache-Busting).

Aufruf:
    python3 bearbeiten/build_site.py
    python3 bearbeiten/build_site.py --final   # bricht ab, solange in den Rechtstexten noch ein
                                               # <!-- TODO(Max): ... --> steht

Nur Python 3 (Standardbibliothek), keine weiteren Pakete.

Sicherheitsnetz: Der Lauf bricht ab, wenn eine Seite Google Fonts, <style>-Blöcke, style-Attribute,
ausführbare Inline-Scripts (nur JSON-LD ist inline erlaubt), mehr oder weniger als eine <h1>,
ungültiges JSON-LD, Gedankenstriche (—) im sichtbaren Text oder einen toten internen Link enthält.
"""
import hashlib, html, json, pathlib, re, subprocess, sys, time

from build_legal import legal_sources, path_of as legal_path

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEITEN = ROOT / "bearbeiten" / "seiten"
HTACCESS_TEMPLATE = ROOT / "bearbeiten" / "htaccess.template"
OUT = ROOT / "website"

DOMAIN = "https://925law.de"
DEFAULT_LANG = "en"   # Sprache unter 925law.de/ und Rückfall (x-default) für Suchmaschinen
LANGS = ("de", "en")

# Passwortschutz vor dem Livegang (Login-Fenster „925law - intern“). Die Zugangsdaten liegen
# in public_html/.htpasswd auf dem Server (nicht im Repo; /usr/www/users/e3ersy/ ist bei Hetzner
# der Webroot public_html, geprüft mit deploy_hetzner.sh --list am 30.11.2026). Der Zugriff auf
# .htpasswd ist per .htaccess gesperrt (FilesMatch "^\."). Zum Livegang auf False setzen,
# neu generieren und hochladen.
PASSWORD_PROTECT = True
HTACCESS_AUTH = """# --- Passwortschutz vor dem Livegang (PASSWORD_PROTECT in bearbeiten/build_site.py) ---
AuthUserFile "/usr/www/users/e3ersy/.htpasswd"
AuthName "925law - intern"
AuthType Basic
require valid-user

"""

PHONE = "+493075003173"
RAHMEN = json.loads((SEITEN / "rahmen.json").read_text(encoding="utf-8"))
ERRORS, WARNINGS = [], []

TEL_SVG = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 2.8 9.4 6.6 '
           '7.7 9.1a14 14 0 0 0 7.2 7.2l2.5-1.7 3.8 2.8-1.4 3.4c-.3.7-1 1.1-1.8 1A18.5 18.5 0 0 1 2.2 '
           '6c-.1-.8.3-1.5 1-1.8Z"/></svg>')
MARK = ('<svg class="brand-mark" width="36" height="36" viewBox="0 0 120 120" aria-hidden="true">'
        '<circle cx="60" cy="60" r="54"/><circle cx="60" cy="60" r="45" class="inner"/>'
        '<text x="60" y="74" text-anchor="middle">925</text></svg>')
TEL_TEXT = {"de": "030&nbsp;75003173", "en": "+49&nbsp;30&nbsp;75003173"}


# ------------------------------------------------------------------ Hilfsfunktionen

def fail(msg):
    ERRORS.append(msg)


LAW_ACTS = ("VV RVG|SGB&nbsp;[IVX]+|SGB|BGB|ZPO|KSchG|ArbGG|RVG|BRAO|BORA|GKG|GVG|BEEG|MuSchG|BetrVG|HGB|BDG|DiszG|"
            "TzBfG|AGG|EStG|UStG|DSGVO|GDPR|BDSG|GewO|BUrlG|EntgFG|NachwG|ArbZG|BBG|LBG|BeamtStG|VwGO|UrhG|DDG|SGB")


def nb(text):
    """Geschützte Leerzeichen nach §/§§, Abs., Art., S., Nr., lit., englisch „section“ vor der Zahl,
    vor € und zwischen Zahl und % – nur im Text, nie in Tags."""
    def fix(t):
        t = re.sub(r"(§§?) ", r"\1&nbsp;", t)
        t = re.sub(r"\b(Abs\.|Art\.|S\.|Nr\.|lit\.) ", r"\1&nbsp;", t)
        t = re.sub(r"\b([Ss]ections?) (?=\d)", r"\1&nbsp;", t)
        t = re.sub(r"\b(Satz|Sätze|sentence|nos?\.) (?=\d)", r"\1&nbsp;", t)
        t = re.sub(r"(\d) %", r"\1&nbsp;%", t)
        t = re.sub(r"\bSGB ([IVX]+)\b", r"SGB&nbsp;\1", t)
        t = re.sub(r"(\d[a-z]?\)?) (%s)\b" % LAW_ACTS, r"\1&nbsp;\2", t)   # „§ 4 KSchG“, „(2) KSchG“
        t = re.sub(r"(\d) Uhr\b", r"\1&nbsp;Uhr", t)
        return t.replace(" €", "&nbsp;€")
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(p if p.startswith("<") else fix(p) for p in parts)


def plain(fragment):
    """HTML-Fragment -> reiner Text (für strukturierte Daten und Prüfungen)."""
    t = re.sub(r"<[^>]+>", " ", fragment)
    t = html.unescape(t).replace(" ", " ").replace("\u00ad", "")
    t = " ".join(t.split())
    return re.sub(r" ([.,;:!?)])", r"\1", t).replace("( ", "(")


def url_of(rel):
    """seiten-relativer Pfad -> Adresse auf der Website."""
    lang, rest = rel.split("/", 1)
    prefix = "/de/" if lang == "de" else "/"
    if rest.endswith(".md"):
        rest = rest[:-3] + ".html"
    if rest == "index.html":
        rest = ""
    elif rest.endswith("/index.html"):
        rest = rest[: -len("index.html")]
    return prefix + rest


def file_of(url):
    p = url.lstrip("/")
    if p == "" or p.endswith("/"):
        p += "index.html"
    return OUT / p


def home_of(lang):
    return "/de/" if lang == "de" else "/"


def read_meta(text, kind):
    """Angaben im Kopf der Quelldatei: <!-- schlüssel: wert --> (.html) bzw. --- … --- (.md)."""
    if kind == "html":
        m = re.match(r"\s*<!--(.*?)-->\n?", text, re.S)
    else:
        m = re.match(r"\s*---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).strip().split("\n"):
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


# ------------------------------------------------------------------ Markdown (Ratgeber-Artikel)

def md_inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"(?<![\w/])_(?!\s)(.+?)(?<!\s)_(?![\w])", r'<i lang="de">\1</i>', t)   # _Begriff_ = deutscher Fachbegriff im englischen Text
    return t


def md_blocks(text):
    """Einfaches Markdown: ## Überschrift, Absätze, - Listen, 1. Listen, > Kasten."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l.rstrip() for l in block.strip().split("\n")]
        if lines[0].startswith("## "):
            out.append(("h2", lines[0][3:].strip()))
            rest = lines[1:]
            if rest:
                out.extend(md_blocks("\n".join(rest)))
        elif lines[0].startswith("# "):
            out.append(("h1", lines[0][2:].strip()))
        elif all(l.startswith(">") for l in lines):
            out.append(("quote", [l[1:].strip() for l in lines]))
        elif all(l.startswith("- ") for l in lines):
            out.append(("ul", [l[2:] for l in lines]))
        elif all(re.match(r"\d+\. ", l) for l in lines):
            out.append(("ol", [re.sub(r"^\d+\. ", "", l) for l in lines]))
        else:
            out.append(("p", " ".join(l.strip() for l in lines)))
    return out


def slugify(t):
    t = t.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:48].rstrip("-")


def smart_quotes(text):
    """Englische Artikel: gerade Anführungszeichen und Apostrophe -> typografische (’ “ ”).
    Nur im Text, nicht in Markdown-Links (URLs) oder Zeilen-Markierungen."""
    def fix(s):
        s = re.sub(r'(^|[\s(\[])"', r'\1“', s)
        s = s.replace('"', '”')
        s = re.sub(r"(^|[\s(\[])'", r"\1‘", s)
        return s.replace("'", "’")
    parts = re.split(r"(\]\([^)]*\))", text)
    return "".join(p if p.startswith("](") else fix(p) for p in parts)


def byline_html(byline, lang):
    """Autorzeile der Ratgeber: kleines Porträt, Name verlinkt auf „Über mich“ der Startseite."""
    if not byline:
        return ""
    b = md_inline(byline)
    if b.startswith("Max Englhard"):
        about = "/de/ueber-mich.html" if lang == "de" else "/about.html"
        b += '&nbsp;· <a href="%s">%s</a>' % (about, RAHMEN[lang]["byline_about"])
        avatar = ('<img class="byline-avatar" src="/portrait-klein.webp" alt="" width="40" height="40" '
                  'loading="lazy" decoding="async">')
        return '<p class="byline">%s<span>%s</span></p>' % (avatar, b)
    return '<p class="byline">%s</p>' % b


def render_article(meta, text, lang, url):
    R = RAHMEN[lang]
    if lang == "en":
        text = smart_quotes(text)
    blocks = md_blocks(text)
    h1 = next(v for k, v in blocks if k == "h1")
    blocks = [b for b in blocks if b[0] != "h1"]
    byline = ""
    if blocks and blocks[0][0] == "p" and "·" in blocks[0][1] and len(blocks[0][1]) < 120:
        byline = blocks.pop(0)[1]
    keypoints = ""
    if blocks and blocks[0][0] == "quote":
        q = blocks.pop(0)[1]
        title = R["keypoints_fallback"]
        if q and re.fullmatch(r"\*\*(.+)\*\*", q[0]):
            title = q[0].strip("*")
            q = q[1:]
        items = "".join("<li>%s</li>" % md_inline(l[2:]) for l in q if l.startswith("- "))
        keypoints = ('      <aside class="keypoints" aria-labelledby="kp-h">\n'
                     '        <p class="keypoints-h" id="kp-h">%s</p>\n        <ul>%s</ul>\n      </aside>\n'
                     % (md_inline(title), items))
    intro, sections, cur = [], [], None
    disclaimer = ""
    for kind, val in blocks:
        if kind == "h2":
            cur = [val, []]
            sections.append(cur)
            continue
        if kind == "p" and re.fullmatch(r"\*[^*].*\*", val):
            disclaimer = val.strip("*")
            continue
        (cur[1] if cur else intro).append((kind, val))

    def body(items):
        h = ""
        for kind, val in items:
            if kind == "p":
                h += "          <p>%s</p>\n" % md_inline(val)
            elif kind == "ul":
                h += '          <ul class="bullets">%s</ul>\n' % "".join("<li>%s</li>" % md_inline(i) for i in val)
            elif kind == "ol":
                h += '          <ol class="numbered">%s</ol>\n' % "".join("<li>%s</li>" % md_inline(i) for i in val)
        return h

    ids, toc, secs = set(), "", ""
    for title, items in sections:
        # „## Titel {m: Vorschau}“: Vorschauzeile für die mobile Akkordeonzeile (data-m-teaser)
        teaser = ""
        tm = re.fullmatch(r"(.*?)\s*\{m:\s*(.+?)\}\s*", title)
        if tm:
            title = tm.group(1)
            teaser = ' data-m-teaser="%s"' % html.escape(tm.group(2).replace(" €", "\u00a0€"), quote=True)
        sid = slugify(re.sub(r"^\d+\.\s*", "", title)) or "abschnitt"
        while sid in ids:
            sid += "-2"
        ids.add(sid)
        toc += '          <li><a href="#%s">%s</a></li>\n' % (sid, md_inline(re.sub(r"^\d+\.\s*", "", title)))
        secs += ('      <section id="%s" aria-labelledby="%s-h"%s>\n        <h2 id="%s-h">%s</h2>\n'
                 '        <div class="prose">\n%s        </div>\n      </section>\n\n'
                 % (sid, sid, teaser, sid, md_inline(title), body(items)))
    toc += '          <li><a href="#kontakt">%s</a></li>\n' % R["toc_contact"]
    guides = home_of(lang) + ("ratgeber/" if lang == "de" else "guides/")
    kicker = R["guides_kicker"] + (" · " + meta["rubrik"] if meta.get("rubrik") else "")
    page = f'''  <div class="wrap">
    <nav class="crumbs" aria-label="{R["crumbs_label"]}">
      <ol>
        <li><a href="{home_of(lang)}">{R["crumb_home"]}</a></li>
        <li><a href="{guides}">{R["crumb_guides"]}</a></li>
        <li><span aria-current="page">{md_inline(h1)}</span></li>
      </ol>
    </nav>
  </div>

  <section class="area-hero article-hero" aria-labelledby="area-h">
    <div class="wrap">
      <p class="kicker area-for">{kicker}</p>
      <h1 id="area-h">{md_inline(h1)}</h1>
      {byline_html(byline, lang)}
    </div>
  </section>

  <div class="wrap area-layout">
    <aside class="area-aside" aria-label="{R["toc_label"]}">
      <div class="aside-inner">
        <p class="toc-h">{R["toc_label"]}</p>
        <ul class="toc">
{toc}        </ul>
      </div>
    </aside>

    <article class="area-main article" aria-labelledby="area-h">
{keypoints}      <div class="prose article-intro">
{body(intro)}      </div>

{secs}      {'<p class="disclaimer">%s</p>' % md_inline(disclaimer) if disclaimer else ''}
    </article>
  </div>
'''
    return page, plain(md_inline(h1))


# ------------------------------------------------------------------ Seitenrahmen

def lang_switch(page, extra_class=""):
    """DE/EN-Umschalter: verlinkt auf die Sprachfassung derselben Seite (sonst auf die Startseite;
    Ratgeber-Artikel ohne Gegenstück, z. B. das englische Glossar, auf die Ratgeber-Übersicht der anderen Sprache)."""
    links = []
    for code in LANGS:
        fallback = home_of(code)
        if page.get("kind") == "article":
            fallback = home_of(code) + ("ratgeber/" if code == "de" else "guides/")
        target = page["alternates"].get(code, fallback)
        cur = ' aria-current="true"' if code == page["lang"] else ""
        links.append('<a href="%s"%s lang="%s" hreflang="%s">%s</a>' % (target, cur, code, code, code.upper()))
    return '<span class="lang%s">%s</span>' % (extra_class, "".join(links))


def nav_items(page, items, indent):
    lang, home = page["lang"], home_of(page["lang"])
    out = []
    for item in items:
        href, label = item[0], item[1]
        if href.startswith("#") and not page["is_home"]:
            href = home + href
        cur = ""
        if len(item) > 2 and page.get("nav") == item[2]:
            cur = ' class="is-current" aria-current="page"'
        out.append('%s<li><a href="%s"%s>%s</a></li>' % (indent, href, cur, label))
    return "\n".join(out)


def header(page):
    R, lang = RAHMEN[page["lang"]], page["lang"]
    contact = "#kontakt" if page["has_contact"] else home_of(lang) + "#kontakt"
    tel = TEL_TEXT[lang]
    return f'''<a class="skip" href="#main">{R["skip"]}</a>

<header class="masthead">
  <div class="wrap masthead-row">
    <a class="brand" href="{home_of(lang)}" aria-label="{R["brand_label"]}">
      {MARK}
      <span class="brand-word">925law</span>
    </a>

    <nav class="nav" aria-label="{R["nav_label"]}">
      <ul>
{nav_items(page, R["nav"], "        ")}
      </ul>
    </nav>

    <div class="masthead-actions">
      <a class="tel" href="tel:{PHONE}" aria-label="{R["tel_label"]}">{TEL_SVG}<span class="tel-num" aria-hidden="true">{tel}</span></a>
      {lang_switch(page)}
      <a class="btn btn-primary btn-head" href="{contact}"><span class="btn-head-long">{R["cta"]}</span><span class="btn-head-short">{R["cta_short"]}</span></a>
      <details class="menu">
        <summary><span class="menu-bars" aria-hidden="true"></span><span class="menu-txt">{R["menu"]}</span></summary>
        <div class="menu-panel">
          <nav aria-label="{R["nav_mobile_label"]}">
            <ul class="d-only">
{nav_items(page, R["nav_menu_desktop"], "              ")}
            </ul>
            <ul class="mob-only">
{nav_items(page, R["nav_mobile"], "              ")}
            </ul>
          </nav>
          <a class="btn btn-primary btn-block" href="{contact}">{R["cta"]}</a>
          <p class="menu-meta"><a href="tel:{PHONE}">{tel}</a>{lang_switch(page)}</p>
        </div>
      </details>
    </div>
  </div>
</header>
'''


def contact_section(page):
    R, lang, meta = RAHMEN[page["lang"]], page["lang"], page["meta"]
    tint = " sec-tint" if meta.get("kontakt", "tint") != "ohne-tint" else ""
    text = meta.get("kontakt_text") or R["kontakt_text_standard"]
    paras = [p.strip() for p in text.split("||") if p.strip()]
    if not paras:
        fail("%s: Angabe kontakt_text fehlt" % page["src"])
    intro = "\n".join("          <p>%s</p>" % p for p in paras)
    note = meta.get("kontakt_hinweis") or R["kontakt_hinweis_standard"]
    note_html = '\n          <span class="direct-note">%s</span>' % note if note else ""
    tel = TEL_TEXT[lang]
    return f'''
  <section class="sec{tint} contact" id="kontakt" aria-labelledby="contact-h">
    <div class="wrap sec-grid" id="contact">
      <p class="sec-label">{R["contact_label"]}</p>
      <div class="sec-body contact-grid">
        <div class="contact-intro" id="contact-intro">
          <h2 id="contact-h">{R["contact_h"]}</h2>
{intro}
        </div>

        <div class="form-wrap">
          <form class="form" id="contact-form" action="/kontakt.php" method="POST" data-preview="{html.escape(R["f_preview"])}" data-length="{html.escape(R["f_length"])}">
            <input type="hidden" name="lang" value="{lang}">
            <div class="hp" aria-hidden="true"><label>{R["f_hp"]} <input type="text" name="fax_ref" tabindex="-1" autocomplete="off"></label></div>
            <div class="field">
              <label for="f-name">{R["f_name"]}</label>
              <input id="f-name" type="text" name="name" autocomplete="name" maxlength="100" required>
              <p class="field-err" id="f-name-err" hidden>{R["f_name_err"]}</p>
            </div>
            <div class="field">
              <label for="f-email">{R["f_email"]}</label>
              <input id="f-email" type="email" name="email" autocomplete="email" maxlength="254" required>
              <p class="field-err" id="f-email-err" hidden>{R["f_email_err"]}</p>
            </div>
            <div class="field">
              <label for="f-msg">{R["f_msg"]}</label>
              <textarea id="f-msg" name="message" rows="6" maxlength="5000" required></textarea>
              <p class="field-err" id="f-msg-err" hidden>{R["f_msg_err"]}</p>
              <p class="field-hint" id="f-msg-max" role="status" data-text="{html.escape(R["f_msg_max"])}"></p>
            </div>
            <div class="check">
              <input id="f-consent" type="checkbox" name="consent" value="1" required>
              <label for="f-consent">{R["f_consent"]}</label>
              <p class="field-err" id="f-consent-err" hidden>{R["f_consent_err"]}</p>
            </div>
            <div class="form-foot">
              <button class="btn btn-primary" type="submit" data-busy="{R["f_busy"]}">{R["f_submit"]}</button>
              <p class="form-note">{R["f_note"]}</p>
            </div>
            <p class="form-status" id="form-status" role="alert" hidden>{R["f_error"]}</p>
          </form>
          <div class="form-thanks" id="form-thanks" hidden>
            <p class="form-thanks-h">{R["f_thanks_h"]}</p>
            <p>{R["f_thanks"]}</p>
          </div>
        </div>

        <address class="direct">
          <a class="direct-tel" href="tel:{PHONE}">{tel}</a>
          <a href="mailto:kontakt@925law.de">kontakt@925law.de</a>
          <span>{R["direct_address"]}</span>{note_html}
        </address>
      </div>
    </div>
  </section>
'''


def footer(page):
    R, lang = RAHMEN[page["lang"]], page["lang"]
    # Auf der Startseite erklärt der Block „Über mich“ „925“ bereits; die Fußnote entfällt dort (keine Doppelung).
    footnote = "" if page.get("is_home") else '      <p class="footnote" id="fussnote">%s</p>' % R["footnote"]
    def links(items):
        return "\n".join('        <li><a href="%s"%s>%s</a></li>'
                         % (h, ' aria-current="page"' if h == page["url"] else "", t) for h, t in items)
    return f'''
<footer class="foot">
  <div class="wrap foot-grid">
    <div class="foot-brand">
      <p class="foot-word">
        {MARK}
        925law
      </p>
{footnote}
    </div>
    <div class="foot-col">
      <p class="foot-h">{R["foot_office_h"]}</p>
      <p>{R["foot_office"]}</p>
      <ul>
        <li><a href="tel:{PHONE}">{TEL_TEXT[lang]}</a></li>
        <li><a href="mailto:kontakt@925law.de">kontakt@925law.de</a></li>
      </ul>
      <p class="foot-small">{R["foot_admitted"]}</p>
    </div>
    <div class="foot-col">
      <p class="foot-h">{R["foot_areas_h"]}</p>
      <ul>
{links(R["foot_areas"])}
      </ul>
    </div>
    <div class="foot-col">
      <p class="foot-h">{R["foot_more_h"]}</p>
      <ul>
{links(R["foot_more"])}
      </ul>
      <p class="foot-h">{R["foot_legal_h"]}</p>
      <ul>
{links(R["foot_legal"])}
      </ul>
      {lang_switch(page, " lang-foot")}
    </div>
  </div>
</footer>
'''


# ------------------------------------------------------------------ Kopf (<head>) und strukturierte Daten

ORG_ID = DOMAIN + "/#kanzlei"      # ein gemeinsamer Knoten für Kanzlei (DE und EN gleich)
PERSON_ID = DOMAIN + "/#max-englhard"


def jsonld_person(lang):
    return {"@type": "Person", "@id": PERSON_ID, "name": "Max Englhard", "jobTitle": "Rechtsanwalt" if lang == "de" else "Lawyer",
            "url": DOMAIN + home_of(lang), "worksFor": {"@id": ORG_ID}, "knowsLanguage": ["de", "en"]}


def jsonld_attorney(page):
    return {
        "@context": "https://schema.org",
        "@type": "Attorney",
        "@id": ORG_ID,
        "name": "925law – Max Englhard",
        "url": DOMAIN + page["url"],
        "image": DOMAIN + RAHMEN[page["lang"]]["og_image"],
        "description": page["meta"]["beschreibung"],
        "telephone": PHONE,
        "email": "kontakt@925law.de",
        "areaServed": "Berlin, Germany",
        "availableLanguage": ["de", "en"],
        "knowsLanguage": ["de", "en"],
        "knowsAbout": ["Vertragsrecht", "Wirtschaftsrecht", "AGB", "Forderungsdurchsetzung", "Arbeitsrecht",
                       "Kündigungsschutz", "Abfindung", "Aufhebungsvertrag", "Beamtenrecht",
                       "Disziplinarverfahren", "Scheinselbstständigkeit", "Arbeitnehmerüberlassung",
                       "Contract law", "Employment law"],
        "founder": jsonld_person(page["lang"]),
        "memberOf": ({"@type": "Organization", "name": "Rechtsanwaltskammer Berlin"} if page["lang"] == "de" else
                     {"@type": "Organization", "name": "Berlin Bar", "alternateName": "Rechtsanwaltskammer Berlin"}),
        "address": {"@type": "PostalAddress", "streetAddress": "Kaiserkorso 2", "postalCode": "12101",
                    "addressLocality": "Berlin", "addressCountry": "DE"},
    }


def jsonld_faq(body):
    """FAQPage aus den sichtbaren Fragen (<div class="faq"> … <details>) – gleicher Text wie auf der Seite."""
    entities = []
    for block in re.findall(r'<div class="faq">(.*?)\n\s*</div>\n', body, re.S):
        for q, a in re.findall(r'<span class="faq-q">(.*?)</span>.*?<div class="faq-a">(.*?)</div>', block, re.S):
            entities.append({"@type": "Question", "name": plain(q),
                             "acceptedAnswer": {"@type": "Answer", "text": plain(a)}})
    if not entities:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities}


def jsonld_breadcrumbs(page, body):
    m = re.search(r'<nav class="crumbs"[^>]*>(.*?)</nav>', body, re.S)
    if not m:
        return None
    items = []
    for n, (href, name) in enumerate(re.findall(r'<li>(?:<a href="([^"]+)">)?(?:<span[^>]*>)?(.*?)(?:</span>)?(?:</a>)?</li>', m.group(1)), 1):
        target = href or page["url"]
        if target.startswith("#") or "#" in target:
            continue   # Sprungmarken (z. B. „Rechtsgebiete“ auf der Startseite) sind keine eigenen Seiten
        items.append({"@type": "ListItem", "position": len(items) + 1, "name": plain(name), "item": DOMAIN + target})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


ARTICLE_PUBLISHED_DEFAULT = "2026-11-30"   # Erstveröffentlichung der Ratgeber; je Artikel änderbar mit „veroeffentlicht:“


def jsonld_article(page, h1):
    stand = page["meta"].get("stand", "")
    data = {
        "@context": "https://schema.org", "@type": "Article", "headline": h1,
        "description": page["meta"]["beschreibung"], "inLanguage": page["lang"],
        "mainEntityOfPage": DOMAIN + page["url"],
        "author": jsonld_person(page["lang"]),
        "publisher": {"@id": ORG_ID, "@type": "Attorney", "name": "925law – Max Englhard",
                      "url": DOMAIN + home_of(page["lang"])},
        "image": DOMAIN + RAHMEN[page["lang"]]["og_image"],
    }
    published = page["meta"].get("veroeffentlicht") or ARTICLE_PUBLISHED_DEFAULT
    data["datePublished"] = published
    data["dateModified"] = max(stand, published) if stand else published
    return data


def head(page, ld):
    R, lang, meta = RAHMEN[page["lang"]], page["lang"], page["meta"]
    title, desc = meta["titel"], meta["beschreibung"]
    url = DOMAIN + page["url"]
    alt = ""
    if len(page["alternates"]) > 1:
        for code in LANGS:
            if code in page["alternates"]:
                alt += '<link rel="alternate" hreflang="%s" href="%s">\n' % (code, DOMAIN + page["alternates"][code])
        default = page["alternates"].get(DEFAULT_LANG)
        if default:
            alt += '<link rel="alternate" hreflang="x-default" href="%s">\n' % (DOMAIN + default)
    robots = "noindex, follow" if page["kind"] == "legal" or page["meta"].get("robots") == "noindex" else "index, follow"
    other = [c for c in LANGS if c != lang][0]
    og_img = DOMAIN + R["og_image"]
    lds = "".join('<script type="application/ld+json">\n%s\n</script>\n'
                  % json.dumps(d, ensure_ascii=False, indent=2).replace("</", "<\\/") for d in ld if d)
    e = lambda s: html.escape(s, quote=True)
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{robots}">
<meta name="author" content="Max Englhard">
<link rel="canonical" href="{url}">
{alt}<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/fonts/ibmplexsans-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/archivo-500.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts.css">
<link rel="stylesheet" href="/site.css">
<script src="/script.js" defer></script>
<meta property="og:type" content="{'article' if page['kind'] == 'article' else 'website'}">
<meta property="og:site_name" content="925law">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(R['og_image_alt'])}">
<meta property="og:locale" content="{R['og_locale']}">
<meta property="og:locale:alternate" content="{RAHMEN[other]['og_locale']}">
<meta name="twitter:card" content="summary_large_image">
{lds}</head>
<body>
'''


# ------------------------------------------------------------------ Seiten zusammensetzen

def collect_pages():
    pages = []
    for lang in LANGS:
        base = SEITEN / lang
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if f.suffix not in (".html", ".md") or f.name.startswith("_"):
                continue
            rel = f.relative_to(SEITEN).as_posix()
            kind = "article" if f.suffix == ".md" else "page"
            meta, body = read_meta(f.read_text(encoding="utf-8"), "md" if kind == "article" else "html")
            for key in ("titel", "beschreibung"):
                if not meta.get(key):
                    fail("%s: Angabe '%s' fehlt" % (rel, key))
            url = url_of(rel)
            pages.append({"src": rel, "lang": lang, "kind": kind, "meta": meta, "source": body, "url": url,
                          "is_home": url == home_of(lang), "has_contact": meta.get("kontakt") != "keine",
                          "nav": meta.get("nav"), "noindex": meta.get("robots") == "noindex",
                          "mtime": f.stat().st_mtime, "path": f})
    for page, lang, content, todos in legal_sources():
        R = RAHMEN[lang]
        title = re.search(r"<h1>(.*?)</h1>", content).group(1)
        pages.append({"src": "recht/%s.%s.html" % (page, lang), "lang": lang, "kind": "legal",
                      "meta": {"titel": R["legal_titles"][page] + R["legal_title_suffix"],
                               "beschreibung": plain(title) + " · 925law", "paar": "recht-" + page},
                      "source": content, "url": legal_path(page, lang), "is_home": False,
                      "has_contact": False, "nav": None, "todos": todos, "legal_title": title})
    # Sprachpaare über die Angabe „paar“
    pairs = {}
    for p in pages:
        if p["meta"].get("paar"):
            pairs.setdefault(p["meta"]["paar"], {})[p["lang"]] = p["url"]
    for p in pages:
        p["alternates"] = pairs.get(p["meta"].get("paar"), {p["lang"]: p["url"]})
    return pages


TOC_BOX = re.compile(r'<div class="aside-inner">\s*<p class="toc-h">(.*?)</p>\s*<ul class="toc">(.*?)</ul>\s*</div>', re.S)


def toc_details(body):
    """Inhaltsverzeichnis als aufklappbarer Block: mobil zu (unter dem Kopfbereich), ab 1100 px offen in der Seitenleiste."""
    return TOC_BOX.sub(lambda m: '<details class="aside-inner toc-box">\n        <summary class="toc-h">%s</summary>\n'
                       '        <ul class="toc">%s</ul>\n      </details>' % (m.group(1), m.group(2)), body)


def name_einzeilig(page_html):
    """„Max Englhard“ steht nie auf zwei Zeilen: im sichtbaren Text (nicht in Attributen, <head>, <script>, <svg>)
    in <span class="nobr"> gesetzt. Das verhindert auch die automatische Trennung „Engl-hard“."""
    head, sep, body = page_html.partition("<body")
    parts = re.split(r"(<script\b.*?</script>|<svg\b.*?</svg>|<option\b.*?</option>|<[^>]+>)", sep + body, flags=re.S)
    for i, p in enumerate(parts):
        if not p.startswith("<"):
            parts[i] = re.sub(r"\bMax(?:\s|&nbsp;)+Englhard\b", '<span class="nobr">Max Englhard</span>', p)
    return head + "".join(parts)


def render(page):
    lang = page["lang"]
    ld = []
    if page["kind"] == "article":
        body, h1 = render_article(page["meta"], page["source"], lang, page["url"])
        ld.append(jsonld_article(page, h1))
    elif page["kind"] == "legal":
        R = RAHMEN[lang]
        content = "\n".join(("    " + l) if l.strip() else "" for l in page["source"].split("\n"))
        body = f'''  <div class="wrap">
    <nav class="crumbs" aria-label="{R["crumbs_label"]}">
      <ol>
        <li><a href="{home_of(lang)}">{R["crumb_home"]}</a></li>
        <li><span aria-current="page">{page["legal_title"]}</span></li>
      </ol>
    </nav>
  </div>

  <div class="wrap legal">
{content}
  </div>
'''
    else:
        body = page["source"].rstrip("\n") + "\n"
    body = re.sub(r'(<p class="kicker[^"]*">)(.*?)(</p>)',
                  lambda m: m.group(1) + m.group(2).replace(" · ", "&nbsp;· ") + m.group(3), body)
    if page["kind"] != "legal":
        body = nb(toc_details(body))
    else:
        body = nb(body)
    if page["is_home"]:
        ld.append(jsonld_attorney(page))
    faq = jsonld_faq(body)
    if faq:
        ld.append(faq)
    if not page["is_home"] and page["kind"] != "legal" and not page.get("noindex"):
        ld.append(jsonld_breadcrumbs(page, body))
    contact = nb(contact_section(page)) if page["has_contact"] else ""
    out = (head(page, ld) + header(page) + '\n<main id="main">\n\n' + body + contact + "\n</main>\n"
           + footer(page) + "</body>\n</html>\n")
    return out


VERSIONED = (".css", ".js", ".webp", ".svg", ".png")


def version_assets(out):
    """?v=<Prüfsumme> an eigene CSS-, JS- und Bilddateien hängen (Cache-Busting)."""
    def stamp(m):
        attr, path = m.group(1), m.group(2)
        f = OUT / path
        if not f.is_file():
            fail("Datei fehlt in website/: %s" % path)
            return m.group(0)
        return '%s="/%s?v=%s"' % (attr, path, hashlib.sha256(f.read_bytes()).hexdigest()[:10])
    out = re.sub(r'(href|src)="/([\w./-]+(?:%s))"' % "|".join(re.escape(x) for x in VERSIONED), stamp, out)
    # Vorschaubilder (og:image, JSON-LD „image“) mit voller Adresse
    def stamp_abs(m):
        f = OUT / m.group(2)
        if not f.is_file():
            fail("Datei fehlt in website/: %s" % m.group(2))
            return m.group(0)
        return '%s/%s?v=%s' % (m.group(1), m.group(2), hashlib.sha256(f.read_bytes()).hexdigest()[:10])
    return re.sub(r'(%s)/(og-[\w-]+\.png)(?![?\w])' % re.escape(DOMAIN), stamp_abs, out)


def visible_text(out):
    t = re.sub(r"<head>.*?</head>", " ", out, flags=re.S)
    t = re.sub(r"<script\b.*?</script>", " ", t, flags=re.S)
    t = re.sub(r"<svg\b.*?</svg>", " ", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def check_page(page, out):
    name = page["url"]
    if "googleapis" in out or "gstatic" in out:
        fail("%s: Google Fonts in der Ausgabe" % name)
    if re.search(r"<style\b", out):
        fail("%s: <style>-Block (CSP erlaubt nur style-src 'self')" % name)
    if re.search(r"\sstyle\s*=", out):
        fail("%s: style-Attribut (CSP)" % name)
    for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", out, re.S):
        if "src=" in attrs:
            if body.strip():
                fail("%s: <script src> mit Inhalt" % name)
            continue
        if 'type="application/ld+json"' not in attrs:
            fail("%s: ausführbares Inline-Script (CSP erlaubt nur script-src 'self')" % name)
            continue
        try:
            json.loads(body)
        except ValueError as err:
            fail("%s: JSON-LD ungültig (%s)" % (name, err))
    if re.search(r"\son[a-z]+\s*=", re.sub(r"<script\b.*?</script>", "", out, flags=re.S)):
        fail("%s: Inline-Event-Handler (on…=)" % name)
    n_h1 = len(re.findall(r"<h1\b", out))
    if n_h1 != 1:
        fail("%s: %d <h1> statt genau einer" % (name, n_h1))
    if '<html lang="%s">' % page["lang"] not in out:
        fail("%s: html lang falsch" % name)
    if "{{" in out or "}}" in out:
        fail("%s: Platzhalter {{…}} übrig" % name)
    if "TODO" in out:
        fail("%s: TODO in der Ausgabe" % name)
    if page["kind"] != "legal" and "—" in visible_text(out):
        fail("%s: Gedankenstrich (—) im sichtbaren Text" % name)
    if page["has_contact"]:
        for needle in ('id="kontakt"', 'id="contact"', 'name="name"', 'name="email"', 'name="message"',
                       'name="consent"', 'name="fax_ref"', 'name="lang" value="%s"' % page["lang"],
                       'action="/kontakt.php"'):
            if needle not in out:
                fail("%s: Kontaktformular unvollständig (%s)" % (name, needle))
    for sheet in ("fonts.css", "site.css"):
        if not re.search(r'<link [^>]*href="/%s\?v=[0-9a-f]{10}"' % re.escape(sheet), out):
            fail("%s: %s nicht mit ?v= eingebunden" % (name, sheet))
    if not re.search(r'<script src="/script\.js\?v=[0-9a-f]{10}" defer>', out):
        fail("%s: script.js nicht mit ?v= eingebunden" % name)
    desc, title = page["meta"]["beschreibung"], page["meta"]["titel"]
    if page["kind"] != "legal" and len(desc) > 155:
        fail("%s: Meta-Description hat %d Zeichen, erlaubt sind 155" % (name, len(desc)))
    if len(title) > 65:
        fail("%s: Titel hat %d Zeichen, erlaubt sind 65" % (name, len(title)))
    consent = re.search(r'<label for="f-consent">(.*?)</label>', out, re.S)
    if consent and 'href="%s"' % legal_path("datenschutz", page["lang"]) not in consent.group(1):
        fail("%s: Einwilligung verlinkt nicht die Datenschutzerklärung in derselben Sprache" % name)


def check_links(outputs):
    """Jeder interne Link (href/src mit /… oder #…) muss auf eine erzeugte Datei bzw. eine vorhandene id zeigen."""
    ids = {url: set(re.findall(r'\sid="([^"]+)"', out)) for url, out in outputs.items()}
    for url, out in outputs.items():
        for attr, target in re.findall(r'\s(href|src)="([^"]+)"', out):
            if target.startswith(("http://", "https://", "mailto:", "tel:", "//")):
                continue
            path, _, frag = target.partition("#")
            path = path.split("?")[0]
            if not path:
                if frag and frag not in ids[url]:
                    fail("%s: Sprungmarke #%s fehlt" % (url, frag))
                continue
            if not path.startswith("/"):
                fail("%s: relativer Link %s (bitte absolut mit / schreiben)" % (url, target))
                continue
            if path in outputs:
                if frag and frag not in ids[path]:
                    fail("%s: Link %s, Sprungmarke fehlt auf der Zielseite" % (url, target))
                continue
            if not file_of(path).is_file():
                fail("%s: toter Link %s" % (url, target))


def git_date(path):
    """Datum des letzten Commits, der die Quelldatei geändert hat (JJJJ-MM-TT); leer, wenn git fehlt."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], cwd=ROOT,
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main():
    pages = collect_pages()
    outputs, todos = {}, []
    titles, descs = {}, {}
    for page in pages:
        out = version_assets(render(page))
        check_page(page, out)
        for d, key in ((titles, "titel"), (descs, "beschreibung")):
            v = page["meta"][key]
            if v in d:
                fail("%s und %s haben dieselbe Angabe '%s'" % (d[v], page["url"], key))
            d[v] = page["url"]
        outputs[page["url"]] = out
        todos += page.get("todos", [])
    check_links(outputs)
    if ERRORS:
        sys.exit("Build-Prüfung fehlgeschlagen:\n  - " + "\n  - ".join(ERRORS))
    for url, out in outputs.items():
        f = file_of(url)
        f.parent.mkdir(parents=True, exist_ok=True)
        out = name_einzeilig(out)
        f.write_text(out, encoding="utf-8")

    # robots.txt + Sitemap (ohne Rechtsseiten: noindex)
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % DOMAIN, encoding="utf-8")
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n')
    for page in pages:
        if page["kind"] == "legal" or page.get("noindex"):
            continue
        lastmod = page["meta"].get("stand") or git_date(page["path"]) or time.strftime("%Y-%m-%d", time.localtime(page["mtime"]))
        sm += "  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n" % (DOMAIN + page["url"], lastmod)
        if len(page["alternates"]) > 1:
            for code in LANGS:
                if code in page["alternates"]:
                    sm += '    <xhtml:link rel="alternate" hreflang="%s" href="%s"/>\n' % (code, DOMAIN + page["alternates"][code])
            if DEFAULT_LANG in page["alternates"]:
                sm += '    <xhtml:link rel="alternate" hreflang="x-default" href="%s"/>\n' % (DOMAIN + page["alternates"][DEFAULT_LANG])
        sm += "  </url>\n"
    sm += "</urlset>\n"
    (OUT / "sitemap.xml").write_text(sm, encoding="utf-8")

    # .htaccess: CSP ohne Inline-Scripts (script-src 'self'); JSON-LD wird nicht ausgeführt und braucht keine Freigabe
    tpl = HTACCESS_TEMPLATE.read_text(encoding="utf-8")
    if "script-src 'self';" not in tpl or "style-src 'self';" not in tpl:
        sys.exit("htaccess.template: \"script-src 'self';\" oder \"style-src 'self';\" fehlt in der CSP")
    (OUT / ".htaccess").write_text((HTACCESS_AUTH if PASSWORD_PROTECT else "") + tpl, encoding="utf-8")

    by_lang = {code: sorted(u for u in outputs if (u.startswith("/de/") == (code == "de"))) for code in LANGS}
    print("Erzeugt: %d Seiten (DE %d, EN %d), sitemap.xml, robots.txt, .htaccess"
          % (len(outputs), len(by_lang["de"]), len(by_lang["en"])))
    for code in LANGS:
        print("  %s: %s" % (code.upper(), ", ".join(by_lang[code])))
    missing = sorted(p["url"] for p in pages if p["kind"] != "legal" and not p.get("noindex") and len(p["alternates"]) < 2)
    if missing:
        print("\nHinweis: ohne Gegenstück in der anderen Sprache: " + ", ".join(missing))
    for w in WARNINGS:
        print("Hinweis: " + w)
    if PASSWORD_PROTECT:
        print("\nHinweis: .htaccess enthält den Passwortschutz (PASSWORD_PROTECT = True).")
    if todos:
        print("\n!!! %d OFFENE PUNKTE in den Rechtstexten (bearbeiten/recht/), vor dem Livegang klären:" % len(todos))
        for t in todos:
            print("  - " + t)
        if "--final" in sys.argv[1:]:
            sys.exit("--final: Abbruch, solange TODO(Max)-Punkte offen sind.")


if __name__ == "__main__":
    main()
