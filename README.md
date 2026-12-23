# Jersey Tech

An athletic jersey block typeface with a circuit-board inline: every stroke carries a
centre trace with via nodes, chip pads, coils and tick bars. Built for athletic and tech
apparel, posters and developer-themed branding.

![Specimen](dist/specimen.png)

![Jersey numbers 01-10](dist/numbers.png)

## Fonts

| File | Style |
|---|---|
| `dist/JerseyTech-Regular.otf` / `.ttf` | Circuit-board inline style |
| `dist/JerseyTech-Light.otf` / `.ttf` | Circuit-board style with thinner lines |
| `dist/JerseyTech-Solid.otf` / `.ttf` | Solid jersey silhouettes |
| `dist/JerseyTech-SolidLight.otf` / `.ttf` | Solid jersey letters with thin strokes |
| `dist/JerseyTech-Outline.otf` / `.ttf` | Hollow outline of the solid letters |
| `dist/JerseyTech-Fill.otf` / `.ttf` | Solid letters with the circuit design cut out (transparent) |

### Character set

- Uppercase `A–Z`, lowercase `a–z`
- Numerals `0–9` (double-line jersey numbers, slashed zero)
- Symbols and punctuation: ``! @ # $ % ^ & * ( ) _ + - = [ ] { } ; : ' " , . < > / ? | \ ~ ` ``
- Code ligatures (`liga` feature): `</>` `!=` `==` `=>` `->` `++` `--` `&&` `||` `+=` `-=`
- Arrow `→` (U+2192)
- Icons: `⌘` U+2318, `⚙` U+2699, `⚡` U+26A1, `⬡` U+2B21, `🔑` U+1F511, `⌥` U+2325,
  `★` U+2605, plus terminal `>_` U+E000, git branch U+E001 and chip U+E002 (Private Use Area)

## Building from source

Requires Python 3.10+.

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt

python build_font.py          # writes the fonts to dist/

# only needed after changing a reference sheet in reference/
pip install opencv-python-headless==5.1.0.95
python tools/trace_reference.py   # rewrites traced_glyphs.json
python render_specimen.py     # writes dist/specimen.png
```

## How it works

- `reference/` holds the design sheets. `tools/trace_reference.py` traces every glyph on
  them (letters, symbols, ligatures and icons) into vector outlines and saves them to
  `traced_glyphs.json`. It saves two versions of each glyph: the full circuit-board drawing,
  and a solid silhouette with the counters cut out.
- `glyph_data.py` holds the numerals as outlines measured from the jersey number sheet.
- `build_font.py` turns the geometry into TrueType (`glyf`) and OpenType CFF outlines
  with fontTools and builds all six styles. Light, Solid Light and Outline are made from
  Regular and Solid by thinning the outlines; Fill cuts the Regular drawing out of the Solid letter.
- `render_specimen.py` renders the poster specimen sheet and the 01–10 jersey number sheet.

## Metrics

1000 UPM · cap height 720 · x-height 564 · ascender 900 · descender −260

## License

Jersey Tech is licensed under the [SIL Open Font License, Version 1.1](OFL.txt).
You can use, modify and redistribute the fonts freely, including in commercial work;
the fonts just can't be sold on their own.
