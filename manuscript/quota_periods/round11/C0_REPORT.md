# Round 11 C0 Offline Loss Decomposition (`LEC-069`)

- **Node / Kernel**: `LEC-069` / `6.12.107+deb13-amd64` / Redis `v=8.0.2`
- **Dataset**: 10 paired blocks, 60 runs, 240 stages, 2880 control windows (480 APC windows)
- **SHA-256 verification**: 124 file(s) checked, 0 mismatches (full manifest verified = True)

## 1. Headline Result vs. Retrospective Reference

| Policy | Scope | p99 ratio to H5 | 95% CI | p99.9 ratio to H5 |
|---|---|---:|---|---:|
| `APC` (5 s window) | Both modes | **0.959** | [0.908, 1.016] | **1.606** |
| `APC` (5 s window) | Burst | 0.896 | [0.851, 0.928] | 0.945 |
| `APC` (5 s window) | Closed | 1.025 | [0.931, 1.142] | 2.730 |
| `H100` (fixed 100 ms) | Both modes | 1.410 | [1.277, 1.572] | 1.760 |
| `posthoc` (hindsight min) | Both modes | **0.639** | [0.594, 0.690] | — |

Online 5 s-window `APC` captures only **9.5%** of the hindsight log-ratio reduction (`log` -0.0423 vs `-0.4474`).

## 2. Exact C0 Loss Decomposition

- **Where the missed gain goes**: **96.9%** occurs during burst stages (`APC` achieves 0.896 vs hindsight 0.409), and **3.1%** comes from closed-mode transition penalties (1.025 vs 1.000).
- **Mechanism 1 — Two-window hysteresis lag in burst**: In windows 0–1 (first 10 s of each 60 s burst stage), `APC` executes under `H5` with median window `q99` **76.81 ms** (**0.989×** `H5`) before the end-of-window-1 switch to `H100` takes effect at window 2 (steady windows 2–11 median `q99` **25.25 ms**, **0.329×** `H5`; logged target distribution `{'H100': 220, 'H5': 20}`). Because full-stage `p99` aggregates all 60 s and 1/6 (16.7%) of burst time runs at ~77 ms while 5/6 runs at ~25 ms, the stage `p99` is dominated by the unswitched initial 10 s (`70.10 ms` vs `31.86 ms` for fixed `H100`).
- **Mechanism 2 — Two-window overshoot + safety rollback tail in post-burst closed mode**: Across the 15 closed stages that follow a burst stage (`closed_after_burst`), `APC` enters still configured at `H100` (`{'H100': 15}`). Because safety rollback fires after window 1 completes (`rollback_locations={'closed_after_burst_w1_H100->H5': 15}`), **both windows 0 and 1 (0–10 s, 16.73% of stage requests)** execute under `H100` with median `q99` **51.47 ms** (vs `11.10 ms` for `H5`, **4.492×** `H5`) in **15/15** post-burst entries. Once rolled back at `t=10 s`, windows 2–11 match `H5` (**10.77 ms**, **1.004×** `H5`), while the 5 initial closed stages (`stage == 0`, already in `H5`) have 0 rollbacks (`geom p99 ratio` `0.982` vs `1.040` post-burst). That 10 s rollback overshoot (~16.7% of requests) drives closed `p99.9` to **2.730×** `H5` (`51.98 ms` post-burst vs `14.06 ms` initial closed).
- **Actuation is NOT the bottleneck**: Cgroup writes cost median **254.5 µs** (max **294.6 µs**), and control-loop decision delay after window end is median **3.97 ms** (max **5.72 ms**). The limitation is strictly **control-timescale mismatch** (5 s window × 2-window confirm/rollback = 10 s lag, and ~16.7% post-burst overshoot volume).

## 3. Regime Stage Summary (`p99` & `p99.9` vs `H5`)

| Transition regime | Stages | `H5` p99 (ms) | `APC` p99 (ms) | `H100` p99 (ms) | `APC/H5` p99 geom | `APC/H5` p99.9 geom |
|---|---:|---:|---:|---:|---:|---:|
| `burst` | 20 | 76.41 | 70.10 | 31.86 | 0.896 | 0.945 |
| `closed_after_burst` | 15 | 11.43 | 11.91 | 52.28 | 1.040 | 3.793 |
| `closed_initial` | 5 | 11.41 | 10.75 | 51.96 | 0.982 | 1.017 |
| `closed_all` | 20 | 11.42 | 11.44 | 52.13 | 1.025 | 2.730 |

## 4. Window-by-Window Median `q99` (ms) by Transition Regime

### `burst`

