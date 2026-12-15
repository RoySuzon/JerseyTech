"""
Jersey Tech typeface: skeleton-based glyph definitions.

Every glyph is described by stroke *skeletons* (centre-lines) with a width.
  * The solid silhouette = union of the buffered skeletons (mitred joins, flat caps).
  * The "tech" style      = thin outer outline of the silhouette
                            (+ an inset second line for numerals)
                            + circuit traces running down the stroke centre-lines,
                            with ring "via" nodes at free ends and small components
                            (resistor pads, hatch coils, tick bars) placed on them.

Coordinates: 1000 UPM, baseline 0, cap height 720, x-height 510,
ascender 740, descender -210.
"""

import math
from shapely.geometry import Polygon, LineString, LinearRing, Point, box as sbox
from shapely.geometry import MultiLineString, GeometryCollection
from shapely.ops import unary_union, linemerge
from shapely import affinity

CAP_H = 720
X_H = 510
ASC = 740
DESC = -210

MITRE = dict(join_style="mitre", mitre_limit=5.0)


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def stroke(pts, w):
    """Buffer a skeleton polyline (closed if first == last) into a solid stroke."""
    if len(pts) > 2 and tuple(pts[0]) == tuple(pts[-1]):
        g = LinearRing(pts[:-1])
    else:
        g = LineString(pts)
    return g.buffer(w / 2.0, cap_style="flat", **MITRE)


def octo(x0, y0, x1, y1, c):
    """Closed chamfered-rectangle skeleton (octagon)."""
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
            (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c), (x0 + c, y0)]


def dbox(x0, y0, x1, y1, c):
    """Closed skeleton with square left corners and chamfered right corners (D, b-bowl)."""
    return [(x0, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0)]


def qbox(x0, y0, x1, y1, c):
    """Closed skeleton with square right corners, chamfered left corners (d/q bowl)."""
    return [(x1, y0), (x1, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c), (x0 + c, y0), (x1, y0)]


def at_y(p, q, y):
    """Point on the infinite line p-q at height y."""
    (x0, y0), (x1, y1) = p, q
    t = (y - y0) / (y1 - y0)
    return (x0 + (x1 - x0) * t, y)


def at_x(p, q, x):
    (x0, y0), (x1, y1) = p, q
    t = (x - x0) / (x1 - x0)
    return (x, y0 + (y1 - y0) * t)


def mirror_pts(pts, w):
    return [(w - x, y) for x, y in pts]


def iter_lines(g):
    if g is None or g.is_empty:
        return
    if isinstance(g, LineString):
        yield g
    elif isinstance(g, (MultiLineString, GeometryCollection)):
        for s in g.geoms:
            yield from iter_lines(s)


class Glyph:
    """Container for a glyph's skeleton description."""

    def __init__(self, w, strokes, traces=None, pads=(), nodes=(), polys=(),
                 cuts=(), clip_y=None, notrace=False, deco=(), auto_nodes=True,
                 outer_nodes=(), sb=None):
        self.w = w
        self.strokes = list(strokes)          # [(pts, width)]
        self.traces = traces                  # None -> use stroke skeletons
        self.pads = list(pads)                # [(trace_index, t(0-1), kind)]
        self.nodes = list(nodes)              # extra ring nodes
        self.polys = list(polys)              # extra solid polygons
        self.cuts = list(cuts)                # polygons subtracted from silhouette
        self.clip_y = clip_y                  # (ymin, ymax)
        self.notrace = notrace
        self.deco = list(deco)                # thin line-art added after styling
        self.auto_nodes = auto_nodes          # put nodes on free trace ends
        self.outer_nodes = list(outer_nodes)  # rings on the outer contour line
        self.sb = sb                          # side bearing override

    def silhouette(self, default_clip):
        parts = [stroke(p, w) for p, w in self.strokes] + self.polys
        g = unary_union(parts)
        for c in self.cuts:
            g = g.difference(c)
        y0, y1 = self.clip_y or default_clip
        g = g.intersection(sbox(0, y0, self.w, y1))
        return g.buffer(0)

    def trace_lines(self):
        if self.notrace:
            return []
        if self.traces is not None:
            return self.traces
        return [p for p, _ in self.strokes]


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

class Style:
    def __init__(self, ow, tw, nr, nh, margin, double=False, dg=0.0, dw=0.0, k=1.0,
                 outer=None):
        self.ow, self.tw, self.nr, self.nh, self.margin = ow, tw, nr, nh, margin
        self.double, self.dg, self.dw, self.k = double, dg, dw, k
        self.outer = outer      # (gap, width): thin contour line outside the glyph


UC_STYLE = Style(ow=21, tw=10, nr=15, nh=6.5, margin=17)
LC_STYLE = Style(ow=19, tw=9, nr=13.5, nh=5.5, margin=15, k=0.86)
NUM_STYLE = Style(ow=16, tw=7, nr=13, nh=6, margin=5, k=1.0, outer=(12, 5))


