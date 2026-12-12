#!/usr/bin/env python3
"""Consistency check for the JoGC package (markdown + LaTeX + PDF)."""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "JGOC_manuscript.md")
PDF = os.path.join(HERE, "main.pdf")

md = open(MD, encoding="utf-8").read()
problems, notes = [], []

# --- headings -------------------------------------------------------------
heads = [(len(m.group(1)), m.group(2).strip()) for m in re.finditer(r"^(#{1,4}) (.+)$", md, re.M)]
numbered = [(lvl, t) for lvl, t in heads if re.match(r"^(\d+(\.\d+)*|[A-Z]\.\d+|Appendix A) ", t)]
if any(lvl > 3 for lvl, _ in heads if re.match(r"^\d", _ or "")):
    problems.append("heading deeper than level 3")
bad_level = []
for i, (lvl, t) in enumerate(heads):
    m = re.match(r"^(\d+(?:\.\d+)*) ", t)
    if not m:
        continue
    depth = m.group(1).count(".") + 1
    if depth != lvl:
        bad_level.append((lvl, t[:50], depth))
for b in bad_level:
    problems.append("heading level %d but number depth %d: %s" % (b[0], b[2], b[1]))

# --- tables and figures ---------------------------------------------------
caps = [int(x) for x in re.findall(r"^\*\*Table (\d+)\*\*", md, re.M)]
if caps != list(range(1, len(caps) + 1)):
    problems.append("table captions out of order: %s" % caps)
figs = [int(x) for x in re.findall(r"\]\(figures/Fig(\d+)\.png\)", md)]
if figs != list(range(1, len(figs) + 1)):
    problems.append("figures out of order: %s" % figs)
notes.append("tables: %d, figures: %d" % (len(caps), len(figs)))

# every figure / table referenced in the prose?
body = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", md)
def referenced(pattern, text):
    seen = set()
    for m in re.finditer(pattern, text):
        for part in re.split(r"\s*,\s*|\s+and\s+", m.group(1)):
            r = re.match(r"^(\d+)\s*[-\u2013]\s*(\d+)$", part.strip())
            if r:
                seen.update(range(int(r.group(1)), int(r.group(2)) + 1))
            elif part.strip().isdigit():
                seen.add(int(part.strip()))
    return seen


figrefs = referenced(r"(?:Fig\.|Figs\.)\s*(\d+(?:\s*(?:[,\u2013-]|and)\s*\d+)*)", body)
for n in range(1, len(figs) + 1):
    if n not in figrefs:
        problems.append("figure %d never referenced in prose" % n)
for n in range(1, len(caps) + 1):
    if not re.search(r"Table\s*%d\b" % n, body):
        problems.append("table %d never referenced in prose" % n)

# --- cross references -----------------------------------------------------
for m in re.finditer(r"(?:Fig\.|Figs\.)\s*([0-9,\s-]+)", body):
    for num in re.findall(r"\d+", m.group(1)):
        if int(num) > len(figs):
            problems.append("reference to Fig. %s but only %d figures" % (num, len(figs)))
for m in re.finditer(r"Table\s*(\d+)", body):
    if int(m.group(1)) > len(caps):
        problems.append("reference to Table %s but only %d tables" % (m.group(1), len(caps)))

# --- citations ------------------------------------------------------------
keys = re.findall(r"@\w+\{([^,]+),", open(os.path.join(HERE, "references.bib"), encoding="utf-8").read())
cites = set()
for m in re.finditer(r"\[(\d+(?:\s*[,\u2013-]\s*\d+)*)\]", body):
    batch = set()
    for part in re.split(r"\s*,\s*", m.group(1)):
        r = re.match(r"^(\d+)\s*[-\u2013]\s*(\d+)$", part)
        if r:
            batch.update(range(int(r.group(1)), int(r.group(2)) + 1))
        elif part.isdigit():
            batch.add(int(part))
    if batch and max(batch) <= len(keys):
        cites.update(batch)
over = [c for c in cites if c > len(keys)]
if over:
    problems.append("citations beyond the reference list: %s" % sorted(over))
notes.append("citations: %d distinct, %d reference entries" % (len(cites), len(keys)))

# --- front matter ---------------------------------------------------------
abs_m = re.search(r"## Abstract\n\n(.+?)\n\n", md, re.S)
aw = len(abs_m.group(1).split()) if abs_m else 0
if not (150 <= aw <= 250):
    problems.append("abstract has %d words (Springer asks 150-250)" % aw)
kw = re.search(r"\*\*Keywords:\*\* (.+)", md)
kwn = len([k for k in kw.group(1).split(";") if k.strip()]) if kw else 0
if not (4 <= kwn <= 6):
    problems.append("keywords: %d (Springer asks 4-6)" % kwn)
notes.append("abstract words: %d, keywords: %d" % (aw, kwn))

# --- PDF numbering vs markdown -------------------------------------------
if os.path.exists(PDF):
    txt = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True).stdout
    lines = [l.strip() for l in txt.split("\n")]
    pdf_heads = []
    for l in lines:
        m = re.match(r"^(\d+(?:\.\d+){0,2})\s+([A-Z].*)$", l)
        if m and len(l) < 130:
            pdf_heads.append((m.group(1), m.group(2)[:40]))
    md_nums = [t.split(" ")[0] for _, t in heads if re.match(r"^\d", t)]
    pdf_nums = [n for n, _ in pdf_heads]
    missing = [n for n in md_nums if n not in pdf_nums]
    if missing:
        problems.append("numbers missing from the PDF: %s" % missing[:10])
    notes.append("pdf headings detected: %d (markdown numbered: %d)" % (len(pdf_nums), len(md_nums)))
    pages = txt.count("\f")
    notes.append("pdf pages: %d" % pages)
    if "???" in txt or "??" in txt:
        problems.append("unresolved references (??) in the PDF")
else:
    notes.append("pdf not built yet")

print("NOTES")
for n in notes:
    print("  -", n)
print("PROBLEMS" if problems else "PROBLEMS: none")
for p in problems:
    print("  !", p)
sys.exit(1 if problems else 0)
