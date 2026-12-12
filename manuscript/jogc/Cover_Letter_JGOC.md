# Cover letter — Journal of Grid Computing

Kaixiang Nie
Fujian Chuanzheng Communications College, Fuzhou, Fujian, China
me@niekaixiang.com

Dear Editor-in-Chief,

I submit for consideration in the *Journal of Grid Computing* the manuscript
**Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts**.

Capacity accounting is where the higher layers of cloud and grid infrastructure get their inputs.
Placement, autoscaling and federation-level admission all assume that the sellable capacity of a node is
known. For the small hosts that carry a large share of the VPS market that assumption fails, and it fails
for reasons specific to the segment: quotas censor the demand signal, tenant bursts share phase structure,
and short histories force sampling decisions.

The manuscript treats these as one design problem, asks what a host has to observe before it can price
capacity safely, and answers with three results. A throttle-corrected demand estimate, together with the
conditions under which it is exact and a construction showing where no estimator working from aggregate
counters can be right. A capacity law driven by phase structure rather than average utilization, supported
by an intervention in which only the phase of the tenants changes and sellable capacity moves by a factor
of 2 to 4. And an admission controller built on both, the only policy of seven that holds the customer
quality bar in both phase regimes.

The evidence is direct. Two testbeds we built, a nested 4-vCPU host and a 96-thread bare-metal machine
carrying a 64-VM fleet, support a seven-policy fourteen-round comparison on identical arrival streams.
Read-only telemetry from two production hosts (285 VMs configured, 8.3x vCPU oversubscription) anchors the
workload model. Every claim carries round-level statistics and explicit boundaries, and all drivers, raw
traces and analysis scripts are public.

For the journal's readership the results are rules that can be checked against a deployment rather than
believed: which control primitives actually protect tail latency (isolation before hard caps, and never
soft priorities), how much memory density balloon-free reclaim buys without tenant-visible regressions
(33.4% of fleet RAM), and where prediction stops being useful when the only history available is censored.

The manuscript is original, has not been published elsewhere and is not under consideration by another
journal. The author declares no competing interests. Production telemetry was collected read-only on
infrastructure operated by the author, pseudonymised, and is reported only in aggregate form; no
user-identifying data are included.

Thank you for your consideration.

Sincerely,
Kaixiang Nie

---

## Notes for the author (delete before sending)

- Suggested reviewers carried over from the earlier JNSM package and **not yet verified for JoGC**:
  Thomas Ledoux (Thomas.Ledoux@imt-atlantique.fr, IMT Atlantique), Pierre Jacquet
  (pierre.jacquet@inria.fr, Inria), Romain Rouvoy (romain.rouvoy@univ-lille.fr, Universite de Lille).
  All three are authors of closely related work that this paper cites; Springer asks for reviewers who
  are independent of the work, so add at least one reviewer from outside that group, or omit the list.
- JoGC is a hybrid journal: choose the subscription route (no APC) or Open Choice (APC applies) at
  acceptance, not at submission.
- No ORCID is supplied (the author has none); the title page carries no ORCID line.
