# JoGC submission checklist

Checked against the journal's own *Submission guidelines*
(https://link.springer.com/journal/10723/submission-guidelines, retrieved 2026-12-03).
Every row names the guideline, what this package does, and where to look.

## 1. Front matter

| Guideline | Status | Where |
|---|---|---|
| Title page carries title, author names, affiliation (institution, city, country) | done | title block, p. 1 of `main.pdf`; first page of `JGOC_manuscript.docx` |
| Corresponding author clearly marked with an active e-mail address | done | `me@niekaixiang.com` on the title page |
| 16-digit ORCID if available | **not applicable — author has no ORCID; the title page omits the line and the build never emits a placeholder** | `00_frontmatter.md` (single source), `build_jogc.py` |
| Abstract of 150-250 words, no undefined abbreviations, no unspecified references | done — 232 words, no citations, VPS and SLO expanded | `00_frontmatter.md` |
| 4-6 keywords | done — 6 | `00_frontmatter.md` |
| Mathematics Subject Classification codes | done — 68M14 (distributed systems), 68M20 (performance evaluation), 90B18 (communication networks), 62G15 (nonparametric tolerance regions) | title page |

## 2. Statements and Declarations

The journal requires the statements under this heading, and expects the same information again in the
submission interface (interface entries are the ones that get published).

| Statement | Status |
|---|---|
| Funding | done — not applicable |
| Competing interests | done — none declared |
| Ethics approval | done — not applicable, with the reason |
| Consent to participate / for publication | done — not applicable |
| Data availability | done — repository layout, telemetry anonymisation, aggregate-only release |
| Code availability | done |
| Author contributions | done — CRediT-free single-author statement |
| Use of AI-assisted tools | done — also described in Sect. 6.3, per Springer's LLM policy |

## 3. Manuscript format

| Guideline | Status | Where |
|---|---|---|
| LaTeX (Springer Nature template encouraged) or Word; editable source required at submission | both supplied | `main.tex` (compiles with `tectonic` or `pdflatex`) and `JGOC_manuscript.docx` |
| Decimal headings, at most three levels | done — chapters 1-11 plus Appendix A, depth 3 | checked by `check_jogc.py` |
| Abbreviations defined at first mention | done — VPS, SLO, P5, PSI, PVE, SMT, NUMA, KSM, FPR, PPC | `build_jogc.py`, `DEFINE` list |
| References cited by bracketed numbers, list numbered, DOIs as full links | done — 22 entries, every one cited, all in Springer Basic order | `references_springer.md`, `references.bib` |
| Tables: Arabic numerals, cited in order, caption above the body | done — 25 tables | `main.pdf`, `JGOC_manuscript.docx` |
| Figures: `Fig. N` label in bold, no terminal punctuation in the caption, cited in order, files named `FigN` | done — 31 figures renumbered to citation order | `FIGURES_JGOC.md` |
| No titles or captions inside the artwork | done — verified file by file | `FIGURES_JGOC.md`, "Artwork checks" |
| Artwork resolution: 174 mm width, >= 300 dpi combined art | done — minimum 307 dpi at 174 mm | `FIGURES_JGOC.md` |
| Supplementary material referred to as "Online Resource" | not used in this version; the split option is pre-computed | `FIGURES_JGOC.md` |
| Data availability statement for original research (mandatory) | done | Statements and Declarations |

## 4. Files to upload

| Upload slot | File | Note |
|---|---|---|
| Manuscript (editable source) | `JGOC_manuscript.docx` | 25 real tables, 31 embedded figures, 22 references |
| LaTeX source (if submitting LaTeX) | `main.tex` + `references.bib` + `figures/` | `main.tex` is self-contained apart from the figures |
| Figures | `figures/Fig1.png` ... `figures/Fig31.png` | only if the submission system asks for separate figure files |
| PDF for review | `main.pdf` | 49 pages, same content as the DOCX |
| Cover letter | `Cover_Letter_JGOC.md` | paste into the cover-letter field |
| Declarations | `Declarations_JGOC.md` | paste into the interface fields |

## 5. Before you press submit

1. **ORCID is optional and intentionally absent** (the author has none). Do not add a placeholder: the build drops the
   line when the front matter carries no real ORCID. If one is obtained later, put it in `00_frontmatter.md` and rebuild.
2. **Check the e-mail address** used on the title page (`me@niekaixiang.com`).
3. **Decide on the reviewer list.** The three names carried over from the JNSM package are authors of
   cited work; Springer asks for independent reviewers, so add one or two from outside that group.
4. **Decide on length.** 49 pages of manuscript with 31 figures and 25 tables is long for JoGC. The
   optional Online-Resource split is listed in `FIGURES_JGOC.md`; if you adopt it, the build script
   renumbers the remaining figures automatically.
5. **Pick the publishing route** at acceptance: subscription (no APC) or Open Choice (APC).
6. **Look at page 1** of the DOCX and of the PDF. Everything else is generated and checked, the title
   page is the part a human must eyeball.

## 6. Known deviations, stated honestly

- **No official Springer class.** `sn-jnl.cls` is not distributed through TeX Live/CTAN and the
  journal's template download requires an Overleaf login, so the LaTeX source reproduces Springer's
  single-column layout with standard packages (Times-like font, 174 mm text width, `Fig.` captions,
  bold labels, numbered references). If the editor insists on the official class, open the Springer
  Nature template in Overleaf and paste the body of `main.tex` from `\section{Introduction}`
  onwards; nothing in the body depends on the preamble.
- **MSC codes are a judgement call.** The journal asks for "an appropriate number"; no MSC entry exists
  for cloud capacity management, so the four codes above describe the methods (distributed systems,
  performance evaluation, networks, nonparametric tolerance) rather than the application.
- **Figure count.** All 31 figures are kept: every one is cited in the text, and the two testbeds plus
  the production telemetry are the paper's evidence. The split is prepared but not applied.
- **Line-art dpi.** 23 figures sit between 300 and 600 dpi at 174 mm. Springer's 600 dpi preference
  applies to line art; these are rasterised plots from vector sources, so a re-export at 600 dpi is
  possible if production asks.
