# Manuscript `v14` — Condensed JSA Submission + Round 14 Validation

Final submission bundle for *Fewer CPU Stalls, Higher Tail Latency? Workload-Dependent Effects and Control Boundaries of Hierarchical cgroup v2 Quota Periods* (**Author:** Kaixiang Nie, `me@niekaixiang.com`), resolving all Round 2 JSA peer-review points and integrating **Round 14** (`C_ablation` + dual-host `C_live_10`, `fbb2ed8d`).

## Verified Deliverables (`v14/`)

| Artifact | Purpose | Verified Build / Metrics |
|---|---|---|
| `paper.tex` + `sections/01..09.tex` | Main JSA manuscript (`elsarticle`) | **20 pages** (`preprint,11pt`), **14 pages** (`5p,times,twocolumn`), ~7,933 prose words, 47 refs, 0 build errors |
| `paper.pdf` | Compiled main manuscript | Zero undefined refs/citations; 7 vector figures + 8 main tables + graphical abstract |
| `supplementary.tex` / `supplementary.pdf` | Standalone Online Supplementary Material | **5 pages**, Tables S1–S12 (incl. unfiltered `C_ablation` & 10-block dual-host `C_live_10`), 0 clipping |
| `highlights.txt` | JSA Research Highlights | 5 bullets, each $\le 85$ characters |
| `REVISION_RESPONSE_R2.md` | Round 2 reviewer & editorial response matrix | Covers all R1/R2/R3/Editorial points and Round 14 additions |
| `figures/*.{pdf,svg}` | Regenerated vector figures (`gen_figs.py`) | 8 figure pairs (`fig_budget_model` .. `fig_r14_live_control` + `graphical_abstract`) |
| `data/r14_derived.json`, `data/global_trace_audit.json` | Derived Round 14 + cumulative trace ledger | `298,423,879` generated / `295,026,417` formally analyzed requests across `1,927` runs |
| Public artifact archive | Synchronized reproducibility repo | `https://github.com/3257085208/cgroup-period-tail-latency` (release tag `v1.4.0`) |

## Build Instructions

```bash
# Main manuscript (run 4 passes + bibtex for resolved hyperref & elsarticle counts)
pdflatex -interaction=nonstopmode paper.tex && bibtex paper && pdflatex -interaction=nonstopmode paper.tex && pdflatex -interaction=nonstopmode paper.tex

# Standalone Supplementary Material
pdflatex -interaction=nonstopmode supplementary.tex && pdflatex -interaction=nonstopmode supplementary.tex

# Regenerate figures from system python3 (requires matplotlib + numpy)
/usr/bin/python3 -B gen_figs.py
```
