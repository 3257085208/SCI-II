# Mock review (v1.1, internal)

This is an internal stress test written by the author's tooling. It is not a journal review and no external reviewer was involved.

## Editor screen

**Recommendation: send out for review.** The manuscript now has a complete arc: a microbenchmark observation, an application-level reversal, a replication on a second guest, an interval-order experiment, a hierarchy control and a workload-scope screen. Length is 16 pages, within the journal's limit.

Reservations: (i) the selection screen is the most attractive result and also the most fragile; the title does not mention it, so the abstract's last paragraph must not read as a controller claim; (ii) the paper still reports a single application family (Redis) plus two light workloads.

## Scheduler expert

1. **The hierarchy control is the strongest addition.** $E/S=0.95$ (0.83–1.10) shows the penalty survives without a parent limit, and $S$ alone gives 1.98. This directly answers the follow-up promised in v1.0.
2. **But no kernel observation is added.** `cpu.stat` snapshots still cover whole calls. The text is careful, yet a reviewer will ask for at least one trial with per-throttle timestamps aligned to the request stream.
3. **Burst versus closed** now differ by 1.69 versus 0.27 under the same hierarchy. The paper attributes this to queueing dynamics; a scheduler reviewer would want that argument made explicit rather than implied.
4. The one-percentage-point headroom contrast (0.90, 0.75–1.08) is underpowered; consider reporting it as a manipulation check rather than a result.

## Cloud resource management expert

1. The selection screen answers the operator's question directly: with known modes, per-mode periods beat the best fixed period by 40% on held-out blocks. The caveats are stated, but the number will be quoted out of context; consider moving it to a clearly labelled subsection.
2. GET and static-file null results are useful but only at 3,000 requests/s. The paper says so; keep that sentence in the abstract-adjacent discussion.
3. Still no Kubernetes framing. A short paragraph mapping `cpu.max` period to the container runtime would help practitioners.
4. Throughput is report as identical (1.000) across all arms; with 16 closed clients this is expected, and the paper should say why rather than leaving it as a bare interval.

## Measurement expert

1. Four hundred runs with a prespecified screen and a training/held-out split is a real improvement over v1.0.
2. **Multiple comparisons**: eight contrasts in Round 10 plus the earlier ones, all with 95% exploratory intervals. Either state that intervals are descriptive or adjust.
3. The twelve unconstrained control runs are excluded from contrasts; that is correct, but their p99 should be shown once so readers can see the quota effect size.
4. Held-out evidence rests on five double-blocks; the interval 0.57–0.62 is narrow only because blocks are homogeneous. Say so.
5. The dispatch timestamp still does not establish server arrival; the text acknowledges this.

## What survives

- The period effect is real, replicated, and conditional on load shape and workload CPU intensity.
- It does not require a parent limit.
- A per-mode choice would have helped in this controlled setting, but no controller was validated.

## What must change before submission

1. A short paragraph on kernel-side evidence and why it is absent.
2. A statement about interval interpretation (descriptive, not confirmatory).
3. The control-run p99 table.
4. Kubernetes mapping paragraph.
5. Confirm author, funding and data-availability statements.
