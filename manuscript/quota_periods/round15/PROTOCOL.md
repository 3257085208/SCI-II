# Round 15 — Prospective Protocol (frozen before the first formal run)

Repository baseline: 3257085208/SCI-II master f7c44456004b22941141754f4bf5a94bc108fe01 (v16 working manuscript).
Historical data (Rounds 5–14) and v16 paper text are not modified. Round 14 kit files are imported unchanged
(clients.py, cgroups.py, protocol.py); Round 15 adds only the files under round15/harness.

## 0. Scope and red lines

- Hosts: only the two authorized idle 2-vCPU guests LEC-069 and LEC-058. No other node, no production host,
  no bare-metal or newly rented machine, never LEC-065. Each guest runs at most one experiment at a time.
- No change to global scheduler parameters, kernel, services, SSH authorization, packages or cron.
  Only the freshly created delegated subtree /sys/fs/cgroup/r15_delegated is touched, and it is removed at the end.
- Redis listens on a private Unix socket only (no TCP port). All identifiers in outputs use LEC aliases.
- No --allow-busy / --skip-kit-check / --blocks / --scale-s style overrides exist in this harness.
- Every run is kept. Failed runs are written to failures.csv and are never silently retried or replaced.

## 1. What is new relative to Round 14, and why

Round 14 controllers, arms and workload driver were used as the comparator. Round 15 adds:
1. generalized periodic-burst schedule: period P ms, width W ms, R = 3000 * P / 1000 requests per frame
   (200 ms -> 600, 350 ms -> 1050, 150 ms -> 450, 250 ms -> 750), spread uniformly inside the width;
2. the Sparse-priority controller exactly as in v16/diagnostics/compare.py (subclass of the unchanged
   Round 14 ApcRateLiveController: if active_slot_frac >= 0.85 -> closed; if <= 0.72 -> burst; else original combined);
3. absolute-clock window accounting. Control windows are the global 400 ms windows starting at the run
   reference clock (ref_ns + gw*400 ms). Stage boundaries may fall inside a window. Every window is classified
   PURE (entirely inside one stage), MIXED (straddles a boundary; the per-stage overlap ns are recorded) or
   UNCOVERED (part of a stage outside any complete PURE window). round(stage/window) is NOT used to assign windows.
   All formal A stages are multiples of 400 ms, so all formal windows are PURE and uncovered = 0; the classifier is
   unit-tested on non-multiple stages.
4. per-window timestamps: window_start_ns, window_end_ns, wake_ns, decision_cost_ns, write_start_ns, write_end_ns,
   readback_ns (all monotonic ns from ref_ns), plus the readback text of cpu.max and of the parent. A write that
   does not read back exactly, or a parent whose cpu.max is not "50000 100000", raises and the run is recorded as failed.

## 2. Arms (frozen)

| Arm | Definition | Child cpu.max | Parent cpu.max |
|---|---|---|---|
| H5 | fixed short period | 2550 5000 | 50000 100000 |
| H100 | fixed long period | 51000 100000 | 50000 100000 |
| APC_orig (A2) | Round 14 ApcRateLiveController(confirm_windows=1, mode="combined") | starts H5, controller may write H100/H5 | 50000 100000 |
| APC_sparse (A3) | v16 Sparse subclass, confirm_windows=1, mode="combined" | same | same |
| APC_rate_only (A4) | Round 14 mode="rate_only" | same | same |
| APC_slot_only (A5) | Round 14 mode="slot_only" (optional arm; not used in formal A) | same | same |

Controller constants (unchanged APC_RATE_CFG): window 400 ms, 20 sub-slots of 20 ms, burst_max_active_frac 0.72,
closed_min_active_frac 0.85, burst_rps_ceiling 3800, closed_rps_floor 4200, confirmation 1, switch cooldown 1,
rollback cooldown 3. All controllers start at H5, receive only their own window's offered/completed counts and
sub-slot occupancy, never see future traffic or labels. Nominal child quota ratio 51 % under a 50 % parent gives
the same effective 50 % long-term capacity in every arm.

## 3. Experiment A (P0, executed on both LEC-069 and LEC-058 in parallel)

Workload: CPU-bound Redis Lua EVALSHA (round14 redis_lua), 16 persistent Unix-socket connections, server pinned to
CPU0 in the child cgroup, driver+supervisor on CPU1. 3000 req/s mean offered rate. Burst = 40 ms of arrivals every
200 ms (600 requests) or 350 ms (1050 requests). Arrival schedules are precomputed before the clock origin.

Design per node: 12 paired blocks (fixed a priori by the time budget; target 20 not reached). Each block runs the
5 arms H5, H100, APC_orig, APC_sparse, APC_rate_only in a randomized order drawn from seed 202615:A:<alias>:<block>.
All arms of a block share the same offset_us. Each arm-run: warm-up 5 s of the 200 ms schedule (not measured), then
4 consecutive 60 s stages without restarting Redis or the controller:
even blocks [B200, B350, B350, B200], odd blocks [B350, B200, B200, B350]. Offsets (ms, relative to the global
clock) by block: 0, 40, 80, 120, 160, 200, 240, 280, 320, 17, 137, 257. Seeds per arm-run are in freeze/plan.json.
Controller state and Redis process persist across all four stages of a run. Per-request raw traces are archived
for block 0 of each node (all 5 arms); blocks 1–11 are archived as per-window and per-stage aggregates only
(declared before measurement to keep the private repository within its size budget).

