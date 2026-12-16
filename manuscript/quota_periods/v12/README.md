# Manuscript v12 — Target Journal: *Journal of Systems Architecture* (Elsevier)

Directory `/home/antigravity/3257085208/SCI-II/manuscript/quota_periods/v12/` upgrades the study from the exploratory draft `v11/` into a structured journal manuscript formatted with Elsevier's `elsarticle` (`preprint,11pt,number` with 2.4~cm A4 margins, `elsarticle-num`).

## Layout

- `paper.tex`: Main Elsevier `elsarticle` driver (`\pending{...}` macro highlights unmerged Round 12 fields).
- `sections/`: Modular section files (`01_introduction.tex` through `09_threats_conclusion.tex`).
- `refs.bib`: 47 verified bibliography entries spanning Linux CFS/EEVDF, hierarchical real-time compositional scheduling, cloud tail latency/autoscaling, and benchmarking methodology.
- `highlights.txt`: 5 Elsevier Highlights bullets (each strictly `<= 85` characters).
- `gen_figs.py`: Reproducible figure generator outputting double-format vector graphics (`figures/*.pdf` + `figures/*.svg`) from `../data/`, `../v11/data/`, and `../round11/`.
- `paper.pdf`: Compiled 22-page manuscript built via `pdflatex` + `bibtex`.

## Improvements Over `v11/`

1. **Journal Structure & Framing**: Reorganized into JSA system architecture narrative integrating theoretical replenishment analysis, mainline `cpu.max.burst <= quota` bounds, Kubernetes CRI / `--cpu-cfs-quota-period` mapping, and multi-round empirical validation (`Rounds 5–11` + `Round 12` protocol).
2. **Resolved Internal Mock-Review Gaps**:
   - Added complete unthrottled (`free`) and parent-only (`parent`) control-arm latency tables (median & IQR from Round 10).
   - Framed post-hoc windowing, bootstrap intervals (`B = 50,000`), and cross-round baselines transparently.
   - Incorporated Round 11 `C0` decomposition (`9.5%` hindsight gain captured at `5 s` window; `10 s` hysteresis & `10 s` rollback overshoot driving `3.793x` closed `p99.9`; `0.25 ms` actuation cost).
3. **Round 12 Integration Hooks (`\pending{...}`)**:
   All Round 12 empirical slots (`micro1` cross-ISA/kernel results across `LEC-018`/`LEC-058`/`LEC-069`, `A2` 1 ms `cpu.stat` correlation, `A3` `cpu.max.burst` ablation, `A1` ±50 ms phase jitter, `B1/B4` native `redis_sort` & C `http_work.c`, `C_fast` `APC_400ms` sub-second replay) are explicitly delimited with `\pending{...}` and zero fabricated values.

## Merging Round 12 Results Once Pushed

1. Verify `round12/results/<NODE>/SHA256SUMS.txt` and `REPORT.md`.
2. Fill the empirical values into `\pending{...}` blocks in `sections/04_microbenchmark.tex`, `sections/05_application_reversal.tex`, `sections/06_mechanism_scope.tex`, `sections/07_adaptive_control.tex`, and `sections/09_threats_conclusion.tex` (plus Abstract).
3. Strip the `\pending` box styling (or replace with plain text) once all placeholders are filled.
4. Re-run:
   ```bash
   /usr/bin/python3 gen_figs.py
   pdflatex -interaction=nonstopmode paper
   bibtex paper
   pdflatex -interaction=nonstopmode paper
   pdflatex -interaction=nonstopmode paper
   ```
5. Fill author names, affiliations, funding grant number, and repository persistent URL in `paper.tex` before Editorial Manager upload.
