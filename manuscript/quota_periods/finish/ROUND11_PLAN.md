# Round 11 plan (frozen design, not executed)

Status: **design and adapter only.** The screen in Round 10 returned `advance = true`, which authorises a prototype validation. The adapter (`adapter.py`) is implemented and passes synthetic tests. The dynamic replay below has **not** been run, and no controller result exists.

## What the screen showed

| Quantity | Estimate | Interval |
|----------|----------|----------|
| Per-mode selection vs best fixed (held-out) | 0.597 | 0.569–0.623 |
| Burst | 0.356 | 0.323–0.388 |
| Closed | 1.000 | — |
| Selected periods | burst 100 ms, closed 5 ms; fixed 5 ms |

The labels were known, no switch cost was paid and the held-out set contains five double-blocks. Round 11 exists to test whether the gain survives inference error, switching and rollback.

## Arms

1. Five fixed periods: H5, H10, H25, H50, H100.
2. The training-best fixed period (H5; identical to arm 1 if the same).
3. The label-assisted controller (two-window confirmation, cooldown, rollback).
4. The post-hoc oracle over the five fixed periods (upper bound).

Arms share the same replay sequence within a block.

## Sequences

- New dynamic replay sequences; the screening blocks are **not** reused.
- Each sequence: four 60 s stages, burst and closed alternating, starting mode balanced across blocks.
- At least 10 paired blocks, random arm order within a block.
- Service and controller state persist across stages; switching windows are reported separately.

## Controller rules (frozen before the first run)

- Decision every 5 s.
- A label must be observed in two consecutive windows before a switch.
- Cooldown of three windows after a switch, six after a rollback.
- Rollback if p99 exceeds twice the trained fixed baseline for two windows, or throughput falls below 90% of it.
- Unknown labels fall back to the fixed period.
- Labels come from the application's declared mode, never from future load or a post-hoc fastest setting.

## Metrics

Primary: geometric mean, over complete sequence blocks, of the stage-p99 ratio of each arm to the trained fixed period, with the two modes weighted equally.
Secondary: within-mode throughput ratio, p99.9, switch overhead, rollbacks, response time and CPU use.
Intervals: resample complete sequence blocks, 50,000 draws.

## Adapter guarantees exercised by tests

- Only the subtree created for the experiment is written.
- The parent fraction is fixed at 50 ms per 100 ms by construction.
- Settings outside {H5, H10, H25, H50, H100} are rejected.
- Every write is read back and verified.
- Any exception or normal exit restores the previous value.

These are synthetic checks; they are not evidence of production readiness.

## Why not executed here

One block costs 8 arms × 4 stages × 60 s ≈ 32 min; ten blocks exceed five hours, and the run must not overlap production or an unvalidated controller. Executing it requires a separate freeze, a dedicated idle window and the same node checks as Rounds 9–10. Until then the paper must not claim a controller benefit.
