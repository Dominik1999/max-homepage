#!/usr/bin/env python3
"""Share-Vorschaubilder (Open Graph) für 925law erzeugen, Gestaltung Koralle (wie die Website).

Schreibt  website/og-925law-de.png  und  website/og-925law-en.png,
je 1200 x 630 px, 8-Bit-PNG (Palette), ohne Metadaten. Die Seiten verweisen über
bearbeiten/seiten/rahmen.json ("og_image") auf diese Dateien. Bei einer neuen Gestaltung
einen NEUEN Dateinamen wählen (Netzwerke speichern Vorschaubilder lange) und rahmen.json anpassen.

Aufruf (aus dem Repo-Wurzelverzeichnis):

    python3 -m venv ~/.venvs/925law-assets            # einmalig, außerhalb des Repos
    ~/.venvs/925law-assets/bin/pip install pillow fonttools brotli uharfbuzz
    ~/.venvs/925law-assets/bin/python bearbeiten/build_og.py
    python3 bearbeiten/build_site.py

Abhängigkeiten: pillow (Zeichnen/PNG), fonttools + brotli (woff2 lesen),
uharfbuzz (Kerning/Zeichenabstände wie im Browser).

Texte ändern: nur die Konstanten im Block TEXTE unten anpassen (sie folgen dem Hero der
Startseite, bearbeiten/seiten/de/index.html und en/index.html) und das Skript erneut starten.
Zeilenumbrüche werden von Hand gesetzt (ein Listeneintrag = eine Zeile); das Skript bricht ab,
wenn eine Zeile nicht passt oder die letzte Zeile nur aus einem einzelnen Wort besteht.

Schriften kommen aus website/fonts/ (woff2, im Speicher entpackt), Farben aus den
CSS-Variablen in website/site.css (spätere Definitionen gelten, wie im Browser). Kein Netzwerkzugriff.
"""
import io
import re
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

# ───────────────────────────── TEXTE ──────────────────────────────
# *Sternchen* markieren Zeichen in der Akzentfarbe (wie die 9 und die 5 im Hero).
# Ein Listeneintrag = eine Zeile auf der Karte.

BRAND = "925law"
URL = "925law.de"
STAMP_TEXT = "925"

KICKER_DE = "RECHTSANWALT MAX ENGLHARD · BERLIN"
HEADLINE_DE = [
    "Wenn bei Ihnen zwischen",
    "*9* und *5* etwas schiefläuft.",
]
TAGLINE_DE = [
    "Wirtschafts-, Vertrags- und Arbeitsrecht für Unternehmen,",
    "Selbstständige, Führungskräfte und Angestellte.",
]

KICKER_EN = "MAX ENGLHARD · LAWYER IN BERLIN"
HEADLINE_EN = [
    "When something goes",
    "wrong in your *9* to *5*.",
]
TAGLINE_EN = [
    "Business, contract and employment law for companies,",
    "the self-employed, executives and employees.",
]

CARDS = {
    "og-925law-de.png": (KICKER_DE, HEADLINE_DE, TAGLINE_DE),
    "og-925law-en.png": (KICKER_EN, HEADLINE_EN, TAGLINE_EN),
}
# ──────────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "website" / "fonts"
SOURCE_CSS = ROOT / "website" / "site.css"
OUT_DIR = ROOT / "website"

W, H = 1200, 630
SS = 3  # Supersampling: intern 3600 x 1890, am Ende herunterskaliert


def css_colors():
    """Farbvariablen aus website/site.css (alle :root-Blöcke, spätere Werte überschreiben frühere)."""
    css = SOURCE_CSS.read_text(encoding="utf-8")
    found = {}
    for block in re.findall(r":root\s*\{(.*?)\}", css, re.S):
        found.update(re.findall(r"--([\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", block))
    for key in ("bg", "ink", "ink-2", "muted", "coral"):
        if key not in found:
            sys.exit(f"FEHLER: CSS-Variable --{key} fehlt in site.css")
    return {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in found.items()}


def mix(fg, bg, alpha):
    return tuple(round(f * alpha + b * (1 - alpha)) for f, b in zip(fg, bg))


