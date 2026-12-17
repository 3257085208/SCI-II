# 05 — Experiment B: classifier robustness matrix — NOT_RUN

Status: NOT_RUN (time budget exhausted by the primary Experiment A; single-experiment-per-host rule forbids overlapping performance runs).

Planned in PROTOCOL.md section 4: periodic burst matrix period {150, 200, 250, 350} ms x width {10, 40, 80} ms at 3000 req/s mean, arms H5, H100, APC_orig, APC_sparse, >= 6 blocks per configuration; plus Poisson 25/50/100/500/3000 req/s, 150+250 ms mixed, jittered and drifting bursts; planned minimum 6 blocks per configuration (exploratory), >= 30 s stages. H100 selection share is never called accuracy.

No live measurement exists for this experiment. In particular:
- Low-rate Poisson misclassifications seen offline (Sparse changes/min: 1.00 at 25/s, 9.50 at 50/s, 12.42 at 100/s, 0 at 500 and 3000/s; original identical at 25-100/s lower or equal elsewhere) remain offline-only observations. Whether they cause business loss was not measured.
- Width 10 ms and 80 ms behaviour, mixed 150+250 ms, jitter and drift were not measured live.
- No figure Page009 (period x width heat map) was generated because there is no live data for it.

The Round 15 verified material relevant to robustness is limited to the live 200 ms and 350 ms, 40 ms-width, 3000 req/s points of Experiment A and the offline replay in 03.
