"""
Renders dist/specimen.png: a poster-style specimen sheet (same layout as the
design reference) drawn with the built Jersey Tech fonts.
"""

import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TECH = "dist/JerseyTech-Regular.ttf"
SOLID = "dist/JerseyTech-Solid.ttf"
UI_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
UI_REG = "C:/Windows/Fonts/segoeui.ttf"

W, H = 1752, 2336
CYAN = (92, 205, 240)
CYAN_DIM = (40, 110, 140)
WHITE = (245, 250, 255)
MUTED = (165, 190, 205)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)


def background():
    img = Image.new("RGB", (W, H))
    px = img.load()
    cx, cy = W * 0.5, H * 0.55
    for y in range(H):
        for x in range(0, W):
            d = (((x - cx) / W) ** 2 + ((y - cy) / H) ** 2) ** 0.5
            k = max(0.0, 1.0 - d * 1.6)
            px[x, y] = (int(8 + 14 * k), int(22 + 30 * k), int(32 + 38 * k))
    return img


def circuit_decor(d):
    rnd = random.Random(7)
    col = (32, 78, 98)
    # top-right board traces
    for i in range(9):
        x = 1290 + i * 42
        y0 = 0
        y1 = 120 + rnd.randint(0, 160)
        x2 = x + rnd.choice([-1, 1]) * rnd.randint(30, 90)
        d.line([(x, y0), (x, y1), (x2, y1 + 60), (x2, y1 + 260)], fill=col, width=3)
        d.ellipse([x2 - 7, y1 + 253, x2 + 7, y1 + 267], outline=col, width=3)
    for i in range(6):
        y = 70 + i * 26
        d.line([(1600, y), (W, y)], fill=col, width=3)
    # left side traces
    for i in range(5):
        y = 1500 + i * 70
        d.line([(0, y), (40 + i * 10, y), (40 + i * 10, y + 300)], fill=col, width=3)
    # bottom traces
    for i in range(5):
        x = 140 + i * 18
        d.line([(x, H), (x, H - 90)], fill=col, width=3)
    d.line([(880, H - 60), (880, H)], fill=col, width=3)
    d.line([(850, H - 60), (910, H - 60)], fill=col, width=3)
    # crosshairs
    for (x, y) in [(50, 1170), (W - 50, 1170)]:
        d.line([(x - 30, y), (x + 30, y)], fill=col, width=3)
        d.line([(x, y - 40), (x, y + 40)], fill=col, width=3)


def glow_text(base, xy, text, fnt, fill, glow=CYAN, radius=7, strength=1.0, anchor="la"):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text(xy, text, font=fnt, fill=glow + (int(200 * strength),), anchor=anchor)
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    base.alpha_composite(layer)
    ImageDraw.Draw(base).text(xy, text, font=fnt, fill=fill, anchor=anchor)


def section_tag(base, x, y, label, line_end):
    d = ImageDraw.Draw(base)
    f = font(UI_BOLD, 31)
    tw = d.textlength(label, font=f)
    w, h = tw + 46, 58
    poly = [(x, y), (x + w, y), (x + w, y + h - 14), (x + w - 14, y + h), (x, y + h)]
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).polygon(poly, outline=CYAN + (255,), width=6)
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(8)))
    d.polygon(poly, fill=(14, 46, 62), outline=CYAN, width=3)
    d.text((x + 23, y + h / 2), label, font=f, fill=WHITE, anchor="lm")
    d.line([(x + w, y + h / 2), (line_end, y + h / 2)], fill=CYAN_DIM, width=2)
    d.rectangle([line_end - 5, y + h / 2 - 5, line_end + 5, y + h / 2 + 5], fill=CYAN_DIM)


def glyph_row(base, chars, fnt, x0, x1, y, anchor="ls"):
    """Spread characters evenly between x0 and x1 (centred in cells)."""
    n = len(chars)
    cell = (x1 - x0) / n
    for i, ch in enumerate(chars):
        cx = x0 + cell * (i + 0.5)
        glow_text(base, (cx, y), ch, fnt, CYAN, anchor="ms", radius=6, strength=0.55)