Primary endpoint: paired block-level ratio Sparse/Original of whole-stage p99 at B350 (whole-stage = all requests
whose planned arrival falls in the 60 s stage, including the first second and the stage end). Per block and arm the
B350 statistic is the geometric mean of the two B350 stage p99 values. The block effect is log(Sparse)-log(Original);
the reported effect is the geometric mean of the 12 per-block ratios with a 95 % paired block bootstrap CI
(50000 resamples of blocks, percentile), median, IQR, improved/worsened block counts, worst block, exact sign-flip
p-value (2^12 sign patterns), and Holm-adjusted p-values within the declared family.

Secondary endpoints (same block pairing): whole-stage p50, p95, p99.9, max latency, steady p99 and p99.9
(excluding the first 1.0 s of each stage), dispatch p99, response p99, completed requests per second, scheduled and
completed counts, late replies (latency > 250 ms, frozen application-proxy deadline) and their rate per 1000,
switches per minute, rollbacks per minute, H100 target share (fraction of windows whose target is H100),
actual H100 residency (time-weighted from readback timestamps), nr_throttled, throttled_usec, usage_usec,
steal_pct, decision/write/readback durations. All five arms are reported against H5 and against APC_orig.

Joint metric: per block and arm, geometric mean of stage p99 over all four measured stages (B200 and B350 equally
weighted) -> ratio vs baseline -> geometric mean over blocks ("joint geometric mean of p99 ratios"). It is not a
pooled request p99 and not a request-weighted latency.

Throughput non-inferiority: frozen margin 2 %; one-sided 95 % lower bootstrap bound of the completed-requests
ratio (candidate/baseline) >= 0.98 is required to claim non-inferiority. Open-loop completion at the fixed plan
only shows the offered rate was met, not equal maximum capacity.

## 4. Other experiments (pre-registered scope; executed only if the budget allows, otherwise NOT_RUN)

- B (classifier robustness): matrix period {150,200,250,350} ms x width {10,40,80} ms at 3000 req/s mean, arms
  H5, H100, APC_orig, APC_sparse; plus low-rate Poisson (25/50/100/500/3000 req/s), 150+250 ms mixed, jittered and
  drifting bursts. Planned minimum 6 blocks per configuration (exploratory), >= 30 s stages. H100 selection share
  is never called accuracy.
- C (dynamic transitions): B350->Closed, Closed->B350, B200->B350, B350->B200, B350->P3000, P3000->Closed,
  Closed->P500, P500->B350; 4-5 continuous stages per run, 40 s or 60 s stages (multiples of 400 ms) plus one
  non-multiple exploratory sequence; controller and Redis persist across stages; transition-window results reported
  with whole-stage results.
- D (overhead): D0 H5 unmonitored, D1 H5 observation only, D2 H5 original decisions without writes (shadow),
  D3 H5 Sparse decisions without writes, D4 original live, D5 Sparse live; 4 workloads (B200, B350, Closed16,
  Poisson3000); >= 10 blocks suggested. Decision cost, write and readback durations are measured per window;
  Redis process CPU time (getrusage RUSAGE_CHILDREN delta) is recorded per run. Because controller and driver
  share one Python thread, D1-D0 etc. isolate only the measured decision computation, not a separate thread.
- E (multicore): requires an authorized idle guest with >= 3 available vCPUs and a spare driver core. The only
  authorized idle guests have 2 vCPUs. Status: BLOCKED_NO_MULTICORE_NODE.
- F (safety/recovery): local unit tests only (no system-level fault injection). No crash-safety or production
  readiness is claimed.

## 5. Statistics (frozen)

Unit of inference = complete paired block. Requests are never treated as independent replicates.
Geometric mean ratios (candidate/baseline; < 1 means lower latency / better), median, IQR (linear interpolation),
95 % percentile bootstrap over blocks with 50000 resamples and fixed RNG seed 202615, per-block raw effects,
improved/worsened counts, worst block, exact sign-flip test (two-sided and one-sided in the improvement direction),
Holm-Bonferroni sensitivity over the declared family of primary and key secondary contrasts. No p-hacking, no
post-hoc outlier removal, no sample extension based on results. Non-significance is not equivalence.
All p99-type values are empirical quantiles with linear interpolation between order statistics (same as Round 14).

## 6. Exclusions, stopping, deviations

- No block is excluded for its result. A run may only be voided for loss of host isolation, parent cgroup change,
  failed write/readback or a crashed process; such events are preserved in failures.csv and reported.
- Early stop: only on the safety conditions above, or loss of SSH reachability.
- Any departure from this document is listed in reports/12_protocol_deviations.md.
- Pilot: track PILOT on LEC-069 (one short block, 12 s stages) validates the pipeline and is stored separately;
  it is not formal data and is not used for effect estimation.