class Face:
    """Eine Schrift aus website/fonts/: woff2 im Speicher entpacken, mit HarfBuzz setzen."""

    def __init__(self, name):
        path = FONT_DIR / f"{name}.woff2"
        self.name = name
        self.tt = TTFont(path)
        self.tt.flavor = None
        buf = io.BytesIO()
        self.tt.save(buf)
        self.data = buf.getvalue()
        self.upm = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap()
        self.hb = hb.Font(hb.Face(self.data))
        self._pil = {}

    def pil(self, px):
        px = round(px)
        if px not in self._pil:
            self._pil[px] = ImageFont.truetype(
                io.BytesIO(self.data), px, layout_engine=ImageFont.Layout.BASIC)
        return self._pil[px]

    def shape(self, text, tracking=0.0):
        """-> ([(Zeichenindex, Glyphname, x in em)], Breite in em). tracking in em je Zeichen."""
        missing = sorted({c for c in text if ord(c) not in self.cmap})
        if missing:
            sys.exit(f"FEHLER: {self.name} enthält die Zeichen {missing} nicht (Text: {text!r})")
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        # Ligaturen aus: 1 Zeichen = 1 Glyphe (wie im Browser bei letter-spacing)
        hb.shape(self.hb, buf, {"liga": False, "clig": False, "calt": False})
        out, x = [], 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.cluster, self.hb.glyph_to_string(info.codepoint),
                        x + pos.x_offset / self.upm))
            x += pos.x_advance / self.upm + tracking
        return out, x - (tracking if out else 0.0)

    def width(self, text, size, tracking=0.0):
        return self.shape(text, tracking)[1] * size

    def draw(self, draw, x, baseline, text, size, fill, tracking=0.0, scale=1):
        """Text mit linker Kante x und Grundlinie baseline zeichnen (Einheiten: Karten-px).
        fill: eine Farbe oder eine Liste mit einer Farbe je Zeichen."""
        glyphs, width = self.shape(text, tracking)
        font = self.pil(size * scale)
        for index, _, gx in glyphs:
            if not text[index].isspace():
                color = fill[index] if isinstance(fill, list) else fill
                draw.text(((x + gx * size) * scale, baseline * scale), text[index],
                          font=font, fill=color, anchor="ls")
        return width * size


def parse_accent(line, normal, accent):
    """'Erst *recht*, wenn' -> ('Erst recht, wenn', [Farbe je Zeichen])"""
    plain, fills = "", []
    for i, part in enumerate(line.split("*")):
        plain += part
        fills += [accent if i % 2 else normal] * len(part)
    return plain, fills


def check_lines(label, lines):
    if len(lines) > 1 and len(lines[-1].replace("*", "").split()) < 2:
        sys.exit(f"FEHLER: {label}: letzte Zeile {lines[-1]!r} ist ein einzelnes Wort "
                 "(Hurenkind) – Zeilen anders umbrechen")


def save_png(img, path, exact=()):
    """8-Bit-PNG mit Palette (256 Farben, ohne Dithering), optimiert, ohne Textchunks/EXIF/ICC.
    exact: Markenfarben; der jeweils nächste Paletteneintrag wird exakt auf sie gesetzt."""
    pal = img.convert("RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE,
                                      dither=Image.Dither.NONE)
    flat = pal.getpalette()
    entries = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
    for color in exact:
        nearest = min(range(len(entries)),
                      key=lambda i: sum((a - b) ** 2 for a, b in zip(entries[i], color)))
        if max(abs(a - b) for a, b in zip(entries[nearest], color)) > 4:
            sys.exit(f"FEHLER: Farbe {color} ging bei der Farbreduktion verloren ({path.name})")
        entries[nearest] = tuple(color)
    pal.putpalette([v for entry in entries for v in entry])
    pal.info.clear()
    pal.save(path, "PNG", optimize=True)


def draw_ring_mark(draw, cx, cy, diameter, ring, ink, face, scale, text_size, stroke, inner=None, inner_stroke=None):
    """Doppelring mit "925" wie das Logo/der Stempel der Seite (Ringe in Koralle, Ziffern in Tinte).
    Bezugsgeometrie wie auf der Website: äußerer Ring r 54, innerer r 45 (inner = 45 / 54)."""
    r = diameter / 2
    w = max(1, round(stroke * scale))
    draw.ellipse([(cx - r) * scale, (cy - r) * scale, (cx + r) * scale, (cy + r) * scale], outline=ring, width=w)
    if inner:
        ri = r * inner
        draw.ellipse([(cx - ri) * scale, (cy - ri) * scale, (cx + ri) * scale, (cy + ri) * scale],
                     outline=ring, width=max(1, round((inner_stroke or stroke * 0.5) * scale)))
    width = face.width(STAMP_TEXT, text_size, -0.02)
    face.draw(draw, cx - width / 2, cy + text_size * 0.36, STAMP_TEXT, text_size, ink, tracking=-0.02, scale=scale)