def _pad_shape(kind, k):
    """Component shape in local coordinates (x along the trace, y across it)."""
    if kind == "R":      # resistor / chip pad
        return sbox(-38 * k, -14 * k, 38 * k, 14 * k)
    if kind == "B":      # big side pad (numerals): trapezoid
        return Polygon([(-92 * k, -20 * k), (92 * k, -20 * k), (80 * k, 20 * k), (-80 * k, 20 * k)])
    if kind == "S":      # square chip pad
        return sbox(-31 * k, -21 * k, 31 * k, 21 * k)
    if kind == "R2":     # long resistor pad
        return sbox(-42 * k, -19 * k, 42 * k, 19 * k)
    if kind == "T4":     # four tick bars
        return unary_union([sbox((i - 1.5) * 15 * k - 3.6 * k, -20 * k, (i - 1.5) * 15 * k + 3.6 * k, 20 * k)
                            for i in range(4)])
    if kind == "H6":     # long hatch coil
        return unary_union([LineString([((i - 2.5) * 22 * k - 13 * k, -15 * k), ((i - 2.5) * 22 * k + 13 * k, 15 * k)])
                            .buffer(3.6 * k, cap_style="flat") for i in range(6)])
    if kind == "Q":      # hollow square chip
        o = sbox(-17 * k, -17 * k, 17 * k, 17 * k)
        return o.difference(o.buffer(-6 * k, **MITRE))
    if kind == "QR":     # hollow rectangular chip
        o = sbox(-36 * k, -20 * k, 36 * k, 20 * k)
        return o.difference(o.buffer(-7 * k, **MITRE))
    if kind == "r":      # small square pad
        return sbox(-17 * k, -13 * k, 17 * k, 13 * k)
    if kind == "H":      # hatch coil ////
        bars = []
        for i in range(5):
            cx = (i - 2) * 13 * k
            bar = LineString([(cx - 11 * k, -17 * k), (cx + 11 * k, 17 * k)]).buffer(3.4 * k, cap_style="flat")
            bars.append(bar)
        return unary_union(bars)
    if kind == "T":      # tick bars ≡ across the trace
        bars = [sbox((i - 1) * 14 * k - 3.5 * k, -18 * k, (i - 1) * 14 * k + 3.5 * k, 18 * k) for i in range(3)]
        return unary_union(bars)
    raise ValueError(kind)


def stylize(g: Glyph, sil, st: Style):
    """Turn a silhouette + skeleton into the Jersey Tech circuit style."""
    inner = sil.buffer(-st.ow, **MITRE)
    parts = [sil.difference(inner)]
    off = st.ow
    if st.double:
        a = sil.buffer(-(st.ow + st.dg), **MITRE)
        b = sil.buffer(-(st.ow + st.dg + st.dw), **MITRE)
        parts.append(a.difference(b))
        off = st.ow + st.dg + st.dw
    region = sil.buffer(-(off + st.margin), **MITRE)
    line_region = sil.buffer(-(off + st.margin + st.nr), **MITRE)

    if st.outer:
        gap, lw = st.outer
        ext = unary_union([Polygon(p.exterior) for p in
                           (sil.geoms if hasattr(sil, "geoms") else [sil])])
        parts.append(ext.buffer(gap + lw, **MITRE).difference(ext.buffer(gap, **MITRE)))
        for n in g.outer_nodes:
            parts.append(Point(n).buffer(st.nr, resolution=6).difference(Point(n).buffer(st.nh, resolution=4)))
    if region.is_empty:
        return unary_union(parts)

    originals = []
    pieces = []
    for pts in g.trace_lines():
        L = LinearRing(pts[:-1]) if (len(pts) > 3 and tuple(pts[0]) == tuple(pts[-1])) else LineString(pts)
        originals.append(L)
        clipped = L.intersection(line_region)
        merged = linemerge(list(iter_lines(clipped))) if not clipped.is_empty else clipped
        for s in iter_lines(merged):
            if s.length > 14:
                pieces.append(s)

    nodes = []
    for i, s in enumerate(pieces if g.auto_nodes else []):
        cs = list(s.coords)
        if cs[0] == cs[-1]:
            continue
        for e in (cs[0], cs[-1]):
            P = Point(e)
            if not any(o.distance(P) < 1.5 for j, o in enumerate(pieces) if j != i):
                nodes.append(e)
    nodes += list(g.nodes)

    comps = [s.buffer(st.tw / 2.0, cap_style="flat", **MITRE) for s in pieces]

    for ti, t, kind in g.pads:
        if ti is None:                       # free pad at (x, y, angle)
            x, y, ang = t
            shp = affinity.rotate(_pad_shape(kind, st.k), ang, origin=(0, 0))
            comps.append(affinity.translate(shp, x, y))
            continue
        if ti >= len(originals):
            continue
        L = originals[ti]
        d = L.project(Point(t)) if isinstance(t, tuple) else L.length * t
        p = L.interpolate(d)
        a = L.interpolate(max(0.0, d - 3))
        b = L.interpolate(min(L.length, d + 3))
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        if kind == "O":
            nodes.append((p.x, p.y))
            continue
        shp = affinity.rotate(_pad_shape(kind, st.k), ang, origin=(0, 0))
        comps.append(affinity.translate(shp, p.x, p.y))

    holes = []
    for n in nodes:
        kind = n[2] if len(n) > 2 else "ring"
        r = n[3] if len(n) > 3 else st.nr
        comps.append(Point(n[:2]).buffer(r, resolution=6))
        if kind == "ring":
            holes.append(Point(n[:2]).buffer(st.nh, resolution=4))

    circuit = unary_union(comps)
    if holes:
        circuit = circuit.difference(unary_union(holes))
    circuit = circuit.intersection(region)
    return unary_union(parts + [circuit] + g.deco).buffer(0)


# ---------------------------------------------------------------------------
# UPPERCASE
# ---------------------------------------------------------------------------

