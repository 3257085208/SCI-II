# Round 11 prospective replay protocol

This implementation amends the arm count in finish/ROUND11_PLAN.md before the first real replay. The historical plan is preserved. The only evidence here is a local integration test without quotas. An application supplies the completed window's label. There is no automatic mode classifier.

## Design

Run only on the reserved idle LEC-069 guest with Redis 8.0.2, two CPUs, the original kernel family and an empty delegated cgroup v2 subtree. No other jobs or traffic are permitted. Allow four hours of timed work plus warm-up, pilot, compression and evaluation. Run the pilot and all ten blocks once with launch.py. A fresh directory and a separate time reservation are required after a failed attempt. Preserve the failure and its logs. Do not replace individual trials.

Each block randomizes the five fixed periods and one adaptive arm (APC). H5 is also the training-best fixed period. The retrospective reference takes the lowest observed stage p99 among fixed runs within each block and uses that same run for secondary outcomes. It benefits from hindsight and measurement noise. Neither reference needs another service run.

Each arm starts a fresh Redis process on CPU 0. The driver and decision loop share CPU 1. Sixteen Unix socket connections persist across all four stages. The workload alternates between 600 Lua calls scheduled over 40 ms every 200 ms and 16 synchronous clients. Starts are balanced by block. A 5 s burst warm-up precedes the timed sequence. The start offset is shared within block. Closed requests drain at the transition, with any delay to the next burst counted from its original schedule. Each formal stage lasts 60 s. The pilot runs APC and H5 for four 15 s stages each. Pilot gates require both complete traces, burst dispatch p99 below 40 ms, no late burst completions and at least one switch. The pilot is excluded from analysis.

## Decisions

Parent receives 50 ms per 100 ms. Every child setting uses 51% of one CPU. Start APC at H5. After two consecutive completed 5 s labels choose H100 for bursts or H5 for closed. Hold decisions for three more windows after switching. Override with H5 and hold for six windows on unknown labels or two adjacent same-mode windows exceeding twice the training H5 p99 or falling below 90% of training H5 reply rate. Either violation must persist separately. Counters reset at stage boundaries. Windows use replies completed within the same stage. Decisions do not consume future requests. The final window is logged without another switch. The live runner creates and removes its own groups and checks writes. It requires exclusive access. A process crash may still require operator cleanup.

## Estimation

Include switching, cooldown, safety fallbacks and late replies. Assign latency by scheduled stage, including drain. Count throughput by replies within the originating stage. The zero-based quantile index is floor(p times n). For each block take the mean log ratio of the four stage p99s to their matched H5 values. Exponentiate the across-block mean. Use the same procedure per mode, for p99.9 and reply rate. Report exploratory percentile intervals from 50,000 complete-block resamples. There are ten independent resampling units under the block independence assumption. The primary contrast is APC against H5. Report all fixed comparisons without selecting a new baseline. No automatic go-live decision.

windows.csv includes completion-triggered latency, scheduled-window latency, decision timestamp relative to run origin, decision delay, write plus readback time on changes and fallback transitions. runs.csv gives service CPU use including warm-up. Late replies, poor dispatch, controller failures and incomplete blocks must be disclosed. No result is valid if a formal arm is missing. Throughput of a fully served open schedule is capped by construction.
