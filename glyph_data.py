"""
Parametric vector geometry definitions for the Jersey Tech typeface.
All coordinates are in a 1000-UPM em-square (baseline = 0, cap height = 720,
x-height = 510, descender = -170).
"""

from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union


CAP_H = 720
X_H = 510
DESC_Y = -170
ASC_H = 740

UC_STEM = 132
LC_STEM = 114


def chamfer_rect(x0, y0, x1, y1, c=36, tl=True, tr=True, br=True, bl=True):
    """Return an axis-aligned rectangle with optional 45-degree chamfered corners."""
    c = max(0.0, min(c, (x1 - x0) / 2.0 - 0.5, (y1 - y0) / 2.0 - 0.5))
    pts = []
    if bl:
        pts.extend([(x0 + c, y0), (x0, y0 + c)])
    else:
        pts.append((x0, y0))
    if tl:
        pts.extend([(x0, y1 - c), (x0 + c, y1)])
    else:
        pts.append((x0, y1))
    if tr:
        pts.extend([(x1 - c, y1), (x1, y1 - c)])
    else:
        pts.append((x1, y1))
    if br:
        pts.extend([(x1, y0 + c), (x1 - c, y0)])
    else:
        pts.append((x1, y0))
    return Polygon(pts)


def chamfer_ring(x0, y0, x1, y1, stem, c_out=48, c_in=26,
                 tl=True, tr=True, br=True, bl=True):
    """Return a chamfered rectangular ring (O-like frame)."""
    outer = chamfer_rect(x0, y0, x1, y1, c_out, tl, tr, br, bl)
    inner = chamfer_rect(x0 + stem, y0 + stem, x1 - stem, y1 - stem,
                         c_in, tl, tr, br, bl)
    return outer.difference(inner)


def diag_bar(x0, y0, x1, y1, w, clip_box=None):
    """Create a thick diagonal bar from (x0, y0) to (x1, y1) with flat/mitre ends."""
    line = LineString([(x0, y0), (x1, y1)])
    poly = line.buffer(w / 2.0, cap_style="flat", join_style="mitre")
    if clip_box is not None:
        bx0, by0, bx1, by1 = clip_box
        poly = poly.intersection(Polygon([(bx0, by0), (bx0, by1), (bx1, by1), (bx1, by0)]))
    return poly


def make_circuit_traces(lines, nodes, cavity, trace_r=7.0, node_r=14.0):
    """Build circuit board traces & circular/octagonal node pads clipped to cavity."""
    parts = []
    for coords in lines:
        if len(coords) >= 2:
            parts.append(LineString(coords).buffer(trace_r, cap_style="round", join_style="mitre", mitre_limit=3.0))
    for nx, ny in nodes:
        parts.append(Point(nx, ny).buffer(node_r, resolution=4))
    if not parts:
        return None
    u = unary_union(parts)
    return u.intersection(cavity)


def stylize_tech(solid, lines, nodes, frame_w=22.0, moat_w=20.0, trace_r=7.0, node_r=14.0):
    """
    Convert a solid jersey silhouette into the Jersey Tech double-line + circuit style.
    """
    inner_cut = solid.buffer(-frame_w, join_style="mitre", mitre_limit=3.0)
    outer_frame = solid.difference(inner_cut)
    cavity = solid.buffer(-(frame_w + moat_w), join_style="mitre", mitre_limit=3.0)
    if cavity.is_empty:
        return outer_frame
    traces = make_circuit_traces(lines, nodes, cavity, trace_r=trace_r, node_r=node_r)
    if traces is None or traces.is_empty:
        return outer_frame
    return unary_union([outer_frame, traces])


def stylize_outline_only(solid, frame_w=18.0):
    """Hollow outline style without internal circuit traces (for small glyphs)."""
    inner_cut = solid.buffer(-frame_w, join_style="mitre", mitre_limit=3.0)
    if inner_cut.is_empty:
        return solid
    return solid.difference(inner_cut)


# ---------------------------------------------------------------------------
# UPPERCASE (A-Z)
# ---------------------------------------------------------------------------