def build_card(filename, kicker, headline, tagline, colors, faces):
    bg, ink, soft, muted, coral = (colors[k] for k in ("bg", "ink", "ink-2", "muted", "coral"))
    line = mix(ink, bg, 0.15)
    img = Image.new("RGB", (W * SS, H * SS), bg)
    d = ImageDraw.Draw(img)

    check_lines(f"{filename} Headline", headline)
    check_lines(f"{filename} Tagline", tagline)

    left, right = 84, W - 84

    # Logo oben links: Ring + Wortmarke (wie die Kopfzeile)
    draw_ring_mark(d, left + 24, 96, 48, coral, ink, faces["a800"], SS, 17, 2.4, inner=45 / 54, inner_stroke=1.8)
    faces["a700"].draw(d, left + 64, 106, BRAND, 30, ink, tracking=-0.01, scale=SS)

    # Stempel rechts (wie im Steckbrief der Startseite)
    stamp_d = 170
    stamp_cx, stamp_cy = right - stamp_d / 2, 228
    draw_ring_mark(d, stamp_cx, stamp_cy, stamp_d, coral, ink, faces["a700"], SS, 50, 3.2, inner=45 / 54, inner_stroke=2.4)

    # Kicker (IBM Plex Sans 600, Versalien, gesperrt, gedeckte Farbe)
    k_size, k_track = 20, 0.12
    if left + faces["p600"].width(kicker, k_size, k_track) > stamp_cx - stamp_d / 2 - 24:
        sys.exit(f"FEHLER: {filename}: Kicker zu lang")
    faces["p600"].draw(d, left, 214, kicker, k_size, muted, tracking=k_track, scale=SS)

    # Headline (Archivo 500, letter-spacing -0.03em, line-height 1.05 wie die H1)
    h_size, h_track = 74, -0.03
    y = 312
    for i, text in enumerate(headline):
        plain, fills = parse_accent(text, ink, coral)
        h_max = (stamp_cx - stamp_d / 2 - 24) if y - h_size < stamp_cy + stamp_d / 2 else right
        if left + faces["a500"].width(plain, h_size, h_track) > h_max:
            sys.exit(f"FEHLER: {filename}: Headline-Zeile {plain!r} ist zu breit – kürzer umbrechen")
        faces["a500"].draw(d, left, y, plain, h_size, fills, tracking=h_track, scale=SS)
        y += h_size * 1.05
    last_baseline = y - h_size * 1.05

    # Unterzeile (IBM Plex Sans 400, Fließtextfarbe)
    t_size = 27
    y = last_baseline + 60
    for text in tagline:
        if left + faces["p400"].width(text, t_size) > right:
            sys.exit(f"FEHLER: {filename}: Tagline-Zeile {text!r} ist zu breit – kürzer umbrechen")
        faces["p400"].draw(d, left, y, text, t_size, soft, scale=SS)
        y += t_size * 1.42

    # Fußzeile: Linie + URL
    d.rectangle([left * SS, 552 * SS, right * SS, 552 * SS + SS - 1], fill=line)
    faces["p600"].draw(d, left, 594, URL, 22, ink, scale=SS)

    out = img.resize((W, H), Image.LANCZOS)
    save_png(out, OUT_DIR / filename, exact=(bg, ink, coral))
    return OUT_DIR / filename


def load_faces():
    return {
        "a500": Face("archivo-500"),
        "a800": Face("archivo-800"),
        "a700": Face("archivo-700"),
        "p400": Face("ibmplexsans-400"),
        "p600": Face("ibmplexsans-600"),
    }


def main():
    colors = css_colors()
    faces = load_faces()
    for filename, (kicker, headline, tagline) in CARDS.items():
        path = build_card(filename, kicker, headline, tagline, colors, faces)
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size} Bytes")


if __name__ == "__main__":
    main()
