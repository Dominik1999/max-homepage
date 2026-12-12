#!/usr/bin/env python3
"""Bildmarke 925law (Doppelring) für Browser-Icons und Mail aus EINER Quelle erzeugen.

Die Marke ist überall dieselbe wie auf der Website (Kopfzeile, Fußzeile, Signatur, Steckbrief):
zwei konzentrische Ringe in Koralle (nur Linie, keine Füllung), darin "925" in Tinte (Archivo 800).
Bezugsgeometrie im 120er-Raster: äußerer Ring r = 54, innerer Ring r = 45.
Nur die Strichstärken passen sich der Darstellungsgröße an, damit die Lücke zwischen den Ringen
auch klein offen bleibt. Beim Favicon (16/32 px) rückt der innere Ring zusätzlich etwas nach innen
(Favicon: r 52,5 / 37,5 statt 54 / 45), sonst laufen die Ringe bei 16 px zu einer Linie zusammen (optische Kleingröße).
Die Ziffern werden als Vektorpfade aus website/fonts/archivo-800.woff2 übernommen; die fertigen
Dateien brauchen keine Schrift.

Schreibt:
    website/favicon.svg            (viewBox 120, heller runder Grund, damit die Marke auch auf
                                    dunklen Tab-Leisten steht; Ringe und Ziffern als Pfade)
    website/favicon-32.png         (32 x 32, transparente Ecken)
    website/apple-touch-icon.png   (180 x 180, deckend, ohne Rundung – iOS rundet selbst)
    website/kontakt.php            ($LOGO_B64: PNG 192 x 192 für die Eingangsbestätigung, weißer Grund)

Aufruf (aus dem Repo-Wurzelverzeichnis, venv siehe build_og.py):

    ~/.venvs/925law-assets/bin/python bearbeiten/build_icons.py
    ~/.venvs/925law-assets/bin/python bearbeiten/build_icons.py --preview /tmp/icons
        # zusätzlich Kontrollbilder (16/32 px, vergrößert) in den Ordner schreiben

Abhängigkeiten: pillow, fonttools, brotli, uharfbuzz (wie build_og.py).
Kein Netzwerkzugriff, keine Metadaten in den Ausgaben.
"""
import base64
import io
import re
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image, ImageChops, ImageDraw

from build_og import OUT_DIR, Face, css_colors

# ─────────────────────────── EINSTELLUNGEN ───────────────────────────
MARK_TEXT = "925"
MARK_FONT = "archivo-800"
GRID = 120                          # Bezugsraster (wie viewBox der Website-Marke)
R_OUT, R_IN = 54, 45                # Ringradien (Website, Mail, Touch-Icon)
# Je Größe: (Radius außen, Radius innen, Strich außen, Strich innen, Ziffernbreite in Rastereinheiten)
SPEC_FAVICON = (52.5, 37.5, 7.5, 7, 60)  # 16 px: Striche und Lücke je ~1 px; 32 px je ~2 px
SPEC_LARGE = (R_OUT, R_IN, 4, 3, 72)       # 180/192 px (Bezugsgeometrie)
BG_FAVICON = (250, 249, 247)        # --bg, runder Grund hinter dem Favicon
# ─────────────────────────────────────────────────────────────────────

SS = 16  # Supersampling für die PNGs


