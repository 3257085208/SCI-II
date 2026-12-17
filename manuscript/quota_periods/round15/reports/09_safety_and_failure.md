# 09 — Safety, failure handling and local robustness tests

Status of Experiment F: local unit tests only. No system-level fault injection was performed; no crash-safety, production-readiness or fault-tolerance claim is made.

## Local unit tests (harness/test_r15.py; 17 tests, all pass on 2026-12-17 before and after the runs)

| Area | Tests | Result |
|---|---|---|
| Schedule generators | 200 ms/40 ms/600 schedule identical to Round 14 for offsets below 1 ms; 350 ms rate; ordering; warm-disabled path | ok |
| Window accounting | aligned stages all PURE, covered = stage, uncovered = 0; 40.2 s non-multiple stages produce MIXED windows with per-stage overlap sums, PURE windows strictly inside one stage, covered + uncovered = total, uncovered > 0 | ok |
| Write safety | successful write + readback text and ordering; parent changed before write -> RuntimeError and child untouched; readback mismatch (simulated) -> RuntimeError; invalid target rejected before any write | ok |
| Controllers | Sparse priority rules (>=0.85 closed, <=0.72 burst, otherwise identical to original on [(3000,0.80,1.2),(3500,0.79,0.4),(4200,0.80,0.3),(3000,0.76,0.9)]); Sparse enters H100 at f<=0.72 with high rate while original stays H5; rate_only / slot_only classifications; static arms have no controller | ok |
| Step behaviour | rollback flag and H100->H5 exit; zero-request window yields sched_rps 0 and no exception; exact settings strings 2550 5000, 51000 100000, parent 50000 100000 | ok |

## Runtime guards active in the formal runs

- Every write is followed by a readback of child cpu.max; a mismatch raises and the run is recorded in failures.csv (none occurred).
- Before and after each write the parent cpu.max is read; if it is not exactly 50000 100000 the write raises (none occurred).
- The parent and child were created per run inside the fresh delegated subtree /sys/fs/cgroup/r15_delegated; the subtree was verified to have no child directories at cleanup and removed with rmdir.
- Every request carries a connection id and stage-local index; replies are verified against the exact expected RESP reply (:50005000) or the Lua return; all replies were received and validated.
- Host steal was 0.0% in every run; no run was lost; failures.csv was never created.

## What is NOT established (F items 3-12)

- Behaviour when the parent cgroup is changed externally during a live run, real kernel rejection of an invalid write, or real readback divergence were not exercised on the guests; they are covered only by simulated local tests. The controller has no retry/recovery loop of its own beyond the hard fail on mismatch.
- Observation of empty windows and missing timestamps was tested only as zero-input calls; no recovery semantics exist for malformed records.
- Transient severe load changes, rollback storms under such changes and fallback-to-fixed under fault were not tested live; Experiment C (transitions) was not run.