def build_uppercase():
    H = CAP_H
    S = 150
    h = S / 2          # 75
    yt, yb = H - h, h  # 645, 75
    c = 62
    G = {}

    # A ---------------------------------------------------------------
    w = 590
    pL0, pL1, pR1, pR0 = (78, -60), (238, yt), (352, yt), (512, -60)
    yb_ = 255
    bl, br = at_y(pL0, pL1, yb_), at_y(pR0, pR1, yb_)
    G["A"] = Glyph(w, [([pL0, pL1, pR1, pR0], S), ([bl, br], 118)],
                   traces=[[pL0, pL1, pR1, pR0], [bl, br]],
                   pads=[(0, 0.30, "R"), (0, 0.70, "R"), (1, 0.5, "O")])

    # B ---------------------------------------------------------------
    w = 545
    ym = 380
    top = [(h, yt), (w - 32 - h - c, yt), (w - 32 - h, yt - c), (w - 32 - h, ym + c * .7),
           (w - 32 - h - c * .7, ym), (h, ym)]
    bot = [(h, ym), (w - h - c, ym), (w - h, ym - c), (w - h, yb + c), (w - h - c, yb), (h, yb)]
    G["B"] = Glyph(w, [([(h, 0), (h, H)], S), (top, S), (bot, 130 if False else S)],
                   traces=[[(h, yb), (h, yt)], top, bot],
                   pads=[(1, 0.22, "r"), (1, 0.55, "R"), (2, 0.48, "R"), (2, 0.88, "r"),
                         (0, 0.25, "T"), (0, 0.7, "O")])

    # C ---------------------------------------------------------------
    w = 530
    pth = [(w - h, H - 232), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, yb + c), (h + c, yb), (w - h - c, yb), (w - h, yb + c), (w - h, 232)]
    G["C"] = Glyph(w, [(pth, S)], pads=[(0, 0.25, "r"), (0, 0.5, "R"), (0, 0.75, "r")])

    # D ---------------------------------------------------------------
    w = 545
    G["D"] = Glyph(w, [(dbox(h, yb, w - h, yt, 105), S)],
                   pads=[(0, 0.10, "r"), (0, 0.42, "R"), (0, 0.84, "R"), (0, 0.98, "r")])

    # E ---------------------------------------------------------------
    w = 480
    G["E"] = Glyph(w, [([(h, 0), (h, H)], S), ([(h, yt), (w, yt)], S),
                       ([(h, 372), (w - 45, 372)], 132), ([(h, yb), (w, yb)], S)],
                   traces=[[(w, yt), (h, yt), (h, yb), (w, yb)], [(h, 372), (w, 372)]],
                   pads=[(0, 0.42, "O"), (0, 0.56, "O"), (1, 0.55, "O")])

    # F ---------------------------------------------------------------
    w = 470
    G["F"] = Glyph(w, [([(h, 0), (h, H)], S), ([(h, yt), (w, yt)], S),
                       ([(h, 365), (w - 50, 365)], 132)],
                   traces=[[(w, yt), (h, yt), (h, -40)], [(h, 365), (w, 365)]],
                   pads=[(0, 0.55, "O")])

    # G ---------------------------------------------------------------
    w = 545
    pth = [(w - h, H - 245), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, yb + c), (h + c, yb), (w - h - c, yb), (w - h, yb + c), (w - h, 340), (w - 215, 340)]
    G["G"] = Glyph(w, [(pth, S)], pads=[(0, 0.42, "R"), (0, 0.72, "r")])

    # H ---------------------------------------------------------------
    w = 570
    G["H"] = Glyph(w, [([(h, 0), (h, H)], S), ([(w - h, 0), (w - h, H)], S), ([(h, 382), (w - h, 382)], 132)],
                   pads=[(2, 0.5, "R")])

    # I ---------------------------------------------------------------
    w = 380
    G["I"] = Glyph(w, [([(w / 2, 0), (w / 2, H)], S), ([(0, H - 62), (w, H - 62)], 124),
                       ([(0, 62), (w, 62)], 124)],
                   traces=[[(w / 2, 0), (w / 2, H)], [(0, H - 62), (w, H - 62)], [(0, 62), (w, 62)]],
                   pads=[(1, 0.5, "r"), (2, 0.5, "r"), (0, 0.5, "H")])

    # J ---------------------------------------------------------------
    w = 505
    pth = [(w - h, H), (w - h, yb + c), (w - h - c, yb), (h + c, yb), (h, yb + c), (h, 235)]
    G["J"] = Glyph(w, [(pth, S)], pads=[(0, 0.22, "R"), (0, 0.72, "r")])

    # K ---------------------------------------------------------------
    w = 575
    up0, up1 = (h, 250), (w - 92, H + 40)
    lj = at_x(up0, up1, 262)
    lo1 = (w - 78, -40)
    G["K"] = Glyph(w, [([(h, 0), (h, H)], S), ([up0, up1], S), ([lj, lo1], S)],
                   traces=[[(h, 0), (h, H)], [up0, up1], [lj, lo1]],
                   pads=[(2, 0.55, "H")])

    # L ---------------------------------------------------------------
    w = 460
    G["L"] = Glyph(w, [([(h, H), (h, yb), (w, yb)], S)], pads=[(0, 0.35, "R")])

    # M ---------------------------------------------------------------
    w = 690
    pth = [(h, -20), (h, yt), (w / 2, 215), (w - h, yt), (w - h, -20)]
    G["M"] = Glyph(w, [(pth, 142)], pads=[(0, 0.18, "R"), (0, 0.82, "R")])

    # N ---------------------------------------------------------------
    w = 590
    pth = [(h, -20), (h, yt), (w - h, yb), (w - h, H + 20)]
    G["N"] = Glyph(w, [(pth, S)], pads=[(0, 0.5, "O"), (0, 0.84, "T")])

    # O ---------------------------------------------------------------
    w = 550
    G["O"] = Glyph(w, [(octo(h, yb, w - h, yt, 85), S)],
                   pads=[(0, 0.125, "r"), (0, 0.36, "R"), (0, 0.635, "r"), (0, 0.86, "R")])

    # P ---------------------------------------------------------------
    w = 525
    yp = 318
    bowl = [(h, yt), (w - h - c, yt), (w - h, yt - c), (w - h, yp + c), (w - h - c, yp), (h, yp)]
    G["P"] = Glyph(w, [([(h, 0), (h, H)], S), (bowl, S)],
                   traces=[[(h, -40), (h, yt)], bowl],
                   pads=[(1, 0.15, "r"), (1, 0.5, "R"), (0, 0.72, "T")])

    # Q ---------------------------------------------------------------
    w = 560
    G["Q"] = Glyph(w, [(octo(h, yb, w - h - 10, yt, 85), S), ([(300, 250), (w - 20, -70)], 122)],
                   traces=[octo(h, yb, w - h - 10, yt, 85), [(300, 250), (w - 20, -70)]],
                   pads=[(0, 0.125, "r"), (0, 0.36, "R"), (0, 0.86, "R")],
                   clip_y=(-90, H))

    # R ---------------------------------------------------------------
    w = 545
    yp = 330
    bowl = [(h, yt), (w - h - c, yt), (w - h, yt - c), (w - h, yp + c), (w - h - c, yp), (h, yp)]
    leg = [(250, yp), (w - 70, -40)]
    G["R"] = Glyph(w, [([(h, 0), (h, H)], S), (bowl, S), (leg, S)],
                   traces=[[(h, -40), (h, yt)], bowl, leg],
                   pads=[(1, 0.15, "r"), (1, 0.5, "R"), (0, 0.6, "O"), (2, 0.6, "H")])

    # S ---------------------------------------------------------------
    w = 535
    ym = 372
    c2 = 52
    pth = [(w - h, H - 205), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, ym + c2), (h + c2, ym), (w - h - c2, ym), (w - h, ym - c2),
           (w - h, yb + c), (w - h - c, yb), (h + c, yb), (h, yb + c), (h, 205)]
    G["S"] = Glyph(w, [(pth, S)], pads=[(0, 0.16, "r"), (0, 0.5, "H"), (0, 0.84, "r")])

    # T ---------------------------------------------------------------
    w = 530
    G["T"] = Glyph(w, [([(0, yt), (w, yt)], S), ([(w / 2, 0), (w / 2, yt)], S)],
                   traces=[[(0, yt), (w, yt)], [(w / 2, -40), (w / 2, yt)]],
                   pads=[(0, 0.5, "r"), (1, 0.45, "H")])

    # U ---------------------------------------------------------------
    w = 560
    pth = [(h, H), (h, yb + c), (h + c, yb), (w - h - c, yb), (w - h, yb + c), (w - h, H)]
    G["U"] = Glyph(w, [(pth, S)], pads=[(0, 0.25, "R"), (0, 0.5, "T")])

    # V ---------------------------------------------------------------
    w = 575
    pth = [(80, H + 40), (w / 2, yb - 5), (w - 80, H + 40)]
    G["V"] = Glyph(w, [(pth, S)], pads=[(0, 0.72, "R")])

    # W ---------------------------------------------------------------
    w = 780
    pth = [(62, H + 30), (215, yb - 5), (w / 2, 545), (w - 215, yb - 5), (w - 62, H + 30)]
    G["W"] = Glyph(w, [(pth, 132)], pads=[(0, 0.86, "R")])

    # X ---------------------------------------------------------------
    w = 575
    d1 = [(48, -40), (w - 48, H + 40)]
    d2 = [(48, H + 40), (w - 48, -40)]
    G["X"] = Glyph(w, [(d1, 146), (d2, 146)])

    # Y ---------------------------------------------------------------
    w = 575
    vy = 330
    G["Y"] = Glyph(w, [([(55, H + 40), (w / 2, vy), (w - 55, H + 40)], S), ([(w / 2, vy + 30), (w / 2, 0)], S)],
                   traces=[[(55, H + 40), (w / 2, vy), (w - 55, H + 40)], [(w / 2, vy), (w / 2, -40)]],
                   pads=[(0, 0.5, "O")])

    # Z ---------------------------------------------------------------
    w = 520
    G["Z"] = Glyph(w, [([(0, yt), (w, yt)], S), ([(0, yb), (w, yb)], S), ([(w - 100, yt), (100, yb)], S + 10)],
                   traces=[[(0, yt), (w - 100, yt), (100, yb), (w, yb)]],
                   pads=[(0, 0.5, "H")])
    return G


