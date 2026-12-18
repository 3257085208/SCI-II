# Scope of the novelty claim

This is a focused comparison with the existing SCI-II bibliography and internal search ledger. New OpenAlex and Crossref queries were blocked by the network. No claim of priority, comprehensive coverage or independent DOI verification is justified.

* Schroeder, Wierman and Harchol-Balter, Open Versus Closed: A Cautionary Tale (NSDI 2006). A closed client waits for replies and service can shape measured traffic. That feedback is established background. Ask whether this effect specifically biases CPU-period selection based on occupied dispatch slots.
* Ugedal and Kumar, Mitigating Unnecessary Throttling in Linux CFS Bandwidth Control (SBAC-PAD 2022, as cited in v18). Separate runtime accounting and quota enforcement from client-side offer measurements.
* CEDULE (ICAC 2018) and Autothrottle (NSDI 2024), as indexed in v18. Compare resource action, feedback variable, controlled objective and transition costs before attributing novelty to an adaptive policy.
* Queue occupancy, outstanding work, time averaging and threshold rules are standard measurements. Neither an in-flight counter nor the name of a new policy establishes novelty. A narrower contribution could be identifying when throttling changes the very dispatch signal used to tune periods, reproducing the resulting failure and testing a low-state diagnostic against simpler alternatives on the same input stream.

An independent search should combine CPU bandwidth control / cpu.max / CFS period with queue drainage, in-flight concurrency, request pacing, feedback bias, control-induced measurement, closed-loop load generation and backpressure. Check systems that sample pending requests or queue nonempty time for autoscaling. Record direct comparison papers and failures to retrieve sources before revising related work.

Deployment boundary: the meter assumes a common monotonic clock and complete dispatch and completion events at one client or proxy. It cannot be reconstructed from cpu.stat alone, and cannot distinguish server execution from queued socket replies. Multiple clients require coordination or a common proxy. Sequential benchmarks with think time and overlapping open pulses are deliberate counterexamples.
