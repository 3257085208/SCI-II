# Round 19 independent checks and count correction

Source 88ea8c5. From this directory run python check.py then python plot.py with NumPy, pandas and Matplotlib. Use the sibling round19 processed, audit and results directories. The lightweight review ZIP alone lacks the ten runs.csv logs. We checked those logs against the archived audit summaries and the B/D block tables. We did not repeat the raw decode or verify every archive digest.

**Correction to the README and reports 00, 06 and 15.** B1/B2/B3/D have 80 + 120 + 280 + 80 = 560 runs, not 620. The 20 mechanism probes bring the logged total to 580. The B/D request and window totals remain 318,192,339 and 204,400. The probes add 6,238,289 requests. B3 scheduled writes near 12,000 ms use the start of the measured run as origin. Closed16 starts after a 12 s prelude.

Both A/A 90% bootstrap intervals extend outside the equivalence band. This shows limited precision and does not attribute the Round 18 failure to noise. Every P1–P7 point estimate exceeds the 1.05 closed p99 screen on both guests. This alone rules out advancement regardless of interpretation of the decision-cost gate. Four blocks per guest cannot establish general inferiority. No E or F evidence.

## Manuscript-ready exploratory comparison

We compared two scheduled returns to H5 after the same 12 s H100 burst prelude. Delaying the return by 400 ms relative to switching at closed-stage onset raised the first 400 ms p99 on the EPYC guest by a factor of 4.95 (95% interval 4.19–5.57). The ratio was 1.002 (0.917–1.092) during seconds 1–5 and 1.017 (0.930–1.112) over 56 s. These intervals do not establish equivalence. On the Xeon guest only six of 20 pairs had defined p99 values in both initial slices. We withheld that estimate. The affected runs remain in the archive.

Page012 shows paired geometric means with pointwise 95% percentile intervals from 20,000 complete-block resamples (seed 19100). The slices were specified before B3, but the direct S3/S2 contrast is post hoc. Intervals overlap in time. A slice with no sends has undefined p99. No missing value was replaced by zero. No interval establishes the effect of an online detector or the timing of kernel replenishment.

## Decision

Preserve the failed prospective verdict. Present the trade-off between burst completion and recovery as the measurement result. For deployment evaluation, compare against both fixed baselines and Original, measure early and whole-stage tails separately, and retain a fixed setting unless a workload-specific trial clears its latency and throughput safeguards. This is an evaluation procedure, not a validated new controller.
