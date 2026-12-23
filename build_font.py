"""
Builds the Jersey Tech font family.

Letters, symbols, code ligatures and icons come from traced_glyphs.json, made by
tools/trace_reference.py from the reference sheets in reference/. Numerals come
from the measured outlines in glyph_data.py.

  dist/JerseyTech-Regular.ttf / .otf   circuit-board inline style (matches specimen)
  dist/JerseyTech-Solid.ttf   / .otf   solid jersey silhouettes (for body / sample text)
"""

import json
from pathlib import Path
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

from glyph_data import (
    build_numerals, build_symbols, stylize, octo, stroke, NUM_STYLE, CAP_H,
)
from shapely import affinity

UPM = 1000
ASCENDER = 900
DESCENDER = -260
VERSION = "1.200"
SB = 42  # side bearing each side

# Light styles are derived from the two drawn styles by thinning the outlines.
THIN = dict(join_style="mitre", mitre_limit=5.0)
LIGHT_TRIM = 4          # Light: circuit lines lose this much on each side
SOLID_LIGHT_TRIM = 28   # Solid Light: solid strokes lose this much on each side
OUTLINE_WIDTH = 18      # Outline: width of the contour line


def knockout(solid, tech):
    """Fill style: the solid letter with the circuit drawing cut out of it."""
    g = solid.difference(tech)
    g = unary_union([p for p in iter_polygons(g) if p.area / p.length > 5])  # drop hairlines
    return g if g.area > 0.3 * solid.area else solid


def lighten(mode, geom, icon=False):
    """Turn a Regular ('tech') or Solid geometry into one of the light styles."""
    if geom.is_empty or mode in ("tech", "solid", "fill"):
        return geom
    if mode == "light" or icon:
        return geom.buffer(-LIGHT_TRIM, **THIN).buffer(0)
    if mode == "solid_light":
        return geom.buffer(-SOLID_LIGHT_TRIM, **THIN).buffer(0)
    if mode == "outline":
        return geom.difference(geom.buffer(-OUTLINE_WIDTH, **THIN)).buffer(0)
    raise ValueError(mode)
X_H = 564  # x-height of the traced lowercase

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

TRACED = Path(__file__).with_name("traced_glyphs.json")

# Icons from the reference sheet. Those without a standard code point go in the
# Private Use Area.
ICON_UNICODE = {
    "icon_command": 0x2318, "icon_terminal": 0xE000, "icon_gear": 0x2699,
    "icon_bolt": 0x26A1, "icon_hexagon": 0x2B21, "icon_key": 0x1F511,
    "icon_option": 0x2325, "icon_branch": 0xE001, "icon_chip": 0xE002,
    "icon_star": 0x2605,
}

# Code ligatures: glyph name -> component glyphs, longest sequences first.
LIGATURES = {
    "lig_tag": ["less", "slash", "greater"],
    "lig_neq": ["exclam", "equal"],
    "lig_eqeq": ["equal", "equal"],
    "lig_eqgt": ["equal", "greater"],
    "lig_arrow": ["hyphen", "greater"],
    "lig_plusplus": ["plus", "plus"],
    "lig_minusminus": ["hyphen", "hyphen"],
    "lig_andand": ["ampersand", "ampersand"],
    "lig_oror": ["bar", "bar"],
    "lig_pluseq": ["plus", "equal"],
    "lig_minuseq": ["hyphen", "equal"],
}

FEATURE_CODE = """
languagesystem DFLT dflt;
languagesystem latn dflt;
feature liga {
""" + "".join(f"    sub {' '.join(c)} by {n};\n" for n, c in LIGATURES.items()) + """} liga;
"""