def render_specimen(out="dist/specimen.png"):
    base = background().convert("RGBA")
    d = ImageDraw.Draw(base)
    circuit_decor(d)

    # frame
    d.rectangle([72, 525, W - 72, H - 50], outline=CYAN_DIM, width=2)

    # titles
    d.text((W / 2, 230), "JERSEY TECH FONT SPECIMEN", font=font(UI_BOLD, 96), fill=WHITE, anchor="mm")
    d.text((W / 2, 315), "COMPLETE CHARACTER & GLYPH SET \u25aa TECH & SOFTWARE ENGINEER STYLE",
           font=font(UI_BOLD, 38), fill=WHITE, anchor="mm")
    d.line([(160, 360), (W - 160, 360)], fill=CYAN_DIM, width=2)
    d.text((W / 2, 400), "TYPEFACE DEVELOPMENT SHEET \u25aa GLYPH METRICS & CHARACTER SPECIFICATION",
           font=font(UI_REG, 29), fill=MUTED, anchor="mm")

    # letters
    section_tag(base, 125, 492, "UPPERCASE (A\u2013Z)", 835)
    section_tag(base, 915, 492, "LOWERCASE (a\u2013z)", 1625)
    d.line([(876, 600), (876, 1165)], fill=CYAN_DIM, width=2)
    f_uc = font(TECH, 132)
    f_lc = font(TECH, 130)
    uc = ["ABCDEFG", "HIJKLMN", "OPQRSTU", "VWXYZ"]
    lc = ["abcdefg", "hijklmn", "opqrstu", "vwxyz"]
    for i, (u, l) in enumerate(zip(uc, lc)):
        y = 712 + i * 150
        glyph_row(base, u, f_uc, 135, 135 + 690 * len(u) / 7, y)
        glyph_row(base, l, f_lc, 925, 925 + 690 * len(l) / 7, y)

    # numerals
    section_tag(base, 125, 1250, "NUMERALS (0\u20139 & 01\u201310)", 1625)
    glyph_row(base, "0123456789", font(TECH, 205), 135, 1625, 1500)
    ftag = font(UI_BOLD, 30)
    for i in range(10):
        x = 145 + i * 67
        d.rounded_rectangle([x, 1528, x + 54, 1570], radius=8, fill=(14, 40, 54), outline=CYAN, width=2)
        d.text((x + 27, 1549), f"{i + 1:02d}", font=ftag, fill=WHITE, anchor="mm")

    # symbols
    section_tag(base, 125, 1632, "SYMBOLS, PUNCTUATION & OPERATORS", 1625)
    f_sym = font(SOLID, 82)
    syms = list("!@#$%^&*()") + [" "] + list("_+-=[]{};:'\",.<>/?|\\~`")
    n = len(syms)
    for i, ch in enumerate(syms):
        d.text((150 + (1600 - 150) * (i + 0.5) / n, 1800), ch, font=f_sym, fill=WHITE, anchor="ms")
    ops = ["</>", "!=", "==", "=>", "\u2192", "++", "--", "&&", "||", "+=", "-=", "//", "*", "#"]
    for i, op in enumerate(ops):
        d.text((150 + (1600 - 150) * (i + 0.5) / len(ops), 1910), op, font=f_sym, fill=WHITE, anchor="ms")

    # sample
    section_tag(base, 125, 1975, "TYPOGRAPHY DISPLAY & SAMPLE", 1625)
    f_sample = font(SOLID, 72)
    sample = "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG"
    tw = d.textlength(sample, font=f_sample)
    scale = min(1.0, 1400 / tw)
    f_sample = font(SOLID, int(72 * scale))
    d.text((150, 2135), sample, font=f_sample, fill=WHITE, anchor="ls")
    d.line([(130, 2135), (1625, 2135)], fill=CYAN_DIM, width=1)
    cap = int(72 * scale * 0.72)
    d.line([(130, 2135 - cap), (1625, 2135 - cap)], fill=CYAN_DIM, width=1)
    d.text((W - 135, 2070), "Glyph Counters", font=font(UI_REG, 20), fill=MUTED, anchor="rs")
    d.text((W - 135, 2165), "Baseline/Cap-height", font=font(UI_REG, 20), fill=MUTED, anchor="rs")
    d.text((150, 2200), "CODE // BUILD // RUN \u2014 VERSION 1.1", font=font(UI_BOLD, 38), fill=WHITE, anchor="ls")
    d.text((150, 2250), "DESIGNED FOR ATHLETIC & TECH APPAREL \u25aa OPEN TYPE (.OTF / .TTF)",
           font=font(UI_REG, 28), fill=MUTED, anchor="ls")

    base.convert("RGB").save(out)
    print(f"Saved {out}")


def render_numbers(out="dist/numbers.png"):
    """Jersey number sheet: 01-10 in a 3-column grid."""
    global W, H
    W0, H0 = W, H
    W, H = 1296, 1728
    base = background().convert("RGBA")
    d = ImageDraw.Draw(base)
    circuit_decor(d)
    d.text((W / 2, 160), "JERSEY NUMBER DESIGN", font=font(UI_BOLD, 76), fill=WHITE, anchor="mm")
    d.text((W / 2, 235), "TECH & SOFTWARE ENGINEER STYLE (01\u201310)", font=font(UI_REG, 40),
           fill=WHITE, anchor="mm")
    f = font(TECH, 330)
    for i in range(10):
        col, row = i % 3, i // 3
        cx = 260 + col * 388
        y = 610 + row * 330
        glow_text(base, (cx, y), f"{i + 1:02d}", f, CYAN, radius=9, strength=0.6, anchor="ms")
    base.convert("RGB").save(out)
    W, H = W0, H0
    print(f"Saved {out}")


if __name__ == "__main__":
    render_specimen()
    render_numbers()