def build_uppercase():
    """Return dict: char -> (width, solid_polygon, trace_lines, trace_nodes)."""
    H = CAP_H
    S = UC_STEM
    m = S / 2.0  # 66
    glyphs = {}

    # A: flat top, angled outer legs, crossbar
    w = 480
    outer_A = Polygon([
        (0, 0), (0, 120), (140, H), (w - 140, H), (w, 120), (w, 0),
        (w - S, 0), (w - S, 130), (w - 130 - S * 0.45, H - S),
        (130 + S * 0.45, H - S), (S, 130), (S, 0)
    ])
    bar_A = Polygon([(70, 210), (w - 70, 210), (w - 70, 210 + 106), (70, 210 + 106)])
    solid_A = unary_union([outer_A, bar_A])
    glyphs["A"] = (
        w, solid_A,
        [
            [(66, 60), (66, 130), (195, H - 66), (w - 195, H - 66)],
            [(w - 66, 60), (w - 66, 130), (w - 180, 560)],
            [(140, 263), (w - 140, 263)],
        ],
        [(66, 60), (w - 66, 60), (w - 195, H - 66), (w - 180, 560), (140, 263), (w - 140, 263)]
    )

    # B
    w = 470
    stem = chamfer_rect(0, 0, S, H, 0, False, False, False, False)
    top_bowl = chamfer_ring(0, 310, w - 16, H, S - 14, 52, 24, tl=False, bl=False)
    bot_bowl = chamfer_ring(0, 0, w, 415, S - 14, 52, 24, tl=False, bl=False)
    solid_B = unary_union([stem, top_bowl, bot_bowl])
    glyphs["B"] = (
        w, solid_B,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - 59), (w - 85, H - 59), (w - 75, H - 105), (w - 75, 420)],
            [(m, 59), (w - 70, 59), (w - 59, 105), (w - 59, 280)],
            [(m, 362), (w - 110, 362)],
        ],
        [(m, 65), (m, H - 65), (w - 75, 420), (w - 59, 280), (w - 110, 362)]
    )

    # C
    w = 460
    ring_C = chamfer_ring(0, 0, w, H, S, 64, 30)
    cut_C = Polygon([(w - S - 20, 225), (w + 10, 225), (w + 10, H - 225), (w - S - 20, H - 225)])
    solid_C = ring_C.difference(cut_C)
    glyphs["C"] = (
        w, solid_C,
        [
            [(w - 66, H - 180), (w - 66, H - 90), (w - 110, H - m), (110, H - m),
             (m, H - 110), (m, 110), (110, m), (w - 110, m), (w - 66, 90), (w - 66, 180)],
        ],
        [(w - 66, H - 180), (m, H / 2), (w - 66, 180)]
    )

    # D
    w = 470
    solid_D = chamfer_ring(0, 0, w, H, S, 76, 36, tl=False, bl=False)
    glyphs["D"] = (
        w, solid_D,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - m), (w - 110, H - m), (w - m, H - 110), (w - m, 110), (w - 110, m), (m, m)],
        ],
        [(m, 65), (m, H - 65), (w - m, H / 2)]
    )

    # E
    w = 440
    solid_E = unary_union([
        Polygon([(0, 0), (0, H), (S, H), (S, 0)]),
        Polygon([(0, H - S), (w, H - S), (w, H), (0, H)]),
        Polygon([(0, 305), (w - 65, 305), (w - 65, 305 + 112), (0, 305 + 112)]),
        Polygon([(0, 0), (w, 0), (w, S), (0, S)]),
    ])
    glyphs["E"] = (
        w, solid_E,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - m), (w - 65, H - m)],
            [(m, 361), (w - 125, 361)],
            [(m, m), (w - 65, m)],
        ],
        [(m, 65), (m, H - 65), (w - 65, H - m), (w - 125, 361), (w - 65, m)]
    )

    # F
    w = 430
    solid_F = unary_union([
        Polygon([(0, 0), (0, H), (S, H), (S, 0)]),
        Polygon([(0, H - S), (w, H - S), (w, H), (0, H)]),
        Polygon([(0, 305), (w - 75, 305), (w - 75, 305 + 112), (0, 305 + 112)]),
    ])
    glyphs["F"] = (
        w, solid_F,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - m), (w - 65, H - m)],
            [(m, 361), (w - 135, 361)],
        ],
        [(m, 65), (m, H - 65), (w - 65, H - m), (w - 135, 361)]
    )

    # G
    w = 470
    ring_G = chamfer_ring(0, 0, w, H, S, 64, 30)
    cut_G = Polygon([(w - S - 20, 360), (w + 10, 360), (w + 10, H - 225), (w - S - 20, H - 225)])
    spur_G = Polygon([(245, 275), (w, 275), (w, 385), (245, 385)])
    solid_G = unary_union([ring_G.difference(cut_G), spur_G])
    glyphs["G"] = (
        w, solid_G,
        [
            [(w - 66, H - 180), (w - 66, H - 90), (w - 110, H - m), (110, H - m),
             (m, H - 110), (m, 110), (110, m), (w - 110, m), (w - 66, 90), (w - 66, 330), (290, 330)],
        ],
        [(w - 66, H - 180), (m, H / 2), (290, 330)]
    )

    # H
    w = 470
    solid_H = unary_union([
        Polygon([(0, 0), (0, H), (S, H), (S, 0)]),
        Polygon([(w - S, 0), (w - S, H), (w, H), (w, 0)]),
        Polygon([(0, 305), (w, 305), (w, 305 + 114), (0, 305 + 114)]),
    ])
    glyphs["H"] = (
        w, solid_H,
        [
            [(m, 65), (m, H - 65)],
            [(w - m, 65), (w - m, H - 65)],
            [(m, 362), (w - m, 362)],
        ],
        [(m, 65), (m, H - 65), (w - m, 65), (w - m, H - 65), (w / 2, 362)]
    )

    # I (with slab serifs like specimen)
    w = 310
    cx = w / 2.0
    solid_I = unary_union([
        Polygon([(cx - m, 0), (cx - m, H), (cx + m, H), (cx + m, 0)]),
        Polygon([(0, H - 108), (w, H - 108), (w, H), (0, H)]),
        Polygon([(0, 0), (w, 0), (w, 108), (0, 108)]),
    ])
    glyphs["I"] = (
        w, solid_I,
        [
            [(cx, 54), (cx, H - 54)],
            [(55, H - 54), (w - 55, H - 54)],
            [(55, 54), (w - 55, 54)],
        ],
        [(55, H - 54), (w - 55, H - 54), (55, 54), (w - 55, 54), (cx, H / 2)]
    )

    # J
    w = 410
    ring_J = chamfer_ring(0, 0, w, H, S, 60, 28, tl=False, tr=False)
    cut_J = Polygon([(-10, 235), (w - S - 10, 235), (w - S - 10, H + 10), (-10, H + 10)])
    solid_J = ring_J.difference(cut_J)
    glyphs["J"] = (
        w, solid_J,
        [
            [(w - m, H - 65), (w - m, 105), (w - 105, m), (105, m), (m, 105), (m, 190)],
        ],
        [(w - m, H - 65), (m, 190)]
    )

    # K
    w = 470
    stem_K = Polygon([(0, 0), (0, H), (S, H), (S, 0)])
    arm_up = diag_bar(S - 25, 295, w - 35, H, 136, (0, 0, w, H))
    arm_dn = diag_bar(S + 35, 390, w - 10, 0, 136, (0, 0, w, H))
    solid_K = unary_union([stem_K, arm_up, arm_dn])
    glyphs["K"] = (
        w, solid_K,
        [
            [(m, 65), (m, H - 65)],
            [(m, 340), (w - 75, H - 65)],
            [(145, 330), (w - 75, 65)],
        ],
        [(m, 65), (m, H - 65), (w - 75, H - 65), (w - 75, 65)]
    )

    # L
    w = 420
    solid_L = unary_union([
        Polygon([(0, 0), (0, H), (S, H), (S, 0)]),
        Polygon([(0, 0), (w, 0), (w, S), (0, S)]),
    ])
    glyphs["L"] = (
        w, solid_L,
        [
            [(m, H - 65), (m, m), (w - 65, m)],
        ],
        [(m, H - 65), (w - 65, m)]
    )

    # M
    w = 540
    left_M = Polygon([(0, 0), (0, H), (S, H), (S, 0)])
    right_M = Polygon([(w - S, 0), (w - S, H), (w, H), (w, 0)])
    diag_l = diag_bar(45, H, w / 2.0 + 18, 175, 118, (0, 0, w, H))
    diag_r = diag_bar(w - 45, H, w / 2.0 - 18, 175, 118, (0, 0, w, H))
    solid_M = unary_union([left_M, right_M, diag_l, diag_r])
    glyphs["M"] = (
        w, solid_M,
        [
            [(m, 65), (m, H - 65), (w / 2.0, 260), (w - m, H - 65), (w - m, 65)],
        ],
        [(m, 65), (w / 2.0, 260), (w - m, 65)]
    )

    # N
    w = 480
    left_N = Polygon([(0, 0), (0, H), (S, H), (S, 0)])
    right_N = Polygon([(w - S, 0), (w - S, H), (w, H), (w, 0)])
    diag_N = diag_bar(42, H, w - 42, 0, 124, (0, 0, w, H))
    solid_N = unary_union([left_N, right_N, diag_N])
    glyphs["N"] = (
        w, solid_N,
        [
            [(m, 65), (m, H - 65), (w - m, 65), (w - m, H - 65)],
        ],
        [(m, 65), (w - m, H - 65)]
    )

    # O
    w = 470
    solid_O = chamfer_ring(0, 0, w, H, S, 70, 32)
    glyphs["O"] = (
        w, solid_O,
        [
            [(m, 140), (m, H - 140), (130, H - m), (w - 130, H - m)],
            [(w - m, H - 140), (w - m, 140), (w - 130, m), (130, m)],
        ],
        [(m, 140), (w - 130, H - m), (w - m, H - 140), (130, m)]
    )

    # P
    w = 460
    stem_P = Polygon([(0, 0), (0, H), (S, H), (S, 0)])
    bowl_P = chamfer_ring(0, 290, w, H, S - 6, 56, 26, tl=False, bl=False)
    solid_P = unary_union([stem_P, bowl_P])
    glyphs["P"] = (
        w, solid_P,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - 63), (w - 95, H - 63), (w - 63, H - 95), (w - 63, 385), (w - 95, 353), (m, 353)],
        ],
        [(m, 65), (w - 63, H / 2 + 140), (160, 353)]
    )

    # Q
    w = 480
    ring_Q = chamfer_ring(0, 0, w, H, S, 70, 32)
    tail_Q = diag_bar(245, 225, w - 10, -25, 118, (0, -40, w + 10, H))
    solid_Q = unary_union([ring_Q, tail_Q])
    glyphs["Q"] = (
        w, solid_Q,
        [
            [(m, 140), (m, H - 140), (130, H - m), (w - 130, H - m)],
            [(w - m, H - 140), (w - m, 140), (w - 130, m), (130, m)],
            [(285, 185), (w - 50, 20)],
        ],
        [(m, 140), (w - 130, H - m), (w - 50, 20)]
    )

    # R
    w = 470
    stem_R = Polygon([(0, 0), (0, H), (S, H), (S, 0)])
    bowl_R = chamfer_ring(0, 290, w - 10, H, S - 8, 56, 26, tl=False, bl=False)
    leg_R = diag_bar(255, 350, w - 15, 0, 128, (0, 0, w, H))
    solid_R = unary_union([stem_R, bowl_R, leg_R])
    glyphs["R"] = (
        w, solid_R,
        [
            [(m, 65), (m, H - 65)],
            [(m, H - 62), (w - 95, H - 62), (w - 72, H - 95), (w - 72, 385), (w - 95, 352), (m, 352)],
            [(285, 300), (w - 68, 60)],
        ],
        [(m, 65), (w - 72, 520), (w - 68, 60)]
    )

    # S
    w = 460
    top_S = chamfer_ring(0, 305, w, H, S - 8, 58, 26)
    cut_S1 = Polygon([(S - 10, 405), (w + 10, 405), (w + 10, 505), (S - 10, 505)])
    bot_S = chamfer_ring(0, 0, w, 429, S - 8, 58, 26)
    cut_S2 = Polygon([(-10, 215), (w - S + 10, 215), (w - S + 10, 315), (-10, 315)])
    solid_S = unary_union([top_S.difference(cut_S1), bot_S.difference(cut_S2)])
    glyphs["S"] = (
        w, solid_S,
        [
            [(w - 62, H - 165), (w - 62, H - 90), (w - 95, H - 62), (95, H - 62),
             (62, H - 95), (62, 395), (95, 367), (w - 95, 367), (w - 62, 335),
             (w - 62, 95), (w - 95, 62), (95, 62), (62, 95), (62, 165)],
        ],
        [(w - 62, H - 165), (w / 2, 367), (62, 165)]
    )

    # T
    w = 460
    cx = w / 2.0
    solid_T = unary_union([
        Polygon([(0, H - S), (w, H - S), (w, H), (0, H)]),
        Polygon([(cx - m, 0), (cx - m, H), (cx + m, H), (cx + m, 0)]),
    ])
    glyphs["T"] = (
        w, solid_T,
        [
            [(65, H - m), (w - 65, H - m)],
            [(cx, H - m), (cx, 65)],
        ],
        [(65, H - m), (w - 65, H - m), (cx, 65)]
    )

    # U
    w = 470
    ring_U = chamfer_ring(0, 0, w, H, S, 68, 32, tl=False, tr=False)
    cut_U = Polygon([(S - 10, H - S - 10), (w - S + 10, H - S - 10), (w - S + 10, H + 10), (S - 10, H + 10)])
    solid_U = ring_U.difference(cut_U)
    glyphs["U"] = (
        w, solid_U,
        [
            [(m, H - 65), (m, 110), (110, m), (w - 110, m), (w - m, 110), (w - m, H - 65)],
        ],
        [(m, H - 65), (w / 2.0, m), (w - m, H - 65)]
    )

    # V
    w = 480
    left_V = diag_bar(52, H, w / 2.0 - 20, 0, 128, (0, 0, w, H))
    right_V = diag_bar(w - 52, H, w / 2.0 + 20, 0, 128, (0, 0, w, H))
    base_V = Polygon([(w / 2.0 - 75, 0), (w / 2.0 + 75, 0), (w / 2.0 + 75, 95), (w / 2.0 - 75, 95)])
    solid_V = unary_union([left_V, right_V, base_V])
    glyphs["V"] = (
        w, solid_V,
        [
            [(72, H - 65), (w / 2.0, 65), (w - 72, H - 65)],
        ],
        [(72, H - 65), (w / 2.0, 65), (w - 72, H - 65)]
    )

    # W
    w = 600
    l_W = diag_bar(50, H, 155, 0, 118, (0, 0, w, H))
    m1_W = diag_bar(155, 0, w / 2.0, 480, 112, (0, 0, w, H))
    m2_W = diag_bar(w / 2.0, 480, w - 155, 0, 112, (0, 0, w, H))
    r_W = diag_bar(w - 50, H, w - 155, 0, 118, (0, 0, w, H))
    solid_W = unary_union([l_W, m1_W, m2_W, r_W])
    glyphs["W"] = (
        w, solid_W,
        [
            [(62, H - 65), (155, 70), (w / 2.0, 415), (w - 155, 70), (w - 62, H - 65)],
        ],
        [(62, H - 65), (w / 2.0, 415), (w - 62, H - 65)]
    )

    # X
    w = 480
    d1_X = diag_bar(55, H, w - 55, 0, 132, (0, 0, w, H))
    d2_X = diag_bar(w - 55, H, 55, 0, 132, (0, 0, w, H))
    solid_X = unary_union([d1_X, d2_X])
    glyphs["X"] = (
        w, solid_X,
        [
            [(78, H - 65), (w - 78, 65)],
            [(w - 78, H - 65), (78, 65)],
        ],
        [(78, H - 65), (w - 78, 65), (w - 78, H - 65), (78, 65)]
    )

    # Y
    w = 470
    cx = w / 2.0
    stem_Y = Polygon([(cx - m, 0), (cx - m, 340), (cx + m, 340), (cx + m, 0)])
    arm_l = diag_bar(52, H, cx, 300, 128, (0, 0, w, H))
    arm_r = diag_bar(w - 52, H, cx, 300, 128, (0, 0, w, H))
    solid_Y = unary_union([stem_Y, arm_l, arm_r])
    glyphs["Y"] = (
        w, solid_Y,
        [
            [(75, H - 65), (cx, 320), (cx, 65)],
            [(w - 75, H - 65), (cx, 320)],
        ],
        [(75, H - 65), (w - 75, H - 65), (cx, 65)]
    )

    # Z
    w = 460
    top_Z = Polygon([(0, H - S), (w, H - S), (w, H), (0, H)])
    bot_Z = Polygon([(0, 0), (w, 0), (w, S), (0, S)])
    diag_Z = diag_bar(w - 45, H - 40, 45, 40, 128, (0, 0, w, H))
    solid_Z = unary_union([top_Z, bot_Z, diag_Z])
    glyphs["Z"] = (
        w, solid_Z,
        [
            [(65, H - m), (w - 65, H - m), (65, m), (w - 65, m)],
        ],
        [(65, H - m), (w - 65, m)]
    )

    return glyphs


