"""
Renders a visual specimen sheet PNG using the built JerseyTech-Regular.ttf font
for visual inspection.
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def render_specimen():
    font_path = "dist/JerseyTech-Regular.ttf"
    W, H = 1400, 1800
    bg = (10, 24, 34)
    cyan = (90, 215, 250)
    white = (240, 248, 255)
    muted = (120, 175, 200)

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(font_path, 68)
    f_lg = ImageFont.truetype(font_path, 76)
    f_md = ImageFont.truetype(font_path, 56)
    f_sm = ImageFont.truetype(font_path, 42)
    f_lbl = ImageFont.load_default()

    y = 50
    draw.text((60, y), "JERSEY TECH FONT", font=f_title, fill=white)
    y += 110

    sections = [
        ("UPPERCASE A-Z", f_lg, cyan, [
            "A B C D E F G",
            "H I J K L M N",
            "O P Q R S T U",
            "V W X Y Z",
        ], 96),
        ("LOWERCASE a-z", f_lg, cyan, [
            "a b c d e f g",
            "h i j k l m n",
            "o p q r s t u",
            "v w x y z",
        ], 96),
        ("NUMERALS 0-9", f_lg, cyan, [
            "0 1 2 3 4 5 6 7 8 9",
        ], 100),
        ("SYMBOLS & OPERATORS", f_md, white, [
            "! @ # $ % ^ & * ( ) _ + - =",
            "[ ] { } ; : ' \" , . < > / ? | \\ ~ `",
            "</> != == => -> ++ -- && ||",
        ], 78),
        ("SAMPLE TEXT", f_sm, white, [
            "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG",
            "code // build // run - version 1.0",
        ], 65),
    ]

    for title, font, color, lines, step in sections:
        draw.text((60, y), title, font=f_lbl, fill=muted)
        y += 28
        for line in lines:
            draw.text((60, y), line, font=font, fill=color)
            y += step
        y += 24

    out = Path("dist/specimen_preview.png")
    img.save(out)
    print(f"Saved {out}")


if __name__ == "__main__":
    render_specimen()
