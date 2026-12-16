# Manuscript v13 — JSA Major Revision (Rounds 5–13)

Directory `manuscript/quota_periods/v13/` contains the revised *Journal of Systems Architecture* (`elsarticle`, `preprint,11pt,number`) submission package addressing all major and minor simulated peer-review critiques (`M1–M6`, `R1-1..R3-4`) with full Round 13 validation across `LEC-069`, `LEC-058`, `LEC-018`, and `LEC-039`.

## Contents

- `paper.tex` & `sections/` (`01_introduction.tex`–`10_appendix.tex`): Main Elsevier manuscript driver and modular sections (~207-word abstract, live public artifact URL, scoped claims, Rounds 5–13 global audit ledger).
- `refs.bib`: Verified bibliography including `luu2021throttling`, `zhang2021sinan`, and `sieber2026runtime`.
- `highlights.txt`: 5 Elsevier JSA highlights bullets (all strictly $\le 85$ characters).
- `extract_r12_data.py` & `extract_r13_data.py`: Reproducible extractors generating `data/r12_derived.json` and `data/r13_derived.json` from verified `../round12/results/` and `../round13/results/` archives (`../round13/results/` untouched).
- `data/`: `global_trace_audit.json`, `r12_derived.json`, and `r13_derived.json`.
- `gen_figs.py`: Vector figure generator producing all 10 dual-format graphics in `figures/` (`fig_microbench` through `fig_r13_live_control` plus `graphical_abstract.{pdf,svg}`).
- `paper.pdf`: Compiled 33-page publication manuscript (`0` LaTeX errors, `0` undefined refs/citations).
- `REVISION_RESPONSE.md`: Point-by-point revision response matrix mapping every critique (`M1–M6`, `R1–R3`, Section V–VI formatting) to manuscript sections and Round 13 data.

## Rebuilding

```bash
/usr/bin/python3 extract_r13_data.py
/usr/bin/python3 gen_figs.py
pdflatex -interaction=nonstopmode paper
bibtex paper
pdflatex -interaction=nonstopmode paper
pdflatex -interaction=nonstopmode paper
```

Public companion artifact repository: <https://github.com/3257085208/cgroup-period-tail-latency> (`main` at `f068399`).
