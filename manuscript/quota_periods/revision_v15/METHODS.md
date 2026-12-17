# Proposed manuscript text

## Supply model and scope

The initial residual r₀ denotes immediately usable service in an ideal single-server budget model. It is a latent model state. We do not observe a kernel pool or sum per-CPU balances. Renewal replaces the model budget by Q. Local carryover, slice transfers and delayed callbacks can change actual service. When r₀ equals the time τ₀ to renewal, the budget reaches zero exactly at renewal and the ideal waiting time is zero. For clarity define the first uninterrupted service interval as r₀ for r₀ < τ₀ and τ₀ + Q otherwise. Use initial waits τ₀ − r₀ and P − Q respectively. At equality the original segmented representation gives the same completion time through a zero-duration wait. The analysis describes CPU supply for an impulse. It omits application queues, delivery and the service-time distribution needed to predict request p99.

Let d* denote the focal child's required long-run CPU share and dᵢ the concurrent requirements of its siblings. Necessary average feasibility requires d* ≤ ρc and d* + Σsiblings dᵢ ≤ ρp. For finite windows compare the sum of all children's demand, including carry-in, against service available from the parent under aligned and misaligned phases. A bandwidth limit specifies a ceiling. Long-run feasibility alone gives no minimum service guarantee.

## Metrics and decision delay

For a given block and mode, take the geometric mean of the repeated stage p99 values within each arm, then divide by the corresponding H5 value. Average these log ratios equally across modes and then blocks, and exponentiate. J2 covers burst and closed. J3 adds Poisson. Resample whole blocks. Whole-stage latency includes completion of requests assigned to a stage even if they drain later. Steady latency excludes requests with assigned time less than one second after stage start. These ratios do not estimate a pooled percentile.

For a fixed latency target T, let N be the stage request count, n the count exposed to a delayed action and pL and pS the respective exceedance fractions among exposed and remaining requests. The empirical breach fraction is (n pL + (N−n) pS)/N. A conservative budget for quantile q requires n + (N−n) pS < (1−q)N when every exposed request might breach T. Use actual request counts under nonstationary traffic. A time fraction approximates n/N only with uniform arrivals. A 400 ms observation period does not bound action latency. In the four-stage replay 112 windows span 44.8 s per nominal 45 s stage. Some decisions occurred 600 ms after a transition even before write costs.

## Algorithm 1. Combined rule implemented in Round 14

The client records offers at dispatch. In each 400 ms window use 20 consecutive 20 ms slot counts. Let f be the fraction of positive counts, v the population standard deviation divided by the mean (zero if the mean is zero), and r the total divided by 0.4 seconds. Completion rate and q99 are logged only.

    current = H5, confirmations = 0, cooldown = 0
    k = 1 or 2
    for every completed window:
        if f >= 0.85 or r >= 4200: desired = H5
        else if r <= 3800 and (f <= 0.72 or v >= 1): desired = H100
        else: desired = current
        if current == H100 and desired == H5:
            current = H5; confirmations = 0; cooldown = 3
        else if cooldown > 0: cooldown -= 1
        else if desired == current: confirmations = 0
        else:
            confirmations += 1
            if confirmations >= k:
                current = desired; confirmations = 0; cooldown = k
        on change: write and verify cpu.max, then cpu.max.burst if present

A checked write can raise an exception. The immediate H5 exit is a classification response. Write-failure recovery and crash-safe restoration require separate tests. The window target denotes the decision after observation. For time spent at a setting, use prior state and actual switch timestamps.

## Suggested results paragraph

The one-window controller reduced the whole-stage joint ratio relative to H5 to 0.897 [0.823, 0.980] on EPYC and 0.914 [0.839, 1.003] on Xeon. Closed-mode point estimates increased to 1.088 and 1.028. Excluding the first second of each stage gave joint ratios of 0.870 and 0.8855. Each guest contributed ten paired blocks. The Xeon whole-stage interval includes unity. An exploratory two-sided sign-flip sensitivity analysis of paired log effects gave whole-stage p-values of 0.053 and 0.090 under independent sign exchangeability. These unadjusted comparisons support a workload-dependent trade-off and warrant caution about deployment.