def traced_geom(polys):
    """[[exterior, hole, ...], ...] from traced_glyphs.json -> shapely geometry."""
    parts = []
    for rings in polys:
        if len(rings[0]) < 3:
            continue
        p = Polygon(rings[0], [r for r in rings[1:] if len(r) >= 3]).buffer(0)
        if not p.is_empty:
            parts.append(p)
    return unary_union(parts) if parts else Polygon()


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
    """style_mode: 'tech', 'solid', 'light', 'solid_light', 'outline' or 'fill'.

    Returns {glyph_name: (advance, geom, unicode)}.
    """
    drawn = "tech" if style_mode in ("tech", "light") else "solid"
    out = {}
    notdef = stroke(octo(30, 30, 430, CAP_H - 30, 50), 50)
    out[".notdef"] = (540, affinity.translate(notdef, SB), None)

    def add(name, g, st, clip, uni):
        sil = g.silhouette(clip)
        if style_mode == "fill":
            geom = knockout(sil, stylize(g, sil, st))
        else:
            geom = lighten(style_mode, stylize(g, sil, st) if drawn == "tech" else sil)
        sb = SB if g.sb is None else g.sb
        out[name] = (g.w + 2 * sb, affinity.translate(geom, sb), uni)

    for ch, g in build_numerals().items():
        add(NUM_NAMES[ch], g, NUM_STYLE, (0, CAP_H), ord(ch))
    out["space"] = (build_symbols()["space"][0], Polygon(), 0x20)

    traced = json.loads(TRACED.read_text(encoding="utf-8"))

    def add_traced(name, key, uni, advance=None):
        t = traced[key]
        icon = key.startswith("icon_")
        solid = drawn == "solid" and t["solid"] and not icon
        geom = traced_geom(t["solid"] if solid else t["tech"])
        polys = list(iter_polygons(geom))
        if polys:   # drop stray specks picked up from a neighbour's glow
            big = max(p.area for p in polys)
            main = unary_union([p for p in polys if p.area > 0.05 * big])
            geom = unary_union([p for p in polys if p.area > 0.05 * big or p.distance(main) < 20])
        if solid:   # drop hairline leftovers of the thin outer contour
            geom = unary_union([p for p in iter_polygons(geom) if p.area / p.length > 6])
        if style_mode == "fill" and solid:
            geom = knockout(geom, traced_geom(t["tech"]))
        geom = lighten(style_mode, geom, icon)
        adv = round(t["w"] + 2 * SB)
        dx = SB
        if advance is not None and advance > adv:
            dx += (advance - adv) / 2   # centre the ligature over its components
            adv = advance
        out[name] = (adv, affinity.translate(geom, dx), uni)

    for key in traced:
        if len(key) == 1:
            add_traced(key, key, ord(key))
        elif key in SYMBOL_UNICODE:
            add_traced(key, key, ord(SYMBOL_UNICODE[key]))
        elif key in ICON_UNICODE:
            add_traced(key, key, ICON_UNICODE[key])
    for name, comps in LIGATURES.items():
        add_traced(name, name, None, sum(out[c][0] for c in comps))
    add_traced("arrowright", "lig_arrow", 0x2192)
    return out


def build_one(out_dir, style_mode, family, style_name, ps_name, weight, description):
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
        "uniqueFontIdentifier": f"{ps_name}-{VERSION}",
        "fullName": f"{family} {style_name}",
        "psName": ps_name,
        "version": f"Version {VERSION}",
        "description": description,
        "typographicFamily": "Jersey Tech",
        "typographicSubfamily": family.replace("Jersey Tech", "").strip() or "Regular",
        "copyright": "Copyright (c) 2026 Goutom Roy (https://github.com/RoySuzon/JerseyTech)",
        "designer": "Goutom Roy",
        "manufacturer": "Goutom Roy",
        "designerURL": "https://github.com/RoySuzon",
        "vendorURL": "https://github.com/RoySuzon/JerseyTech",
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
               # Arrows, Misc Technical, Misc Symbols, non-BMP, Private Use
               ulUnicodeRange2=(1 << 5) | (1 << 13) | (1 << 14) | (1 << 25) | (1 << 28),
               ulCodePageRange1=1,            # Latin 1 (cp1252)
               fsSelection=1 << 6,            # REGULAR
               fsType=0,                      # installable: OFL allows full embedding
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
        fb.font["head"].fontRevision = float(VERSION)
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
    styles = [
        ("tech", "Jersey Tech", "JerseyTech-Regular", 700,
         "Athletic jersey block typeface with circuit-board inline traces."),
        ("light", "Jersey Tech Light", "JerseyTech-Light", 300,
         "Jersey Tech with thinner circuit-board lines."),
        ("solid", "Jersey Tech Solid", "JerseyTech-Solid", 800,
         "Solid athletic jersey block letters."),
        ("solid_light", "Jersey Tech Solid Light", "JerseyTech-SolidLight", 300,
         "Solid athletic jersey block letters with thin strokes."),
        ("outline", "Jersey Tech Outline", "JerseyTech-Outline", 400,
         "Hollow outline of the solid jersey letters."),
        ("fill", "Jersey Tech Fill", "JerseyTech-Fill", 800,
         "Solid jersey letters with the circuit-board design cut out."),
    ]
    for mode, family, ps_name, weight, description in styles:
        build_one(out_dir, mode, family, "Regular", ps_name, weight, description)


if __name__ == "__main__":
    build_fonts(Path("dist"))