# ---------------------------------------------------------------------------
# LOWERCASE (a-z)
# ---------------------------------------------------------------------------

def build_lowercase():
    """Return dict: char -> (width, solid_polygon, trace_lines, trace_nodes)."""
    XH = X_H
    AH = ASC_H
    DY = DESC_Y
    S = LC_STEM
    m = S / 2.0  # 57
    glyphs = {}

    # a (double-story chamfered a)
    w = 410
    top_a = chamfer_ring(15, 250, w, XH, S - 10, 44, 20)
    cut_a = Polygon([(-10, 250), (w - S, 250), (w - S, XH - S + 5), (-10, XH - S + 5)])
    bot_a = chamfer_ring(0, 0, w, 305, S - 10, 42, 20)
    stem_a = Polygon([(w - S, 0), (w, 0), (w, XH - 42), (w - S, XH - 42)])
    solid_a = unary_union([top_a.difference(cut_a), bot_a, stem_a])
    glyphs["a"] = (
        w, solid_a,
        [
            [(75, XH - 52), (w - 75, XH - 52), (w - 57, XH - 75), (w - 57, 55)],
            [(w - 57, 255), (75, 255), (52, 230), (52, 75), (75, 52), (w - 57, 52)],
        ],
        [(75, XH - 52), (w - 57, 55), (52, 150)]
    )

    # b
    w = 420
    solid_b = unary_union([
        Polygon([(0, 0), (0, AH), (S, AH), (S, 0)]),
        chamfer_ring(0, 0, w, XH, S, 52, 24, tl=False, bl=False),
    ])
    glyphs["b"] = (
        w, solid_b,
        [
            [(m, 55), (m, AH - 55)],
            [(m, XH - m), (w - 85, XH - m), (w - m, XH - 85), (w - m, 85), (w - 85, m), (m, m)],
        ],
        [(m, AH - 55), (w - m, XH / 2), (m, 55)]
    )

    # c
    w = 390
    ring_c = chamfer_ring(0, 0, w, XH, S, 52, 24)
    cut_c = Polygon([(w - S - 15, 160), (w + 10, 160), (w + 10, XH - 160), (w - S - 15, XH - 160)])
    solid_c = ring_c.difference(cut_c)
    glyphs["c"] = (
        w, solid_c,
        [
            [(w - 57, XH - 125), (w - 57, XH - 70), (w - 80, XH - m), (80, XH - m),
             (m, XH - 80), (m, 80), (80, m), (w - 80, m), (w - 57, 70), (w - 57, 125)],
        ],
        [(w - 57, XH - 125), (m, XH / 2), (w - 57, 125)]
    )

    # d
    w = 420
    solid_d = unary_union([
        Polygon([(w - S, 0), (w - S, AH), (w, AH), (w, 0)]),
        chamfer_ring(0, 0, w, XH, S, 52, 24, tr=False, br=False),
    ])
    glyphs["d"] = (
        w, solid_d,
        [
            [(w - m, 55), (w - m, AH - 55)],
            [(w - m, XH - m), (85, XH - m), (m, XH - 85), (m, 85), (85, m), (w - m, m)],
        ],
        [(w - m, AH - 55), (m, XH / 2), (w - m, 55)]
    )

    # e
    w = 410
    ring_e = chamfer_ring(0, 0, w, XH, S - 6, 52, 24)
    cut_e = Polygon([(w - S - 10, 125), (w + 10, 125), (w + 10, 225), (w - S - 10, 225)])
    bar_e = Polygon([(0, 220), (w, 220), (w, 220 + 96), (0, 220 + 96)])
    solid_e = unary_union([ring_e.difference(cut_e), bar_e])
    glyphs["e"] = (
        w, solid_e,
        [
            [(54, 268), (w - 54, 268), (w - 54, XH - 80), (w - 80, XH - 54), (80, XH - 54),
             (54, XH - 80), (54, 80), (80, 54), (w - 75, 54)],
        ],
        [(54, 268), (w - 54, 268), (w - 75, 54)]
    )

    # f
    w = 320
    stem_f = chamfer_ring(w / 2.0 - 45, 0, w + 70, AH, S - 6, 52, 22, br=False, bl=False)
    cut_f = Polygon([(w / 2.0 + S - 45, -10), (w + 80, -10), (w + 80, AH - 175), (w / 2.0 + S - 45, AH - 175)])
    cut_f_r = Polygon([(w - 10, -10), (w + 80, -10), (w + 80, AH + 10), (w - 10, AH + 10)])
    bar_f = Polygon([(0, XH - S), (w, XH - S), (w, XH), (0, XH)])
    solid_f = unary_union([stem_f.difference(cut_f).difference(cut_f_r), bar_f])
    glyphs["f"] = (
        w, solid_f,
        [
            [(w / 2.0 + 14, 55), (w / 2.0 + 14, AH - 54), (w - 40, AH - 54)],
            [(50, XH - m), (w - 50, XH - m)],
        ],
        [(w / 2.0 + 14, 55), (w - 40, AH - 54), (50, XH - m), (w - 50, XH - m)]
    )

    # g
    w = 420
    bowl_g = chamfer_ring(0, 0, w, XH, S - 4, 52, 24, tr=False, br=False)
    tail_g = chamfer_ring(0, DY, w, XH, S - 4, 52, 24, tl=False, tr=False)
    cut_g = Polygon([(-10, DY + S - 5), (w - S + 4, DY + S - 5), (w - S + 4, 0), (-10, 0)])
    solid_g = unary_union([bowl_g, tail_g.difference(cut_g)])
    glyphs["g"] = (
        w, solid_g,
        [
            [(w - 55, XH - 55), (80, XH - 55), (55, XH - 80), (55, 80), (80, 55), (w - 55, 55)],
            [(w - 55, XH - 55), (w - 55, DY + 80), (w - 80, DY + 55), (70, DY + 55)],
        ],
        [(55, XH / 2), (70, DY + 55)]
    )

    # h
    w = 420
    stem_h = Polygon([(0, 0), (0, AH), (S, AH), (S, 0)])
    arch_h = chamfer_ring(0, 0, w, XH, S, 52, 24, tl=False, br=False, bl=False)
    cut_h = Polygon([(S - 5, -10), (w - S + 5, -10), (w - S + 5, S + 10), (S - 5, S + 10)])
    solid_h = unary_union([stem_h, arch_h.difference(cut_h)])
    glyphs["h"] = (
        w, solid_h,
        [
            [(m, 55), (m, AH - 55)],
            [(m, XH - m), (w - 85, XH - m), (w - m, XH - 85), (w - m, 55)],
        ],
        [(m, AH - 55), (m, 55), (w - m, 55)]
    )

    # i
    w = 180
    cx = w / 2.0
    stem_i = Polygon([(cx - m, 0), (cx - m, XH), (cx + m, XH), (cx + m, 0)])
    dot_i = chamfer_rect(cx - m, XH + 80, cx + m, XH + 80 + S, 20)
    solid_i = unary_union([stem_i, dot_i])
    glyphs["i"] = (
        w, solid_i,
        [
            [(cx, 55), (cx, XH - 55)],
        ],
        [(cx, 55), (cx, XH - 55), (cx, XH + 80 + m)]
    )

    # j
    w = 240
    stem_j = chamfer_ring(-60, DY, w - 20, XH, S, 48, 22, tl=False, tr=False)
    cut_j = Polygon([(-70, DY + S - 5), (w - 20 - S + 5, DY + S - 5), (w - 20 - S + 5, XH + 10), (-70, XH + 10)])
    dot_j = chamfer_rect(w - 20 - S, XH + 80, w - 20, XH + 80 + S, 20)
    solid_j = unary_union([stem_j.difference(cut_j), dot_j])
    glyphs["j"] = (
        w, solid_j,
        [
            [(w - 20 - m, XH - 55), (w - 20 - m, DY + 75), (w - 20 - 80, DY + m), (30, DY + m)],
        ],
        [(w - 20 - m, XH - 55), (30, DY + m), (w - 20 - m, XH + 80 + m)]
    )

    # k
    w = 400
    stem_k = Polygon([(0, 0), (0, AH), (S, AH), (S, 0)])
    arm_ku = diag_bar(S - 20, 210, w - 35, XH, 114, (0, 0, w, XH))
    arm_kd = diag_bar(S + 25, 290, w - 10, 0, 114, (0, 0, w, XH))
    solid_k = unary_union([stem_k, arm_ku, arm_kd])
    glyphs["k"] = (
        w, solid_k,
        [
            [(m, 55), (m, AH - 55)],
            [(m, 250), (w - 65, XH - 55)],
            [(130, 240), (w - 65, 55)],
        ],
        [(m, 55), (m, AH - 55), (w - 65, XH - 55), (w - 65, 55)]
    )

    # l
    w = 180
    cx = w / 2.0
    solid_l = Polygon([(cx - m, 0), (cx - m, AH), (cx + m, AH), (cx + m, 0)])
    glyphs["l"] = (
        w, solid_l,
        [
            [(cx, 55), (cx, AH - 55)],
        ],
        [(cx, 55), (cx, AH - 55)]
    )

    # m
    w = 570
    arch_m1 = chamfer_ring(0, 0, 340, XH, S - 10, 48, 22, tl=False, br=False, bl=False)
    arch_m2 = chamfer_ring(230, 0, w, XH, S - 10, 48, 22, tl=False, br=False, bl=False)
    cut_m1 = Polygon([(S - 15, -10), (235, -10), (235, S + 10), (S - 15, S + 10)])
    cut_m2 = Polygon([(335, -10), (w - S + 15, -10), (w - S + 15, S + 10), (335, S + 10)])
    solid_m = unary_union([
        Polygon([(0, 0), (0, XH), (S - 10, XH), (S - 10, 0)]),
        arch_m1.difference(cut_m1),
        arch_m2.difference(cut_m2),
    ])
    glyphs["m"] = (
        w, solid_m,
        [
            [(52, 55), (52, XH - 52), (285, XH - 52), (285, 55)],
            [(285, XH - 52), (w - 52, XH - 52), (w - 52, 55)],
        ],
        [(52, 55), (285, 55), (w - 52, 55)]
    )

    # n
    w = 420
    arch_n = chamfer_ring(0, 0, w, XH, S, 52, 24, tl=False, br=False, bl=False)
    cut_n = Polygon([(S - 5, -10), (w - S + 5, -10), (w - S + 5, S + 10), (S - 5, S + 10)])
    solid_n = unary_union([
        Polygon([(0, 0), (0, XH), (S, XH), (S, 0)]),
        arch_n.difference(cut_n),
    ])
    glyphs["n"] = (
        w, solid_n,
        [
            [(m, 55), (m, XH - m), (w - 85, XH - m), (w - m, XH - 85), (w - m, 55)],
        ],
        [(m, 55), (w - m, 55)]
    )

    # o
    w = 410
    solid_o = chamfer_ring(0, 0, w, XH, S, 54, 24)
    glyphs["o"] = (
        w, solid_o,
        [
            [(m, 100), (m, XH - 100), (100, XH - m), (w - 100, XH - m)],
            [(w - m, XH - 100), (w - m, 100), (w - 100, m), (100, m)],
        ],
        [(m, 100), (w - m, XH - 100)]
    )

    # p
    w = 420
    solid_p = unary_union([
        Polygon([(0, DY), (0, XH), (S, XH), (S, DY)]),
        chamfer_ring(0, 0, w, XH, S, 52, 24, tl=False, bl=False),
    ])
    glyphs["p"] = (
        w, solid_p,
        [
            [(m, DY + 55), (m, XH - 55)],
            [(m, XH - m), (w - 85, XH - m), (w - m, XH - 85), (w - m, 85), (w - 85, m), (m, m)],
        ],
        [(m, DY + 55), (w - m, XH / 2), (m, XH - 55)]
    )

    # q
    w = 420
    solid_q = unary_union([
        Polygon([(w - S, DY), (w - S, XH), (w, XH), (w, DY)]),
        chamfer_ring(0, 0, w, XH, S, 52, 24, tr=False, br=False),
    ])
    glyphs["q"] = (
        w, solid_q,
        [
            [(w - m, DY + 55), (w - m, XH - 55)],
            [(w - m, XH - m), (85, XH - m), (m, XH - 85), (m, 85), (85, m), (w - m, m)],
        ],
        [(w - m, DY + 55), (m, XH / 2), (w - m, XH - 55)]
    )

    # r
    w = 320
    stem_r = Polygon([(0, 0), (0, XH), (S, XH), (S, 0)])
    top_r = chamfer_rect(0, XH - S, w, XH, 42, tl=False, bl=False, br=False)
    solid_r = unary_union([stem_r, top_r])
    glyphs["r"] = (
        w, solid_r,
        [
            [(m, 55), (m, XH - m), (w - 60, XH - m)],
        ],
        [(m, 55), (w - 60, XH - m)]
    )

    # s
    w = 390
    top_s = chamfer_ring(0, 210, w, XH, S - 10, 44, 20)
    cut_s1 = Polygon([(S - 15, 295), (w + 10, 295), (w + 10, 365), (S - 15, 365)])
    bot_s = chamfer_ring(0, 0, w, 314, S - 10, 44, 20)
    cut_s2 = Polygon([(-10, 145), (w - S + 15, 145), (w - S + 15, 215), (-10, 215)])
    solid_s = unary_union([top_s.difference(cut_s1), bot_s.difference(cut_s2)])
    glyphs["s"] = (
        w, solid_s,
        [
            [(w - 52, XH - 110), (w - 52, XH - 75), (w - 75, XH - 52), (75, XH - 52),
             (52, XH - 75), (52, 285), (75, 262), (w - 75, 262), (w - 52, 238),
             (w - 52, 75), (w - 75, 52), (75, 52), (52, 75), (52, 110)],
        ],
        [(w - 52, XH - 110), (w / 2.0, 262), (52, 110)]
    )

    # t
    w = 310
    cx = w / 2.0
    stem_t = chamfer_ring(cx - m, 0, w + 70, AH - 40, S - 4, 44, 20, tl=False, tr=False)
    cut_t = Polygon([(cx + m - 4, S - 10), (w + 80, S - 10), (w + 80, AH), (cx + m - 4, AH)])
    cut_t_r = Polygon([(w - 10, -10), (w + 80, -10), (w + 80, AH + 10), (w - 10, AH + 10)])
    bar_t = Polygon([(0, XH - S), (w, XH - S), (w, XH), (0, XH)])
    solid_t = unary_union([stem_t.difference(cut_t).difference(cut_t_r), bar_t])
    glyphs["t"] = (
        w, solid_t,
        [
            [(cx, AH - 95), (cx, 75), (cx + 25, 54), (w - 40, 54)],
            [(45, XH - m), (w - 45, XH - m)],
        ],
        [(cx, AH - 95), (w - 40, 54), (45, XH - m), (w - 45, XH - m)]
    )

    # u
    w = 420
    ring_u = chamfer_ring(0, 0, w, XH, S, 52, 24, tl=False, tr=False)
    cut_u = Polygon([(S - 5, XH - S - 10), (w - S + 5, XH - S - 10), (w - S + 5, XH + 10), (S - 5, XH + 10)])
    solid_u = ring_u.difference(cut_u)
    glyphs["u"] = (
        w, solid_u,
        [
            [(m, XH - 55), (m, 85), (85, m), (w - 85, m), (w - m, 85), (w - m, XH - 55)],
        ],
        [(m, XH - 55), (w / 2.0, m), (w - m, XH - 55)]
    )

    # v
    w = 410
    l_v = diag_bar(45, XH, w / 2.0 - 15, 0, 112, (0, 0, w, XH))
    r_v = diag_bar(w - 45, XH, w / 2.0 + 15, 0, 112, (0, 0, w, XH))
    b_v = Polygon([(w / 2.0 - 65, 0), (w / 2.0 + 65, 0), (w / 2.0 + 65, 80), (w / 2.0 - 65, 80)])
    solid_v = unary_union([l_v, r_v, b_v])
    glyphs["v"] = (
        w, solid_v,
        [
            [(65, XH - 55), (w / 2.0, 55), (w - 65, XH - 55)],
        ],
        [(65, XH - 55), (w / 2.0, 55), (w - 65, XH - 55)]
    )

    # w
    w = 540
    l_w = diag_bar(42, XH, 138, 0, 104, (0, 0, w, XH))
    m1_w = diag_bar(138, 0, w / 2.0, 355, 100, (0, 0, w, XH))
    m2_w = diag_bar(w / 2.0, 355, w - 138, 0, 100, (0, 0, w, XH))
    r_w = diag_bar(w - 42, XH, w - 138, 0, 104, (0, 0, w, XH))
    solid_w = unary_union([l_w, m1_w, m2_w, r_w])
    glyphs["w"] = (
        w, solid_w,
        [
            [(55, XH - 55), (138, 55), (w / 2.0, 300), (w - 138, 55), (w - 55, XH - 55)],
        ],
        [(55, XH - 55), (w / 2.0, 300), (w - 55, XH - 55)]
    )

    # x
    w = 400
    d1_x = diag_bar(45, XH, w - 45, 0, 114, (0, 0, w, XH))
    d2_x = diag_bar(w - 45, XH, 45, 0, 114, (0, 0, w, XH))
    solid_x = unary_union([d1_x, d2_x])
    glyphs["x"] = (
        w, solid_x,
        [
            [(65, XH - 55), (w - 65, 55)],
            [(w - 65, XH - 55), (65, 55)],
        ],
        [(65, XH - 55), (w - 65, 55), (w - 65, XH - 55), (65, 55)]
    )

    # y
    w = 410
    l_y = diag_bar(45, XH, w / 2.0, 60, 112, (0, 0, w, XH))
    r_y = diag_bar(w - 45, XH, 105, DY, 112, (0, DY, w, XH))
    solid_y = unary_union([l_y, r_y])
    glyphs["y"] = (
        w, solid_y,
        [
            [(65, XH - 55), (w / 2.0, 120)],
            [(w - 65, XH - 55), (125, DY + 55)],
        ],
        [(65, XH - 55), (w - 65, XH - 55), (125, DY + 55)]
    )

    # z
    w = 390
    top_z = Polygon([(0, XH - S), (w, XH - S), (w, XH), (0, XH)])
    bot_z = Polygon([(0, 0), (w, 0), (w, S), (0, S)])
    diag_z = diag_bar(w - 40, XH - 35, 40, 35, 112, (0, 0, w, XH))
    solid_z = unary_union([top_z, bot_z, diag_z])
    glyphs["z"] = (
        w, solid_z,
        [
            [(55, XH - m), (w - 55, XH - m), (55, m), (w - 55, m)],
        ],
        [(55, XH - m), (w - 55, m)]
    )

    return glyphs


