# v22 | Private review materials

The paper has 18 pages and the supplement 10. Use v22-source.zip for compilation. This private archive also contains data and diagnostics. Do not submit the whole private archive as manuscript source.

Verify SHA256SUMS.txt before rebuilding. Build with TeX Live including elsarticle. Run pdflatex paper, bibtex paper and pdflatex paper twice, followed by pdflatex supplementary three times. With Python, NumPy and pandas run python switch_audit.py then python verify.py without disabling assertions. Compare switches.csv, corrected_gate.csv and checks.csv. Older diagnostics scripts are retained for provenance and require their original input trees.

## Claim map
- Abstract and application results. evidence/formal.csv and r10_runs.csv from v11/data. Geometric means of paired run ratios, not ratios of arm medians. F1 and F1r are periodic, F4 Poisson. The 5 vs 50 ms comparison is distinct from the later 5 vs 100 ms policies.
- Historical ledger. data/global_trace_audit.json contains aggregate counts through Round 14. R15stage and R16stage extracts retain host, arm, block, stage, mode, p99 and counts from archived stages.csv. R16 joint gives each mode one third, unlike R18 which gives each stage one quarter. R17 reuses R16.
- R18. The arm-block and recovery files come from round18/data. Counts use main runs.csv. The script resamples paired log ratios with seed 17018. Throughput uses archived rates. Conditional recovery is not a randomized contrast.
- R19. Block and slice tables from round19/processed. Counts from r19check. The S3/S2 comparison is exploratory, based on prescribed switch times. The two initial slices have defined p99 in only six paired Xeon blocks. No imputation.
- Event verification. From the quota_periods directory the original logs are in round19/results. From v22 run python switch_audit.py ../round19/results to re-extract the event keys if those logs are available. The default uses evidence/events.csv.gz. The independent per-window indicators in evidence/r19switch.csv.gz exclude the duplicate event table. The original gate is archived for comparison only.

These checks cover selected numerical results, including all abstract contrasts. They include redundant checks and do not constitute raw replay of every study, external validation of citations or an audit of every plotted point. Missing historical traces remain unavailable. The earlier public release does not contain the later studies.
