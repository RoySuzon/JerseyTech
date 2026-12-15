"""
Builds the Jersey Tech font family from glyph_data.py:

  dist/JerseyTech-Regular.ttf / .otf   circuit-board inline style (matches specimen)
  dist/JerseyTech-Solid.ttf   / .otf   solid jersey silhouettes (for body / sample text)
"""

from pathlib import Path
from shapely.geometry import Polygon, MultiPolygon
from shapely.geometry.polygon import orient
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

from glyph_data import (
    build_uppercase, build_lowercase, build_numerals, build_symbols,
    stylize, octo, stroke, UC_STYLE, LC_STYLE, NUM_STYLE, CAP_H, X_H, DESC,
)
from shapely import affinity

UPM = 1000
ASCENDER = 900
DESCENDER = -260
SB = 42  # side bearing each side

SYMBOL_UNICODE = {
    "exclam": "!", "at": "@", "numbersign": "#", "dollar": "$", "percent": "%",
    "asciicircum": "^", "ampersand": "&", "asterisk": "*", "parenleft": "(",
    "parenright": ")", "underscore": "_", "plus": "+", "hyphen": "-", "equal": "=",
    "bracketleft": "[", "bracketright": "]", "braceleft": "{", "braceright": "}",
    "semicolon": ";", "colon": ":", "quotesingle": "'", "quotedbl": '"', "comma": ",",
    "period": ".", "less": "<", "greater": ">", "slash": "/", "question": "?",
    "bar": "|", "backslash": "\\", "asciitilde": "~", "grave": "`", "space": " ",
    "arrowright": "→",
}
NUM_NAMES = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
             "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}

FEATURE_CODE = """
languagesystem DFLT dflt;
languagesystem latn dflt;
feature liga {
    sub hyphen greater by arrow_right.liga;
} liga;
"""


def iter_polygons(geom):
    if geom is None or geom.is_empty:
        return
    if isinstance(geom, Polygon):
        if geom.area > 1.0:
            yield geom
    elif isinstance(geom, MultiPolygon) or hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from iter_polygons(g)


def draw_ring(pen, coords, dx):
    pts = [(round(x + dx), round(y)) for x, y in coords[:-1]]
    out = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    while len(out) >= 2 and out[0] == out[-1]:
        out.pop()
    if len(out) < 3:
        return
    pen.moveTo(out[0])
    for p in out[1:]:
        pen.lineTo(p)
    pen.closePath()


def draw_geom(pen, geom, dx, ttf):
    sign = -1.0 if ttf else 1.0
    for poly in iter_polygons(geom):
        p = orient(poly, sign=sign)
        draw_ring(pen, list(p.exterior.coords), dx)
        for ring in p.interiors:
            if Polygon(ring).area > 1.0:
                draw_ring(pen, list(ring.coords), dx)


def collect(style_mode):
    """style_mode: 'tech' or 'solid'. Returns {glyph_name: (advance, geom, unicode)}."""
    out = {}
    notdef = stroke(octo(30, 30, 430, CAP_H - 30, 50), 50)
    out[".notdef"] = (540, affinity.translate(notdef, SB), None)

    def add(name, g, st, clip, uni):
        sil = g.silhouette(clip)
        geom = stylize(g, sil, st) if style_mode == "tech" else sil
        sb = SB if g.sb is None else g.sb
        out[name] = (g.w + 2 * sb, affinity.translate(geom, sb), uni)

    for ch, g in build_uppercase().items():
        add(ch, g, UC_STYLE, (0, CAP_H), ord(ch))
    for ch, g in build_lowercase().items():
        add(ch, g, LC_STYLE, (0, 760), ord(ch))
    for ch, g in build_numerals().items():
        add(NUM_NAMES[ch], g, NUM_STYLE, (0, CAP_H), ord(ch))
    for name, (w, geom) in build_symbols().items():
        uni = ord(SYMBOL_UNICODE[name]) if name in SYMBOL_UNICODE else None
        if name == "space":
            out[name] = (w, geom, uni)
        else:
            out[name] = (w + 2 * SB, affinity.translate(geom, SB), uni)
    return out


def build_one(out_dir, style_mode, family, style_name, ps_name, weight):
    glyphs = collect(style_mode)
    order = [".notdef", "space"] + [g for g in glyphs if g not in (".notdef", "space")]
    cmap = {u: n for n, (_, _, u) in glyphs.items() if u is not None}
    metrics = {}
    for n, (adv, geom, _) in glyphs.items():
        lsb = 0 if (geom is None or geom.is_empty) else round(geom.bounds[0])
        metrics[n] = (adv, lsb)

    names = {
        "familyName": family,
        "styleName": style_name,
        "uniqueFontIdentifier": f"{ps_name}-1.100",
        "fullName": f"{family} {style_name}",
        "psName": ps_name,
        "version": "Version 1.100",
        "description": "Athletic jersey block typeface with circuit-board inline traces.",
        "copyright": "Copyright (c) 2026 RoySuzon (https://github.com/RoySuzon/JerseyTech)",
        "designer": "RoySuzon",
        "licenseDescription": ("This Font Software is licensed under the SIL Open Font License, "
                               "Version 1.1. This license is available with a FAQ at: "
                               "https://openfontlicense.org"),
        "licenseInfoURL": "https://openfontlicense.org",
    }
    os2 = dict(sTypoAscender=ASCENDER, sTypoDescender=DESCENDER, sTypoLineGap=0,
               usWinAscent=ASCENDER, usWinDescent=-DESCENDER,
               sCapHeight=CAP_H, sxHeight=X_H, usWeightClass=weight,
               # Declare Latin support so Word and other Windows apps use the font
               # for Latin text instead of substituting a fallback font.
               ulUnicodeRange1=1,             # Basic Latin
               ulUnicodeRange2=1 << 5,        # Arrows (U+2192)
               ulCodePageRange1=1,            # Latin 1 (cp1252)
               fsSelection=1 << 6,            # REGULAR
               achVendID="RSZN")

    results = []
    for ttf in (True, False):
        fb = FontBuilder(UPM, isTTF=ttf)
        fb.setupGlyphOrder(order)
        fb.setupCharacterMap(cmap)
        if ttf:
            tt = {}
            for n in order:
                pen = TTGlyphPen(None)
                draw_geom(pen, glyphs[n][1], 0, True)
                tt[n] = pen.glyph()
            fb.setupGlyf(tt)
        else:
            cs = {}
            for n in order:
                pen = T2CharStringPen(glyphs[n][0], None)
                draw_geom(pen, glyphs[n][1], 0, False)
                cs[n] = pen.getCharString()
            fb.setupCFF(psName=ps_name, fontInfo={"FullName": names["fullName"]},
                        charStringsDict=cs, privateDict={})
        fb.setupHorizontalMetrics(metrics)
        fb.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER)
        fb.setupNameTable(names)
        fb.setupOS2(**os2)
        fb.setupPost()
        if ttf:
            fb.setupMaxp()
        addOpenTypeFeaturesFromString(fb.font, FEATURE_CODE)
        path = out_dir / f"{ps_name}.{'ttf' if ttf else 'otf'}"
        fb.save(str(path))
        results.append(path)
        print(f"Built {path} ({path.stat().st_size:,} bytes, {len(order)} glyphs)")
    return results


def build_fonts(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    build_one(out_dir, "tech", "Jersey Tech", "Regular", "JerseyTech-Regular", 700)
    build_one(out_dir, "solid", "Jersey Tech Solid", "Regular", "JerseyTech-Solid", 800)


if __name__ == "__main__":
    build_fonts(Path("dist"))