| Window | Time (s) | `H5` q99 (ms) | `APC` q99 (ms) | `H100` q99 (ms) | `APC` targets | Switches / Rollbacks |
|---:|---:|---:|---:|---:|---|---|
| 0 | 0-5 | 76.78 | 76.67 | 71.43 | H5:20 | 0 / 0 |
| 1 | 5-10 | 76.74 | 76.95 | 30.19 | H100:20 | 20 / 0 |
| 2 | 10-15 | 75.27 | 25.16 | 29.96 | H100:20 | 0 / 0 |
| 3 | 15-20 | 75.66 | 25.71 | 27.86 | H100:20 | 0 / 0 |
| 4 | 20-25 | 75.48 | 24.89 | 29.75 | H100:20 | 0 / 0 |
| 5 | 25-30 | 75.89 | 27.04 | 25.59 | H100:20 | 0 / 0 |
| 6 | 30-35 | 76.61 | 24.98 | 27.83 | H100:20 | 0 / 0 |
| 7 | 35-40 | 75.92 | 25.29 | 27.73 | H100:20 | 0 / 0 |
| 8 | 40-45 | 76.54 | 25.21 | 29.15 | H100:20 | 0 / 0 |
| 9 | 45-50 | 77.36 | 25.91 | 26.19 | H100:20 | 0 / 0 |
| 10 | 50-55 | 75.92 | 25.35 | 29.19 | H100:20 | 0 / 0 |
| 11 | 55-60 | 76.43 | 25.18 | 26.40 | H100:20 | 0 / 0 |

### `closed_after_burst`

| Window | Time (s) | `H5` q99 (ms) | `APC` q99 (ms) | `H100` q99 (ms) | `APC` targets | Switches / Rollbacks |
|---:|---:|---:|---:|---:|---|---|
| 0 | 0-5 | 10.75 | 50.95 | 51.56 | H100:15 | 0 / 0 |
| 1 | 5-10 | 11.45 | 51.98 | 52.48 | H5:15 | 15 / 15 |
| 2 | 10-15 | 11.47 | 10.86 | 52.46 | H5:15 | 0 / 0 |
| 3 | 15-20 | 10.73 | 10.75 | 52.50 | H5:15 | 0 / 0 |
| 4 | 20-25 | 11.46 | 10.81 | 52.45 | H5:15 | 0 / 0 |
| 5 | 25-30 | 11.76 | 10.75 | 52.50 | H5:15 | 0 / 0 |
| 6 | 30-35 | 11.43 | 10.77 | 52.47 | H5:15 | 0 / 0 |
| 7 | 35-40 | 11.71 | 10.77 | 52.46 | H5:15 | 0 / 0 |
| 8 | 40-45 | 12.33 | 10.86 | 52.47 | H5:15 | 0 / 0 |
| 9 | 45-50 | 11.40 | 10.76 | 52.28 | H5:15 | 0 / 0 |
| 10 | 50-55 | 10.79 | 10.77 | 52.44 | H5:15 | 0 / 0 |
| 11 | 55-60 | 12.31 | 10.87 | 52.29 | H5:15 | 0 / 0 |

### `closed_initial`

| Window | Time (s) | `H5` q99 (ms) | `APC` q99 (ms) | `H100` q99 (ms) | `APC` targets | Switches / Rollbacks |
|---:|---:|---:|---:|---:|---|---|
| 0 | 0-5 | 10.33 | 10.60 | 51.94 | H5:5 | 0 / 0 |
| 1 | 5-10 | 9.16 | 10.80 | 51.95 | H5:5 | 0 / 0 |
| 2 | 10-15 | 10.36 | 10.62 | 51.93 | H5:5 | 0 / 0 |
| 3 | 15-20 | 11.39 | 10.88 | 51.95 | H5:5 | 0 / 0 |
| 4 | 20-25 | 11.40 | 10.84 | 51.97 | H5:5 | 0 / 0 |
| 5 | 25-30 | 10.35 | 10.84 | 51.95 | H5:5 | 0 / 0 |
| 6 | 30-35 | 10.37 | 10.85 | 51.97 | H5:5 | 0 / 0 |
| 7 | 35-40 | 10.36 | 10.82 | 51.93 | H5:5 | 0 / 0 |
| 8 | 40-45 | 11.41 | 10.74 | 51.97 | H5:5 | 0 / 0 |
| 9 | 45-50 | 10.40 | 10.65 | 52.00 | H5:5 | 0 / 0 |
| 10 | 50-55 | 11.43 | 10.65 | 51.95 | H5:5 | 0 / 0 |
| 11 | 55-60 | 11.42 | 10.85 | 51.97 | H5:5 | 0 / 0 |

