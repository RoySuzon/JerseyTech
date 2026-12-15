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
| `dist/JerseyTech-Solid.otf` / `.ttf` | Solid jersey silhouettes |

### Character set

- Uppercase `A–Z`, lowercase `a–z`
- Numerals `0–9` (double-line jersey numbers, slashed zero)
- Symbols and punctuation: ``! @ # $ % ^ & * ( ) _ + - = [ ] { } ; : ' " , . < > / ? | \ ~ ` ``
- Arrow `→` (U+2192); `->` becomes `→` through the `liga` feature

## Building from source

Requires Python 3.10+.

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt

python build_font.py          # writes the fonts to dist/
python render_specimen.py     # writes dist/specimen.png
```

## How it works

- `glyph_data.py` describes every glyph as stroke skeletons (centre-lines with a width).
  The solid silhouette is the union of the buffered strokes. The tech style draws the
  silhouette's outline and runs circuit traces along the same centre-lines, so the traces
  always sit in the middle of each stroke.
- `build_font.py` turns the geometry into TrueType (`glyf`) and OpenType CFF outlines
  with fontTools and builds both the Regular and Solid families.
- `render_specimen.py` renders the poster specimen sheet and the 01–10 jersey number sheet.

## Metrics

1000 UPM · cap height 720 · x-height 510 · ascender 740 · descender −210

## License

Jersey Tech is licensed under the [SIL Open Font License, Version 1.1](OFL.txt).
You can use, modify and redistribute the fonts freely, including in commercial work;
the fonts just can't be sold on their own.