# ---------------------------------------------------------------------------
# NUMERALS (0-9)
# ---------------------------------------------------------------------------

def build_numerals():
    """Return dict: char -> (width, solid_polygon, trace_lines, trace_nodes)."""
    H = CAP_H
    S = UC_STEM
    m = S / 2.0
    glyphs = {}

    # 0 (chamfered O with diagonal slash in center like specimen)
    w = 460
    ring_0 = chamfer_ring(0, 0, w, H, S, 70, 32)
    slash_0 = diag_bar(90, 140, w - 90, H - 140, 74, (60, 60, w - 60, H - 60))
    solid_0 = unary_union([ring_0, slash_0])
    glyphs["0"] = (
        w, solid_0,
        [
            [(m, 140), (m, H - 140), (130, H - m), (w - 130, H - m)],
            [(w - m, H - 140), (w - m, 140), (w - 130, m), (130, m)],
        ],
        [(m, 140), (w - 130, H - m), (w - m, H - 140), (130, m)]
    )

    # 1 (top-left serif + bottom base)
    w = 360
    cx = w / 2.0 + 15
    stem_1 = Polygon([(cx - m, 0), (cx - m, H), (cx + m, H), (cx + m, 0)])
    serif_1 = Polygon([(30, H - 165), (cx, H), (cx, H - 110), (30, H - 255)])
    base_1 = Polygon([(15, 0), (w - 15, 0), (w - 15, 114), (15, 114)])
    solid_1 = unary_union([stem_1, serif_1, base_1])
    glyphs["1"] = (
        w, solid_1,
        [
            [(cx, 57), (cx, H - 65)],
            [(65, 57), (w - 65, 57)],
        ],
        [(cx, H - 65), (65, 57), (w - 65, 57)]
    )

    # 2
    w = 460
    top_2 = chamfer_ring(0, 310, w, H, S - 8, 58, 26)
    cut_2 = Polygon([(-10, 310), (w - S + 5, 310), (w - S + 5, 490), (-10, 490)])
    diag_2 = diag_bar(w - 50, 375, 40, 50, 126, (0, 0, w, H))
    bot_2 = Polygon([(0, 0), (w, 0), (w, S), (0, S)])
    solid_2 = unary_union([top_2.difference(cut_2), diag_2, bot_2])
    glyphs["2"] = (
        w, solid_2,
        [
            [(62, H - 145), (62, H - 90), (95, H - 62), (w - 95, H - 62),
             (w - 62, H - 95), (w - 62, 360), (62, 62), (w - 65, 62)],
        ],
        [(62, H - 145), (w - 62, 360), (w - 65, 62)]
    )

    # 3
    w = 460
    top_3 = chamfer_ring(0, 305, w, H, S - 10, 58, 26)
    bot_3 = chamfer_ring(0, 0, w, 427, S - 10, 58, 26)
    cut_3 = Polygon([(-10, 195), (155, 195), (155, H - 195), (-10, H - 195)])
    solid_3 = unary_union([top_3, bot_3]).difference(cut_3)
    glyphs["3"] = (
        w, solid_3,
        [
            [(65, H - 61), (w - 95, H - 61), (w - 61, H - 95), (w - 61, 95), (w - 95, 61), (65, 61)],
            [(145, 366), (w - 61, 366)],
        ],
        [(65, H - 61), (145, 366), (65, 61)]
    )

    # 4
    w = 470
    right_4 = Polygon([(w - 170, 0), (w - 170, H), (w - 170 + S, H), (w - 170 + S, 0)])
    diag_4 = diag_bar(w - 170 + 60, H, 35, 225, 126, (0, 180, w, H))
    bar_4 = Polygon([(0, 180), (w, 180), (w, 180 + S), (0, 180 + S)])
    solid_4 = unary_union([right_4, diag_4, bar_4])
    glyphs["4"] = (
        w, solid_4,
        [
            [(w - 170 + m, 65), (w - 170 + m, H - 65)],
            [(w - 170 + m, H - 100), (80, 246), (w - 55, 246)],
        ],
        [(w - 170 + m, 65), (w - 170 + m, H - 65), (w - 55, 246)]
    )

    # 5
    w = 460
    top_5 = Polygon([(0, H - S), (w, H - S), (w, H), (0, H)])
    stem_5 = Polygon([(0, 315), (0, H), (S, H), (S, 315)])
    bot_5 = chamfer_ring(0, 0, w, 435, S - 10, 58, 26)
    cut_5 = Polygon([(-10, 185), (145, 185), (145, 315), (-10, 315)])
    solid_5 = unary_union([top_5, stem_5, bot_5.difference(cut_5)])
    glyphs["5"] = (
        w, solid_5,
        [
            [(w - 65, H - m), (m, H - m), (m, 374), (w - 95, 374), (w - 61, 340),
             (w - 61, 95), (w - 95, 61), (65, 61)],
        ],
        [(w - 65, H - m), (65, 61)]
    )

    # 6
    w = 460
    ring_6 = chamfer_ring(0, 0, w, H, S - 8, 62, 28)
    cut_6 = Polygon([(w - S, 415), (w + 10, 415), (w + 10, H - 195), (w - S, H - 195)])
    bot_6 = chamfer_ring(0, 0, w, 420, S - 8, 58, 26)
    solid_6 = unary_union([ring_6.difference(cut_6), bot_6])
    glyphs["6"] = (
        w, solid_6,
        [
            [(w - 75, H - 62), (95, H - 62), (62, H - 95), (62, 95), (95, 62),
             (w - 95, 62), (w - 62, 95), (w - 62, 325), (w - 95, 358), (62, 358)],
        ],
        [(w - 75, H - 62), (62, 200), (w - 62, 200)]
    )

    # 7
    w = 450
    top_7 = Polygon([(0, H - S), (w, H - S), (w, H), (0, H)])
    diag_7 = diag_bar(w - 50, H - 40, 120, 0, 132, (0, 0, w, H))
    solid_7 = unary_union([top_7, diag_7])
    glyphs["7"] = (
        w, solid_7,
        [
            [(65, H - m), (w - 65, H - m), (145, 65)],
        ],
        [(65, H - m), (w - 65, H - m), (145, 65)]
    )

    # 8
    w = 460
    top_8 = chamfer_ring(0, 305, w, H, S - 10, 56, 24)
    bot_8 = chamfer_ring(0, 0, w, 425, S - 10, 56, 24)
    solid_8 = unary_union([top_8, bot_8])
    glyphs["8"] = (
        w, solid_8,
        [
            [(61, 95), (61, H - 95), (95, H - 61), (w - 95, H - 61), (w - 61, H - 95),
             (w - 61, 95), (w - 95, 61), (95, 61)],
            [(61, 365), (w - 61, 365)],
        ],
        [(61, 365), (w - 61, 365), (w / 2.0, H - 61), (w / 2.0, 61)]
    )

    # 9
    w = 460
    ring_9 = chamfer_ring(0, 0, w, H, S - 8, 62, 28)
    cut_9 = Polygon([(-10, 195), (S, 195), (S, 305), (-10, 305)])
    top_9 = chamfer_ring(0, 300, w, H, S - 8, 58, 26)
    solid_9 = unary_union([ring_9.difference(cut_9), top_9])
    glyphs["9"] = (
        w, solid_9,
        [
            [(75, 62), (w - 95, 62), (w - 62, 95), (w - 62, H - 95), (w - 95, H - 62),
             (95, H - 62), (62, H - 95), (62, 395), (95, 362), (w - 62, 362)],
        ],
        [(75, 62), (w - 62, 520), (62, 520)]
    )

    return glyphs


