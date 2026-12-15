"""
Traces the reference design sheets in reference/ into font outlines.

For every glyph on a sheet the bright line art (outer contour line, main
outline, circuit traces, pads and nodes) is thresholded, traced with OpenCV
and simplified into polygons in font units. A solid silhouette is derived
as well (for the Solid family) by filling everything inside the main
outline except the counters.

Output: traced_glyphs.json  {glyph_name: {"w": advance_ink_width,
                                           "tech": [[ring, hole, ...], ...],
                                           "solid": [[ring, hole, ...], ...]}}

Run:  python tools/trace_reference.py
"""

import json
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "reference"
OUT = ROOT / "traced_glyphs.json"

UP = 4            # supersampling factor before thresholding
THRESH = 118      # brightness threshold for line art (max RGB channel)
EPS = 1.1         # polygon simplification tolerance (supersampled px)
PAD = 22          # px around the main outline that still belongs to a glyph


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def bright(img):
    return img.max(axis=2)


def detect(gray, roi, open_k=5, min_area=150):
    """Boxes (x, y, w, h) of glyphs, found from the thick main outline only."""
    y0, y1, x0, x1 = roi
    m = (gray > THRESH).astype(np.uint8)
    r = np.zeros_like(m)
    r[y0:y1, x0:x1] = m[y0:y1, x0:x1]
    op = cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((open_k, open_k), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(op)
    boxes = [list(map(int, st[i][:4])) for i in range(1, n) if st[i][4] > min_area]

    def inside(a, b, pad=8):
        return (a[0] >= b[0] - pad and a[1] >= b[1] - pad and
                a[0] + a[2] <= b[0] + b[2] + pad and a[1] + a[3] <= b[1] + b[3] + pad)

    boxes.sort(key=lambda b: -b[2] * b[3])
    keep = []
    for b in boxes:
        if not any(inside(b, k) for k in keep):
            keep.append(b)
    return keep


def union_box(bs):
    x0 = min(b[0] for b in bs); y0 = min(b[1] for b in bs)
    x1 = max(b[0] + b[2] for b in bs); y1 = max(b[1] + b[3] for b in bs)
    return [x0, y0, x1 - x0, y1 - y0]


def rows_sorted(boxes, row_gap=120):
    """Sort boxes into reading order using the box bottoms to form rows."""
    boxes = sorted(boxes, key=lambda b: b[1] + b[3])
    rows, cur = [], []
    for b in boxes:
        if cur and (b[1] + b[3]) - (cur[-1][1] + cur[-1][3]) > row_gap:
            rows.append(cur); cur = []
        cur.append(b)
    if cur:
        rows.append(cur)
    out = []
    for r in rows:
        out.append(sorted(r, key=lambda b: b[0]))
    return out


# ---------------------------------------------------------------------------
# Tracing
# ---------------------------------------------------------------------------

def glyph_mask(gray, box, others):
    """Supersampled binary mask of one glyph's line art, plus its crop origin."""
    x, y, w, h = box
    cx0, cy0 = max(0, x - PAD), max(0, y - PAD)
    cx1, cy1 = min(gray.shape[1], x + w + PAD), min(gray.shape[0], y + h + PAD)
    crop = gray[cy0:cy1, cx0:cx1].astype(np.float32)

    # Give each pixel to the nearest glyph box so touching neighbours separate.
    yy, xx = np.mgrid[cy0:cy1, cx0:cx1]

    def dist(b):
        bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
        dx = np.maximum(np.maximum(bx0 - xx, 0), xx - bx1)
        dy = np.maximum(np.maximum(by0 - yy, 0), yy - by1)
        return np.hypot(dx, dy)

    own = dist(box)
    keep = own <= PAD
    for o in others:
        if o is box:
            continue
        keep &= own <= dist(o)
    crop = np.where(keep, crop, 0)

    big = cv2.resize(crop, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    big = cv2.GaussianBlur(big, (0, 0), 1.2)
    mask = (big > THRESH).astype(np.uint8)
    # drop specks
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    for i in range(1, n):
        if st[i][4] < 60:
            mask[lab == i] = 0
    return mask, (cx0, cy0)


def solid_mask(mask, open_k, min_body=1500, min_counter=90):
    """Fill the glyph body: everything inside the main outline except counters.

    Thin details (traces, the outer contour line) are removed with an opening,
    leaving the thick outline bands. In the contour tree of the bands the glyph
    edge sits at depth 0, the band's inner edge at depth 1, the counter band's
    outer edge at depth 2 and the counter itself at depth 3, so the body is the
    depth-0 shapes minus the large depth-3 holes.
    """
    k = np.ones((open_k * UP, open_k * UP), np.uint8)
    band = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    cs, hier = cv2.findContours(band, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
    out = np.zeros_like(mask)
    if hier is None:
        return out
    hier = hier[0]

    def depth(i):
        d = 0
        while hier[i][3] != -1:
            i = hier[i][3]; d += 1
        return d

    min_body *= UP * UP
    min_counter *= UP * UP
    ds = [depth(i) for i in range(len(cs))]
    for i, c in enumerate(cs):
        if ds[i] % 4 == 0 and cv2.contourArea(c) > min_body:
            cv2.drawContours(out, cs, i, 1, thickness=cv2.FILLED)
    for i, c in enumerate(cs):
        if ds[i] % 4 == 3 and cv2.contourArea(c) > min_counter:
            cv2.drawContours(out, cs, i, 0, thickness=cv2.FILLED)
            cv2.drawContours(out, cs, i, 1, thickness=1)
    return out


def to_polys(mask, origin, scale, base_y, left_x):
    """Trace a mask into polygons (list of [exterior, holes...]) in font units."""
    cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return []
    hier = hier[0]
    ox, oy = origin

    def conv(c):
        c = cv2.approxPolyDP(c, EPS, True).reshape(-1, 2).astype(float)
        pts = []
        for px, py in c:
            X = ((ox + (px + 0.5) / UP) - left_x) * scale
            Y = (base_y - (oy + (py + 0.5) / UP)) * scale
            pts.append([round(X, 1), round(Y, 1)])
        return pts

    polys = []
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or len(c) < 3:
            continue
        ring = [conv(c)]
        j = hier[i][2]
        while j != -1:
            if len(cs[j]) >= 3:
                ring.append(conv(cs[j]))
            j = hier[j][0]
        polys.append(ring)
    return polys


def trace_sheet(path, roi, names, scale, baselines, open_k=5, solid_k=4, merge=None,
                min_area=150):
    """Trace one sheet.

    names     : glyph names in reading order
    scale     : font units per source pixel
    baselines : per-row baseline y (source px), or callable(box)->y
    merge     : optional function(list_of_rows) -> list of rows of boxes
    """
    img = cv2.imread(str(path))
    gray = bright(img)
    boxes = detect(gray, roi, open_k, min_area)
    if merge:
        boxes = merge(boxes)
    rows = rows_sorted(boxes)
    flat = [b for r in rows for b in r]
    if len(flat) != len(names):
        raise SystemExit(f"{path.name}: found {len(flat)} glyphs, expected {len(names)}: "
                         + str([[b for b in r] for r in rows]))
    out = {}
    i = 0
    for ri, r in enumerate(rows):
        for b in r:
            name = names[i]; i += 1
            mask, origin = glyph_mask(gray, b, flat)
            if baselines is None:
                base_y = float(np.median([bb[1] + bb[3] for bb in r]))
            else:
                base_y = baselines(ri, b) if callable(baselines) else baselines[ri]
            # ink extents (supersampled) -> left edge in source px
            ys, xs = np.nonzero(mask)
            left_x = origin[0] + xs.min() / UP
            right_x = origin[0] + (xs.max() + 1) / UP
            tech = to_polys(mask, origin, scale, base_y, left_x)
            sm = solid_mask(mask, solid_k)
            solid = to_polys(sm, origin, scale, base_y, left_x) if sm.any() else []
            out[name] = {"w": round((right_x - left_x) * scale, 1), "tech": tech, "solid": solid,
                         "box": b}
    return out


def merge_dots(boxes, small_h=90, max_gap=60):
    """Attach small parts (the dots of i and j) to the glyph body below them."""
    small = [b for b in boxes if b[3] < small_h]
    big = [b for b in boxes if b[3] >= small_h]
    for s in small:
        cx = s[0] + s[2] / 2
        cands = [b for b in big if b[0] - 10 <= cx <= b[0] + b[2] + 10 and
                 0 <= b[1] - (s[1] + s[3]) <= max_gap]
        if cands:
            t = min(cands, key=lambda b: b[1] - (s[1] + s[3]))
            big[big.index(t)] = union_box([t, s])
        else:
            big.append(s)

    def inside(a, b, pad=4):
        return (a is not b and a[0] >= b[0] - pad and a[1] >= b[1] - pad and
                a[0] + a[2] <= b[0] + b[2] + pad and a[1] + a[3] <= b[1] + b[3] + pad)
    return [b for b in big if not any(inside(b, o) for o in big)]


def trace_groups(path, groups, open_k=3, min_area=150):
    """Trace glyphs defined by regions on a sheet.

    groups: list of (name, (x0, y0, x1, y1), scale, baseline_y). Every detected
    part whose centre lies in the region belongs to that glyph.
    """
    img = cv2.imread(str(path))
    gray = bright(img)
    parts = detect(gray, (0, gray.shape[0], 0, gray.shape[1]), open_k, min_area)
    boxes = []
    for name, (x0, y0, x1, y1), sc, base in groups:
        mine = [b for b in parts if x0 <= b[0] + b[2] / 2 <= x1 and y0 <= b[1] + b[3] / 2 <= y1]
        if not mine:
            raise SystemExit(f"{path.name}: no parts found for {name}")
        boxes.append(union_box(mine))
    out = {}
    for (name, _, sc, base), b in zip(groups, boxes):
        mask, origin = glyph_mask(gray, b, boxes)
        ys, xs = np.nonzero(mask)
        left_x = origin[0] + xs.min() / UP
        right_x = origin[0] + (xs.max() + 1) / UP
        tech = to_polys(mask, origin, sc, base, left_x)
        sm = solid_mask(mask, 2 if sc > 6 else 3, min_body=200, min_counter=15)
        solid = to_polys(sm, origin, sc, base, left_x) if sm.any() else []
        out[name] = {"w": round((right_x - left_x) * sc, 1), "tech": tech, "solid": solid, "box": b}
    return out


S_SYM = 720.0 / 194.0     # '!' and '#' are cap height on the symbols sheet
S_LIG = S_SYM * 2.26      # ligature row is drawn smaller: scale so its "!" matches row 1
S_ICON = 640.0 / 114.0    # icons about 640 units tall

SYMBOL_GROUPS = [
    # row 1, baseline 759
    ("exclam", (155, 550, 220, 770), S_SYM, 759),
    ("at", (240, 550, 435, 770), S_SYM, 759),
    ("numbersign", (450, 550, 605, 770), S_SYM, 759),
    ("dollar", (625, 540, 755, 785), S_SYM, 759),
    ("percent", (775, 555, 955, 770), S_SYM, 759),
    ("asciicircum", (970, 555, 1092, 660), S_SYM, 759),
    ("ampersand", (1110, 555, 1275, 770), S_SYM, 759),
    ("asterisk", (1280, 555, 1390, 665), S_SYM, 759),
    ("parenleft", (1415, 545, 1490, 780), S_SYM, 759),
    ("parenright", (1520, 545, 1595, 780), S_SYM, 759),
    # row 2, baseline chosen so brackets centre on the cap height
    ("underscore", (150, 1080, 285, 1130), S_SYM, 1110),
    ("plus", (305, 940, 440, 1085), S_SYM, 1110),
    ("hyphen", (478, 985, 580, 1040), S_SYM, 1110),
    ("equal", (620, 955, 745, 1065), S_SYM, 1110),
    ("braceleft", (795, 890, 890, 1130), S_SYM, 1110),
    ("braceright", (940, 890, 1035, 1130), S_SYM, 1110),
    ("bracketleft", (1090, 890, 1170, 1130), S_SYM, 1110),
    ("bracketright", (1220, 890, 1298, 1130), S_SYM, 1110),
    ("bar", (1370, 885, 1420, 1135), S_SYM, 1110),
    ("backslash", (1478, 890, 1600, 1130), S_SYM, 1110),
    # row 3, baseline 1467
    ("colon", (158, 1310, 212, 1472), S_SYM, 1467),
    ("semicolon", (255, 1310, 310, 1500), S_SYM, 1467),
    ("quotedbl", (350, 1255, 458, 1340), S_SYM, 1467),
    ("quotesingle", (490, 1255, 545, 1340), S_SYM, 1467),
    ("less", (578, 1295, 692, 1450), S_SYM, 1467),
    ("greater", (732, 1295, 845, 1450), S_SYM, 1467),
    ("comma", (884, 1415, 938, 1500), S_SYM, 1467),
    ("period", (980, 1415, 1036, 1472), S_SYM, 1467),
    ("question", (1070, 1255, 1198, 1472), S_SYM, 1467),
    ("slash", (1222, 1255, 1345, 1480), S_SYM, 1467),
    ("asciitilde", (1368, 1340, 1508, 1405), S_SYM, 1467),
    ("grave", (1520, 1255, 1595, 1315), S_SYM, 1467),
    # row 4: code ligatures, baseline 1746
    ("lig_tag", (155, 1650, 308, 1760), S_LIG, 1746),
    ("lig_neq", (335, 1655, 420, 1745), S_LIG, 1746),
    ("lig_eqeq", (446, 1680, 560, 1730), S_LIG, 1746),
    ("lig_eqgt", (585, 1670, 695, 1742), S_LIG, 1746),
    ("lig_arrow", (716, 1670, 815, 1742), S_LIG, 1746),
    ("lig_plusplus", (836, 1670, 958, 1740), S_LIG, 1746),
    ("lig_minusminus", (980, 1695, 1075, 1718), S_LIG, 1746),
    ("lig_andand", (1100, 1655, 1238, 1755), S_LIG, 1746),
    ("lig_oror", (1268, 1645, 1322, 1766), S_LIG, 1746),
    ("lig_pluseq", (1350, 1670, 1468, 1740), S_LIG, 1746),
    ("lig_minuseq", (1492, 1680, 1596, 1730), S_LIG, 1746),
    # row 5: icons, baseline 2080
    ("icon_command", (155, 1955, 280, 2085), S_ICON, 2080),
    ("icon_terminal", (310, 1970, 432, 2075), S_ICON, 2080),
    ("icon_gear", (456, 1955, 587, 2087), S_ICON, 2080),
    ("icon_bolt", (612, 1948, 707, 2095), S_ICON, 2080),
    ("icon_hexagon", (734, 1950, 860, 2090), S_ICON, 2080),
    ("icon_key", (885, 1956, 1012, 2085), S_ICON, 2080),
    ("icon_option", (1039, 1968, 1159, 2074), S_ICON, 2080),
    ("icon_branch", (1192, 1955, 1294, 2087), S_ICON, 2080),
    ("icon_chip", (1318, 1955, 1449, 2086), S_ICON, 2080),
    ("icon_star", (1472, 1958, 1597, 2081), S_ICON, 2080),
]


# ---------------------------------------------------------------------------
# Sheets
# ---------------------------------------------------------------------------

def main():
    glyphs = {}

    # Uppercase: cap height 268 px -> 720 units; baseline = bottom of outline boxes.
    uc_scale = 720.0 / 268.0
    uc_names = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    uc = trace_sheet(REF / "uppercase.jpg", (460, 2200, 120, 1620), uc_names, uc_scale, None)
    print("uppercase:", len(uc))
    glyphs.update(uc)

    # Lowercase: same drawing scale as the uppercase sheet (ascender ~740 units).
    lc_names = [chr(c) for c in range(ord("a"), ord("z") + 1)]
    lc = trace_sheet(REF / "lowercase.jpg", (440, 2200, 120, 1640), lc_names, uc_scale, None,
                     merge=merge_dots)
    print("lowercase:", len(lc))
    glyphs.update(lc)

    sym = trace_groups(REF / "symbols.jpg", SYMBOL_GROUPS)
    print("symbols, ligatures, icons:", len(sym))
    glyphs.update(sym)
    OUT.write_text(json.dumps(glyphs))


if __name__ == "__main__":
    main()
