# Author work plan and response evidence

All rows refer to v15. This is a prospective revision plan. Only the linked diagnostics and draft material have been prepared. Do not claim that a proposed experiment has been run.

| ID | Priority and target | Action and acceptance evidence |
|---|---|---|
| R1-1 | P0 §§1,8 | Compare the control variable, fixed share, load process and outcome with prior accounting, burst and SLO work. Verify the original papers before claiming priority. |
| R1-2 | P0 §2 Eqs. 1–2 | Insert the residual definition in METHODS. Check W at and on both sides of Q and the initial supply, including equality of residual and time to renewal. |
| R1-3 | P0 §§2,6,9 | Tabulate impulse MAE separately from the signed 40 ms wave residuals. Retain both residual signs and units. Remove application prediction language. |
| R1-4 | P0 §4 and supplement | List accepted, rejected and read-back values by build and write order from K_burst. No extrapolation to all kernels. |
| R2-1 | P1 §§3,9 | Retain one-core scope or execute experiment B below. Keep ARM and Linux 6.18 microbenchmarks separate from application results. |
| R2-2 | P0 §3 and supplement | Use review_v15/check.py and results.txt. Publish per-block estimates and sign-flip assumptions. Show n for every contrast, including four-block exploratory sweeps. |
| R2-3 | P0 Abstract, §§7,9 | Insert whole-stage, steady and closed results together. Keep Xeon uncertainty explicit. |
| R2-4 | P0 §5 Table 4, §7 | Use short/long for static comparisons, reciprocating interval endpoints in reverse order. Retain controller/H5 separately. Include stress.csv and limit its scope. |
| R2-5 | P1 §3 platform table | Annotate observed, provider-reported and unavailable fields using preflight logs. Never infer physical pinning, host kernel, Turbo or SMT from vCPU names. |
| R3-1 | P0 §7 Fig. 7 | Report experiment A including the 350 ms failure and the phase range. Add real traces only if claiming generalization. |
| R3-2 | P0 §7 Algorithm 1, Tables 6–7 | Insert METHODS and state.svg. Rebuild window labels from timestamps for R13 and R14. Separate pure, mixed and uncovered time. Preserve measured actions. |
| R3-3 | P0 §§3,7 and S11–S13 | Specify joint metrics and pairwise exclusions. Verify against public stages and keep both denominators visible. |
| R3-4 | P1 §7 and supplement | Report measured switch cost and actual transitions separately. Run experiment C before claiming negligible total overhead. |
| R3-5 | P0 §7 Table 7 | Replace sibling-only slack with all-child demand and distinguish admission feasibility from guaranteed service. |

## Experiment A — executed offline

Run `python stress.py /path/to/round14` from this directory with NumPy and pandas. Pass the directory holding the unmodified v15 clients.py, protocol.py and cgroups.py. The script overwrites the derived stress.csv. Each sequence starts at H5 with one-window confirmation, 150 decisions and a 60 s horizon. Periodic pulses have P times 3 requests per period in ms, evenly spaced at bin midpoints across their width. Phase offsets cover [0,P) every 5 ms. Mean rate is nominal over complete cycles. Finite endpoints may differ. Superposition uses two 1,500/s streams with periods 150 and 250 ms and 40 relative offsets from 0 to 195 ms. Poisson controls use independent slot counts with 40 seeds per rate. No CPU or response process was simulated.

Across 690 schedules and 103,500 decisions, H100 target fractions for 40 ms pulses were 1.000 at periods 150, 200 and 250 ms. At 350 ms the phase mean was 0.4931 (range 0.4267–1.000), with 42 switches for phase zero. At 350 ms the 10 and 80 ms width means were 0.4931 and 0.6055. Both Poisson controls (500 and 3,000/s) stayed at H5. Each 350 ms frame has 1,050 requests. Two complete pulses in 400 ms produce 5,250/s, exceeding the 4,200/s immediate exit threshold despite the lower long-run rate. Phase sweeps are deterministic scenarios, not independent service trials. This is neither an error rate against an optimal period nor an online latency estimate.

## Experiments B and C — proposed only

B. On an authorized idle multicore guest, reserve a separate driver core. Compare a single worker on one core with two independent workers sharing the same child on two cores. Keep the aggregate parent and child CPU budgets and total offered demand unchanged. Cross H5/H50 with periodic and closed workloads. Randomize within matched blocks, record worker placement, throttling, dispatch, throughput and whole-stage p99. Treat this as a joint change in execution topology and worker count. Add two workers on one core to isolate placement.

C. On the same guest and schedules compare fixed H5 with observation disabled, observation only, shadow decisions without writes, and live switching. Measure thread CPU, process CPU, decision delay, write/readback duration, changes per minute, throughput and p99. Isolate observation and decision cost with the fixed-policy arms. Live minus shadow also contains service-policy changes. Include 200 and 350 ms periodic cases. Record failures on a disposable mock first. Freeze seeds, endpoint, block count based on pilot variance and stopping rule before formal runs.

## Final editorial checks

Directly cite the public release v1.5.0 and commit 88dbb8a. The tag and main resolved to the same commit at review time. Confirm raw data retention and any DOI before promising access. Shorten the abstract, remove internal identifiers, split dense tables, increase figure lettering and verify every citation against its source. Keep the simulation label on these reports.
