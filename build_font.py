"""
Builds JerseyTech-Regular.ttf and JerseyTech-Regular.otf from glyph_data.py.
"""

from pathlib import Path
from shapely.geometry import Polygon, MultiPolygon
from shapely.geometry.polygon import orient
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

from glyph_data import (
    build_uppercase,
    build_lowercase,
    build_numerals,
    build_symbols,
    stylize_tech,
    stylize_outline_only,
    chamfer_ring,
)


UPM = 1000
ASCENDER = 820
DESCENDER = -200
CAP_HEIGHT = 720
X_HEIGHT = 510
LSB = 45
RSB = 45


CHAR_TO_GLYPH_NAME = {
    "!": "exclam",
    "@": "at",
    "#": "numbersign",
    "$": "dollar",
    "%": "percent",
    "^": "asciicircum",
    "&": "ampersand",
    "*": "asterisk",
    "(": "parenleft",
    ")": "parenright",
    "_": "underscore",
    "+": "plus",
    "-": "hyphen",
    "=": "equal",
    "[": "bracketleft",
    "]": "bracketright",
    "{": "braceleft",
    "}": "braceright",
    ";": "semicolon",
    ":": "colon",
    "'": "quotesingle",
    '"': "quotedbl",
    ",": "comma",
    ".": "period",
    "<": "less",
    ">": "greater",
    "/": "slash",
    "?": "question",
    "|": "bar",
    "\\": "backslash",
    "~": "asciitilde",
    "`": "grave",
    " ": "space",
}


def iter_polygons(geom):
    """Yield valid non-empty Polygon objects from any Shapely geometry."""
    if geom is None or geom.is_empty:
        return
    if isinstance(geom, Polygon):
        if geom.area > 1.0:
            yield geom
    elif isinstance(geom, MultiPolygon):
        for g in geom.geoms:
            if g.area > 1.0:
                yield g
    elif hasattr(geom, "geoms"):
        for g in geom.geoms:
            yield from iter_polygons(g)


def draw_ring_to_pen(pen, coords, shift_x=0.0):
    """Draw a closed linear ring (without duplicate endpoint) into a fontTools Pen."""
    pts = [(round(x + shift_x), round(y)) for x, y in coords[:-1]]
    # Remove consecutive duplicate points after rounding
    cleaned = []
    for p in pts:
        if not cleaned or cleaned[-1] != p:
            cleaned.append(p)
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1]:
        cleaned.pop()
    if len(cleaned) < 3:
        return
    pen.moveTo(cleaned[0])
    for p in cleaned[1:]:
        pen.lineTo(p)
    pen.closePath()


def geom_to_tt_glyph(geom, shift_x=0.0):
    """Convert Shapely geometry to TrueType TTGlyph (clockwise outer, CCW holes)."""
    pen = TTGlyphPen(None)
    for poly in iter_polygons(geom):
        p_tt = orient(poly, sign=-1.0)
        draw_ring_to_pen(pen, list(p_tt.exterior.coords), shift_x)
        for interior in p_tt.interiors:
            if Polygon(interior).area > 1.0:
                draw_ring_to_pen(pen, list(interior.coords), shift_x)
    return pen.glyph()


def geom_to_cff_charstring(geom, advance_width, shift_x=0.0):
    """Convert Shapely geometry to CFF T2CharString (CCW outer, CW holes)."""
    pen = T2CharStringPen(advance_width, None)
    for poly in iter_polygons(geom):
        p_cff = orient(poly, sign=1.0)
        draw_ring_to_pen(pen, list(p_cff.exterior.coords), shift_x)
        for interior in p_cff.interiors:
            if Polygon(interior).area > 1.0:
                draw_ring_to_pen(pen, list(interior.coords), shift_x)
    return pen.getCharString()


def collect_all_glyphs():
    """Build final stylized geometry and metrics for every glyph."""
    all_glyphs = {}  # glyph_name -> (advance_width, geom, unicode_int_or_None)

    # .notdef
    notdef_geom = chamfer_ring(40, 0, 440, CAP_HEIGHT, 60, 30, 14)
    all_glyphs[".notdef"] = (520, notdef_geom, None)

    # Uppercase A-Z
    for ch, (w, solid, lines, nodes) in build_uppercase().items():
        geom = stylize_tech(solid, lines, nodes, frame_w=19.0, moat_w=17.0, trace_r=8.5, node_r=16.5)
        all_glyphs[ch] = (w + LSB + RSB, geom, ord(ch))

    # Lowercase a-z
    for ch, (w, solid, lines, nodes) in build_lowercase().items():
        geom = stylize_tech(solid, lines, nodes, frame_w=17.0, moat_w=15.0, trace_r=7.5, node_r=14.0)
        all_glyphs[ch] = (w + LSB + RSB, geom, ord(ch))

    # Numerals 0-9
    num_names = {
        "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
        "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
    }
    for ch, (w, solid, lines, nodes) in build_numerals().items():
        geom = stylize_tech(solid, lines, nodes, frame_w=19.0, moat_w=17.0, trace_r=8.5, node_r=16.5)
        all_glyphs[num_names[ch]] = (w + LSB + RSB, geom, ord(ch))

    # Symbols & Ligatures
    rev_sym_unicode = {v: ord(k) for k, v in CHAR_TO_GLYPH_NAME.items()}
    for gname, (w, solid, mode) in build_symbols().items():
        if solid is None:
            geom = None
        elif mode == "outline":
            geom = stylize_outline_only(solid, frame_w=18.0)
        else:
            geom = solid
        adv = w if gname == "space" else (w + LSB + RSB)
        all_glyphs[gname] = (adv, geom, rev_sym_unicode.get(gname))

    return all_glyphs