class Digits:
    """Geometrie der Ziffern in Font-Einheiten (y nach oben)."""

    def __init__(self):
        self.face = Face(MARK_FONT)
        self.glyphs, _ = self.face.shape(MARK_TEXT, -0.02)
        self.glyph_set = self.face.tt.getGlyphSet()
        pen = BoundsPen(self.glyph_set)
        for _, name, x_em in self.glyphs:
            self.glyph_set[name].draw(TransformPen(pen, (1, 0, 0, 1, x_em * self.face.upm, 0)))
        self.xmin, self.ymin, self.xmax, self.ymax = pen.bounds

    def transforms(self, width):
        """Ziffern zentriert im 120er-Raster mit gegebener Breite -> Transformationen je Glyphe."""
        s = width / (self.xmax - self.xmin)
        x0 = GRID / 2 - (self.xmax - self.xmin) * s / 2 - self.xmin * s
        baseline = GRID / 2 + (self.ymax - self.ymin) * s / 2 + self.ymin * s
        return [(name, (s, 0, 0, -s, x0 + x_em * self.face.upm * s, baseline)) for _, name, x_em in self.glyphs]

    def svg_path(self, width):
        pen = SVGPathPen(self.glyph_set, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        for name, t in self.transforms(width):
            self.glyph_set[name].draw(TransformPen(pen, t))
        return pen.getCommands()

    def polygons(self, width, scale):
        """Glyphen als Polygone (für PIL), skaliert auf Pixel."""
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        polys = []
        for name, (a, b, c, d, e, f) in self.transforms(width):
            rec = DecomposingRecordingPen(self.glyph_set)
            self.glyph_set[name].draw(rec)
            cur, start = [], None
            def pt(p):
                return ((a * p[0] + e) * scale, (d * p[1] + f) * scale)
            last = None
            for op, args in rec.value:
                if op == "moveTo":
                    cur = [pt(args[0])]; last = args[0]
                elif op == "lineTo":
                    cur.append(pt(args[0])); last = args[0]
                elif op == "qCurveTo":
                    pts = list(args)
                    # implizite Zwischenpunkte auflösen
                    seq = [last] + pts
                    segs = []
                    ctrl = seq[1:-1]
                    p0 = seq[0]
                    for i, cpt in enumerate(ctrl):
                        p2 = seq[-1] if i == len(ctrl) - 1 else ((cpt[0] + ctrl[i + 1][0]) / 2, (cpt[1] + ctrl[i + 1][1]) / 2)
                        segs.append((p0, cpt, p2)); p0 = p2
                    if not ctrl:
                        cur.append(pt(seq[-1]))
                    for p0_, p1_, p2_ in segs:
                        for k in range(1, 9):
                            t = k / 8
                            x = (1 - t) ** 2 * p0_[0] + 2 * (1 - t) * t * p1_[0] + t * t * p2_[0]
                            y = (1 - t) ** 2 * p0_[1] + 2 * (1 - t) * t * p1_[1] + t * t * p2_[1]
                            cur.append(pt((x, y)))
                    last = seq[-1]
                elif op == "curveTo":
                    p0_, (p1_, p2_, p3_) = last, args
                    for k in range(1, 13):
                        t = k / 12
                        x = (1-t)**3*p0_[0] + 3*(1-t)**2*t*p1_[0] + 3*(1-t)*t*t*p2_[0] + t**3*p3_[0]
                        y = (1-t)**3*p0_[1] + 3*(1-t)**2*t*p1_[1] + 3*(1-t)*t*t*p2_[1] + t**3*p3_[1]
                        cur.append(pt((x, y)))
                    last = p3_
                elif op in ("closePath", "endPath"):
                    if len(cur) > 2:
                        polys.append(cur)
                    cur = []
        return polys


def ring_path(r, w):
    """Ring als gefüllter Pfad (äußerer Kreis minus innerer Kreis, evenodd)."""
    def circle(rad):
        return (f"M{GRID/2 - rad:g} {GRID/2:g}a{rad:g} {rad:g} 0 1 0 {2*rad:g} 0"
                f"a{rad:g} {rad:g} 0 1 0 {-2*rad:g} 0Z")
    return circle(r + w / 2) + circle(r - w / 2)


def raster(digits, edge, spec, coral, ink, bg, round_bg, opaque_bg=None, margin=0.0):
    """PNG der Marke: edge px Kante; margin = Rand je Seite als Anteil der Kante (Touch-Icon)."""
    r_out, r_in, w_out, w_in, text_w = spec
    big = edge * SS
    base = opaque_bg + (255,) if opaque_bg else (0, 0, 0, 0)
    img = Image.new("RGBA", (big, big), base)
    d = ImageDraw.Draw(img)
    inner_edge = big * (1 - 2 * margin)
    off = big * margin
    s = inner_edge / GRID                         # px je Rastereinheit
    c = off + GRID / 2 * s
    if round_bg:
        rr = GRID / 2 * s
        d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=bg + (255,))
    for r, w in ((r_out, w_out), (r_in, w_in)):
        ro, ri = (r + w / 2) * s, (r - w / 2) * s
        d.ellipse([c - ro, c - ro, c + ro, c + ro], fill=coral + (255,))
        d.ellipse([c - ri, c - ri, c + ri, c + ri], fill=(bg if (round_bg or opaque_bg) else (0, 0, 0)) + ((255,) if (round_bg or opaque_bg) else (0,)))
    # Ziffern: Konturen per XOR zusammensetzen (ergibt die Gegenformen, z. B. das Loch in der 9)
    acc = Image.new("1", (big, big), 0)
    for poly in digits.polygons(text_w, s):
        m = Image.new("1", (big, big), 0)
        ImageDraw.Draw(m).polygon([(x + off, y + off) for x, y in poly], fill=1)
        acc = ImageChops.logical_xor(acc, m)
    img.paste(ink + (255,), (0, 0), acc.convert("L"))
    return img.reduce(SS)