# ---------------------------------------------------------------------------
# SYMBOLS, PUNCTUATION & CODING OPERATORS / LIGATURES
# ---------------------------------------------------------------------------

def build_symbols():
    """
    Return dict: name -> (width, solid_polygon, outline_mode)
    outline_mode: 'tech' (double-line), 'outline' (hollow), or 'solid' (clean geometric)
    """
    H = CAP_H
    S = 90
    syms = {}

    # space
    syms["space"] = (280, None, "solid")

    # !
    w = 200
    cx = w / 2.0
    syms["exclam"] = (
        w,
        unary_union([
            chamfer_rect(cx - 46, 200, cx + 46, H, 14),
            chamfer_rect(cx - 46, 0, cx + 46, 110, 18),
        ]),
        "outline"
    )

    # .
    w = 180
    cx = w / 2.0
    syms["period"] = (w, chamfer_rect(cx - 48, 0, cx + 48, 105, 18), "outline")

    # ,
    w = 180
    cx = w / 2.0
    syms["comma"] = (
        w,
        Polygon([(cx - 45, 0), (cx - 45, 110), (cx + 45, 110), (cx + 45, 0), (cx - 10, -110), (cx - 55, -110), (cx - 10, 0)]),
        "solid"
    )

    # :
    w = 180
    cx = w / 2.0
    syms["colon"] = (
        w,
        unary_union([
            chamfer_rect(cx - 46, 360, cx + 46, 465, 16),
            chamfer_rect(cx - 46, 0, cx + 46, 105, 16),
        ]),
        "outline"
    )

    # ;
    w = 180
    cx = w / 2.0
    syms["semicolon"] = (
        w,
        unary_union([
            chamfer_rect(cx - 46, 360, cx + 46, 465, 16),
            Polygon([(cx - 45, 0), (cx - 45, 110), (cx + 45, 110), (cx + 45, 0), (cx - 10, -110), (cx - 55, -110), (cx - 10, 0)]),
        ]),
        "solid"
    )

    # ' (quotesingle)
    w = 170
    cx = w / 2.0
    syms["quotesingle"] = (w, chamfer_rect(cx - 38, 490, cx + 38, H, 12), "solid")

    # " (quotedbl)
    w = 290
    syms["quotedbl"] = (
        w,
        unary_union([
            chamfer_rect(55, 490, 128, H, 12),
            chamfer_rect(162, 490, 235, H, 12),
        ]),
        "solid"
    )

    # ` (grave)
    w = 220
    syms["grave"] = (w, diag_bar(65, H, 155, 535, 76, (0, 480, w, H)), "solid")

    # - (hyphen)
    w = 340
    syms["hyphen"] = (w, chamfer_rect(35, 290, w - 35, 385, 16), "outline")

    # _ (underscore)
    w = 400
    syms["underscore"] = (w, chamfer_rect(20, -90, w - 20, -10, 14), "outline")

    # + (plus)
    w = 400
    cx = w / 2.0
    syms["plus"] = (
        w,
        unary_union([
            chamfer_rect(40, 295, w - 40, 385, 14),
            chamfer_rect(cx - 45, 150, cx + 45, 530, 14),
        ]),
        "outline"
    )

    # = (equal)
    w = 400
    syms["equal"] = (
        w,
        unary_union([
            chamfer_rect(40, 395, w - 40, 485, 14),
            chamfer_rect(40, 195, w - 40, 285, 14),
        ]),
        "outline"
    )

    # ( (parenleft)
    w = 280
    syms["parenleft"] = (
        w,
        Polygon([(175, -80), (45, 110), (45, H - 110), (175, H + 80),
                 (245, H + 40), (135, H - 105), (135, 105), (245, -40)]),
        "outline"
    )

    # ) (parenright)
    w = 280
    syms["parenright"] = (
        w,
        Polygon([(105, -80), (235, 110), (235, H - 110), (105, H + 80),
                 (35, H + 40), (145, H - 105), (145, 105), (35, -40)]),
        "outline"
    )

    # [ (bracketleft)
    w = 280
    syms["bracketleft"] = (
        w,
        unary_union([
            Polygon([(45, -80), (45, H + 80), (135, H + 80), (135, -80)]),
            Polygon([(45, H - 10), (240, H - 10), (240, H + 80), (45, H + 80)]),
            Polygon([(45, -80), (240, -80), (240, 10), (45, 10)]),
        ]),
        "outline"
    )

    # ] (bracketright)
    w = 280
    syms["bracketright"] = (
        w,
        unary_union([
            Polygon([(w - 135, -80), (w - 135, H + 80), (w - 45, H + 80), (w - 45, -80)]),
            Polygon([(40, H - 10), (w - 45, H - 10), (w - 45, H + 80), (40, H + 80)]),
            Polygon([(40, -80), (w - 45, -80), (w - 45, 10), (40, 10)]),
        ]),
        "outline"
    )

    # { (braceleft)
    w = 300
    syms["braceleft"] = (
        w,
        Polygon([(240, -80), (110, -80), (80, -40), (80, 275), (20, 320), (80, 365),
                 (80, H + 40), (110, H + 80), (240, H + 80), (240, H), (165, H),
                 (165, 390), (115, 320), (165, 250), (165, 0), (240, 0)]),
        "outline"
    )

    # } (braceright)
    w = 300
    syms["braceright"] = (
        w,
        Polygon([(60, -80), (190, -80), (220, -40), (220, 275), (280, 320), (220, 365),
                 (220, H + 40), (190, H + 80), (60, H + 80), (60, H), (135, H),
                 (135, 390), (185, 320), (135, 250), (135, 0), (60, 0)]),
        "outline"
    )

    # < (less)
    w = 390
    syms["less"] = (
        w,
        unary_union([
            diag_bar(w - 50, 535, 50, 340, 90, (0, 0, w, H)),
            diag_bar(50, 340, w - 50, 145, 90, (0, 0, w, H)),
        ]),
        "outline"
    )

    # > (greater)
    w = 390
    syms["greater"] = (
        w,
        unary_union([
            diag_bar(50, 535, w - 50, 340, 90, (0, 0, w, H)),
            diag_bar(w - 50, 340, 50, 145, 90, (0, 0, w, H)),
        ]),
        "outline"
    )

    # / (slash)
    w = 340
    syms["slash"] = (w, diag_bar(w - 40, H + 20, 40, -60, 96, (0, -80, w, H + 40)), "outline")

    # \ (backslash)
    w = 340
    syms["backslash"] = (w, diag_bar(40, H + 20, w - 40, -60, 96, (0, -80, w, H + 40)), "outline")

    # | (bar)
    w = 220
    cx = w / 2.0
    syms["bar"] = (w, chamfer_rect(cx - 46, -80, cx + 46, H + 40, 14), "outline")

    # ? (question)
    w = 430
    top_q = chamfer_ring(0, 290, w, H, 108, 52, 24)
    cut_q = Polygon([(-10, 290), (w - 115, 290), (w - 115, 480), (-10, 480)])
    stem_q = chamfer_rect(w / 2.0 - 50, 180, w / 2.0 + 50, 355, 16)
    dot_q = chamfer_rect(w / 2.0 - 50, 0, w / 2.0 + 50, 105, 18)
    syms["question"] = (w, unary_union([top_q.difference(cut_q), stem_q, dot_q]), "outline")

    # * (asterisk)
    w = 380
    cx, cy = w / 2.0, 480
    syms["asterisk"] = (
        w,
        unary_union([
            diag_bar(cx, cy - 135, cx, cy + 135, 76),
            diag_bar(cx - 120, cy - 70, cx + 120, cy + 70, 76),
            diag_bar(cx - 120, cy + 70, cx + 120, cy - 70, 76),
        ]),
        "solid"
    )

    # # (numbersign)
    w = 460
    syms["numbersign"] = (
        w,
        unary_union([
            diag_bar(145, 0, 195, H, 76, (0, 0, w, H)),
            diag_bar(275, 0, 325, H, 76, (0, 0, w, H)),
            Polygon([(40, 445), (w - 30, 445), (w - 30, 525), (40, 525)]),
            Polygon([(20, 195), (w - 50, 195), (w - 50, 275), (20, 275)]),
        ]),
        "solid"
    )

    # % (percent)
    w = 480
    syms["percent"] = (
        w,
        unary_union([
            diag_bar(w - 60, H, 60, 0, 82, (0, 0, w, H)),
            chamfer_ring(30, H - 230, 210, H, 54, 30, 12),
            chamfer_ring(w - 210, 0, w - 30, 230, 54, 30, 12),
        ]),
        "solid"
    )

    # ^ (asciicircum)
    w = 380
    syms["asciicircum"] = (
        w,
        unary_union([
            diag_bar(45, 420, w / 2.0, H, 84, (0, 380, w, H)),
            diag_bar(w / 2.0, H, w - 45, 420, 84, (0, 380, w, H)),
        ]),
        "solid"
    )

    # ~ (asciitilde)
    w = 420
    syms["asciitilde"] = (
        w,
        Polygon([(35, 320), (135, 415), (285, 305), (385, 400),
                 (385, 310), (285, 215), (135, 325), (35, 230)]),
        "solid"
    )

    # $ (dollar)
    w = 450
    top_dl = chamfer_ring(0, 305, w, H - 55, 104, 48, 20)
    cut_dl1 = Polygon([(95, 395), (w + 10, 395), (w + 10, 485), (95, 485)])
    bot_dl = chamfer_ring(0, 55, w, 415, 104, 48, 20)
    cut_dl2 = Polygon([(-10, 235), (w - 95, 235), (w - 95, 325), (-10, 325)])
    bar_dl = Polygon([(w / 2.0 - 42, -30), (w / 2.0 - 42, H + 30), (w / 2.0 + 42, H + 30), (w / 2.0 + 42, -30)])
    syms["dollar"] = (w, unary_union([top_dl.difference(cut_dl1), bot_dl.difference(cut_dl2), bar_dl]), "outline")

    # @ (at)
    w = 500
    outer_at = chamfer_ring(0, 0, w, H, 82, 60, 28)
    cut_at = Polygon([(w - 180, 0), (w + 10, 0), (w + 10, 145), (w - 180, 145)])
    inner_at = chamfer_ring(135, 165, w - 110, H - 165, 76, 36, 16)
    syms["at"] = (w, unary_union([outer_at.difference(cut_at), inner_at]), "solid")

    # & (ampersand)
    w = 460
    top_amp = chamfer_ring(45, 365, 335, H, 92, 42, 18)
    bot_amp = chamfer_ring(0, 0, 365, 435, 96, 46, 20)
    cut_amp = Polygon([(300, 160), (420, 160), (420, 340), (300, 340)])
    leg_amp = diag_bar(155, 420, w - 20, 0, 96, (0, 0, w, H))
    syms["ampersand"] = (w, unary_union([top_amp, bot_amp.difference(cut_amp), leg_amp]), "outline")

    # Coding Ligature Glyphs (mapped to OpenType 'liga')
    # </> -> slash_less_greater.liga
    w = 760
    syms["tag_close.liga"] = (
        w,
        unary_union([
            diag_bar(210, 535, 40, 340, 82, (0, 0, w, H)),
            diag_bar(40, 340, 210, 145, 82, (0, 0, w, H)),
            diag_bar(465, 620, 295, 60, 82, (0, 0, w, H)),
            diag_bar(550, 535, w - 40, 340, 82, (0, 0, w, H)),
            diag_bar(w - 40, 340, 550, 145, 82, (0, 0, w, H)),
        ]),
        "solid"
    )

    # -> -> hyphen_greater.liga
    w = 580
    syms["arrow_right.liga"] = (
        w,
        unary_union([
            chamfer_rect(35, 295, w - 95, 385, 12),
            diag_bar(w - 230, 530, w - 35, 340, 86, (0, 0, w, H)),
            diag_bar(w - 35, 340, w - 230, 150, 86, (0, 0, w, H)),
        ]),
        "solid"
    )

    # => -> equal_greater.liga
    w = 580
    syms["fat_arrow.liga"] = (
        w,
        unary_union([
            chamfer_rect(35, 390, w - 140, 470, 10),
            chamfer_rect(35, 210, w - 140, 290, 10),
            diag_bar(w - 230, 540, w - 35, 340, 86, (0, 0, w, H)),
            diag_bar(w - 35, 340, w - 230, 140, 86, (0, 0, w, H)),
        ]),
        "solid"
    )

    # != -> exclam_equal.liga
    w = 520
    syms["not_equal.liga"] = (
        w,
        unary_union([
            chamfer_rect(35, 390, w - 35, 470, 12),
            chamfer_rect(35, 210, w - 35, 290, 12),
            diag_bar(w - 115, 595, 115, 85, 84, (0, 0, w, H)),
        ]),
        "solid"
    )

    # == -> equal_equal.liga
    w = 560
    syms["equal_equal.liga"] = (
        w,
        unary_union([
            chamfer_rect(35, 395, w - 35, 485, 14),
            chamfer_rect(35, 195, w - 35, 285, 14),
        ]),
        "outline"
    )

    return syms