FEATURE_CODE = """
languagesystem DFLT dflt;
languagesystem latn dflt;

feature liga {
    sub less slash greater by tag_close.liga;
    sub hyphen greater by arrow_right.liga;
    sub equal greater by fat_arrow.liga;
    sub exclam equal by not_equal.liga;
    sub equal equal by equal_equal.liga;
} liga;
"""


def build_fonts(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    glyphs = collect_all_glyphs()
    glyph_order = [".notdef", "space"] + [g for g in glyphs if g not in (".notdef", "space")]

    cmap = {code: gname for gname, (_, _, code) in glyphs.items() if code is not None}
    metrics = {}
    for gname, (adv, geom, _) in glyphs.items():
        if geom is None or geom.is_empty:
            metrics[gname] = (adv, 0)
        else:
            minx = round(geom.bounds[0]) + LSB
            metrics[gname] = (adv, minx)

    name_strings = {
        "familyName": "Jersey Tech",
        "styleName": "Regular",
        "uniqueFontIdentifier": "JerseyTech-Regular-1.000",
        "fullName": "Jersey Tech Regular",
        "psName": "JerseyTech-Regular",
        "version": "Version 1.000",
        "description": "Athletic jersey block typeface with tech circuit-board inline traces and coding ligatures.",
    }

    # 1. Build TrueType (.ttf)
    fb_ttf = FontBuilder(UPM, isTTF=True)
    fb_ttf.setupGlyphOrder(glyph_order)
    fb_ttf.setupCharacterMap(cmap)
    tt_glyphs = {
        gname: geom_to_tt_glyph(glyphs[gname][1], shift_x=(0.0 if gname == "space" else LSB))
        for gname in glyph_order
    }
    fb_ttf.setupGlyf(tt_glyphs)
    fb_ttf.setupHorizontalMetrics(metrics)
    fb_ttf.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER)
    fb_ttf.setupNameTable(name_strings)
    fb_ttf.setupOS2(
        sTypoAscender=ASCENDER,
        sTypoDescender=DESCENDER,
        sCapHeight=CAP_HEIGHT,
        sxHeight=X_HEIGHT,
        usWeightClass=700,
    )
    fb_ttf.setupPost()
    fb_ttf.setupMaxp()
    addOpenTypeFeaturesFromString(fb_ttf.font, FEATURE_CODE)
    ttf_path = out_dir / "JerseyTech-Regular.ttf"
    fb_ttf.save(str(ttf_path))

    # 2. Build OpenType CFF (.otf)
    fb_otf = FontBuilder(UPM, isTTF=False)
    fb_otf.setupGlyphOrder(glyph_order)
    fb_otf.setupCharacterMap(cmap)
    cff_charstrings = {
        gname: geom_to_cff_charstring(
            glyphs[gname][1],
            glyphs[gname][0],
            shift_x=(0.0 if gname == "space" else LSB),
        )
        for gname in glyph_order
    }
    fb_otf.setupCFF(
        psName="JerseyTech-Regular",
        fontInfo={"FullName": "Jersey Tech Regular", "Weight": "Bold"},
        charStringsDict=cff_charstrings,
        privateDict={"defaultWidthX": 500, "nominalWidthX": 0},
    )
    fb_otf.setupHorizontalMetrics(metrics)
    fb_otf.setupHorizontalHeader(ascent=ASCENDER, descent=DESCENDER)
    fb_otf.setupNameTable(name_strings)
    fb_otf.setupOS2(
        sTypoAscender=ASCENDER,
        sTypoDescender=DESCENDER,
        sCapHeight=CAP_HEIGHT,
        sxHeight=X_HEIGHT,
        usWeightClass=700,
    )
    fb_otf.setupPost()
    addOpenTypeFeaturesFromString(fb_otf.font, FEATURE_CODE)
    otf_path = out_dir / "JerseyTech-Regular.otf"
    fb_otf.save(str(otf_path))

    print(f"Built {ttf_path} ({ttf_path.stat().st_size} bytes)")
    print(f"Built {otf_path} ({otf_path.stat().st_size} bytes)")
    print(f"Total glyphs: {len(glyph_order)}")


if __name__ == "__main__":
    build_fonts(Path("dist"))
