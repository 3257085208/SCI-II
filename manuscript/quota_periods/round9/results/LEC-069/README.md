# Round 9 — LEC-069

Timing-arrangement experiment (fixed / alternating / sweep) at a fixed quota fraction, 20 blocks × 3 schedules × 2 configurations = **120 runs**.

## Status

- Node: **LEC-069** (declared by operator; the programs do not identify the asset).
- Frozen at **2026-12-14T10:46:18Z**, before the first formal run.
- All 120 runs completed; **120/120 valid**, 120,000 requests each.
- Preflight (separate directory, **no quota**): dispatch p99 1.08–1.16 ms (gate: 40 ms), backlog 0, max outstanding 0, late end 0 → **passed**.
- Formal gates: dispatch p99 max **1.48 ms**, backlog cycles **0**, late end **0**.

## Main estimate

Primary metric: per double-block mean of `log(p99_T6/p99_T0 | sweep) − log(p99_T6/p99_T0 | alternating)`, exponentiated over the 10 complete double-blocks; 50,000 bootstrap resamples.

| Quantity | Value |
|----------|-------|
| Interaction ratio (sweep vs alternating) | **0.808** |
| 95% exploratory interval | **[0.710, 0.920]** |
| Complete double-blocks | **10 / 10** |
| Direction +1 | 0.755 |
| Direction −1 | 0.865 |

A ratio below one means the *arrangement* of the same 199/201 ms gap multiset changed the T6/T0 p99 ratio: the sweep ordering showed a smaller period penalty than the alternating ordering.

## Secondary observations

| Schedule | median p99 T0 (ms) | median p99 T6 (ms) | median replies at 40 ms (T0 → T6) |
|----------|--------------------|--------------------|-----------------------------------|
| fixed | 40.6 | 75.1 | 325.0 → 132.5 |
| alternating | 44.8 | 75.0 | 359.8 → 128.5 |
| sweep | 46.0 | 76.0 | 339.8 → 136.3 |

`sent40` median 592 of 600 in every schedule: the offered load did not differ between arrangements.

## Interpretation limits

- Both variable arrangements have the **same gap histogram** (100×199 ms, 100×201 ms); only the order differs.
- The comparison therefore speaks to **sensitivity to arrival history**, not to a kernel replenishment phase.
- No kernel-side event was captured; `cpu.stat` snapshots cover the whole call and cannot locate replenishments. **Do not cite this round as evidence for a real replenishment-phase mechanism.**
- Absolute latencies are not comparable with Round 8 (Unix socket, different send timestamp and warm-up).

## Contents

| File | Contents |
|------|----------|
| `round9_LEC-069_part01..18.zip` | per-run `requests.csv.gz` (rid, scheduled_ns, send_ns, done_ns) and `meta.json` |
| `round9_LEC-069_meta.zip` | `freeze.json`, `summary.csv`, `interaction.json`, preflight summary and log |
| `MANIFEST.json` | per-part sizes and SHA256 |
| `SHA256SUMS.txt` | `sha256sum -c` compatible list |

## Reproduction notes

- Kit verified against `KIT.sha256` (7/7 OK); `test_plan.py` passed before the run.
- Program hashes are recorded in `freeze.json` (run.py, analyze.py, blocks.csv, starts.csv, test_plan.py, design.py).
- The analysis was re-run once after the run loop ended, because the first invocation started while the last run's `meta.json` was still being written; no data were excluded, replaced or retried.