# ---------------------------------------------------------------------------
# LOWERCASE
# ---------------------------------------------------------------------------

def build_lowercase():
    xh = X_H
    s = 124
    h = s / 2                     # 62
    yt, yb = xh - h, h            # 448, 62
    c = 50
    dy = DESC + h                 # -148
    G = {}
    D = (DESC, ASC)               # clip for descending glyphs

    # a
    w = 450
    p1 = [(h, 352), (h, yt - c), (h + c, yt), (w - h - c, yt), (w - h, yt - c), (w - h, -20)]
    p2 = [(w - h, 272), (h + 40, 272), (h, 232), (h, yb + 40), (h + 40, yb), (w - h, yb)]
    G["a"] = Glyph(w, [(p1, s), (p2, 112)], pads=[(0, 0.3, "r"), (1, 0.55, "O")])

    # b
    w = 455
    G["b"] = Glyph(w, [([(h, 0), (h, ASC)], s), (dbox(h, yb, w - h, yt, c), s)],
                   traces=[[(h, ASC), (h, yt)], dbox(h, yb, w - h, yt, c)],
                   pads=[(1, 0.5, "R"), (1, 0.08, "O"), (1, 0.9, "R")])

    # c
    w = 425
    pth = [(w - h, xh - 162), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, yb + c), (h + c, yb), (w - h - c, yb), (w - h, yb + c), (w - h, 162)]
    G["c"] = Glyph(w, [(pth, s)], pads=[(0, 0.25, "r"), (0, 0.5, "R"), (0, 0.75, "r")])

    # d
    w = 455
    G["d"] = Glyph(w, [([(w - h, 0), (w - h, ASC)], s), (qbox(h, yb, w - h, yt, c), s)],
                   traces=[[(w - h, ASC), (w - h, yt)], qbox(h, yb, w - h, yt, c)],
                   pads=[(1, 0.6, "R"), (1, 0.1, "R"), (1, 0.85, "O")])

    # e
    w = 450
    pth = [(h, 262), (w - h, 262), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, yb + c), (h + c, yb), (w - 30, yb)]
    G["e"] = Glyph(w, [(pth, s)], pads=[(0, 0.5, "O"), (0, 0.9, "r")])

    # f
    w = 340
    sx = 128
    pth = [(w, ASC - 58), (sx + c, ASC - 58), (sx, ASC - 58 - c), (sx, -30)]
    G["f"] = Glyph(w, [(pth, s), ([(8, 452), (w - 22, 452)], 108)],
                   traces=[pth, [(8, 452), (w - 22, 452)]],
                   pads=[(0, 0.68, "H")])

    # g
    w = 455
    tail = [(w - h, xh), (w - h, dy + c), (w - h - c, dy), (30, dy)]
    G["g"] = Glyph(w, [(qbox(h, yb + 20, w - h, yt, c), s), (tail, s)],
                   traces=[qbox(h, yb + 20, w - h, yt, c), tail],
                   pads=[(0, 0.55, "R"), (1, 0.45, "R"), (1, 0.8, "O")],
                   clip_y=D)

    # h
    w = 455
    arch = [(h, yt), (w - h - c, yt), (w - h, yt - c), (w - h, -30)]
    G["h"] = Glyph(w, [([(h, 0), (h, ASC)], s), (arch, s)],
                   pads=[(0, 0.35, "T"), (1, 0.5, "O")])

    # i
    w = 150
    G["i"] = Glyph(w, [([(w / 2, 0), (w / 2, xh)], s + 26), ([(w / 2, 600), (w / 2, 735)], s + 26)],
                   traces=[[(w / 2, -40), (w / 2, xh + 40)]],
                   nodes=[(w / 2, 667)], pads=[(0, 0.5, "R")])

    # j
    w = 300
    pth = [(w - 75, xh), (w - 75, dy + c), (w - 75 - c, dy), (0, dy)]
    G["j"] = Glyph(w, [(pth, 150), ([(w - 75, 600), (w - 75, 735)], 150)],
                   traces=[pth], nodes=[(w - 75, 667)], pads=[(0, 0.32, "R")], clip_y=D)

    # k
    w = 460
    up0, up1 = (h, 150), (w - 70, xh + 40)
    lj = at_x(up0, up1, 215)
    G["k"] = Glyph(w, [([(h, 0), (h, ASC)], s), ([up0, up1], s), ([lj, (w - 62, -40)], s)],
                   traces=[[(h, -40), (h, ASC + 40)], [up0, up1], [lj, (w - 62, -40)]],
                   cuts=[sbox(h + 70, xh, w + 50, 1000)], pads=[(2, 0.5, "H")])

    # l
    w = 150
    G["l"] = Glyph(w, [([(w / 2, 0), (w / 2, ASC)], s + 26)], pads=[(0, 0.5, "H")])

    # m
    w = 690
    sm = 116
    hm = sm / 2
    mid = w / 2
    a1 = [(hm, yt + 4), (mid - c, yt + 4), (mid, yt + 4 - c), (mid, -30)]
    a2 = [(mid, yt + 4), (w - hm - c, yt + 4), (w - hm, yt + 4 - c), (w - hm, -30)]
    G["m"] = Glyph(w, [([(hm, 0), (hm, xh)], sm), (a1, sm), (a2, sm)],
                   traces=[[(hm, -40), (hm, xh + 40)], a1, a2],
                   pads=[(0, 0.35, "R"), (2, 0.72, "R")])

    # n
    w = 455
    arch = [(h, yt), (w - h - c, yt), (w - h, yt - c), (w - h, -30)]
    G["n"] = Glyph(w, [([(h, 0), (h, xh)], s), (arch, s)],
                   traces=[[(h, -40), (h, xh + 40)], arch],
                   pads=[(1, 0.62, "T")])

    # o
    w = 455
    G["o"] = Glyph(w, [(octo(h, yb, w - h, yt, 70), s)],
                   pads=[(0, 0.125, "r"), (0, 0.375, "R"), (0, 0.625, "r"), (0, 0.875, "R")])

    # p
    w = 455
    G["p"] = Glyph(w, [([(h, DESC), (h, xh)], s), (dbox(h, yb, w - h, yt, c), s)],
                   traces=[[(h, DESC - 40), (h, yb)], dbox(h, yb, w - h, yt, c)],
                   pads=[(1, 0.5, "R"), (1, 0.9, "O")], clip_y=D)

    # q
    w = 455
    G["q"] = Glyph(w, [([(w - h, DESC), (w - h, xh)], s), (qbox(h, yb, w - h, yt, c), s)],
                   traces=[[(w - h, DESC - 40), (w - h, yb)], qbox(h, yb, w - h, yt, c)],
                   pads=[(1, 0.6, "R"), (1, 0.1, "O")], clip_y=D)

    # r
    w = 345
    arm = [(h, 290), (h + 120, yt), (w, yt)]
    G["r"] = Glyph(w, [([(h, 0), (h, xh)], s), (arm, s - 8)],
                   traces=[[(h, -40), (h, xh + 40)], arm],
                   pads=[(0, 0.45, "H")])

    # s
    w = 425
    ym = 258
    c2 = 40
    pth = [(w - h, xh - 140), (w - h, yt - c), (w - h - c, yt), (h + c, yt), (h, yt - c),
           (h, ym + c2), (h + c2, ym), (w - h - c2, ym), (w - h, ym - c2),
           (w - h, yb + c), (w - h - c, yb), (h + c, yb), (h, yb + c), (h, 140)]
    G["s"] = Glyph(w, [(pth, 116)], pads=[(0, 0.5, "H"), (0, 0.86, "r")])

    # t
    w = 345
    sx = 128
    pth = [(sx, 660), (sx, yb + c), (sx + c, yb), (w, yb)]
    G["t"] = Glyph(w, [(pth, s), ([(8, 455), (w - 10, 455)], 110)],
                   pads=[(0, 0.42, "H")])

    # u
    w = 455
    pth = [(h, xh), (h, yb + c), (h + c, yb), (w - h, yb)]
    G["u"] = Glyph(w, [(pth, s), ([(w - h, 0), (w - h, xh)], s)],
                   traces=[pth, [(w - h, -40), (w - h, xh + 40)]],
                   pads=[(1, 0.55, "T")])

    # v
    w = 480
    G["v"] = Glyph(w, [([(62, xh + 40), (w / 2, yb - 4), (w - 62, xh + 40)], s)],
                   pads=[(0, 0.3, "O"), (0, 0.7, "O")], clip_y=(0, xh))

    # w
    w = 690
    G["w"] = Glyph(w, [([(52, xh + 30), (178, yb - 4), (w / 2, 390), (w - 178, yb - 4), (w - 52, xh + 30)], 114)],
                   pads=[(0, 0.12, "O"), (0, 0.88, "O")], clip_y=(0, xh))

    # x
    w = 470
    G["x"] = Glyph(w, [([(42, -40), (w - 42, xh + 40)], s), ([(42, xh + 40), (w - 42, -40)], s)],
                   pads=[(0, 0.75, "O")], clip_y=(0, xh))

    # y
    w = 480
    r0, r1 = (w - 58, xh + 40), (130, DESC - 40)
    vj = at_y(r0, r1, 40)
    G["y"] = Glyph(w, [([r0, r1], s), ([(58, xh + 40), vj], s)],
                   traces=[[r0, r1], [(58, xh + 40), vj]],
                   pads=[(0, 0.68, "R")], clip_y=(DESC, xh))

    # z
    w = 430
    G["z"] = Glyph(w, [([(0, yt), (w, yt)], s), ([(0, yb), (w, yb)], s), ([(w - 85, yt), (85, yb)], s + 10)],
                   traces=[[(0, yt), (w - 85, yt), (85, yb), (w, yb)]],
                   pads=[(0, 0.5, "R")])
    return G


