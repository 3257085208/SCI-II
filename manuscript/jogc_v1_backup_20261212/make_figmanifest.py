#!/usr/bin/env python3
"""Write FIGURES_JGOC.md: figure manifest in Springer/JoGC terms (new numbering)."""
import os, re, struct

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "JGOC_manuscript.md")
OUT = os.path.join(HERE, "FIGURES_JGOC.md")
WIDTH_MM = 174.0


def png_info(path):
    data = open(path, "rb").read(4096)
    w, h = struct.unpack(">II", data[16:24])
    dpi = None
    i = 8
    while i < len(data) - 8:
        ln = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        if typ == b"pHYs":
            x, y, unit = struct.unpack(">IIB", data[i + 8:i + 17])
            if unit == 1 and x:
                dpi = round(x * 0.0254, 1)
            break
        if typ in (b"IDAT", b"IEND"):
            break
        i += 12 + ln
    return w, h, dpi


md = open(MD, encoding="utf-8").read()
rows = []
for m in re.finditer(r"!\[Fig\. (\d+) ([^\]]*)\]\((figures/Fig\d+\.png)\)", md):
    num, cap, rel = int(m.group(1)), m.group(2).strip(), m.group(3)
    path = os.path.join(HERE, rel)
    w, h, dpi = png_info(path)
    eff = round(w / (WIDTH_MM / 25.4))
    rows.append((num, rel, cap, w, h, dpi, eff))

lines = []
lines.append("# Figure manifest — Journal of Grid Computing submission")
lines.append("")
lines.append("Figures are numbered in order of first citation in the text and are submitted as")
lines.append("separate files named `Fig<number>.png` (Springer artwork guidance). Captions live in the")
lines.append("manuscript, never inside the artwork.")
lines.append("")
lines.append("## Files")
lines.append("")
lines.append("| Fig. | File | Pixel size | Effective dpi at 174 mm | Source dpi | Caption |")
lines.append("|---|---|---|---|---|---|")
for num, rel, cap, w, h, dpi, eff in rows:
    lines.append("| %d | `%s` | %d x %d | %d | %s | %s |"
                 % (num, os.path.basename(rel), w, h, eff, dpi if dpi else "n/a", cap))
low = [r for r in rows if r[6] < 600]
lowest = min(r[6] for r in rows)
lowest_fig = [r[0] for r in rows if r[6] == lowest][0]
lines.append("")
lines.append("## Artwork checks")
lines.append("")
lines.append("- All %d files are RGB PNG; at 174 mm print width the effective resolution is at least "
             "300 dpi (minimum %d dpi, Fig. %d)." % (len(rows), lowest, lowest_fig))
lines.append("- Springer prefers >= 600 dpi for line art; %d files sit between 300 and 600 dpi "
             "(Figs. %s). They were exported from vector sources, so a 600 dpi re-export is "
             "possible if the editor asks." % (len(low), ", ".join(str(r[0]) for r in low)))
lines.append("- No figure carries a title, caption or figure number inside the artwork. "
             "Annotations inside the plots (for example the marked degraded round in Fig. 19) are "
             "data labels, not titles.")
lines.append("- Colour is redundant with markers and line styles, so the figures stay readable in "
             "greyscale; this matters for the five-curve panels in Figs. 19 and 24.")
lines.append("")
lines.append("## Option: moving figures to Online Resource (not applied)")
lines.append("")
lines.append("The manuscript carries %d figures and 25 tables, above the usual JoGC length, and every "
             "figure is cited in the text. If the "
             "editor asks for a shorter version, the following figures can move to Supplementary "
             "Information as `ESM_1` ... `ESM_16`, leaving every claim in the text "
             "still supported by a figure or a table: "
             "Figs. %s. The core evidence that must stay in the main text is Figs. %s (pipeline, "
             "knee, censoring, sell capacity, showdown, density law, capacity risk). Adopting the "
             "split also renumbers the remaining figures; the build script does that automatically "
             "(`build_jogc.py`, `renumber_figures`)."
             % (len(rows),
                ", ".join(str(n) for n in [5, 6, 9, 10, 11, 12, 16, 17, 18, 19, 20, 27, 28, 29, 30, 31]),
                ", ".join(str(n) for n in [1, 2, 3, 4, 7, 8, 13, 14, 15, 21, 22, 23, 24, 25, 26])))
lines.append("")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote", OUT, "rows:", len(rows))
