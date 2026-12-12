# Journal of Grid Computing submission package

Journal: **Journal of Grid Computing** (Springer, hybrid; "From Grids to Cloud Federations").
Manuscript: *Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts* — Kaixiang Nie.

The body lives in `source/body.md`. Version 2 of the manuscript (24 pages, 9 figures, 9 tables) was
rewritten for the resubmission: the previous 49-page text was restructured and shortened, italic
emphasis and run-in italic headings were removed, the formal proofs moved to a compact appendix, and a
new interventional section on phase arrangement was added. See `REVISION_NOTES.md` for the point-by-point
response to the editor's decision. No number, claim or experiment was changed. `build_jogc.py`
falls back to `../submission/JNSM_manuscript.md` if that file is absent, so the JNSM original is still
recoverable as the origin of every sentence.

## What to upload

| File | Role |
|---|---|
| `JGOC_manuscript.docx` | **primary submission file** (Word, editable, 9 real tables, 9 embedded figures) |
| `main.tex` + `figures/` + `references.bib` | LaTeX route, compiles to `main.pdf` |
| `main.pdf` | typeset copy for review (24 pages) |
| `Cover_Letter_JGOC.md` | cover letter |
| `Declarations_JGOC.md` | statements for the submission interface |
| `FIGURES_JGOC.md` | figure manifest, artwork checks, optional Online-Resource split |
| `SUBMISSION_CHECKLIST_JGOC.md` | guideline-by-guideline compliance table and pre-submit steps |

## Build

```
python3 build_jogc.py          # front matter + body -> JGOC_manuscript.md + main.tex
python3 make_docx_jogc.py      # -> JGOC_manuscript.docx
python3 make_figmanifest.py    # -> FIGURES_JGOC.md
python3 check_jogc.py          # consistency gate (headings, figure/table order, citations, abstract)
tectonic -X compile main.tex   # -> main.pdf   (or pdflatex twice)
```

`build_jogc.py` is deterministic: it reads the JNSM source, applies the journal house style, and
writes both the markdown and the LaTeX from the same text, so the DOCX and the PDF cannot drift.

## Layout

```
00_frontmatter.md      title, author, abstract, keywords, MSC
source/body.md         edited body text (the authoritative manuscript content)
references.bib         22 BibTeX entries
references_springer.md Springer Basic reference list + number/key map
md2tex.py              markdown -> LaTeX renderer used by the build
build_jogc.py          assembly + house style + figure renumbering
make_docx_jogc.py      DOCX builder (parameterised copy of ../make_docx.py)
make_figmanifest.py    figure manifest
check_jogc.py          consistency gate
figures/Fig1..Fig31    artwork, named per Springer guidance
build_report.txt       build statistics + figure renumbering map
```

## Figure numbering

Springer asks that figures be cited in consecutive order. The original manuscript cited Fig. 17 before
Fig. 3, so the build renumbers every figure by first citation and rewrites every mention, caption and
file name. The map (old -> new) is in `build_report.txt`; the short version:

```
1-2: unchanged      3->5  4->6  5->7  6->9  7->11 8->12 9->10 10->16 11->13 12->14 13->18
14->21 15->22 16->23 17->3 18->8 19->17 20->15 21->25 22->27 23->29 24->30 25->31 26->28
27->19 28->26 29->4 30->24 31->20
```

If you need to map back to the old labels (website, slides, CHANGELOG), use that table.

## Known placeholders

- **ORCID**: none. The author has no ORCID, so the title page carries no ORCID line and the build deliberately
  never emits a placeholder. `00_frontmatter.md` is the single source; add a real id there and rebuild if one is obtained.
- Reviewer suggestions in the cover letter are carried over from the JNSM draft and are *not* verified
  for JoGC; see the note at the end of the cover letter.