# ---------------------------------------------------------------------------
# NUMERALS
# ---------------------------------------------------------------------------

def build_numerals():
    """Jersey numerals traced from the 'Jersey Number Design' reference sheet.

    Each digit is an exact outline polygon (measured in font units from the
    reference, digit height 715) with explicit circuit traces and components.
    """
    G = {}
    SBN = 36                         # tight pair spacing, as on a jersey
    DOT, RING = "dot", "ring"

    def num(w, outer, holes=(), traces=(), pads=(), nodes=(), outer_nodes=(), deco=()):
        poly = Polygon(outer, [h for h in holes])
        return Glyph(w, [], polys=[poly], traces=list(traces), pads=list(pads),
                     nodes=list(nodes), outer_nodes=list(outer_nodes), deco=list(deco),
                     auto_nodes=False, sb=SBN)

    def oct_pts(x0, y0, x1, y1, cx, cy=None):
        cy = cx if cy is None else cy
        return [(x0 + cx, y0), (x1 - cx, y0), (x1, y0 + cy), (x1, y1 - cy),
                (x1 - cx, y1), (x0 + cx, y1), (x0, y1 - cy), (x0, y0 + cy)]

    # 0 ---------------------------------------------------------------
    w = 445
    hole = oct_pts(135, 138, 308, 574, 38)
    band = LineString([(318, 560), (128, 160)]).buffer(29, cap_style="flat")
    slash = band.difference(band.buffer(-6, **MITRE)).intersection(Polygon(hole))
    G["0"] = num(
        w, oct_pts(0, 0, w, 715, 95, 105), [hole],
        traces=[oct_pts(67, 69, 377, 645, 58) + [(67 + 58, 69)]],
        pads=[(0, (222, 645), "S"), (0, (222, 69), "S"),
              (0, (67, 350), "B"), (0, (377, 350), "B")],
        outer_nodes=[(-19, 455), (-19, 353), (464, 353), (464, 262), (255, 734), (245, -19)],
        deco=[slash])

    # 1 ---------------------------------------------------------------
    w = 276
    G["1"] = num(
        w, [(0, 0), (276, 0), (276, 128), (206, 128), (206, 715), (92, 715), (0, 623),
            (0, 544), (70, 544), (70, 128), (0, 128)],
        traces=[[(77, 631), (135, 631), (135, 66)], [(52, 66), (220, 66)],
                [(164, 525), (164, 390), (114, 352), (114, 240)]],
        pads=[(1, (135, 66), "S"), (None, (142, 330, 37), "H")],
        outer_nodes=[(228, 223)])

    # 2 ---------------------------------------------------------------
    w = 421
    G["2"] = num(
        w, [(0, 0), (421, 0), (421, 186), (300, 186), (300, 138), (131, 138), (421, 425),
            (421, 609), (322, 715), (101, 715), (0, 609), (0, 491), (142, 491), (142, 557),
            (170, 583), (265, 583), (292, 557), (292, 447), (0, 168)],
        traces=[[(68, 539), (68, 587), (110, 646), (330, 646), (350, 620), (350, 447),
                 (66, 168), (66, 70), (138, 70)], [(290, 70), (359, 70), (359, 131)]],
        pads=[(0, (215, 646), "S"), (0, (350, 524), "T4"), (0, (208, 306), "R2"),
              (None, (214, 70, 0), "H6")],
        nodes=[(68, 539, DOT), (359, 131, DOT)])

    # 3 ---------------------------------------------------------------
    w = 417
    G["3"] = num(
        w, [(97, 0), (318, 0), (417, 94), (417, 300), (351, 362), (417, 425), (417, 605),
            (318, 715), (97, 715), (0, 605), (0, 498), (141, 498), (141, 557), (167, 583),
            (251, 583), (277, 557), (277, 451), (251, 425), (148, 425), (148, 307),
            (251, 307), (277, 285), (277, 153), (251, 124), (167, 124), (138, 153),
            (138, 212), (0, 212), (0, 101)],
        traces=[[(68, 557), (68, 590), (130, 646), (288, 646), (347, 590), (347, 420),
                 (300, 362), (347, 305), (347, 116), (288, 65), (130, 65), (68, 153)],
                [(300, 362), (207, 362)]],
        pads=[(0, (210, 646), "S"), (0, (347, 520), "T4"), (0, (347, 230), "R2"),
              (0, (210, 65), "S")],
        nodes=[(68, 557, DOT), (68, 153, DOT), (207, 362, DOT)])

    # 4 ---------------------------------------------------------------
    w = 419
    G["4"] = num(
        w, [(195, 0), (412, 0), (412, 124), (368, 124), (368, 179), (419, 179), (419, 307),
            (372, 307), (372, 715), (228, 715), (0, 322), (0, 179), (243, 179), (243, 124),
            (195, 124)],
        [[(118, 296), (250, 296), (250, 532)]],
        traces=[[(66, 241), (66, 330), (247, 646), (306, 646), (306, 68)],
                [(66, 241), (390, 241)], [(240, 68), (370, 68)]],
        pads=[(0, (150, 470), "R2"), (0, (306, 400), "H"), (2, (306, 68), "S")],
        nodes=[(180, 241, DOT, 10), (209, 241, DOT, 10), (239, 241, DOT, 10), (368, 241, DOT)],
        outer_nodes=[(391, 381)])

    # 5 ---------------------------------------------------------------
    w = 415
    G["5"] = num(
        w, [(0, 315), (0, 715), (393, 715), (393, 583), (143, 583), (143, 462), (305, 462),
            (415, 359), (415, 94), (313, 0), (96, 0), (0, 101), (0, 212), (125, 212),
            (125, 153), (151, 124), (250, 124), (276, 153), (276, 315), (250, 340),
            (143, 340), (125, 318)],
        traces=[[(331, 646), (70, 646), (70, 381), (121, 381), (143, 400), (283, 400),
                 (346, 337), (346, 116), (287, 68), (125, 68), (59, 157)]],
        pads=[(0, (250, 646), "H6"), (0, (346, 234), "R2"), (0, (206, 68), "S")],
        nodes=[(70, 476, RING), (59, 157, DOT)])

    # 6 ---------------------------------------------------------------
    w = 417
    G["6"] = num(
        w, [(97, 0), (318, 0), (417, 94), (417, 337), (296, 436), (141, 436), (141, 557),
            (167, 583), (251, 583), (277, 550), (277, 517), (417, 517), (417, 605),
            (318, 715), (97, 715), (0, 605), (0, 94)],
        [oct_pts(145, 135, 277, 293, 28)],
        traces=[[(347, 567), (288, 646), (130, 646), (68, 583), (68, 116), (130, 65),
                 (288, 65), (347, 116), (347, 307), (288, 374), (130, 374), (68, 307)]],
        pads=[(0, (215, 646), "S"), (0, (68, 410), "T4"), (0, (347, 215), "R2"),
              (0, (215, 65), "S")],
        nodes=[(347, 567, DOT)])

    # 7 ---------------------------------------------------------------
    w = 415
    G["7"] = num(
        w, [(0, 513), (0, 715), (415, 715), (415, 572), (195, 0), (48, 0), (261, 572),
            (132, 572), (132, 513)],
        traces=[[(62, 565), (62, 646), (349, 646), (140, 61)], [(262, 330), (215, 210)]],
        pads=[(0, (215, 646), "H6"), (1, (245, 290), "H")],
        nodes=[(62, 565, DOT), (140, 61, DOT)],
        outer_nodes=[(296, 182)])

    # 8 ---------------------------------------------------------------
    w = 415
    loop = [(133, 646), (280, 646), (346, 587), (346, 418), (280, 362), (346, 300),
            (346, 116), (280, 65), (133, 65), (66, 116), (66, 300), (133, 362),
            (66, 418), (66, 587), (133, 646)]
    G["8"] = num(
        w, [(99, 0), (309, 0), (415, 94), (415, 300), (349, 362), (415, 418), (415, 605),
            (309, 715), (99, 715), (0, 605), (0, 418), (66 - 33, 362), (0, 300), (0, 94)],
        [oct_pts(140, 429, 276, 575, 32), oct_pts(140, 135, 276, 289, 32)],
        traces=[loop, [(133, 362), (280, 362)]],
        pads=[(0, (210, 646), "T4"), (0, (210, 65), "T4"), (0, (346, 511), "Q"),
              (0, (346, 208), "T"), (1, (207, 362), "QR")],
        nodes=[(66, 487, RING), (66, 234, RING)])

    # 9 ---------------------------------------------------------------
    w = 417
    G["9"] = num(
        w, [(97, 0), (311, 0), (417, 94), (417, 605), (311, 715), (97, 715), (0, 605),
            (0, 395), (97, 278), (266, 278), (277, 290), (277, 153), (251, 124),
            (167, 124), (141, 153), (141, 197), (0, 197), (0, 101)],
        [oct_pts(145, 413, 277, 575, 30)],
        traces=[[(68, 142), (130, 65), (288, 65), (351, 116), (351, 587), (288, 646),
                 (130, 646), (68, 587), (68, 425), (148, 341), (281, 341), (351, 407)]],
        pads=[(0, (215, 646), "S"), (0, (68, 500), "R2"), (0, (215, 65), "S")],
        nodes=[(68, 142, DOT), (351, 263, RING)])
    return G


