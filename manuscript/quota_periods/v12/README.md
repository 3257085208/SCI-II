# Manuscript v12 — Target Journal: *Journal of Systems Architecture* (Elsevier)

Directory `/home/antigravity/3257085208/SCI-II/manuscript/quota_periods/v12/` upgrades the study from the exploratory draft `v11/` into a structured journal manuscript formatted with Elsevier's `elsarticle` (`preprint,11pt,number` with 2.4~cm A4 margins, `elsarticle-num`).

## Layout

- `paper.tex`: Main Elsevier `elsarticle` driver (`preprint,11pt,number`).
- `sections/`: Modular section files (`01_introduction.tex` through `09_threats_conclusion.tex`) with all Round 5--12 empirical results integrated.
- `refs.bib`: Verified bibliography spanning Linux CFS/EEVDF, hierarchical real-time compositional scheduling, cloud tail latency/autoscaling, and benchmarking methodology.
- `highlights.txt`: 5 Elsevier Highlights bullets (each strictly `<= 85` characters).
- `extract_r12_data.py`: Reproducible extractor producing `data/r12_derived.json` from verified `../round12/results/` archives (`A1` jitter gaps, `A2` 1~ms `cpu.stat` correlations, `C_fast` steady-state $t_{\mathrm{rel}}\geq 1.0$~s decomposition).
- `gen_figs.py`: Reproducible figure generator outputting double-format vector graphics (`figures/*.pdf` + `figures/*.svg`) from `../data/`, `../v11/data/`, `../round11/`, `../round12/results/`, and `data/r12_derived.json`.
- `paper.pdf`: Compiled final JSA manuscript built via `pdflatex` + `bibtex`.

## Final Integration Summary (Rounds 5–12)

1. **Journal Structure & Framing**: Organized into a JSA systems architecture narrative covering discrete replenishment & mainline `cpu.max.burst <= Q_c` bounds, Kubernetes `--cpu-cfs-quota-period` mapping, and multi-round empirical validation (`Rounds 5–12`).
2. **Resolved Audit & Methodological Safeguards**:
   - Full unthrottled (`free`), parent-only (`parent`), single-level (`S`), and equal-quota (`E`) controls.
   - Formal window filtering (`[5,35)`~s), adversarial warm-up permutation bounds, matched geometric-ratio block bootstrap CIs (`B = 50,000` primary / `B = 10,000` R12), and transparent reporting of shared-host `LEC-058` VM preemption outliers alongside clean `LEC-069` and `LEC-018` (`aarch64` Linux `6.1` CFS).
3. **Round 12 Full Integration**:
   - `micro1` cross-ISA/kernel continuity & burst re-stalling across `LEC-018`, `LEC-069`, and `LEC-058` (`Table~\ref{tab:r12_micro1}`).
   - Non-Lua `B1` (`redis_sort`) and `B4` (`http_work.c`) dual-direction replication (`Table~\ref{tab:r12_b1_b4}`).
   - `A2` 1~ms `cpu.stat` correlation ($r = 0.878$), `A3` `cpu.max.burst` ablation, and `A1` $\pm 50$~ms arrival jitter robustness (`Table~\ref{tab:r12_mechanisms}`).
   - `C_fast` (`APC_400ms`) full trace decomposition showing why static `q99 < 45`~ms thresholds caused 93 false burst rollbacks (`Table~\ref{tab:r12_cfast}`, `fig_r12_validation.pdf`).

## Rebuilding

```bash
/usr/bin/python3 extract_r12_data.py
/usr/bin/python3 gen_figs.py
pdflatex -interaction=nonstopmode paper
bibtex paper
pdflatex -interaction=nonstopmode paper
pdflatex -interaction=nonstopmode paper
```

Manuscript frontmatter, CRediT statement, non-funded declaration, and archive availability statements in `paper.tex` are finalized for Editorial Manager submission.

