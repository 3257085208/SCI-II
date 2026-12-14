# Cover letter (draft)

Dear Editors,

We submit the manuscript *When Shorter CPU Quota Periods Increase Redis Tail Latency under Periodic Bursts*
for consideration as a research article.

The study asks how an operator should choose the period of a CPU quota when the quota fraction is held fixed.
Across paired blocks on two guests we find that shortening the child period removes long execution gaps in a
continuously runnable worker while increasing request-level tail latency for periodic Redis bursts; Poisson arrivals
at the same mean rate do not show the increase; and changing only the *order* of the same short and long inter-burst
intervals changes the size of the penalty. A final screen over five candidate periods, two workload modes and a
held-out set of blocks reports whether a per-mode selection would have beaten a single fixed period, together with
the throughput condition attached to that decision.

We believe the result is useful to operators because the period is a zero-cost parameter that is rarely chosen
deliberately, and to researchers because it separates three quantities that are often conflated: execution gaps,
offered load at the end of an active interval, and completed-request latency.

The manuscript reports measurement only. It does not claim a kernel-level mechanism, and it does not evaluate an
online controller. All raw per-request records, freeze files and analysis code are provided with SHA-256 manifests.

Thank you for your consideration.

*Author names, affiliations, funding and competing-interest statements are to be completed by the authors.*
