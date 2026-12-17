# 15 — Reviewer-response evidence pointers (draft for V17)

This file maps the recurring reviewer/editor concerns recorded in v16/README.md and revision_v15/TASKS.md to the concrete Round 15 artefacts. It does not alter the manuscript.

| Concern | Evidence in Round 15 | Honest status |
|---|---|---|
| R3-1 "350 ms failure only in synthetic decisions; show real traces" | reports/04, figures/Page008 (real window-by-window target trace of block 0 with 7-window cycle), data/*/block_effects.csv, raw block-0 traces | Now measured on two real Linux cgroup v2 + Redis hosts. Include the negative B200 result when citing. |
| Provenance of the original controller | reports/03, audit controller replay 36 runs / 21,600 windows / 0 mismatch per host, shadow replay 10,976 rows / 0 mismatch | Replication evidence available |
| Candidate controller rationale and its risks | reports/04, 13; offline low-rate Poisson weakness still present in v16/diagnostics/summary.txt | Do not describe Sparse-priority as uniformly superior; report 200 ms cost and untested low-rate regime |
| R1-4 / R2-1 "application results on pinned single-core guests" | reports/08 (BLOCKED_NO_MULTICORE_NODE), 13 item 10 | External validity beyond 2-vCPU guests remains unaddressed in Round 15 |
| R3-4 "measured switch cost and transition behaviour" | reports/07 (per-window write 70-116 us, readback 43-58 us, switch totals) | Partial: micro-cost measured; load-transition experiment C and D0-D5 decomposition NOT_RUN |
| "Controller overhead and thread CPU" | reports/07 table of measured costs and Redis CPU/throttle counters | No isolated thread-CPU experiment; only bounded claims |
| R3-2 window accounting / mixed / uncovered | reports/02, 04, 11; harness window_geometry unit tests; all formal A stages multiples of 400 ms so all 72,000 windows PURE with uncovered 0 | Mechanism exists and is tested; formal A did not need MIXED handling; real mixed-stage evidence not produced |
| R2-3 whole-stage vs steady and closed costs | reports/04 both whole-stage and steady (drop first 1 s) for every arm; closed regimes not in Round 15 A (only burst schedules) | Whole-stage/steady agreement shown; closed-phase cost of switching is not re-measured here |
| R2-4 / statistical reporting | reports/10: n=12, geo mean, median, IQR, 95% bootstrap, per-block effects, improved/worsened, worst block, exact sign-flip, Holm sensitivity, explicit non-equivalence wording | Meets the requested reporting format for Experiment A |
| Independent audit / reproducibility | reports/11, 16; analysis/r15audit.py; raw volume manifest; frozen plan | Available |
| "Ablation: which feature matters?" | reports/04 rate_only vs orig vs sparse | Live: rate-only nearly identical to original; Sparse's priority change is what flips 350 ms decisions; slot-only not run in Round 15 (Round 14 C_ablation covers it) |
