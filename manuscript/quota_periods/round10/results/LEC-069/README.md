# Round 10 — LEC-069

Mechanism contrast (A), workload extension (B) and period-selection screen (C). 20 blocks × 20 configurations = **400 runs**, including 20 unconstrained and 20 parent-only burst controls.

## Status

- Node: **LEC-069** (2 vCPU, Linux 6.12.107, Redis 8.0.2, web server 1.26.3).
- Formal window: 2026-12-14T14:57:55Z → 2026-12-14T19:01:19Z.
- **400/400 runs valid**, 90,000 requests per open run (30 s at 3,000 s⁻¹), 16 closed clients.
- Preflight (no quota): dispatch p99 1.08 ms (burst), 1.08 ms (GET), 0.20 ms (static file), carry 0, late 0 → passed.
- Pilot: six runs, CPU counters and Redis version checked → passed.
- Formal gates: dispatch p99 max **1.45 ms**, carry **0**, replies after the window **1,600 in 400 runs** (closed-loop drains).

## A. Does the parent limit create the penalty?

| Quantity | Estimate | 95% exploratory interval |
|----------|----------|--------------------------|
| Burst H5/H50 | 1.691 | 1.535–1.889 |
| Burst E5/E50 (equal levels) | 1.877 | 1.673–2.169 |
| Burst S5/S50 (child only) | 1.977 | 1.796–2.184 |
| Parent interaction E/S | 0.950 | 0.827–1.096 |
| Headroom interaction H/E | 0.901 | 0.750–1.075 |

The penalty survives without a parent limit; the parent-level contrast does not exclude one.

## B. Which workloads show it?

| Workload | H5/H50 | Interval | Median p99 H5 → H50 (ms) |
|----------|--------|----------|--------------------------|
| Burst (Lua) | 1.691 | 1.535–1.889 | 74.7 → 46.3 |
| Closed (Lua) | 0.269 | 0.244–0.295 | 10.8 → 36.8 |
| GET | 1.006 | 0.991–1.021 | 1.26 → 1.26 |
| Static file | 0.967 | 0.745–1.232 | 0.53 → 0.52 |

## C. Period selection screen

- Training (blocks 0–9): burst → **H100**, closed → **H5**; best single fixed period → **H5**.
- Held-out (blocks 10–19): combined ratio **0.597 [0.569, 0.623]**; burst **0.356 [0.323, 0.388]**; closed **1.000**.
- Throughput ratios 1.000 in every arm.
- Prespecified `advance` conditions all held → **PROTOTYPE_AND_VALIDATE**.

`advance` authorises a controller prototype; it is not a controller result (labels known, no switch cost, five held-out double-blocks).

## Contents

| Path | Contents |
|------|----------|
| `round10_LEC-069_preflight.zip` | four unconstrained runs |
| `round10_LEC-069_pilot.zip` | six pilot runs |
| `round10_LEC-069_formal_part01..59.zip` | per-run `requests.csv.gz` and `meta.json` |
| `round10_LEC-069_meta.zip` | `freeze.json`, `workflow.jsonl`, `orchestrate.log`, `summary.csv`, `analysis.json` |
| `MANIFEST.json`, `SHA256SUMS.txt` | per-part hashes |

## Notes

- `nginx-light` 1.26.3 was installed on the node for the static-file workload; its system service was stopped and disabled before the run, and the experiment used a temporary instance only.
- The analysis was not re-run selectively; all 400 runs are retained and each contrast uses its corresponding subset.
- Only node labels are used; no addresses, ports or credentials appear in the archives.