# ---------------------------------------------------------------------------
# SYMBOLS (solid, bold white in the specimen)
# ---------------------------------------------------------------------------

def build_symbols():
    """Return dict glyph_name -> (width, solid_geometry_or_None)."""
    W = 92                 # stroke weight
    hw = W / 2
    M = 330                # math axis
    G = {}

    def solid(w, strokes, polys=(), clip=None):
        g = unary_union([stroke(p, sw) for p, sw in strokes] + list(polys))
        if clip:
            g = g.intersection(sbox(*clip))
        return (w, g.buffer(0))

    def sq(x, y, s=112):
        return sbox(x - s / 2, y, x + s / 2, y + s)

    G["space"] = (270, None)
    G["exclam"] = solid(130, [([(65, 250), (65, 720)], 118)], [sq(65, 0, 118)])
    G["period"] = solid(130, [], [sq(65, 0, 118)])
    G["comma"] = solid(150, [([(95, 118), (95, 40), (40, -110)], 104)], [sq(80, 0, 104)])
    G["colon"] = solid(130, [], [sq(65, 0, 118), sq(65, 340, 118)])
    G["semicolon"] = solid(150, [([(95, 118), (95, 40), (40, -110)], 104)], [sq(80, 0, 104), sq(80, 340, 112)])
    G["quotesingle"] = solid(110, [([(55, 720), (55, 470)], 104)])
    G["quotedbl"] = solid(280, [([(55, 720), (55, 470)], 104), ([(225, 720), (225, 470)], 104)])
    G["grave"] = solid(200, [([(30, 760), (170, 600)], 84)])
    G["hyphen"] = solid(340, [([(0, M), (340, M)], W)])
    G["underscore"] = solid(520, [([(0, -60), (520, -60)], W)])
    G["plus"] = solid(480, [([(240, M - 220), (240, M + 220)], W), ([(20, M), (460, M)], W)])
    G["equal"] = solid(480, [([(20, M - 100), (460, M - 100)], W), ([(20, M + 100), (460, M + 100)], W)])
    G["parenleft"] = solid(290, [([(270, 800), (hw + 20, 590), (hw + 20, 70), (270, -140)], W)],
                           clip=(0, -150, 290, 820))
    G["parenright"] = solid(290, [(mirror_pts([(270, 800), (hw + 20, 590), (hw + 20, 70), (270, -140)], 290), W)],
                            clip=(0, -150, 290, 820))
    G["bracketleft"] = solid(270, [([(270, 800 - hw), (hw, 800 - hw), (hw, -140 + hw), (270, -140 + hw)], W)])
    G["bracketright"] = solid(270, [(mirror_pts([(270, 800 - hw), (hw, 800 - hw), (hw, -140 + hw), (270, -140 + hw)], 270), W)])
    brace = [(320, 800 - 42), (210, 800 - 42), (150, 698), (150, 400), (60, M), (150, 260), (150, -38),
             (210, -140 + 42), (320, -140 + 42)]
    G["braceleft"] = solid(320, [(brace, 84)], clip=(0, -150, 320, 820))
    G["braceright"] = solid(320, [(mirror_pts(brace, 320), 84)], clip=(0, -150, 320, 820))
    G["less"] = solid(440, [([(430, M + 250), (40, M), (430, M - 250)], W)], clip=(0, -100, 440, 800))
    G["greater"] = solid(440, [([(10, M + 250), (400, M), (10, M - 250)], W)], clip=(0, -100, 440, 800))
    G["slash"] = solid(380, [([(30, -100), (350, 800)], W)], clip=(0, -100, 380, 800))
    G["backslash"] = solid(380, [([(30, 800), (350, -100)], W)], clip=(0, -100, 380, 800))
    G["bar"] = solid(120, [([(60, -170), (60, 830)], 100)])
    q = [(55, 520), (55, 640), (130, 720 - hw), (380, 720 - hw), (455 - hw, 640), (455 - hw, 470),
         (390, 410), (300, 410), (255, 360), (255, 230)]
    G["question"] = solid(460, [(q, W)], [sq(255, 0, 112)], clip=(0, 0, 460, 720))
    ast = []
    for a in (90, 30, 150):
        r = math.radians(a)
        dx, dy = 175 * math.cos(r), 175 * math.sin(r)
        ast.append(([(220 - dx, 500 - dy), (220 + dx, 500 + dy)], 84))
    G["asterisk"] = solid(440, ast)
    G["numbersign"] = solid(600, [([(195, 20), (245, 700)], 86), ([(375, 20), (425, 700)], 86),
                                  ([(30, 235), (570, 235)], 86), ([(30, 470), (570, 470)], 86)],
                            clip=(0, 0, 600, 720))
    G["percent"] = solid(640, [(octo(84, 418, 240, 680, 40), 76), (octo(400, 40, 556, 302, 40), 76),
                               ([(60, -20), (580, 740)], 86)], clip=(0, 0, 640, 720))
    G["asciicircum"] = solid(460, [([(20, 400), (230, 720 - 40), (440, 400)], W)], clip=(0, 360, 460, 720))
    G["asciitilde"] = solid(500, [([(20, 270), (130, 380), (250, 300), (370, 380), (480, 300)], 82)])
    sp = [(440 - hw, 560), (440 - hw, 640 - 30), (380, 640), (120, 640), (60 + 0, 580), (60, 420),
          (110, 370), (390, 370), (440 - hw + 6, 320), (440 - hw + 6, 140), (380, 80), (110, 80),
          (60, 140), (60, 210)]
    G["dollar"] = solid(500, [(sp, 88), ([(250, -40), (250, 760)], 76)])
    at_o = [(560, 120), (150, 120), (60, 210), (60, 560), (150, 650), (520, 650), (610, 560),
            (610, 260), (560, 210), (470, 210), (430, 250), (430, 480)]
    at_i = octo(225, 250, 430, 480, 40)
    G["at"] = solid(680, [(at_o, 80), (at_i, 80)])
    amp = [(560, 0), (190, 410), (150, 470), (150, 580), (220, 680), (330, 680), (400, 590),
           (400, 510), (130, 300), (90, 240), (90, 140), (170, 50), (360, 50), (520, 250)]
    G["ampersand"] = solid(600, [(amp, 90)], clip=(0, 0, 600, 730))

    # arrow (→) and ligature for "->"
    arrow = [([(20, M), (560, M)], W), ([(330, M + 220), (560, M), (330, M - 220)], W)]
    G["arrowright"] = solid(620, arrow, clip=(0, 0, 620, 720))
    G["arrow_right.liga"] = G["arrowright"]
    return G
