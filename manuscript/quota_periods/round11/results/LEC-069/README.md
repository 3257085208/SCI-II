# Round 11 — LEC-069

Prospective replay of a label-assisted period controller (APC) against five fixed periods and a retrospective reference.

## Status

- Node: **LEC-069** (2 vCPU, Linux 6.12.107, Redis 8.0.2, Python 3.13, NumPy 2.2.4, pandas 2.2.3).
- Kit verified with `KIT.sha256`; `launch.py` tests OK; freeze written before the pilot.
- Pilot (H5 and APC, four 15 s stages each) passed its gates and is excluded from analysis.
- **Formal: 60/60 runs, 240 stages, 2,880 windows**; `sha256sum -c RESULTS.sha256` passes (134 files).
- Late replies 1,919 across stages (drain); burst dispatch p99 max 1.49 ms.

## Primary contrast: APC vs H5 (p99 of stage latency)

| Scope | Ratio APC/H5 | 95% exploratory interval |
|-------|--------------|--------------------------|
| Both modes | **0.959** | **0.908 – 1.016** |
| Burst | 0.896 | 0.851 – 0.928 |
| Closed | 1.025 | 0.931 – 1.142 |

The prespecified primary interval includes one: the replay does **not** demonstrate an overall p99 benefit of the controller over the training-best fixed period.

## Secondary quantities (APC vs H5)

| Metric | Scope | Ratio | Interval |
|--------|-------|-------|----------|
| p99.9 | both | 1.606 | 1.436 – 1.801 |
| p99.9 | burst | 0.945 | 0.901 – 0.980 |
| p99.9 | closed | 2.730 | 2.179 – 3.413 |
| reply rate | both | 1.012 | 1.002 – 1.029 |
| reply rate | burst | 1.000 | 1.000 – 1.000 |
| reply rate | closed | 1.025 | 1.004 – 1.059 |

## Fixed arms relative to H5 (p99)

| Arm | both | burst | closed |
|-----|------|-------|--------|
| H10 | 1.120 [1.040, 1.217] | 0.930 [0.858, 0.982] | 1.349 [1.163, 1.577] |
| H25 | 1.238 [1.163, 1.320] | 0.815 [0.742, 0.906] | 1.880 [1.566, 2.275] |
| H50 | 1.328 [1.197, 1.483] | 0.577 [0.520, 0.628] | 3.052 [2.618, 3.627] |
| H100 | 1.410 [1.277, 1.572] | 0.422 [0.354, 0.516] | 4.716 [4.343, 5.139] |
| retrospective reference | 0.639 [0.594, 0.690] | 0.409 [0.353, 0.478] | 0.999 [0.997, 1.000] |

Median stage p99 (ms): burst H5 76.41, APC 70.10, H100 31.86; closed H5 11.42, APC 11.44, H100 52.13.

## Controller behaviour

- Switches: **35**; rollbacks: **15**; unsafe (twice-baseline or throughput) windows: **15**; 480 APC windows in total.
- Switch cost (write + readback): median **0.25 ms**, max **0.29 ms**.
- Decision delay relative to window end: median **3.97 ms**.
- The controller recovers part of the burst gain but cannot capture the retrospective reference, which assumes instant hindsight-optimal switching.

## Reading

- Labels were supplied by the application; no classifier was inferred. No automatic go-live is claimed.
- The closed-mode p99.9 penalty (2.73×) and the 15 rollbacks are part of the result and are not excluded.
- The primary contrast is not significant; the burst-mode p99 improvement (0.896) is secondary and exploratory.

## Contents

| Path | Contents |
|------|----------|
| `round11_LEC-069_meta.zip` | `freeze.json`, `KIT.sha256`, `RESULTS.sha256`, `launch.log` |
| `round11_LEC-069_pilot.zip` | pilot traces and tables |
| `round11_LEC-069_formal_partNN.zip` | 60 runs (`requests.csv.gz`, `meta.json`) and `runs.csv`, `stages.csv`, `windows.csv`, `comparison.csv` |
| `MANIFEST.json`, `SHA256SUMS.txt` | per-part hashes |
