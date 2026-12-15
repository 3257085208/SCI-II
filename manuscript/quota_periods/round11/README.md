# Round 10 audit and Round 11 validation kit

Run from this directory with Python 3, NumPy and pandas, with assertions enabled. The Round 10 source and result packs at d267563 are required. The archive README corrects a control count without changing the measured data.

    (cd ../round10/results/LEC-069 && sha256sum -c SHA256SUMS.txt)
    python audit.py
    python screen.py
    python test_replay.py
    python evaluate.py local
    sha256sum -c CHECKS.sha256

All 61 packaged archives passed SHA-256. The 400 formal runs contain 44,027,020 records. Their timestamp order, schedule or closed-client sequence, chronological plan and reconstructed summary fields matched the source summary and manuscript table. Maximum dispatch p99 was 1.447703 ms. All 1,600 late replies were closed drains. No open request carried to the next cycle. verified.csv adds child CPU counter deltas. Hash agreement checks file integrity, not preregistration timing.

contrasts.csv reproduces the held-out ratio 0.596701 against H5. Only the burst arm differs. Closed uses identical H5 data. This is a static selection exercise.

## Exploratory delay sensitivity

mixture.csv and lag_summary.csv reuse the ten held-out blocks. For each mode and block, allocate d seconds of a hypothetical 60 s stage to the other mode's selected configuration and the rest to the correct choice. Weight each empirical distribution by seconds times its measured in-window reply rate, keeping all latencies including drain. Take the p99 of that mixture, divide by the same block's H5 p99 and average log ratios equally. This mixes distributions, not percentiles.

| Delay (s) | Burst | Closed | Both after transitions | Balanced starts from H5 |
|---:|---:|---:|---:|---:|
| 0 | 0.356 | 1.000 | 0.597 | 0.597 |
| 5 | 0.852 | 1.017 | 0.931 | 0.929 |
| 10 | 0.909 | 1.086 | 0.994 | 0.983 |
| 15 | 0.935 | 1.224 | 1.070 | 1.043 |
| 30 | 0.972 | 5.102 | 2.227 | 1.816 |

The last column averages both alternating four-stage start orders for every block. Both burst stages begin at H5. Of the two closed stages, on average 1.5 start at H100 and 0.5 already use H5. The exponents are therefore 0.5 for burst and 0.375 for closed, with the remaining weight on unity. The calculation assumes a switch after every delay and ignores transient queues, phase, write cost, cooldown and rollback. It cannot predict a deployed controller. In particular, 30 s is a stress scenario, not the policy's normal delay.

## Replay status

Round11-kit.zip contains the prospective protocol, runner, analysis, tests and Chinese operating instructions. The local directory is an unthrottled smoke test with 411,793 requests and simulated decisions only. No live quota write or formal replay has been validated. Preserve the two-window policy for the primary replay even if the delay analysis suggests a faster alternative.
