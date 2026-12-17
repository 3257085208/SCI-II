# Simulated editorial decision and referee reports

Internal revision exercise for the 20-page v15 manuscript at SCI-II 7520eeb. No journal decision or acceptance is implied.

## Associate editor

**Major revision.** The most persuasive result is that reducing the quota period changes tail latency in opposite directions under periodic bursts and saturated closed clients. The paper should establish this observation first, explain which features of a simplified CPU supply model survive measurement, then evaluate the controller as an application of the result. The online comparison is informative even if the controller has a narrow operating range. Please give whole-stage results priority in deployment claims.

## Reviewer 1 — Operating systems and kernel scheduling

The comparison at fixed nominal capacity is useful. The gap between a periodic supply abstraction and Linux runtime accounting limits how strongly the paper can identify a kernel mechanism.

- **R1-1.** Distinguish prior runtime-accounting fixes, credit mechanisms and SLO controllers from changing the replenishment period at a fixed fraction. An observed kernel constraint alone carries little novelty.
- **R1-2.** Define the usable residual budget, renewal rule and equality case in Proposition 2. Pinning removes migration but does not eliminate local runtime accounting. Explain the omitted slice and expiry effects.
- **R1-3.** Separate impulse fit from the residuals of finite arrival waves. Explain how completion of CPU work differs from a request latency percentile. Give an example where the model misses the application outcome.
- **R1-4.** Restrict the burst-credit cap to tested builds and update sequences. Distinguish a rejected write from the state retained after a failed update.

**Recommendation.** Major revision. The evidence warrants a scoped empirical claim.

## Reviewer 2 — Experimental systems and performance evaluation

The paired observations support the reversal. Readers need to see the uncertainty of each system-level comparison without relying on the aggregate request count.

- **R2-1.** State which results depend on one pinned service core and local sockets. The cross-ISA microbenchmarks cannot establish application performance on a multicore cluster.
- **R2-2.** Report the unit of replication per contrast, preserve pairings and show small-sample sensitivity. Describe randomized ordering separately from independence across hosts.
- **R2-3.** The Xeon whole-stage interval spans one. Show both host intervals, closed costs and the first-second exclusion beside each other. Avoid selecting a primary endpoint after observing the outcomes.
- **R2-4.** Assess whether period, duration, phase, overlapping arrivals and service demand alter the result. Separate classifier behavior under ideal schedules from latency under backpressure.
- **R2-5.** Distinguish guest-visible CPU identifiers from verified host configuration. Mark unobserved host scheduling, topology and frequency settings explicitly.

**Recommendation.** Major revision. More requests at the same setting would add little information.

## Reviewer 3 — Adaptive resource management and architecture

The fast classifier is a credible prototype. Its operating assumptions need to be tested against the decision clock and the action being optimized.

- **R3-1.** Report how the 400 ms clock interacts with burst intervals other than 200 ms. Disclose phase-specific failures, sparse uniform traffic, and the distinction between classifying bursts and minimizing latency.
- **R3-2.** Specify the observation site, thresholds, tie handling, state retention, confirmation, cooldown, emergency exit and behavior after a write error. Reconcile controller and stage clocks.
- **R3-3.** Define joint ratios, their denominator, stage weighting and resampling order. Clarify whether a stage percentile includes drainage.
- **R3-4.** Separate write duration from total CPU and telemetry overhead. Quantify oscillation and explain which fault handling was actually tested.
- **R3-5.** Include the focal child in the capacity condition and account for demand carried into the parent window. Quotas alone cannot guarantee minimum service.

**Recommendation.** Major revision. Keep the design contribution conditional on measured workloads and make its failure cases reproducible.