def save_png(img, path):
    img.info.clear()
    img.save(path, "PNG", optimize=True)


def main():
    colors = css_colors()
    coral, ink = colors["coral"], colors["ink"]
    hx = lambda c: "#%02X%02X%02X" % c
    digits = Digits()

    r_out, r_in, w_out, w_in, text_w = SPEC_FAVICON
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}">\n'
        f'  <circle cx="60" cy="60" r="60" fill="{hx(BG_FAVICON)}"/>\n'
        f'  <path fill="{hx(coral)}" fill-rule="evenodd" d="{ring_path(r_out, w_out)}{ring_path(r_in, w_in)}"/>\n'
        f'  <path fill="{hx(ink)}" d="{digits.svg_path(text_w)}"/>\n'
        "</svg>\n"
    )
    (OUT_DIR / "favicon.svg").write_text(svg, encoding="utf-8")

    fav32 = raster(digits, 32, SPEC_FAVICON, coral, ink, BG_FAVICON, round_bg=True)
    save_png(fav32, OUT_DIR / "favicon-32.png")
    touch = raster(digits, 180, SPEC_LARGE, coral, ink, BG_FAVICON, round_bg=False,
                   opaque_bg=BG_FAVICON, margin=0.1)
    save_png(touch.convert("RGB"), OUT_DIR / "apple-touch-icon.png")
    mail = raster(digits, 192, SPEC_LARGE, coral, ink, (255, 255, 255), round_bg=False,
                  opaque_bg=(255, 255, 255), margin=0.02)
    buf = io.BytesIO()
    mail = mail.convert("RGB")
    mail.info.clear()
    mail.save(buf, "PNG", optimize=True)
    php = OUT_DIR / "kontakt.php"
    src = php.read_text(encoding="utf-8")
    new, n = re.subn(r"\$LOGO_B64 = '[A-Za-z0-9+/=]*';",
                     "$LOGO_B64 = '%s';" % base64.b64encode(buf.getvalue()).decode(), src, count=1)
    if n != 1:
        sys.exit("FEHLER: $LOGO_B64 in website/kontakt.php nicht gefunden")
    php.write_text(new, encoding="utf-8")

    for name in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png"):
        print(f"website/{name}  {(OUT_DIR / name).stat().st_size} Bytes")
    print(f"website/kontakt.php  $LOGO_B64 {len(buf.getvalue())} Bytes PNG")

    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        out.mkdir(parents=True, exist_ok=True)
        fav16 = raster(digits, 16, SPEC_FAVICON, coral, ink, BG_FAVICON, round_bg=True)
        sheet = Image.new("RGB", (16 * 20 + 32 * 10 + 180 + 192 + 180, 2 * 360), (255, 255, 255))
        for row, back in enumerate(((241, 243, 244), (53, 54, 58))):
            y = row * 360
            ImageDraw.Draw(sheet).rectangle([0, y, sheet.width, y + 360], fill=back)
            x = 20
            for icon, zoom in ((fav16, 1), (fav32, 1), (fav16, 20), (fav32, 10)):
                tile = icon.resize((icon.width * zoom, icon.height * zoom), Image.NEAREST)
                sheet.paste(tile, (x, y + 20), tile)
                x += tile.width + 20
            sheet.paste(touch, (x, y + 20)); x += 200
            sheet.paste(mail, (x, y + 20))
        sheet.save(out / "icons-kontrollblatt.png")
        fav16.save(out / "favicon-16.png")
        mail.save(out / "mail-logo.png")
        print(f"Kontrollbilder in {out}")


if __name__ == "__main__":
    main()
