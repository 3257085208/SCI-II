# Protocol B3 — Prescribed H100->H5 switching mechanism (frozen before first B3 run)

## Specialized short mechanism design (declared before data)
Common prelude 12.0 s B200 periodic bursts (period200ms,width40ms,600 req/frame ->36,000 requests) followed immediately by formal Closed16 56.0 s; 16 conns, Redis-Lua, 2.0 s warm B200 (6000 replies) before measured stages. All arms use identical stages, offset/seed within block, full Meter + Guard shadow logging (no live controller). Per host 20 complete paired blocks x7 arms S0..S6=140 arm-runs (280 total); within block seven arms run in seed-19019 random order. Effective measured stage total68 s/arm-run, 170 x400 ms windows per run. Blocks differ only random arm order/offset/seed; no forward/reverse because prelude must precede closed by protocol design (block index is replication, order of arms randomized).
- S0: initial H5, no writes (H5 throughout).
- S1: initial H5, no scheduled policy; repeated same-config H5 write+readback at every 400 ms window boundary for entire 68 s run (170 writes).
- S2: initial H100 during 12 s prelude; at Closed16 start (0 ms) scheduled write to H5 and readback.
- S3: initial H100 prelude; at Closed16 start+400 ms scheduled H5 write.
- S4: +100 ms; S5:+50 ms scheduled H5 write.
- S6: initial H100 throughout, no writes.
Switch times are protocol-fixed clock times independent of requests/classifier; scheduled task logs due/wake/write/readback actual ns in switches.csv; windows rows carry actual setting/effective proxy readback. Initial cgroup setting is verified equal to arm initial. All arms same parent/child ratios (H100 "51000 100000", H5 "2550 5000").

## Endpoints and analysis
Hard failures as master; require 20/20 blocks x7 arms rc0 and raw/audit integrity. Primary mechanism contrast: Closed16 p99 ratio S_k/S0 for k=1..6, paired block log ratios, 20k block bootstrap seed19100, two-sided95% CI, improved counts; full56s primary; also completion-rate ratio. Predeclared time slices of closed stage by send-time attribution (replies retained past slice; recomputed per stage then paired log ratio): 0-50,0-100,0-200,0-400 ms,0-1s,1-5s,5-14s,14-28s,28-56s,full56; masks overlap and are secondary early diagnostics; high-quantile instability for small slices reported with n. Also report per-stage actual first write time, switch success, write/readback durations, short write impact S1 vs S0, late>250 fraction, p99.9/max, and burden of prelude (S0 vs Round18 fixed H5 not directly identical due shorter warm; do not pool). Direct measured evidence only for observable timeline/counters; internal kernel causal mechanism only if Task C logs support; otherwise hypotheses only. No tuning/relaxation from B3; B3 only diagnoses.
