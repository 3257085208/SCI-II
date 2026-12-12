<!-- Journal of Grid Computing — front matter (Springer, hybrid) -->

# Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts

**Kaixiang Nie**

Fujian Chuanzheng Communications College, Fuzhou, Fujian, China

*Corresponding author:* Kaixiang Nie, me@niekaixiang.com

## Abstract

Small providers sell cheap virtual private servers (VPS) by packing many mostly idle tenants onto a few
physical cores, so oversubscription is the arithmetic of the business rather than an option. Capacity
decisions in this market usually rest on three numbers: the usage a tenant reports, the average host
utilization, and a static oversubscription ratio. Each of them fails here for a structural reason. A binding
quota truncates demand, so reported usage is only a lower bound; we characterise when a throttle-corrected
estimate recovers demand, and construct a case in which no estimator that sees only aggregate usage and
throttle counters can be correct for all workloads. Tenant bursts share phase structure, so two fleets with
the same average duty differ several-fold in the capacity they can carry, 28 against 8 seats at 20% duty and
a customer bar of P5 at or above 70%. Sampling resolution then decides whether the bursts are visible at
all. We combine the three into a capacity procedure, a corrected demand estimate, a phase-aware admission
rule and a sampling requirement, implemented as a controller and evaluated on a nested host, a 96-thread
machine carrying a 64-VM fleet, and read-only telemetry from two production hosts. The controller holds the
customer bar at 16-20 tenants under randomized phases and stops at 8 under aligned phases, where a
utilization-based baseline oversells to 40 and drops customer P5 to 16%.

**Keywords:** Cloud resource management; Oversubscription; Admission control; Censored demand; Tail latency; Virtualization

**Mathematics Subject Classification (MSC 2020):** 68M14; 68M20; 90B18; 62G15

---

# 1 Introduction

## 1.1 Setting

Cheap virtual private servers are sold on the assumption that most tenants stay idle most of the time. A
provider buys a few physical cores and sells a much larger number of small VMs, so oversubscription is not
an optimization the provider may adopt but the arithmetic of the business: "1 core, 2 GB" is affordable
because the tenant rarely asks for its core. Two hosts we operate show the scale. One carries 64 customer
VMs (70 vCPUs configured) on 4 physical cores, 8 logical threads. The other configures 285 VMs, of which
276 run, on 50 cores: 8.3x vCPU and 2.0x memory oversubscription in steady state.

The question a provider faces is therefore not whether to oversubscribe but how far, and the answer has to
come from data the provider actually has. That data is poorer than it looks. Reported usage, average
utilization and a static oversubscription ratio are the three numbers such decisions usually rest on, and
each of them fails in this operating regime for a different structural reason.

## 1.2 Why the usual capacity numbers fail

*Censoring.* CPU quotas are standard here and they protect the host, but they also destroy the signal the
provider needs. Once a tenant reaches its cap, its usage stops tracking its demand: a tenant throttled at
50% while asking for 100% looks, in aggregate counters, like a tenant that wants half a core.
Section 3.3.1 shows that better aggregation does not remove the ambiguity, because two processes can
produce identical (usage, throttle) observations with different demand; no estimator that sees only these
counters is correct for all workloads. What can be certified is narrower, a point estimate of the mean over
the running stretch together with a floor $q(1+t)$ that holds under continuous saturation.

*Phase.* Capacity is governed by when tenants work, not by how much they work on average. At the same 20%
duty, 64 tenants in random phase safely sell 28 seats at the customer bar (P5 $\geq$ 70% of baseline, with
a fine-scanned boundary of [28,32)), while the same tenants fully aligned sell 8 (boundary [8,10)). The
reverse ordering appears as well: a fleet that is 35% busy overall collapses while a fleet that is 98% busy
stays healthy. Utilization cannot separate these cases. One-second per-tenant history can, and the phase of
incoming tenants can to some extent be arranged at provisioning time.

*Resolution.* The sampling rate has to resolve the bursts whose collisions the controller prices. A monitor
averaging over a window longer than the burst reports the mean of a signal it never saw, which is why the
same policy can look safe in one configuration and oversell in another.

The three failures have one cause: the host observes less than it needs. We treat that as a design problem
rather than a modelling one, and ask what observation set is necessary and how small it can be while still
supporting a safe admission decision. Section 3.6 answers the first half of that question for the capabilities
we use; the evaluation answers the second half for our workload family.

## 1.3 Approach

Fig. 1 shows the study pipeline. Two testbeds make the questions measurable: a nested Proxmox VE host
(4 vCPU, 19.5 GiB, 16 tenants) and a bare-metal machine (2x Xeon 8259CL, 96 threads, 991 GiB, a 64-VM
fleet), with isolation claims checked against the SMT and NUMA topology. Read-only telemetry from the two
production hosts anchors the workload model.

![Fig. 1 Study pipeline: Identify -> Predict -> Actuate with the minimal observation set](figures/Fig1.png)

For identification we analyse the censoring estimator (Section 3.3.1), validate it over 90 paired cycles and
run a three-estimator ablation (naive, quota-scaled, throttle-corrected) on a mixed-occupancy workload. For
prediction we derive a capacity law $N^* = C/(\varphi + (1-\varphi)\rho) = C/(\rho\kappa)$, test it at
three mixed-phase operating points, and run an experiment in which only the phase of the tenants changes.
For actuation we specify a risk-calibrated admission controller (Section 5.3.1), compare it online against
six alternative policies on identical arrival streams, and measure which primitives survive stress: core
isolation, memory double gating, IO caps.

## 1.4 Results

Censoring. Five tenants pegged at a 30% quota report 1.50 cores while their true demand is 5.00 cores, a
3.3x under-report in 7 of 7 rounds. In the 50%-quota repeat, throttle-corrected estimates match the truth
over all 90 cycles while naive "release" decisions violate the SLO in 90 of 90. The 30%-quota rework
replicates the direction (naive 3.6x low; corrected median absolute error 0.55 cores, 88/90 within
$\pm$20%). A mixed-occupancy ablation (3 pegged and 3 idle at 30%, truth 3.3) gives aggregate errors of
-2.31 for the naive estimator, +0.01 for quota scaling, -0.20 for throttle correction, +2.70 for full-vCPU
and -0.16 uncapped. The +0.01 needs a warning: quota scaling is closest here only because bursty peaks
saturate the quota, and per tenant it is the corrected estimator that stays exact, while the window-averaged
throttle fraction is diluted by idle time for bursty tenants (0.033 against a true 0.10). Estimator choice
therefore has to rest on per-tenant correctness, which is why Section 9 turns to multi-resolution throttle
sequences.

Phase. The capacity law meets its three mixed-phase break points on the physical host: at $\varphi$ = 0.50
it predicts 13.3 (13 pass, 16 fail), at 0.75 it predicts 10.0 (10 pass, 13 fail), at 0.25 it predicts 20.0
(20-24 pass, 28 fail). Random-phase capacity is 3.5x the aligned figure at the primary bar, and 3.5x to 4x
across bars. The utilization counterexample (35% against 98%) holds on both testbeds.

Actuation. Isolation is the only primitive that survives every storm we ran, with physical core placement
verified. The phase-aware admission stops inside the fine-scanned synchronized bracket (8 seats, where 10
is the first failure) and meets the customer bar. Kernel Samepage Merging reclaims 21.4 GiB, 33.4% of fleet
RAM, with service P99 moving from 0.73 to 0.76 ms; idle "1 GB" VMs hold 156-315 MB of host memory once free
pages are reported back. Micro-period quotas were re-measured in the same campaign, and the earlier +35%
throughput claim is withdrawn (Section 9.1).

Evidence. The knee rests on 100 rounds in two batches, censoring on 180 cycles in two batches, the combined
stress on a 30-round campaign, and the boundary statements on a 4-round fine scan and 3 synchronized rounds.
Anomalies are reported rather than smoothed: VMs lost to the OOM killer, degraded rounds, drift between
batches. Statistics are round-clustered, with Clopper-Pearson bounds wherever a zero-failure count is
quoted.

## 1.5 Contributions

Identification of censoring, validated across batches: the running-stretch-mean estimator and the conditions
under which it is exact, a conditional floor, a construction showing aggregate non-identifiability, and
validation over 180 cycles and 60 independent rounds in two batches.

A phase-aware admission controller with intervention evidence: the full specification (pseudocode,
parameters, calibration protocol), the 14-round comparison against six policies under identical arrival
streams, the phase-arrangement intervention that changes capacity 2x to 4x with identical tenants, and
fine-scanned boundaries (synchronized [8,10), random [28,32)).

Two supporting results. The safe-capacity approximation and its three prediction artifacts (parametric
simulation, empirical forward prediction, online peak envelope) are reported at the quality the measurements
support, 4 of 5 cases with zero over-admission, the optimistic synchronized case being vetoed by the online
gate; prediction ranks risk here, the gate carries safety. A per-resource efficiency ledger separates gains
that tenants cannot see from costs that they can.

Both testbeds, the production telemetry, every script and all raw traces are released.

## 1.6 Organization

Section 2 reviews related work. Section 3 gives the system model, the metrics and the identifiability
analysis. Section 4 reports the measurement study that motivates the design, Section 5 specifies the
controller and the shaping playbook, and Section 6 documents the implementation and the testbeds. Section 7
evaluates admission and shaping, Section 8 validates the capacity law on the bare-metal host, and Section 9
covers the resource-efficiency modules. Section 10 discusses validity and Section 11 concludes.

# 2 Related Work

## 2.1 Oversubscription and Admission in Cloud Platforms

Oversubscription is central to cloud resource efficiency. AUDIBLE [1] (ASPLOS 2024) controls server capacity violations with per-tenant empirical distributions combined convolutionally, and substantially improves packing at hyperscale. Coach [2] (ASPLOS 2025) exploits long-term temporal patterns across all resources, then monitors and mitigates contention. Hestia [3] (SIGCOMM 2026) aggregates workloads by temporal complementarity, using a volatility metric (MCV) to stabilize oversubscription ratios. All three assume long, rich, correlatable history, and all three target platform-side capacity accounting.

Our setting exposes two blind spots in that line when the provider is small. The first is synchronization. Temporal complementarity works because tenant loads are out of phase. When tenant loads synchronize (hourly jobs, batch deployments, attacks), aggregation aligns the spikes, and our one-minute periodic spike timeline is direct evidence. The second is the observability gap. Hyperscalers aggregate over billing windows, whereas small providers protect themselves with hard quotas. Once a quota binds, "usage" becomes a censored observation, and Section 5 shows that decisions based on it systematically overestimate headroom (3.3× underestimate of true demand).

On the admission side, Kerveros [4] (OSDI 2023) reports production capacity bookkeeping and buffering in a large public cloud. ProtoHAIL/ProtoRAIL [5] learns risk-aware adaptive vCPU oversubscription ratios through prototypical imitation learning, with a human in the loop. Conformal demand envelopes for GPU clusters [7] (2024) turn oversubscription into calibrated risk envelopes. SCROOGEVM [6] adjusts oversubscription ratios from detected host quiescence. RSR [8] (2026) uses calibrated interval prediction to size individual VMs. These works are strong on prediction and calibration, but their evaluation targets are platform-side capacity violations or single-VM sizing. None of them asks which control mechanism actually protects business tail latency on a small host. Our controlled comparisons of CPU quotas, CPU weights, core isolation, memory double-gates and IO caps/weights answer that question, and they yield the "isolation first, hard caps second, no soft priorities" conclusion.

## 2.2 Resource-Control Primitives and Scheduling

cgroup v2 supplies the entire control surface we use: `cpu.max` (bandwidth quota and period), `cpu.weight`, `memory.high`/`memory.max`, `memory.swap.max`, `io.max`/`io.weight`/`io.latency`, and Pressure Stall Information (PSI) [16-18]. The kernel documentation defines the semantics of each knob but leaves their combined behavior under multi-tenant oversubscription open. Our measurements add facts that matter operationally. Block-IO accounting may bind to the whole-disk device rather than the mounted partition. `io.weight` distributes bandwidth only when an IO scheduler such as BFQ honors it, so the host default `none` turns it into a no-op. CPU quotas protect averages and manufacture pulse trains that hurt tail latency. Even 100× CPU weight does not protect short-request tails on a saturated host.

On the KVM scheduling side, the community has long studied lock-holder preemption and vCPU spinning under oversubscription [18] (KVM Forum 2021). A December 2025 kernel patch series (sched/kvm: Semantics-aware vCPU scheduling for oversubscribed KVM) continues that work with a vCPU debooster and IPI-aware directed yield. These mechanism-level results agree with ours. Tail latency on an oversubscribed host is not an average-value problem. The reliable way to bring tails back under control is to remove the critical workload from the contention set (isolation) rather than to fine-tune priorities within it.

## 2.3 Industrial Practice and Tools

The Kubernetes ecosystem expresses differentiated policies as "overcommit classes". Inditex's k8s-overcommit-operator [10] rewrites resource requests per workload label, and OpenShift's ClusterResourceOverride [11] controls node density through request/limit ratios. KubeVirt [12] exposes a global `cpuAllocationRatio`, and its community still requests per-VM overcommit overrides (issue #15710: opened 2025-09, closed unfixed 2026-02). Per-customer oversubscription tiers therefore remain poorly supported in practice. Research prototypes SweetSpotVM/SlackVM [13] demonstrate multi-level oversubscription templates with local schedulers. Calabi [14]'s host resource management stacks Gold/Silver/Bronze slices, guest/emulator CPU pools and pinning, and uses KSM/zram for memory oversubscription. Our work complements these artifacts with quantitative boundaries. On the memory path, for instance, compression/swap is the failure path our measurements recommend keeping off by default. Uncapped trials OOM-killed two tenants, and capped trials drained host swap. The double-gate (memory.high + memory.swap.max=0) instead bounds oversubscription without killing tenants or polluting host swap. ORCA [22] combines consolidation prediction with memory oversubscription and reports production deployment experience. Its density-versus-regression trade-off is complementary to this work.

## 2.4 Measurement Methodology

Metior [9] (ASE 2021) warns that adjacent time-series samples are not independent, so quantile comparisons must be estimated in time blocks or in independent runs. All our controlled comparisons use a fixed SLO (P99 ≤ 10 ms), identical arrival sequences and open-loop generators that log planned and actual send times, timeouts and errors. Every key conclusion is replicated: five rounds for the knee, seven for censoring, four synthesis passes. Results that do not meet this standard are labeled preliminary.

## 2.5 Positioning

The distinction from temporal-pattern work is mechanistic, and we state the boundary explicitly. Coach [2] and Hestia [3] also exploit temporal structure, but their mechanisms presuppose mobility or arrangability. Coach relies on long-term prediction and on VM types with guaranteed/oversubscribed partitions, while Hestia aggregates complementary workloads into groups and schedules them with a control-plane budget. Our regime (one or few small hosts, no migration freedom, no long history, quota-censored demand) forbids these mechanisms. PPC is therefore a read-only, measurement-driven estimator, and its new mechanism has two parts. The first is a joint block bootstrap over per-tenant 1-s phase profiles, which convolves the measured joint structure rather than the marginals. The second is a decision rule that pairs the Section 3.3.1 identifiability boundary with "point estimate + tail bar + zero-over-admission". The two settings therefore ask different questions. Prior work schedules workloads to smooth volatility; this paper predicts safe capacity and enforces it online when scheduling is unavailable.

We claim neither a new learning algorithm nor a new prediction theory. This is a measurement-driven systems study for small providers. It decomposes "multi-resource oversubscription with multiple control levers" into experimental units that can be compared separately. It quantifies which folk practices hold and which do not under short history, censored demand and mixed bursty loads. It also delivers a combined-stress-validated admission and shaping configuration. The relationship to hyperscale work is complementary. Our hosts are smaller, observability is worse, and the decision population is cheaper. Those are the operating conditions of a large share of the global low-cost VPS market.

---

# 3 System Model and Problem Definition

> This section formalizes only what the later experiments actually use. No assumption is introduced without an evaluation.

## 3.1 Platform and Tenant Model

We consider a single multi-tenant host, the typical small-provider setup, with $C$ logical CPUs, $M$ bytes of physical memory and one shared block device. Throttling and accounting are keyed to the whole-disk device. Two classes of workloads run on it:

- Sensitive services: $s$ lightweight service VMs, for example status monitoring, gateway and static serving, whose end-to-end latency must meet a service-level objective. We instrument one HTTP and one Redis service.
- Customer VMs (tenants): $n$ oversubscribed customer machines, typically 1 vCPU and a few GiB of memory. These are the revenue source. A tenant's load is described by a class: duty cycle $\rho$ (fraction of time working), period $P$, phase $\phi$ (aligned or randomized), resident memory and IO intensity. We cover four classes: pegged ($\rho{=}1$), bursty ($\rho{\approx}1/3$), idle ($\rho{\approx}1/10$) and synchronized (aligned phase).

Each tenant VM $i$ can be constrained by a control vector $a_i = (\mathrm{pin}_i, q_i, w_i, g_i, b_i, \mathrm{swapmax}_i)$, all of it through the cgroup v2 interface [15]: core set, CPU quota (`cpu.max`), CPU weight (`cpu.weight`), memory soft limit (`memory.high`), block-IO cap (`io.max`) and per-cgroup swap limit (`memory.swap.max`). Controls never change the sold configuration, so there is no migration and no down-sizing, which matches the operational envelope of small providers.

## 3.2 Service-Level Objective and Metrics

*Service SLO.* Within an evaluation window of length $W$, the $P_{99}$ of request completion latency must satisfy $P_{99} \le L$. We use $W \in [30, 120]$ s depending on the scenario and $L = 10$ ms. Thresholds are fixed before the runs and never adjusted afterwards. A window that violates is counted as a violation window. Requests are injected at a fixed rate by an open-loop generator that records planned send time, actual send time and completion. Timeouts (>2 s) and errors are counted separately and excluded from latency quantiles.

*Customer-side experience.* The work rate of a tenant is its measurable busy-loop iteration rate (it/s), compared against the unconstrained full-speed baseline, roughly 55–75 M it/s depending on load shape. This metric expresses where the cost lands. A fleet is summarised by the 5th percentile of this ratio across its tenants, written P5.

*Host-side evidence.* We read per-cgroup `cpu.stat` (`usage_usec`, `nr_throttled`, `throttled_usec`), `memory.current`/`memory.events` and `io.stat`, plus host-level `MemAvailable`/swap, the 3-second CPU busy fraction and PSI pressure counters [16].

## 3.3 Demand, Censoring, and the Observation Model

The true demand $d_i(t)$ of tenant $i$ is the CPU it would consume without quota and without contention truncation. The observable usage satisfies

$$u_i(t) \;\le\; \min\big(d_i(t),\; q_i\big),$$

Usage is truncated either by an explicit quota ($q_i$ binding) or by contention, since all tenants shrink proportionally when the host saturates. Both hide demand from a usage dashboard. We focus on quota censoring and detect it through throttle evidence:

$$\text{censored}_i(t) \;=\; \mathbf{1}\big[\Delta\,\mathrm{throttled\_usec}_i(t) > \epsilon \;\vee\; \Delta\,\mathrm{nr\_throttled}_i(t) > 0 \big],$$

that is, the tenant was actually throttled in the window. Two estimators follow:

- naive: $\hat d_i^{\text{naive}} = u_i$ (dashboards take usage as demand);
- censoring-aware (empirical estimator): if $\text{censored}_i = 1$, with throttle fraction $t_i$ over the window, take $\hat d_i = \min(\text{vCPU},\, u_i/(1-t_i))$. The formula assumes the tenant would keep burning at its unthrottled rate during throttled time. It is near-unbiased for saturated demand, our primary workload family, where the ground-truth error is ≤9% in Section 7.3.2. It over-estimates bursty demand, with a counterexample in the unit tests: true demand 0.3, quota 0.2 → estimate 1.0. It may under-estimate intermittent saturation. It is therefore an empirical estimator to be characterized per workload family, not a distribution-free bound, and "at least its full vCPU" remains the conservative fallback. If $\text{censored}_i = 0$, use $u_i$, since $u_i$ is always a (weak) lower bound on demand. The absence of throttling rules out quota censoring only, not contention shrinkage.

*History length* enters the same way. A newly arrived tenant has $T_{\text{hist}} = 0$ and admits only class priors or conservative bounds. The cold-start discussion builds on this, and a dedicated experiment is listed as future work.

### 3.3.1 Identifiability of Censoring: What Counters Can and Cannot Recover

*Observation model and assumptions.* The window $W$ spans several quota periods $P$, the quota $q$ is in cores, and the budget is $qP$ per period. Let $u$ be mean usage, $t$ the throttled-time fraction, $\bar d$ the window-mean demand, and $\overline{d}_{\text{run}}/\overline{d}_{\text{thr}}$ the mean demand inside the running and throttled stretches. Assumptions: (A1) single cgroup, work-conserving, no external steal; (A2) the budget is exhausted within the window, otherwise there is no throttle evidence; (A3) $W \gg P$, so period-boundary effects are ignored. Caveat: `throttled_usec` counts the cgroup's throttled state in real CFS and may include slack inside throttled windows. The identities below are therefore a bandwidth (budget-exhaustion) model, and the residual against the implementation is reported at the end.

Proposition 1 (what the point estimate really is, and when it is exact). When the budget is exhausted, total delivery in the window is $uW = qW$, all of it inside the unthrottled stretch. Hence
$$\hat d := \frac{q}{1-t} \;=\; \overline{d}_{\text{run}}\qquad(\text{mean demand over the running stretch}),$$
and under $d(t)\ge q$ throughout (no idle slack) we have the bias identity
$$\bar d - \hat d \;=\; t\,\big(\overline{d}_{\text{thr}} - \overline{d}_{\text{run}}\big).$$
The exactness condition is $\overline{d}_{\text{thr}} = \overline{d}_{\text{run}}$, that is, equal means over the throttled and running stretches. Constant demand is sufficient but not necessary. *Non-constant example:* take $q{=}0.3$, one 1 s period, and demand 0.6 (first 0.5 s) / 0.4 (0.25 s) / 0.8 (0.25 s). The budget is exhausted at 0.5 s, $t{=}0.5$, and $\hat d = 0.3/0.5 = 0.6 = \bar d$, although demand is plainly not constant. In general, peaks inside the running stretch followed by decay (the typical burst) produce over-estimation, and demand rising during throttle (low-then-high) produces under-estimation. The sign is shape-dependent and not identifiable from aggregates.

*Counterexamples in both directions (idealized model).* Over-estimation: $q{=}0.5$, $P{=}1$ s, demand 1.0 for the first 0.5 s and then 0.5. The budget is exhausted at 0.5 s, $t{=}0.5$, $\hat d = 1.0 > \bar d = 0.75$. Under-estimation: $q{=}0.5$, demand 0.5 for 0.9 s and then 1.0. The budget exhausts at 0.95 s, $t{=}0.05$, $\hat d = 0.526 < \bar d = 0.55$.

*Proposition 2 (conditional lower bound, under $d \ge q$).* If $d(t) \ge q$ throughout the window (continuous saturation, no slack), then
$$\bar d \;\ge\; q\,(1+t).$$
*(Proof: the running stretch accumulates exactly $qW$; the throttled stretch contributes at least $q\,tW$ because $d \ge q$ there; add and divide by $W$. Equality iff $d \equiv q$ while throttled. $\square$)* Boundary: the precondition "$d \ge q$ throughout" cannot be verified from aggregate counters. It is a property of the target workload family (continuous saturation), not a per-tenant certification. In the system this floor is used only for tenants with continuous throttle evidence, the conservative backstop of Section 3.3. For everyone else we report the point estimate plus uncertainty and claim no bound.

*Boundary (counterexample):* "continuous throttling" and "d>=q throughout" are not equivalent. Take q=0.2 with demand 1.0 for the first 20% of each period and 0.1 for the rest. The budget still exhausts every period (t=0.8, constant throttle evidence), yet the true mean is 0.28, *below* q(1+t)=0.36. The engineering trigger is therefore an empirical conservative policy, not a certified bound. Its bias direction is over-estimation, that is, more conservative admission, so it cannot cause over-admission. The status of the bound remains conditional on d>=q per Proposition 2.

*Proposition 3 (aggregate non-identifiability).* There exist two demand processes with identical $(u,t,q)$ but different window means. No function of $(u,t,q)$ can be correct for all processes, which is an identifiability impossibility, and the bias sign is not identifiable. *Construction (throttle time explicitly accounted).* Take $q{=}0.2$, vCPU$=1$, window = one period. Process A: $d \equiv 5/9 \approx 0.556$; it never goes slack, and $5/9$ makes $t$ exactly 0.64. The budget exhausts at $0.36W$, $t=0.64$, $u=0.2$, mean $5/9 \approx 0.556$. Process B: $d=1.0$ for 84% of the duration, 0 otherwise. The budget exhausts at $0.2W$, throttled until $0.84W$, $t=0.64$, $u=0.2$, mean $0.84$. The observation $(u,t)=(0.2,0.64)$ is identical while the means differ by $0.284$, so any estimator errs by $\ge 0.142$ on one of them. $\square$

*Practical consequences.* (i) Aggregate unbiasedness is unattainable, so estimators are characterized per workload family. (ii) Recovering demand *structure* requires *time resolution*, a per-window $t$ sequence or 1-s history. That is the motivation for the phase-profiled aggregation in Section 5: amplitude from throttle evidence, with a conservative floor, and structure from time history. (iii) Under-estimation, the unsafe direction, needs an explicit backstop. For continuously saturated tenants the design uses $\hat d = \mathrm{vCPU}$.

*Empirical characterization.* On the saturated family the error is ≤9% across three quota levels (6.3c). In the v2 batch (90 cycles = 450 tenant-windows incl. 90 offline) throttle detection plus the vCPU backstop gives exactly 1.00. The 360 online windows average $t = 0.470$, and the bare formula gives 0.943, which is −5.7% low. That gap is the residual between Proposition 1's model and real CFS accounting (period boundaries, throttled-state timing including slack), and the backstop removes it. The bursty family exposes the other side. The backstop reports 1.0 for a true 0.3 (Section 3.3), and it is conservative by design. For the intermittent family the no-double-promise and pause monitors cover the under-estimation.

## 3.4 Decision Problems

The system makes two kinds of decisions over an arrival sequence:

1. Admission: for each arriving tenant, the system uses the currently visible evidence (history, throttle evidence, host pressure, latest service-tail windows) to output allow or defer with a reason. Batch arrivals require reservation accounting, so the same spare capacity is not promised twice.
2. Shaping: choose control parameters $a_i$ for admitted tenants, and decide on "release/expand" requests from capped tenants.

The objective is to maximize admitted volume (count, VM-hours or configuration-weighted) subject to the service SLO. Costs (customer work-rate loss, throttled-tenant queueing) are reported separately and not hidden.

## 3.5 Assumptions and Scope

- Tenant load is not adversarial. Our "pegged tenant" is legitimate but extreme (mining, compilation). Malicious behavior is out of scope.
- There is no live migration, no killing of tenants and no re-configuring of already-sold resources. These change the service model and are deferred.
- The testbed is a nested virtualization environment, Proxmox inside a KVM guest. Results reflect the behavior of a topology isomorphic to small-provider production, but they do not substitute for bare-metal extrapolation.
- The 10 ms SLO is our strict default. The evaluation section discusses sensitivity across thresholds.

## 3.6 What must be observed

The decision problems studied here are limited by what the host can observe, not by the capacity algorithm. Three constructions carry that argument. Appendix A states them formally and checks them numerically, and each one also has a measured counterpart in the experiments below.

*Proposition A (censoring impossibility).* Given only aggregate counters (usage, throttle fraction, quota), no estimator that sees only these counters can be correct for all workloads: two processes can produce identical observations with different demand (construction in Section 3.3.1, Prop. 3). This is an identifiability impossibility, since it holds for any deterministic function of the observations, and it is stronger than statistical unbiasedness. *Corollary:* dashboard-driven release/oversell decisions are unfixably dangerous. 90/90 independent-round judgments violate (Section 4.3b).

Proposition B1 (capacity is not determined by marginals; construction). $N$ tenants each work $w$ seconds per period $P$, with identical per-tenant marginals. Aligned phases give peak concurrency N, while random phases give an overlap distribution with mean $\rho N$, where $\rho = w/P$. With pool capacity $C$, the aligned fleet is safe iff $N \leq C$. The random fleet's capacity is bounded above by $C/\rho$; the necessary condition on mean concurrency is $\rho N \leq C$. That is a capacity ratio of at most $1/\rho = 5$ at $\rho = 0.2$, so random/aligned $\leq 5$. Physical realization (Section 8.4): primary-bar capacities 28 vs 8 (fine-scan brackets [28,32)/[8,10)), with the unsafe fleet reporting *lower* utilization (30.4% vs 66.4–68.0%).

*Proposition B2 (threshold impossibility; theorem).* Let the monitoring window be $L$ seconds. An aligned fleet's windowed delivered utilization is capped at $U(L) = [w\lfloor L/P \rfloor + \min(L \bmod P, w)] / L$. The total overlap of an $L$-second window with the burst windows is at most $w\lfloor L/P \rfloor + \min(L \bmod P, w)$, so delivery is at most C times that overlap. For $L \leq P$, $U(L) = \min(w,L)/L$, which gives 12/30 = 40% for the 30-s rolling window of the sync experiments. For $L$ an integer multiple of $P$, $U = \rho$. For $L = kP + r$ with $r > 0$, $U$ can slightly exceed $\rho$, for example 24/90 = 26.7% at $L = 90$ s. Hence any rule "admit while windowed utilization $< \theta$" with $\theta > U(L)$ admits unbounded $N$ on aligned fleets whose safe capacity is only $C$. *Measured counterpart:* util80 ($L$=30 s, $\theta$=80% > 40%) sells to the experiment cap (40) in the aligned phase while its criterion reads ~20-40% (Section 7.4.1). The "35%-busy collapse vs 98%-busy safe" inversion is a field instance of this theorem.

*Proposition C (sampling insufficiency).* Let a monitor sample utilization at a fixed interval $\Delta$, with burst width $w < \Delta$. There exist benign and dangerous fleets whose sample sequences are identical, for example all zeros while the safe capacities differ: place the bursts between samples. *Evidence level:* formal construction plus indirect measurement. util80's stop alternates 28 vs 40 across identical runs, which is sampling-moment sensitive (Section 7.4.1). The direct experiment (fixed phases, sampling interval varied) is listed as future work, so this proposition is cited as a construction with indirect evidence only. *Corollary:* the sampling rate must resolve the burst shape of interest. Our online history uses 1 second, and a 12-s aligned burst is one phase-bucket wide.

Minimal sufficient observation set (this paper's design implements it):

**Table 1** Observation capabilities: the failure axis each covers, mechanism, and measured consequence when missing

| Capability | Failure axis it covers | Mechanism | Measured consequence when missing |
|---|---|---|---|
| (1) Censoring identification (quota + throttle evidence) | hidden demand | point estimate + conservative heuristic | naive/quantile: 90/90 release violations |
| (2) Phase resolution (joint structure, >= 1 s history) | overlap averaged away | phase profiles + PPC | iid/marginal methods: 40 seats in sync, P5 = 16% |
| (3) Time resolution (sampling rate >= burst width) | bursts sampled away | 1-s history + aligned sampling | single-point busy: 28/40 stop drift across identical runs |

*Evidence levels and boundaries:* A, B1, B2 and C are formal constructions or theorems, with B2 provable, and each has measured counterparts: A at 90/90, B1 and B2 at Section 8.4 and the util80 sync record, C as a construction plus the util80 drift as indirect evidence, with direct runs queued. Executable re-checks are in Appendix A (`tools/theory_tests.py`, output archived in `research_data/theory_checks.txt`). "Jointly sufficient" is an empirical statement for our target workload family and quality bars, not a theorem. In the 14 rounds, the policy with all three is the only one with no service-side violation in either phase and random-phase customer compliance. The aligned-phase customer evidence (show5) is merged, and the anti-aliasing direct experiment remains future work.


---

# 4 Measurement Study

> This section is the paper's empirical core (Figs. 2, 3, 5–12). All numbers come from the archived pilot data plus the v2 mass-repeat campaign, and each subsection ends with explicit boundaries. Settings are shared across the section. The service SLO is P99 ≤ 10 ms. Probes inject 100 req/s in open loop and log the planned and actual send time and the completion time of every request. Host busy fraction comes from 3-second `/proc/stat` windows. Customer rate counts busy-loop iterations per second, with a full-speed baseline of ≈ 55–75 M it/s.

## 4.1 Knee and Instantaneous Overlap (Fig. 2)

![Fig. 2 Knee curve: service latency vs pegged co-tenants (nested bed)](figures/Fig2.png)

*Setup.* Two services, one HTTP and one Redis at 1 vCPU each, are held constant while pegged neighbors (1 vCPU busy loops) are added from 0 to 5. Each level is probed for 20 s per service at 100 req/s, after a 10 s settle. Five rounds run in randomized order.

*Results.* Cross-round means (ms):

**Table 2** Knee curve: service latency vs number of pegged co-tenants (5 rounds)

| Neighbors | HTTP P50 | HTTP P99 | HTTP P999 | Redis P99 | Host busy |
|---|---|---|---|---|---|
| 0 | 1.39 | 2.57 | 4.0 | 2.40 | ~3% |
| 1 | 1.44 | 3.00 | 6.3 | 2.68 | ~42% |
| 2 | 1.59 | 3.38 | 13.7 | 3.19 | ~67% |
| 3 | 1.92 | 4.86 | 26.8 | 4.95 | ~86% |
| 4 | 11.0 | 23.8 | 27.4 | 20.8 | 100% |
| 5 | 6.9 | 21.5 | 25.9 | 18.5 | 100% |

*Observations.* (i) The knee sits stably at 3→4. With the fourth pegged neighbor, P50 jumps from 1.9 to 11.0 ms and P99 from 4.9 to 23.8 ms, tightly across five rounds. (ii) The tail warns before the median collapses: P999 already fluctuates at 2–3 neighbors (14–27 ms), one or two levels earlier. (iii) The 4-vs-5 comparison is non-monotonic in P50 (11.0 vs 6.9), so reading averages alone would rank 5 neighbors "better". (iv) There were no timeouts anywhere. By error rate or mean, the service "looks healthy".

*Interpretation.* Once the runnable set persistently exceeds the logical core count (C = 4: the fourth pegged tenant plus the service and probe threads), short requests begin queueing for scheduling shares. Collapse is an event of instantaneous concurrency crossing the capacity line. It is not average utilization reaching a threshold; at 3 neighbors the host is already 86% busy and still healthy. That is why fixed-utilization thresholds fail here, and why we manage instantaneous concurrency in the design.

*Boundaries.* One host with 4 logical cores, and neighbors continuously pegged, which is the worst case. No quotas or isolation are applied. The absolute numbers do not extrapolate to other core counts; the mechanism does not depend on the count.

### 4.1.1 Repeat: 50-Round Amplification (Fig. 3)

![Fig. 3 50-round knee repeat (v2 reconstruction); v3 rework in Fig. 4](figures/Fig3.png)

![Fig. 4 Knee v3 rework (all neighbors online): L2 clean, L3 45/50, L4 100% collapse](figures/Fig4.png)

*Setup.* The automated engine reran the Section 4.1 procedure 50 times (v2 campaign, randomized order, a settle between levels, two 20 s probes per round). In round 2 the host OOM-killed the fourth pegged neighbor, which stayed down. From then on the nominal 4-neighbor level in fact ran 3 neighbors, and the nominal 5-neighbor level ran 4. We therefore merge by neighbors actually running: L3 plus L4-from-round-3, all at 3 neighbors, gives n = 98; L5-from-round-3, at 4 neighbors, gives n = 48.

*Results (HTTP P99, ms; Fig. 3 left).*

**Table 3** Knee sweep, 50-round rebuild (v2 batch), grouped by the number of co-tenants actually running

| Neighbors running | n | mean | median | range | > 10 ms |
|---|---|---|---|---|---|
| 0 | 50 | 2.92 | 2.84 | 2.45–4.17 | 0 |
| 1 | 50 | 3.42 | 3.31 | 2.74–4.82 | 0 |
| 2 | 50 | 4.47 | 4.47 | 3.19–5.95 | 0 |
| 3 | 98 | 7.36 | 7.10 | 4.71–13.50 | 7 (7%) |
| 4 | 48 | 24.44 | 24.42 | 20.66–28.48 | 48 (100%, all > 20 ms) |

Redis mirrors this (6.8 ms → 21.4 ms). The round-1 L4 sample, taken while the fourth neighbor was still up so that exactly 4 were running, reads 22.99 ms, inside the four-neighbor band.

Rework batch: all five neighbors online throughout, 50 rounds (Fig. 4).

**Table 4** Knee sweep, v3 rework: 50 rounds with all five co-tenants online throughout

| Neighbors running | n | mean | median | range | > 10 ms |
|---|---|---|---|---|---|
| 0 (v3) | 50 | 3.14 | 3.1 | 2.6–4.1 | 0 (0%) |
| 1 (v3) | 50 | 3.62 | 3.6 | 2.9–4.6 | 0 (0%) |
| 2 (v3) | 50 | 5.35 | 5.3 | 3.9–8.0 | 0 (0%) |
| 3 (v3) | 50 | 15.41 | 16.0 | 7.4–23.4 | 45 (90%) |
| 4 (v3) | 50 | 24.45 | 24.1 | 19.9–30.6 | 50 (100%) |
| 5 (v3) | 50 | 21.62 | 21.1 | 18.5–25.5 | 50 (100%) |


*Observations.* (i) The 3→4 cliff reproduces round after round. All 48/48 four-neighbor rounds sit at P99 ≥ 20.7 ms, while 93/98 three-neighbor rounds stay ≤ 12 ms, and the two distributions do not overlap (Fig. 3 right). (ii) Absolute levels run slightly higher than in the first 5-round batch (3n 4.9, 4n 23.8 ms → 7.4/24.4 ms here). The ordering and the cliff position are unchanged. We record the drift; plausible causes include host state after ~40 days online and cache or fragmentation differences between batches. (iii) The verdict is threshold-insensitive. Even at a 13.5 ms bar, only 7% of three-neighbor rounds would be flagged, while the four-neighbor minimum is 20.7 ms. (iv) In the v3 rework L2 stays clean (all ≤ 8.0 ms; the eps=0 capacity remains 2). L3's violation rate moves up sharply, to 45/50 rounds (median P99 16.0 ms), diverging from the v2 reconstruction (eps~7%; exact Clopper-Pearson 95% interval [78%, 97%] for L3). Both batches agree that L4 collapses 100% ([93%, 100%]). The eps=0 capacity and the L4 collapse therefore replicate; only L3's risk budget drifts with the host environment (same protocol, same 87% busy; absolute drift recorded). The conservative statement uses the eps=0 capacity of 2.

*Boundaries.* The batch baseline differs from the first batch, which is the absolute drift; the post-mortem level merging uses run logs and is automated in `make_v2_figs.py`. The v3 rework shows that L3's risk budget is batch-sensitive, 7% vs 90% violation across batches at the same busy. Capacity claims therefore use the eps=0 bar, 2 neighbors, and per-batch eps values are reported explicitly.

## 4.2 Synchronized Bursts (Figs. 5 and 6)

*Setup.* The tenant mix is "6 synchronized (working during the first ~6 s of every wall-clock minute) + 2 bursty + 2 pegged", and a 120 s probe records per-second latency. Two phase controls follow. The first compares ten idle-class customers with clustered phases (near-simultaneous starts) against fully randomized phases (`--randphase`). The second mixes randomized phases with a single pegged tenant.

*Results.* (i) The synchronized scenario has a strict periodic timeline (Fig. 5):

![Fig. 5 Synchronized burst timeline](figures/Fig5.png)

```
quiet:    P99 ≈ 2–3 ms
burst:    P50 rises to 4–8 ms, P99 14–22 ms (max 33 ms)
after:    back to 2–3 ms; repeats every 60 s
```

Four replicates (p3, p3b, p3c, p3d) give aggregate P99 13.1–22.6 ms, all violating. (ii) Phase control (Fig. 6): ten idle tenants with clustered phases give P99 10.2–17.3 ms, violating; fully randomized phases give 2.7–3.8 ms in two clean rounds. (iii) Randomized phases plus one pegged tenant give P99 14.0–20.8 ms over four rounds (p6, p6b, p6c, p6d), all violating.

![Fig. 6 Phase-clustering experiment](figures/Fig6.png)

*Interpretation.* "Mostly idle" and "clean tail" are different properties. An idle population still has a nonzero probability of several members being awake at the same moment. Synchronization, whether from intentional alignment or an incidental co-start, turns that probability into a regular event. The realistic production mix is closer to "randomized phases + a few persistent heavy tenants". Combining this with the knee in Section 4.1 shows that one persistently pegged tenant plus random overlaps already breaks a strict SLO. That is the cold-start problem: at arrival time we cannot know whether a newcomer is idle or is that pegged tenant.

*Boundaries.* The aligned bursts are synthetic. Clustered phases arise from a simultaneous first boot; production tenants boot at dispersed times, so the fully randomized case is the optimistic, realistic one. Loads are synthetic duty-cycle loops rather than real applications.

## 4.3 Demand Censoring under CPU Quotas (Fig. 7)

![Fig. 7 Censoring: usage panel vs true demand (both panels n=7 cycles)](figures/Fig7.png)

*Setup.* Five tenants are pegged, each with a true demand of 1.0 core, and capped at `cpu.max = 30000/100000`, which is 30% on average. Two phases are measured: quota, with the caps in effect, and released, with the caps lifted to simulate an operator who trusts the usage dashboard. We ran seven cycles, three in c3 and two each in c4 and c5. Each phase probes both services for 30 s at 100 req/s and reads per-VM `cpu.stat` deltas.

*Results.* (i) Estimation: the observed combined usage under quota is 1.50 cores (0.30 each). Throttle evidence (`nr_throttled` growing by ~440–450 per 63 s window; throttled time fraction ≈ 0.3–0.7) reveals a true demand of 5.00 cores, a 3.3× underestimate that is identical in 7/7 runs. (ii) Services, in ms:

**Table 5** Censoring under quota: service tails in the quota and released phases (7 cycles)

| Phase | HTTP P99 (range over 7 cycles) | Redis P99 (range) | Host busy |
|---|---|---|---|
| quota | 9.2 – 14.0 | 8.8 – 13.8 | ~57% |
| released | 16.7 – 25.0 | 15.0 – 20.9 | 100% |

After release, customer rates fall to about 27–32 M it/s, about half of full speed, and the host is instantaneously saturated. Service P99 violates in 7/7 runs, degrading 5–10 ms beyond the quota phase. (iii) The quota phase itself is not "gentle". Quotas slice load into pulses and hold service P99 near the SLO line, sometimes across it (9–14 ms).

*Interpretation.* Censoring has two stacked consequences. The first is estimation bias. The dashboard shows "2.5 cores of headroom" while the host is already 25% over capacity, and decisions taken on that reading (release, expand, sell more) turn the hidden gap into a public incident. The second is a pulse tax: quotas protect averages while manufacturing periodic bursts that hurt tails by themselves, consistent with the quota comparisons in Section 4.4. The censoring-aware estimate turns throttle evidence plus the throttle fraction into the empirical estimate u/(1−t). That estimate is near-exact for saturated demand (≤9% in Section 7.3.2) and has a known bias for bursty patterns (see Section 3.3). On this run it yields 5.00 cores and correctly reports "no headroom; capacity action required", which avoids the self-inflicted release.

The rework (v3cen, 30 rounds x 3 cycles = 90 cycles, five tenants @30%) gives a naive mean of 1.54 cores against a truth of 5.59 cores, a 3.6x under-report. Throttle correction brings the |error| median to 0.55 cores, with 88/90 cycles within +-20%, and the naive figure stays below 70% of truth in 90/90 cycles. Direction and magnitude replicate in an independent batch. The correction is not exact, which is why Section 3.3.1 frames it as an empirical heuristic.

*Boundaries.* One quota level (30%) and synthetic pegged tenants. The quota-phase SLO outcome fluctuates around the line and should be read as "this host already sits at the overload boundary". The correct next action (migrate/upgrade/refuse) is beyond the scope of online decision-making here.

### 4.3.1 Repeat: 90 Cycles (Fig. 8)

![Fig. 8 Censoring 90-cycle repeat: 2x under-report, 90/90 release violations](figures/Fig8.png)

*Setup.* The v2 campaign reran the Section 4.3 procedure as 30 rounds × 3 cycles, 90 cycles in all, at a 50% quota with 4 tenants actually running; the fourth was offline early in the batch. Tenants remain pegged, with a true demand of 1.0 core each. Each cycle probes both phases for 30 s.

*Results (Fig. 8).* (i) Estimation: in 90/90 cycles the usage panel reports 2.00 cores (4 × 0.50) while throttle evidence recovers 4.00 cores, which is exactly the truth. A half-size quota halves the reported demand, every cycle. (ii) Service: quota-phase HTTP P99 averages 11.4 ms (range 9.1–14.6; 98% of cycles already across the 10 ms line). The released phase averages 24.7 ms (range 20.6–28.9) with 90/90 (100%) violations. The lowest released-phase cycle is still above the quota phase's 95th percentile.

*Causal clarification.* Two statements need to be kept apart. The quota-kept phase already fluctuates around the SLO line (mean 11.4 ms; ~98% of cycles violate). A release decision therefore significantly worsens an existing overload condition rather than moving the host from compliant to first violation. The causal claim here is estimation error -> wrong release -> worse latency.

*Interpretation.* The direction matches the 7-cycle pilot (5 tenants @30%: naive 1.50 vs aware 5.00), but the evidence is far harder. The underestimate factor equals the quota fraction exactly, throttle evidence restores the truth, and the naive release decision fails in 30 independent rounds, that is 90 time-correlated cycles clustered by round. The failure is independent of the quota level; the 30% and 50% variants agree.

*Boundaries.* As in 4.3. This batch runs 4 tenants, one of them offline.

## 4.4 Reliability of Control Levers (Figs. 9–12)

We test five candidate levers against the service tail: CPU quotas, CPU weights, core isolation, memory double-gates, and IO caps, with an IO-weight counterexample.

### 4.4.1 CPU quotas: bound averages, not boost safe packing (Fig. 9)

![Fig. 9 CPU quota vs the safe knee (isolated arm tested to 5 neighbors, others 4 - a different-load-intensity comparison)](figures/Fig9.png)

We re-ran the neighbor sweep with newcomers capped at 0.75 and 0.50 cores. Neither cap improves the safe knee, since the fourth tenant violates regardless (P99 14.0/11.2 and 15.2/11.3 ms; see Section 4.1 for the eps=0 bar and the batch drift). Customers do slow down, to ~72–78% and ~48–53% of full speed. The quota-pulse comparison (qp1) shows that extending the period from 100 ms to 1 s changes nothing (P99 12.0 ms), and staggered periods (100–300 ms) help marginally (10.7 ms) but stay non-compliant. Quotas buy no additional safe seats; they only slow customers and sharpen peaks.

### 4.4.2 CPU weights: 100× priority still fails (Fig. 10)

![Fig. 10 Quota pulse: service P99](figures/Fig10.png)

We raised the service VMs' `cpu.weight` to 1000 (10×) and to 10000 (100×, a verification run), against default-100 tenants under five pegged tenants. Service P99 came out at 25.4/22.8 and 24.0/22.7 ms, worse than no weights at all (historic five-pegged P99 21.6/19.5 ms) and opposite to the intuition that weights favor the service. IO weights (`io.weight` 50 vs 500) are equally inert. Soft priorities are not tail-latency protections; isolation is.

### 4.4.3 Core isolation: the only lever that survives storms on our testbed (Figs. 9 and 16)

Pinning services and probe to cores 0–1 and tenants to cores 2–3 yields zero violations at 1–5 pegged neighbors (P99 2.9–3.2 ms). Tenants share the remaining two cores as expected, about 44% of full speed each at five tenants. The combined-stress synthesis (Section 7.5) reproduces this four times. The cost is explicitly relocated to the "economy tier": protected services no longer compete.

### 4.4.4 Memory: the double gate (Fig. 11)

![Fig. 11 Memory double gate](figures/Fig11.png)

With unbounded growth (10 tenants, progressive ballast), the host's 1 GB swap is exhausted at about 13.8 GB of combined tenant residency. Two customer VMs are OOM-killed and several tenants' SSH goes unresponsive; services, being small, survive. Adding `memory.high` (1000/800 MB) eliminates the deaths and stabilizes the host, but the reclaim triggered by capped tenants lands almost entirely on anonymous-page swap-out. The small swap drains within seconds and becomes a global bottleneck, and tenants experience brief unresponsiveness. Adding `memory.swap.max = 0` alongside forms the double gate and stops swap pollution: oversubscription is throttled in place. One further note: with ballooning disabled, memory a tenant "has touched" returns to the host only on VM restart. Dynamic return and the "no compression" stance are an explicit tradeoff.

### 4.4.5 Block IO: hard caps work, the offender pays (Fig. 12)

![Fig. 12 Block-IO cap (io.max)](figures/Fig12.png)

Ten tenants running 4K 70/30 random read/write (O_DIRECT) push the host to about 16.5k IOPS and drag service P99 to 12.1 ms, a violation, although services perform almost no disk IO. This is a storm hitting "over the mountain". Applying `io.max = 300 riops / 150 wiops` per tenant caps exactly as configured, drops the host to 2.6k IOPS, and returns service P99 to 2.7 ms. The cost is that capped tenants' read completion P99 rises to ~96 ms from queueing at the throttle. Two operational details matter here. IO accounting in cgroups keys to the whole-disk device (8:0), not the partition, and `io.weight` is a no-op because the host's IO scheduler is `none` (no BFQ).

*Section boundaries.* Service VMs being lightweight is a precondition of "isolation works". We leave the mechanism behind the weight failure, whether a host-side packet path or scheduling-credit dynamics, as an open question. The memory numbers are tied to the 1 GB swap environment.

---

# 5 Design: Risk-Calibrated Admission and a Shaping Playbook

> This section turns the measurement findings into a decision framework a small provider can execute. Two principles guide it. First, we do not rely on mechanisms our own measurements falsified: soft priorities, average utilization, uncorrected usage. Second, protection and business stay separate. Isolation guards the service SLO, and density is bought with evidence.

## 5.1 Overview

The framework has two layers, one for each operational action.

- Shaping decides the competitive form of each admitted tenant, and in doing so defines the host's protection envelope: which resources are held, under what conditions, and to what degree. Section 4 condenses to one sentence. Isolation first, hard caps second, soft priorities never.
- Admission decides whether an arriving tenant may enter. It estimates the headroom left inside the protection envelope from censoring-corrected demand evidence, and returns allow or defer with reasons.

Both layers share one set of monitors: service tail latency, host pressure, per-VM throttle and censoring evidence, and data quality. The same monitors act as the pause trigger for admission.

## 5.2 The Shaping Playbook

*CPU.* Step one, the only step we validated under every storm on this testbed, is to carve out dedicated cores for sensitive services. Pin service and probe threads to $c_{\text{svc}}$ logical cores (2 on our testbed), and give the rest to tenants (`taskset`/cpuset; on Proxmox, `taskset -apc` on the qemu process). The lighter the services, the cheaper this step. Step two is optional: per-tenant `cpu.max` quotas, understood as business tiering and cost control, that is, what each tier sells. Quotas are not a way to admit more. They do not move the safe knee (Section 4.4.1), only the tenant's own speed. Do not use `cpu.weight` as a protection mechanism (Section 4.4.2: 100× weight fails). Monitors: service P99/P999 and scheduling delay where available.

*Memory.* Double gate plus reserve. For each tenant set `memory.high`, a hot-memory budget with $\sum \text{high} \le M_{\text{hot}}$, where $M_{\text{hot}}$ leaves room for host and service reserves. Also set `memory.swap.max = 0`, which forbids over-users from consuming host swap. Host swap is reserved for services or disabled. Section 4.4.4 shows that swap amplifies the reclaim tax, and the double gate converts overuse into in-place throttling. If the product promises "no compression", the sales language must state the rest as well: with ballooning off, touched tenant memory is not returned until the VM restarts. Dynamic return and no-compression are mutually exclusive. The hot-memory budget is then the memory a provider can actually deliver.

*Block IO.* Per-tenant `io.max` (riops/wiops or bandwidth per sold tier) [17] is the only remedy we measured against an IO explosion. Host IOPS and business latency snap back immediately, and the cost lands on the throttled tenant's own queueing delay (Section 4.4.5). Two implementation notes. cgroup accounting keys to the whole-disk device, so partition numbers may be inert. `io.weight`/`io.latency` depend on an IO scheduler honoring them, and the default `none` makes weights no-ops; do not rely on weights before enabling BFQ. (`io.cost`/iocost offers a scheduler-independent cost model. We did not evaluate it here and draw no conclusions about it.)

*Envelope language.* "Selling 16 vCPU / 48 GiB / 400 GiB" is the nominal sales envelope. The protection envelope is the SLO commitment on $c_{\text{svc}}$ dedicated cores for services, plus each tenant's $\text{high}$ bytes of hot memory, plus each tenant's IO cap. The difference between the two envelopes *is* the economy-tier product space, and it is the basis for tiered pricing.

## 5.3 Risk-Calibrated Admission

*Inputs (visible at decision time).* Per-VM history (usage series), censoring evidence (`nr_throttled`/`throttled_usec` deltas), cohort priors from same-configuration tenants, and the arrival batch size. Host state joins them: busy fraction, pressure signals, and the latest full service-tail window.

*Demand estimation (empirical censoring correction).* For each admitted tenant we first check for censoring evidence. Where it is present, compute $\hat d_i = \min(\text{vCPU},\, u_i/(1-t_i))$ from the observable throttle fraction $t_i$, that is $\Delta$`throttled_usec` divided by the window. The estimator is empirical. It is near-unbiased for saturated demand (≤9% on the three cells of Section 7.3.2), it over-estimates bursty demand, and it may under-estimate intermittent saturation; assumptions and boundaries are in Section 3.3. "At least full vCPU" remains the fallback. Without censoring evidence we take a windowed history quantile, P95 over per-window $u/(1-t)$. An optional staggered relaxation probe, a bounded 2 s quota release one tenant at a time, supplies direct demand samples. For an arriving tenant ($T_{\text{hist}} = 0$) the prior is the censoring-corrected estimate of same-configuration tenants. When the cohort is too small, degrade to "full vCPU": cold-start risk is priced at worst case first and relaxed after an observation window.

*Decision rule (time-aligned aggregation).* Maintain 1 s per-VM history. For the admitted set we predict aggregate demand over the decision horizon from wall-clock phase profiles, with per-second demand envelopes that preserve synchronization. Capacity is reserved at a quantile of the measured aggregate demand. Each new candidate is charged the class prior pi, the median of the admitted tenants' mean rates, or 0.2 when there is no history. The quota is only a *period-average* bound. `cpu.max` limits the CPU-time budget per quota period, not the instantaneous rate, so a throttled tenant can still reach a full vCPU until its period budget runs out. The per-second envelopes are therefore built from measured usage and capped at one full vCPU (min(vCPU, u*f)), which doubles as the full-vCPU fallback for continuously saturated tenants (Section 3.3.1). Admit only if reserve + candidate caps ≤ effective tenant-core capacity (× utilization budget). Batch arrivals reserve capacity first, and the same spare must not be promised twice.

*Calibration and pausing.* The safety margin is calibrated on independent validation windows against a measured violation budget. The calibration is empirical: we report measured coverage rather than distribution-free guarantees. New admission pauses on any of the following, and resumes with hysteresis. A breach of the service-tail monitor. A customer-side canary breach, in wakeup stall or work rate. Estimation uncertainty that is too large, because history is too short or the interval too wide. A data-quality event: missing data, counter resets, refresh-period changes. Drift, meaning a distribution shift or new configuration classes. Sustained host pressure. Resumption requires consecutive stable windows, and thresholds are fixed on training and validation sets only.

*Decision horizon.* The default is 5 minutes, with sensitivity runs at 1 and 15 minutes. The horizon is a controller refresh cadence, not a long-term service commitment.

### 5.3.1 Admission Algorithm: Pseudocode and Parameters

```
Algorithm A (risk-calibrated admission; runs on arrival or every Delta minutes)
Input: admitted set S with 1-s usage history u_s(t) (last 120 s), throttle evidence t_s,
       host busy counters, capacity C (tenant cores), utilization budget 0.9
1  for each s in S:
     f_s <- min(2.5, 1/(1 - t_s)) if t_s > 0.02 else 1.0   # censoring correction (no-censor arm: f_s = 1)
     p_s[b] <- max over the last 120 s of min(vCPU_s, u_s(t) * f_s), bucket b = t mod 60
2  peak <- max_b sum_{s in S} p_s[b]                       # phase-profile aggregate peak
   residual <- host-busy cores (independent counter) - sum_s mean30(u_s)
   bg <- max(0, Q95(last 20 residuals) - 0.2)              # measured background reserve (no double counting)
3  pi <- median of admitted tenants' mean rates (0.2 if no history)   # class prior for new candidates
   low-history guard: if more than a third of the admitted tenants (minimum 2) have < 30 samples: defer
4  if peak + |B| * pi + bg <= 0.9 * C: allow; else defer (log which term binds)
Guardrail (parallel): service P99 window violation OR canary wakeup stall > 250 ms OR customer P5 < 70%
   => pause admission; hysteretic recovery after 3 stable windows
Calibration: 0.9 and the hysteresis are fixed on a validation split; report one-sided Clopper-Pearson
bounds and the trials required for a target bound (zero-failure: <=10% needs >=29 trials, <=1% needs
>=299); present as an "empirical safety envelope", never as a 1% guarantee.
```

*Accounting scale and residual risk.* Capacity reservation works at the 1-second scale, since the envelopes are per second and the quota bounds the 1-s mean. Sub-second quota pulses fall outside the accounting. They are covered by isolation plus the service-side guardrail, which triggers independently of prediction error. The two layers make no stacked promises.

### 5.3.2 Certification Protocol for Safety Statements (statistical scope)

*Goal.* For any configuration/workload family, report a one-sided 95% Clopper-Pearson upper bound on the round-level violation rate, and the minimum number of independent rounds the claimed bound requires.

**Table 6** Zero-failure budget: Clopper-Pearson upper bound vs independent rounds.

| Independent rounds n | Violation-rate upper bound |
|---|---|
| 10 | 25.9% |
| 30 | 9.5% |
| 50 | 5.8% |
| 90 | 3.3% |
| 299 | 1.0% |

*Correlation correction.* Rounds share host state: long-run drift, caches, same-batch VM state. Independence is therefore an optimistic bound. The protocol asks for three things. The effective sample size is computed by time-block or round clustering, and reported as effective < nominal rounds. Block-level worst-window sensitivity is reported as well. Every "zero-violation" statement carries its round count and bound.

*Scope of the protocol.* This protocol defines how safety statements must be phrased and what evidence they carry. It is not itself a guarantee. The experiments reported in this paper state their round counts and measured bounds explicitly. For example, 29/30 envelope passes carry an optimistic one-sided bound of ~14.9%. They do not constitute a 1% risk certificate.

## 5.4 Contrast with Naive Policies

**Table 7** Naive policies: what each cannot see and the measured consequence

| Policy | What it cannot see | Consequence (measured) |
|---|---|---|
| Fixed oversubscription ratio | Any host/tenant state | Admits 5/5, four violation windows (Section 7.2) |
| Average-utilization threshold | Instantaneous overlap; censoring | Signs off under phase-clustered/synchronized load (Sections 4.1–4.2) |
| Uncorrected historical quantile | Censoring; synchronization | Throttled tenants read as "idle" (Section 4.3) |
| This design | — (manages both explicitly; pauses on uncertainty) | See Section 6 |

## 5.5 Assumptions and Limitations

- There are no distribution-free risk guarantees. Under arbitrary drift or adversarial load we promise monitoring and conservative behavior only.
- The demand estimator is empirical. A cross-pattern characterization (5 workload patterns × 3 quotas × 3 quota periods × multi-vCPU, 10 rounds each) is a v2 study. This paper commits only to empirical boundaries on the primary (saturated-heavy) workload family.
- Calibration and pause ablations are re-measured in v2 as a four-policy fair comparison (naive / AUDIBLE-style / aware / time-aligned; ×10 rounds, with an 800/1920 MB memory-gate A/B).
- The CPU quota remains optional. Providers without tiering needs can run "isolation + memory double gate + IO caps" alone.


---

# 6 Implementation and Testbed

## 6.1 Testbed

The testbed is a nested host, isomorphic to small-provider production. It runs Proxmox VE 8.4.21 (Debian 12 base) [19] inside a KVM guest (`systemd-detect-virt = kvm`; `/dev/kvm` and `vmx/svm` both available). It reports 4 vCPUs (AMD EPYC 9575F), 19.5 GiB of RAM, one 200 GB virtual disk (cgroup accounting device 8:0), and 1 GB of swap. Ballooning is off by default, which is the return-versus-no-compression tradeoff of Section 4.4.4. The host idles at 2–4% busy. We remove all background noise during experiments: the local monitoring agent and the per-VM apt/man-db/fstrim timers are disabled.

Load topology. There are 2 service VMs (HTTP/nginx and Redis, 1 vCPU / 1 GiB each), 1 probe VM, and 16 customer VMs (1 vCPU, 3072 MiB). Some earlier experiments used 1024/5120 MiB, noted per section. All VMs are clones of one Debian 12 cloud template, and cloud-init injects networking and keys. Customer VMs carry no persistent agents.

## 6.2 Toolchain (all scripts submitted with the paper)

**Table 8** Experiment drivers and analysis scripts shipped with the paper

| Script | Purpose |
|---|---|
| `tools/probe.py` | Open-loop fixed-rate probe: per-request planned/actual send times, connect and total latency, timeouts/errors; JSON summary + raw CSV |
| `tools/burner.py` | Programmable tenant load: duty cycle / period / phase (random, wall-clock aligned); writes rate/state locally |
| `tools/ballast.py` | Progressive memory allocation (step/interval/target), reports residency |
| `tools/sweep.sh` | Neighbor sweep (0–5, randomized order, host busy + dual-service probes) |
| `tools/analyze_curve.py` / `analyze_packing.py` / `analyze_admission.py` / `analyze_shaping.py` | Per-experiment summaries and timelines |
| `tools/admission_pilot.py` | Admission closed loop (arrivals, decisions, execution, measured windows) |
| `tools/shaping_pilot.py` / `shaping_host.py` | Shaping comparison (quota/pin/weight; host-side direct version for robustness under load) |
| `tools/packing_host.py` | Mixed-group packing (class/phase combinations) |
| `tools/mem_phase_host.py` | Memory ballast trials (wave growth, guards, double gate) |
| `tools/disk_phase_host.py` | Disk storm (fio 4K random; io.max / io.weight) |
| `tools/quota_pulse_host.py` | Quota-pulse remedies (period / staggering / weights) |
| `tools/censor_phase_host.py` | Censoring experiment (quota/released phases; cpu.stat evidence) |
| `tools/synthesis_host.py` | Triple-storm synthesis (full protection envelope) |

All control-plane operations use cgroup v2 primitives: `cpu.max`/`cpu.weight`, `memory.high`/`memory.swap.max`, and `io.max`/`io.weight` on `qemu.slice/<vmid>.scope`. Pinning applies `taskset -apc` to all threads of the qemu process. Host busy and memory figures come from `/proc/stat` and `/proc/meminfo`. Per-VM service volume and throttle evidence come from each scope's `cpu.stat` (`usage_usec`, `nr_throttled`, `throttled_usec`).

## 6.3 Use of AI-Assisted Tools

AI assistants were used for language editing, code review, and manuscript organization during preparation. All experiment design and execution, data verification, and scientific claims are the author's own. Every reported number was checked against the archived raw logs (see Statements and Declarations).

## 6.4 Read-Only Production Telemetry

The two production hosts are monitored read-only and anonymously. PVE read-only interfaces (`pvesh get /nodes`, `/nodes/{node}/status`, `/cluster/resources`) and `/proc` provide CPU service volume, throttle counters, pressure signals, memory, and lifecycle events at 60-second granularity, for a 7-day target. The remote collector HMAC-pseudonymizes VM and node IDs in memory. It never collects VM names, IPs, business content, or disk data. It installs nothing, changes no customer quota, and applies no stress. Credentials are used once for key exchange and then discarded; keys live only on the researcher's workstation.

## 6.5 Reproducibility

Testbed scripts, all raw data (219 raw files, 34 JSONL logs, analysis scripts), and the experimental protocol are archived with the paper. The data dictionary (fields, units, semantics, quality flags) and an execution log of every environment change and anomaly are included. All violation determinations use the pre-registered SLO and window definitions. Rejected candidates are never started, and evaluation inputs retain their planned demand, so there is no post-hoc selection of runs.


---

# 7 Evaluation

> The evaluation runs in three groups: (A) admission-policy comparison, (B) shaping and protection-envelope comparison, and (C) combined-stress synthesis validation. Production telemetry and an explicit gap list follow. Common SLO: service P99 ≤ 10 ms.

## 7.1 Setup Recap

Testbed and metrics come from Sections 3–4 and 7. Admission comparisons run a closed loop: five candidate tenants arrive one at a time, a policy decides allow or defer from evidence visible at that moment, and allowed candidates are actually started and measured. Shaping comparisons use the neighbor sweep (0–5 tenants) plus the full combined-stress. Every key conclusion replicates at least twice (knee: 5 rounds; censoring: 7 cycles; synthesis: 4 passes).

## 7.2 Admission-Policy Comparison (companion to Fig. 6)

Four policies run over the same arrival sequence with the same evidence surface, in two rounds with different orders:

**Table 9** Two-round admission pilot: seats admitted and violation windows per policy

| Policy | Evidence | Admitted (round A / B) | Violation windows | Worst P99 (HTTP/Redis) |
|---|---|---|---|---|
| Fixed ratio (2.0×) | Configuration only | 5 / 5 | 4 / 4 | 23.7 / 25.8 |
| Busy threshold (80%) | Host busy fraction | 3 / 3 | 0 / 0 | 7.8 / 5.7 |
| Historical demand budget | Per-VM usage quantile + budget | 3 / 3 | 0 / 0 | 6.1 / 4.8 |
| Calibrated + tail pause (candidate) | Demand budget + single-window P999 pause | 3 / 2 | 0 / 0 | 4.3 / 3.3 |

*Reading.* The fixed-ratio policy ignores all state and walks straight past the knee (Section 4). It produces four violation windows and is the cleanest counterexample. The three state-aware policies all stop at the knee (3 tenants) with zero violations, so the knee is reachable from evidence. The candidate is more conservative, but it exposes an implementation flaw. Single-window P999 (n ≈ 2 samples) is noisy, and one 16.3 ms spike falsely paused round B, giving up one safe tenant. That is direct evidence that pause mechanisms need smoothing, hysteresis or longer windows; it is already on the improvement list. Every policy used only information visible at decision time, and allowed or rejected candidates were actually started or withheld, so there is no post-hoc cherry-picking.

## 7.3 Censoring-Corrected Decisions (Direct Comparison of the Core Claim)

The scenario of Section 4.3 becomes a decision comparison over 7 cycles. The same state (5 tenants capped at 30%, true demand 5.0 cores) goes to two estimators.

**Table 10** Censoring-corrected decisions: evidence, action, outcome

| Decision | Evidence used | Action | Outcome |
|---|---|---|---|
| Naive (trust usage) | 1.50 cores used, "2.5 cores spare" | Release the caps (believed to be an optimization) | P99 16.7–25.0 ms, 7/7 violating |
| Censoring-aware | Throttle evidence → ≥ 5.00 cores | Refuse the release; report "no headroom, capacity action required" | No new load introduced; quota state holds (P99 9–14 ms, near the SLO line) |

*Reading.* Both decisions consume the same data and differ only in estimation. The naive one takes censored usage as demand and hallucinates half the host as empty. The aware one pins the demand lower bound above the quota from throttle evidence. The first action pushes the host into instantaneous saturation: tenants at 27–32 M it/s, host at 100%. The second avoids the self-inflicted wound and emits the correct capacity signal. We keep the detail that the quota state itself sits near the SLO line. This host is already at the overload boundary, and the upper action (migrate or upgrade) is out of scope here.

### 7.3.1 Method Ablation and Cold Start (Preliminary, Fig. 13)

![Fig. 13 Method evaluation: policy ablation and cold start](figures/Fig13.png)

*Ablation (censoring scenario).* Six candidates arrive one at a time, each shaped with a 50% cap on admission. Four estimators run the same sequence:

**Table 11** Cold-start pilot: seats admitted out of 6 candidates

| Policy | Admitted (of 6) | Violation windows | Notes |
|---|---|---|---|
| naive (usage) | 6 | 3 | P99 17.8/15.6/20.7 ms from the 4th tenant |
| AUDIBLE-style (MC convolution, uncorrected) | 6 | 4 | likewise sees only the 50%-censored usage; 10.5 ms already at tenant 3 |
| aware (censoring-fixed) | 3 | 0 | stops exactly at the knee (9.8 ms brushes the line) |
| aware + calibration + tail pause | 1 | 0 | a single window with P999 = 12.2 ms falsely paused it with no recovery — another instance of "pausing needs smoothing/hysteresis" |

*Cold start (no history).* Two arrival populations and three priors:

**Table 12** Cold-start estimator: all-heavy vs all-light arrivals

| Prior | All-heavy arrivals | All-light arrivals |
|---|---|---|
| optimistic (0.2 core) | 6 admitted, 4 violation windows (11.7–17.2 ms) | 6 admitted, 0 violations (but a wrong bet breaks the SLO) |
| conservative (charge configured 1.0 core) | 3 admitted, 1 violation window (at the line) | only 3 admitted — 3 seats lost |
| probe-and-relax (conservative first, relax after observation) | 3 admitted, 0 violations | 6 admitted, 0 violations — safe and full-seat |

*Reading.* The optimistic prior is unsafe under heavy arrivals. A static conservative prior is safe but halves the seats. "probe first, relax on evidence" wins on both sides. Together the two panels support the design principle of Section 5: priors are evidence-driven and must be cost-aware.

### 7.3.2 Empirical Validation of the Censoring-Corrected Estimator (b2, Fig. 14)

![Fig. 14 Demand-recovery validation (b2)](figures/Fig14.png)

Five pegged tenants are measured at quotas of 20/40/60%. The estimate $\hat d = \min(1, u/(1-t))$ uses only observable counters, the quota and the throttled time fraction t. Ground truth is then measured by lifting one tenant's quota at a time and leaving the rest capped, so five-way contention cannot pollute the reference:

**Table 13** Estimator validation (b2): quota, throttled fraction, estimate vs truth, error

| quota | mean t | estimate | truth | error |
|---|---|---|---|---|
| 0.20 | 0.80 | 0.998 | 0.989 | +0.9% |
| 0.40 | 0.58 | 0.955 | 0.988 | −3.3% |
| 0.60 | 0.32 | 0.886 | 0.971 | −8.6% |

*Reading (empirical boundaries).* This table validates the estimator on the saturated-demand family. Host-side counters (quota plus throttle counters) recover the censored demand within 9%. That is not a general guarantee. The same counters over-estimate bursty demand, with a counterexample in the unit tests (true 0.3, quota 0.2 → estimate 1.0), and they may under-estimate intermittent saturation. The "conservative direction" holds only on the saturated family. We therefore position the method as an empirical censoring-corrected estimator, with its assumptions and boundaries in Section 3.3 and a cross-pattern characterization (5 patterns × 3 quotas × 3 periods × multi-vCPU) left as a v2 study. It is integrated into the design (Section 5.3).

## 7.4 Shaping Comparison: Safe Packing Limit and Cost (Fig. 9)

The comparison uses the same knee protocol and the same service-SLO criterion.

**Table 14** Shaping comparison: measured safe limit and customer cost per configuration

| Shaping | Safe limit (measured) | 4th tenant violates? | Customer rate (of full speed) |
|---|---|---|---|
| No controls | 3 | yes (22.7/20.7 ms) | 100% |
| Quota 0.75 core | 3 | yes (14.0/11.2 ms) | ~72–78% |
| Quota 0.50 core | 3 | yes (15.2/11.3 ms) | ~48–53% |
| Core isolation | ≥5 (tested to 5) | no violations 1–5 (P99 2.9–3.2 ms) | shares remaining cores (~44% at five) |

*Reading.* Only isolation raises the safe limit, to ≥5. Quotas change tenant speed, not the limit (Section 4.4.1). The cost relocation is visible: isolation moves the cost from the service SLO to economy-tier customers, while quotas satisfy neither side. The remaining defenses, the memory double gate and the IO caps, do not raise the CPU knee. They stop their own storms from dragging the service under, and they are necessary parts of the synthesis configuration.

### 7.4.1 Online Admission Comparison (Fig. 15)

![Fig. 15 Online admission comparison: policy stops vs measured capacity brackets (14 rounds)](figures/Fig15.png)

*Protocol.* Seven policies run on the 8-core tenant pool: `worstcase` quota-conservative, `fixed` 2x, `util80` busy-80%, `quantile` history-quantile, `audible`-style MC convolution, `ours` phase-profile, and `ours_p` phase-profile plus pause guardrail. Each runs in two phases (random and aligned) on an identical arrival stream (+2 tenants per step, 25 s settle, 15 s dual-service probes), with identical available evidence and a tenant duty of 20%/60 s. The quality bar is the primary bar of Section 8.4: service P99 $\leq$ 10 ms AND customer P5 ≥ 70%. The capacity oracle is the measured bar-qualified capacity (random 28, aligned 8; fine-scan brackets [28,32) and [8,10)). We record seats at stop, the first violating step, safe VM-hours (the integral of n before the first violation), and the gap to the oracle.

*v1 preliminary (10 rounds, legacy sampling; labeled).* `fixed` stops at 16 and `quantile` at 8. `util80` never stops: it runs to the 40 experiment cap, and at the 50% floor bar slow customers appear from n = 30. `audible` opens to 40 in the aligned phase, because the independence assumption erases phase correlation, which is its known failure mode. The fixed `ours` stops at 8 in the aligned phase; its profile peak counts 0 → 2.0 → 4.0 → 6.0, and it refuses the 10th tenant at 8.4 > 7.2. The first four random-phase rounds used the legacy format, without per-customer rates.

*v2 complete: all 14 rounds (Fig. 15).* Arrival streams, evidence and primary bar are identical (service P99 $\leq$ 10 ms AND customer P5 ≥ 70%). Scope: 14 rounds = 7 policies x 2 phases, one round per cell; the show4/show5 repeat batches and the show6 arrival-order repeat are separate. "Audible-style" is a simplified Monte-Carlo re-implementation of the independence-convolution core, not the full AUDIBLE system. Its synchronized failure therefore indicts the independence assumption of that core, not the complete original method. A faithful re-implementation against the full system is future work.

**Table 15** Online admission comparison: stops per policy and phase, with violation evidence

| policy | rand stop | sync stop | sync violation evidence |
|---|---|---|---|
| worstcase | 8 OK | 8 OK (both bars: service + customer P5~99% at N=8) | — (vCPU-ceiling only) |
| quantile | 8 OK | 8 OK (both bars: same as above) | — |
| fixed 2x | 16 OK | 16 VIOL (service OK; customer P5=48.6% < 70%) | beyond fine-scan bracket [8,10); 4-round ladder P5=48.6% at N=16 |
| audible-style | 16 OK | 40 (cap) VIOL | independence erases phase; P5=16% from n=18; show5 rerun: 8/8 active customers <70% at 40 |
| ours (PPC) | 16 OK | 8 OK (both bars: customer P5~99%) | stops inside the fine-scan bracket [8,10) |
| ours_p | 20 OK | 8 OK (both bars: same as above) | same |
| util80 | 28 OK (P5=78%) | 40 (cap) VIOL | P5=16% from n=18; show5 rerun: 8/8 active customers <70% at 40 |

*Implementation scope.* The `ours` policy in this table implements the phase-resolution gate of Algorithm A: one-second history into 60 phase buckets, peak counting, a fixed 10% margin, plus the `ours_p` customer-P5 pause. The full Algorithm A chain (censoring-aware demand correction, background-residual Q95 reserve, dual service/customer pause guards) is implemented as `ours_full` (`tb_admit.py`). The conclusions in the table are those of the gate; the full-chain end-to-end run and the component ablations are reported in Section 7.4.2.

The attribution below gives the measured counterparts of Section 3.6:

**Table 16** Observation-axis attribution: missing capability vs measured failure per policy

| Policy | Missing capability | Measured failure |
|---|---|---|
| naive / quota-scaling (7.3) | (1) censoring identification | 90/90 release violations; 2–3x underestimate |
| audible-style | (2) phase resolution (iid convolution) | sells 40 in sync (P5 = 16%) |
| util80 | (3) time resolution (single-point busy) | 28 vs 40 stop drift across identical runs; sells 40 in sync |
| worstcase | (1)(2)(3), all-conservative | always 8 (wastes 2–3x in rand) |
| ours / ours_p | none (all three) | the only policies safe on both bars with rand 16-20 and aligned 8 (customer P5 ≈ 99% at N=8) |

*Three conclusions.* (i) The phase-aware controller is the only policy that combines the aligned-phase 8-seat bracket with competitive random-phase capacity of 16–20. Worstcase and quantile stop at 8 in *both* phases, and fixed at 16 in both. The fine scan pins the aligned boundary at [8,10): 10 seats give customer P5=62.2%, which is the first fail. (ii) Utilization-based criteria turn out to be phase-dependent. util80 sells 28 (safe) under random phases and 40 under aligned phases, where customer P5 collapses to 16%. Same policy, same hardware, opposite risk. Audible-style collapses likewise. (iii) Fixed and worstcase/quantile verify the other two corners. Safe VM-hours and round-level intervals from the show4/show5 repeats are reported above where available.

*Sampling caveat.* The earlier sync rounds have a probe-before-rates ordering defect that pushed rate sampling out of the burst window. Audible and util80 happen to have valid violation evidence through phase drift; fixed and the others lack the p5 column. The corrected seven-round rerun (show5) was completed, and the sync customer columns are reported through the four-round ladder.

### 7.4.2 Repeat, Ablation, and Sensitivity Checks (show6-show12)

Arrival-order repeat (show6 seed 42 + show12 seeds 101/202; 24 runs). show6 re-ran all seven policies under a second order and reproduced the aligned-phase stop column exactly: audible-style 32 with first violation 34, fixed 16, ours 8, ours_p 8, quantile 8, util80 32 with first violation 34, worstcase 8. Random-phase stops stayed in a narrow band (ours 18 against 16; ours_p 20; audible-style 16; util80 32 against 28; worstcase 8). show12 then re-ran the core three policies under two further orders. Worstcase, ours and ours_p stop at 8 in the aligned phase in every order, while random-phase stops vary within a band rather than a point: ours 16/18/18/24 and ours_p 20/20/18/14 across the four orders, and worstcase exactly 8 in all of them. The band (~+/-25%) is the honest uncertainty of the random-phase operating point under arrival-order variation. The aligned safety stop is order-invariant.

*Full-chain end-to-end (show7).* The complete Algorithm A chain (`ours_full`: censoring correction, background-residual Q95 reserve, dual pause guards) stops at 8 when aligned and 16 when random, with customer P5 = 100.2% at stop. That matches the gate-only profiles, so on this workload the corrections preserve the operating point and close the chain end-to-end.

*Component ablations (show8, one round per cell).*

**Table 17** Component ablations: aligned and random stops with evidence per arm

| arm | aligned stop | random stop | evidence |
|---|---|---|---|
| admission under an 80% quota cap | 10 | 18 | mild aligned oversell (10 = first-fail level of the fine scan); random P5 = 79.3% at stop |
| 80% cap without censoring correction | 10 | 14 | capacity bracket binds at n = 16 (peak 5.86 + prior + reserve 1.20 > 7.20); 14-seat stop within the run-to-run phase-placement band |
| phase gate removed (full quota) | 32 -> 34 VIOL | 28 | phase blindness reproduces the aligned failure of audible/util80; random phases forgive it (P5 = 99.0% at stop) |

*Reading.* The phase gate is the aligned-phase safety-critical component; removing it re-creates the 32-seat failure. The two 80%-cap arms differ by four random-phase seats (18 vs 14). Both stops were capacity-bracket deferrals, not guard triggers, verified in the decision logs at n = 20 and n = 16 respectively. Each round re-randomizes tenant phases independently, so the difference is dominated by run-to-run phase placement, and the show12 band is about +/-25%. At one round per arm the systematic effect of the censoring correction is therefore not separable. Capping admitted tenants at 80% mildly oversells the aligned bracket, from 8 to 10, which is the first failing level.

**Table 18** Unified customer-quality conventions at the boundary (70% bar): safe capacity and first-alarm level per convention and sampling dataset.

| dataset | convention | aligned: safe / first alarm | random: safe / first alarm |
|---|---|---|---|
| standard 18-sample | max (primary) | 8 / 10 (62.2%) | 28 / 32 (69.1%) |
| standard 18-sample | median | 8 / 10 (58.2%) | 28 / 32 (61.7%) |
| standard 18-sample | time-P5 | 8 / 10 (52.7%) | 26 / 28 (68.6%) |
| dense 1-s | max | >=12 / no alarm <=12 (75.4%) | >=32 / no alarm <=32 (90.6%) |
| dense 1-s | act-median | 10 / 12 (57.9%) | >=32 / no alarm <=32 (76.7%) |
| dense 1-s | time-P5 | 8 / 10 (47.8%) | 28 / 30 (58.3%) |

Dense-sampling confirmation of the boundary (show9, 1 s sampling). Re-running the sell ladders at one-second resolution confirms the aligned boundary: level 8 holds customer P5 at 97.3% under the per-customer time-P5 with the median convention, while level 10 collapses to 47.8%. Random 28 holds 75.7% and 30 falls to 58.3%, which tightens the dense random boundary to [28,30); the max-rate convention still reads 90.6% at 32, the convention sensitivity quantified in Section 8.4. Service P99 stays at 0.70-0.75 ms at every level. The binding constraint is the customer rate, not the service tail.

*Guard-metric sensitivity (show10).* Switching the guard metric from max to median keeps the aligned stop at 8 but pulls the random stop down to 4. The pause monitor triggers on 6/6 checks, with P5 = 101.9% at stop. The metric trades random-phase efficiency for conservatism.

*Guard semantics.* The customer guard consumes one number per admitted tenant. The tenant's rate series has six samples, ordered before the service probes so work phases are captured, and is summarized per tenant by max (the largest observed work-phase rate), med or min. The guard value is the cross-customer 5th percentile of that summary (p5_max / p5_med / p5_min), and admission pauses when it falls below 70%, or when the service or canary thresholds fire. The primary bar uses p5_max because idle samples are not evidence of denial. A tenant's work capability is evidenced by its work-phase rate, and sustained contention lowers the max too, so a full-speed burst cannot survive sustained overload. Median and min conflate design-idle with contention-throttling and false alarm. In the show10 median arm every pause check in the random phase tripped (6/6 windows, because idle samples dilute each tenant's median) and the run stopped at 4 seats, while the aligned phase keeps tenants active and still stops at 8. The 70% and service thresholds are the pre-declared constants of Section 8.4; the 0.9 budget and hysteresis are fixed on validation splits.

*Activity-conditioned cross-check (implemented mid-batch, show14).* To separate design-idle from denial without relying on the max convention, we also compute the customer metric over active samples only: a per-customer median over the samples where the workload itself reports a work phase (state flag), excluding design-idle samples, then a cross-customer P5 (`p5_act`). The false-alarm mechanism is visible directly in the logs. Windows whose raw p5_med / p5_min read 0.0% under idle-sample dilution read 102.6% under the activity-conditioned rule, and across the integrated runs `p5_act` tracks `p5_max` at 101-103% at every safe stop. The two conventions agree once design-idle samples are excluded.

*Unified convention table (offline, all ladders).* Customer quality near the boundary depends on the percentile convention and the sampling dataset, and Table 18 reports the alarm behavior under the unified 70% bar. On the standard 18-sample ladders (pooled rounds) all conventions agree at the aligned boundary: safe 8, first alarm 10, with max 62.2%, median 58.2% and time-P5 52.7%. They separate at the random end: safe capacities are max 28, median 28 and time-P5 26, and first alarms are max/median 32 at 69.1/61.7% and time-P5 28 at 68.6%. On the dense 1-s ladders the aligned 8/10/12 read 99.2/86.2/75.4 under max, 98.0/71.7/57.9 under activity-conditioned median, and 97.3/47.8/47.2 under time-P5. The random 28/30/32 read 95.1/94.3/90.6 under max, 90.6/84.3/76.7 under act-median, and 75.7/58.3/55.9 under time-P5. The conventions are nested by construction (time-P5 <= act-median <= max on the same samples), so the informative content is the alarm level, not cross-metric comparison. The strict time-P5 convention alarms at aligned 10 and random 30 on dense data, and at 28 on standard data, which is the early-warning bound. The primary max convention alarms at aligned 10 on standard data and not through 12/32 on dense data, because dense sampling recovers true peaks and raises max readings. The online guard intentionally follows the primary max convention plus throttle evidence and the service/canary guards (Section 8.4). The strict conventions quantify how much earlier a tightening would fire; adopting one, and its false-alarm rate at safe levels, is future work.

*Production observability (honest scope).* The activity flag used here is the workload's own work-phase indicator, which is available in experiments; on an opaque host without a guest agent it is not directly observable. The deployment path is therefore two-track. Online, the controller keeps p5_max plus throttle evidence and the service and canary guards, all host-side. p5_act is a validation-grade metric: it can be computed in production with an optional guest agent, or by host-side activity inference of the same kind the censoring analysis studies (Section 3.3.1), and its online use is future work.

*Phase-selective admission (show11, `ours_sel`).* The probation mechanism observes candidates at 5% quota for 40 s before the admission decision. It keeps the aligned stop at 8 and raises the random stop to 24 with no violation, the highest safe random-phase stop in the comparison (`ours_full` 16, `ours_p` 20). Phase evidence acquired before the decision therefore converts into measurable random-phase capacity at equal safety.

*Integrated re-validation (show13, `ours_int` = probation + full-chain background reserve and low-history guards).* End-to-end, the integrated controller stops at random 12-16 across three arrival orders (14/12/16) and at aligned 6 in both repeated orders. All of these are capacity-bracket deferrals: subset peak 6.1-7.0 plus reserve 1.1-1.6 exceeds 7.20. The 24-seat random figure of the probation mechanism therefore does not survive equal-accounting integration. Its gain is consumed by the background-reserve term, which the probation-only decision omitted, and in the aligned phase the probation-priced candidates stop earlier than the class-prior-priced chain (6 vs 8). The unified operating point of the complete system remains `ours_full` (random 16 / aligned 8). We report the three measured points (24/8 probation-only upper bound, 14/6 integrated, 16/8 full chain) and the accounting difference behind them as measured; reconciling candidate pricing with the reserve is future work.

*Why the integrated stop is lower (analysis).* Two accounting differences explain the drop. (i) The background-reserve term (1.56-1.62 cores against the 7.20-core budget) is charged in the integrated runs but absent from the probation-only decision. At the defer points the subset peak (6.15/6.03) plus reserve exceeds 7.20, while the same peak without reserve is admissible, so the reserve alone accounts for the gap. (ii) Candidate pricing differs roughly 3x between conventions. Probation prices each candidate by its own corrected measured profile, about 0.6-0.75 cores per aligned candidate at the stop point, while the full chain charges the class prior of about 0.2 cores, and the integrated configuration inherits the stricter convention. Reconciling the two (e.g., capping probation-derived candidate billing at the class prior, or explicitly folding the reserve into candidate pricing) and re-validating at equal accounting is future work.

## 7.5 Triple-Storm Synthesis (Fig. 16)

![Fig. 16 Combined-stress validation (4 runs)](figures/Fig16.png)

*Configuration.* Services and the probe are pinned to cores 0–1, and 16 tenants to 2–3. Per tenant we set `memory.high = 800 MiB`, `memory.swap.max = 0` and `io.max = 200/100` IOPS; admission follows the censoring-aware rules, and this validation targets the protection envelope, so admission does not intervene. For storm composition we run a CPU mix (8 idle, 6 idle/bursty, 2 pegged), a memory ballast and 4K random-write fio all at once, with service probes at 100 req/s for 60 s each.

**Table 19** Triple-storm synthesis: service percentiles, errors and host state per pass

| Pass | HTTP P50/P99/P999 | Redis P50/P99/P999 | Timeouts/errors | Host state |
|---|---|---|---|---|
| syn1 | 1.38 / 2.54 / 4.90 | 1.09 / 2.07 / 3.92 | 0 / 0 | avail ≥ 3.0 GB, swap stable |
| syn2 | 1.51 / 2.82 / 5.37 | 1.21 / 7.55 / 27.45 | 0 / 0 | same (pegged tenants survive the whole run) |
| syn3 | — / 3.01 / — | — / 2.70 / — | 0 / 0 | completed cleanly (customer-side 13/16 collected) |
| syn4 | — / 3.46 / — | — / 3.35 / — | 0 / 0 | same (pegged tenants alive throughout) |

*Reading.* All four passes hold "service P99 ≤ 10 ms", with an HTTP margin of about 3–4×. Redis in syn2 shows a heavier tail (P999 27.5 ms, max 74 ms at single-response level, no timeouts), reported as measured. The suite defuses all three storms at once, against the unprotected cases of Section 4: a CPU storm at 21–23 ms, a disk storm at 12 ms and a memory storm that killed two customer VMs. The customer-side cost matches design expectations. Memory and IO caps throttle over-users first, so some tenants are briefly unresponsive over SSH, which is the normal operating state of the economy tier.

*Collection note.* Customer-side detail under hard throttling collects incompletely, 13/16 in syn3. Service-side metrics carry the protection conclusion, with customer-side work rates and throttle counters as corroborating evidence.

*Rework repeat (Fig. 17).* The rework reran the same storm end-to-end with 20 s probes and fresh state per round. 25 of 26 rounds pass. HTTP P99 has mean 4.82 ms (median 4.02, range 2.95–25.26), and Redis mean 3.34 ms (2.53–4.13, always compliant). One round, r24, violates at 25.3 ms; in that round 8 tenants returned no rate samples, a degraded state. The envelope has held across 29 of 30 passes (4 pilot + 26 rework). The optimistic independent-binomial one-sided 95% bound for 29/30 is ~14.9%. The earlier 11.7% for 24/24 was an optimistic pre-rework estimate, and rounds share host state and are time-correlated, so the bound is indicative. "Near-zero violations" is not a long-term guarantee.

![Fig. 17 Combined-stress rework, 26 rounds: 25/26 pass, one degraded round at 25.3 ms](figures/Fig17.png)

### 7.5.1 Joint Admission + Shaping Validation (j1, Fig. 18)

![Fig. 18 Joint admission + shaping validation (j1)](figures/Fig18.png)

The protection envelope is fully active: services and the probe pinned to cores 0–1, customers to 2–3, a per-customer memory double gate at 800 MB with swap.max=0, and IO caps. Background load is four tenants (3 idle + 1 bursty). Six candidates arrive one at a time, each capped at 50% on admission, and two admission policies decide within the same envelope:

**Table 20** Joint admission + shaping (j1): committed seats and canary behavior

| policy | committed seats | service violations | customer-side canary (background idle VM) |
|---|---|---|---|
| naive (usage) | 3 | 0 | max wakeup stall 3.8–4.4 s per 5 s window |
| aware (throttle-corrected) | 1 | 0 | 3.8 s (same source) |

*Reading.* (i) Pinning and caps keep the service safe: zero violations under both policies. In joint operation the admission policy decides *how many seats are committed*, not service safety. (ii) The dominant customer-side pain comes from the tight memory gate. The canary's multi-second stalls are nearly identical at 1 and 3 seats, which shows that `memory.high = 800 MB` is too tight for a 3 GB guest (cf. the soft-threshold semantics of Section 4.4.4); the economy tier's experience ceiling is a product parameter, not a policy defect. (iii) Throttle-corrected estimation carries a phase bias. With bursty background, instant sampling at decision time underestimates demand (estimates oscillated between 0.01 and 1.90 cores), which makes the aware policy over-conservative (1 seat against naive's 3). That is the design-to-implementation gap against the time-aligned aggregate upper quantile of Section 5.3, tracked as an improvement item. The revision implements the time-aligned aggregation and is re-measured as a four-policy comparison on the second testbed, with results merged as supplementary material.

## 7.6 Production Telemetry: Workload Portrait (Fig. 19)

![Fig. 19 Production portrait: 72% near-idle, 4268 short bursts, 5.76x oversubscription anchor](figures/Fig19.png)

Both production hosts are infrastructure we operate ourselves and offer as free VPS to external users; telemetry runs on our own facility, read-only, with anonymized user VMs (no names, no IPs, no business content). This section quantifies the portrait from one of them (LEC-HK-1): Xeon Gold 6248 (50 cores, no SMT, single NUMA), 251.7 GiB RAM + 64 GiB swap, one 1.1 TB SSD (393 GB used), PVE 9.2.21. A one-shot read-only inventory (procfs + `*.conf` files, no PVE API) gives 285 VMs configured and 276 running, *sum vCPU = 417 (8.3x)*, sum RAM = 500 GB (2.0x), and sum disk = 5.38 TB thin-allocated on a 1.1 TB volume (4.9x, 36% actually used). Disks are qcow2 thin clones sharing base template images. The 60 s telemetry window saw 210 running VMs (sum vCPU = 288, 5.8x), and running counts fluctuate 210–276 over the lifecycle. Usage boundary: no training, no scheduling feedback, no active experiments.

*Unit check.* Sum of guest `cpu` x vCPUs gives 15.3 cores, close to the host counter busy value of 14.8 cores; the single-core reading gives only 10.2 cores. The guest `cpu` field is confirmed as fraction of allocated vCPU, consistent at host level.

*Portrait (Fig. 19).* The classes are idle (<5%) at 71.9%, light (5–30%) at 27.1% and heavy (>30%) at 1.0%, which matches the "mostly idle, a few heavy" modeling premise. The oversubscription anchors are 5.76x for vCPU (configured vCPUs over 50 cores), 1.12x for the memory limit, and about 95 GiB of actual memory in use; the testbed's 5x scale comes from real practice, not inflation. Burst structure: 4268 active runs (>=5% consecutive) with median 1 minute, 3550 of them single-minute, so short bursts dominate. Value-level autocorrelation is ~0 across 1–30 min, so there is no minute-scale persistence and no clock period, while the state layer persists (Markov self-transitions 0.85/0.37/0.26). Real bursts are therefore runs of varying length with drifting phase, neither i.i.d. nor clocked. Saturated instances (>=95% vCPU) occupy 0.046% of VM-samples: genuinely heavy tenants are rare but present.

*Implications.* (i) A 1% heavy class plus instantaneous overlap is the entire risk source, which echoes the Sect. 4 result that a single pegged neighbor collapses the tail. (ii) Real bursts drift rather than tick. The synthetic "strict 60 s alignment" is a worst-case upper bound, so the mixed-phase model's $\varphi$ should be read low on production hosts and safe capacity sits near the random end, consistent with 5.76x oversubscription running in the field. (iii) The read-only interface lacks throttle counters, so the censoring share is proxied by the saturated-instance fraction as a lower bound. (iv) On inter-tenant correlation at minute granularity: 204 active VMs, 20706 pairs, mean Pearson r = 0.12, median 0.07, P95 0.45, and 15.7% of pairs above 0.3, which is *weakly positive, not independent*. Phase structure is not an artifact of synthetic loads, while the random-end assumption of the capacity model is only an approximation, and sub-minute synchrony stays invisible at this granularity. (v) For two-window representativeness, the 3-h dense excerpt is a night-time quiet segment (busy 30.1%), while the 42-h light window covers day and night (busy 37.3%, peak 66.1%). The "mostly idle" portrait is a per-VM statement; host-level load follows a day/night rhythm, and capacity-model anchors taken from the quiet segment are labeled as such (the controlled experiments here align with that segment, and day/night peak regimes are future work).

*Second production host (OVH ns503701).* A 6-hour dense window (60 s samples, 344 points) on a second, independent production host: Xeon E5-1630 v4 (4 cores / 8 threads, 62.7 GiB RAM, swap nearly full at inventory time) with 66 running guests and sum vCPU 73 (9.1x). Host busy has mean 30.9% and peak 44.6%; CPU PSI (some) avg300 has mean 7.2 and peak 8.2, and PSI (full) is 0.0 throughout. Guest CPU consumption is 1.84 of 8 threads (23%), node memory in use is 43.3 of 62.7 GiB (69%), and the heavy share (>=30% of a vCPU) is 2.2%. The portrait reproduces the HK structure at similar density: 9-12x vCPU oversubscription coexisting with a mostly-idle host and zero full-stall pressure, corroborating that the testbed's scale and the "mostly idle, a few heavy" premise are drawn from field practice.

*Boundaries and the two-state anchor (Fig. 20).* The dense window is only 170 minutes and is a *night-time quiet segment* (host busy 30.1%, peak 47.2%). The light stream has accumulated 42 hours of day/night coverage (as of 2026-10-14; 305 points at 5-minute intervals, with ~39% of samples missing to relay jitter): host busy mean 37.3%, P95 55.3%, peak 66.1%, and guests consume 14.8% of host CPU on average. Memory available never drops below 63.7 GB, CPU PSI avg300 has mean 5.2 and peak 14.0, and there is no reboot in the window. The two-state anchor holds: the quiet night dense segment, to which the controlled testbed experiments align, and the full day/night light segment together bracket the real load range. 1-minute granularity cannot resolve sub-minute synchrony.


![Fig. 20 Production two-state anchor: 42-h light window vs the 3-h night excerpt](figures/Fig20.png)

---

# 8 Physical-Host Validation and the Density Law

> The concern behind this section is external validity: one nested testbed, too small to generalize. We therefore repeat the core conclusions of Sects. 4-6 on a bare-metal host (2x Xeon Platinum 8259CL, 48 cores / 96 threads, 991 GiB, PVE 9.2.20, no nesting) with a fleet of 64 customer VMs. On that host, "safe sell capacity" stops being a qualitative statement and becomes quantified curves plus a law (Sect. 8.5: N* ≈ C/(ρκ)).

---

## 8.1 Testbed

Host: 2x Xeon Platinum 8259CL (48 physical cores / 96 threads, dual NUMA), 8x128 GB DCPMM in Memory Mode (991 GiB usable, 520+520 GiB per node), 3x NVMe plus 2x SATA SSD, PVE 9.2.20 (kernel 7.0.14-19-pve, `systemd-detect-virt=none`), internal `vmbr0` 10.10.0.0/24 with NAT.

Fleet: one HTTP (nginx), one Redis, one probe (open loop, 100 req/s) and 64 customer VMs (1 vCPU / 1 GiB, Debian 12 cloud template). Tenant load comes from the Sect. 4 duty-cycle burner (`burner.py`), and per-tenant rate logs give the per-customer experience metrics. Services and probe are core-isolated (cores 2/3/4), and the tenant pool is pinned with `taskset -apc` (2–32 cores configurable). The isolation claim is topology-verified. The SMT siblings of the service cores (50/51/52) do not intersect the sibling set of the tenant pool 8–23 (56–71), and both sets sit on NUMA node 0. That is physical-core isolation, not merely disjoint logical numbering.

> Recorded incident. During setup the host took one kernel panic (`Attempted to kill init! exitcode=0x9`, with the log stopping near a batch VM start), and at the time its memory subsystem was degraded: only 7 of 8 DCPMM were online. A cold boot fixed the memory (8/8 online, 991 GiB), and after that batched starts of 48 VMs plus hours of saturated experiments ran clean. This is not part of the method. It is evidence that production hardware also runs sick, which makes monitoring and conservative design matter more, not less.

## 8.2 Multi-Scale Knee Replication (Fig. 21)

![Fig. 21 Physical host multi-scale knee: isolation vs shared (4 rounds)](figures/Fig21.png)

We repeat the knee experiment of Section 4.1 at five pool sizes (2/4/8/16/32 physical cores), once with services isolated on dedicated cores and once with services shared inside the pool. Pegged neighbors (1 core each) are added one step at a time, and service P99 is recorded (Fig. 21; x-axis = pegged tenants / pool cores).

*Results.*

- Isolated: P99 stays at 0.68–0.78 ms across all five scales and oversubscription ratios 0–2.5x, including 48 pegged neighbors on a 32-core pool. The claim that isolation protects the tail survives the jump from a 4-vCPU nested bed to a 96-thread physical host.
- Shared: every scale cliffs exactly at the pool saturation point (ratio = 1.0). A 2-core pool goes L2→L4 (4.1→10.2 ms), a 4-core pool L3→L4 (1.5→10.2 ms) and a 16-core pool L13→L16 (1.0→12.0 ms). The 4-round fine scan of the 16-core pool gives L15 = 2.13 ms [2.00–2.29] (still flat) and L16 = 10.95 ms [9.97–12.02], with 4/4 rounds jumping at L15→L16; beyond saturation (L17–L18) P99 plateaus at 9.8–10.6 ms. It is the same shape as BeroHost's 3→4.

*Reading.* Scale changes the ticks, not the shape. The shared-pool knee always sits where peak demand meets pool capacity, and isolation flattens the whole curve. That answers the external-validity concern directly: on a 96-thread machine the phenomenon, its magnitude (0.7 ms → 10–12 ms) and the isolation result all replicate item by item.

## 8.3 Phase Structure: Synchronized vs Randomized (Fig. 22)

![Fig. 22 64-tenant fleet: synchronized vs random (timeline + 3-round repeat)](figures/Fig22.png)

We scale the Section 4.2 synchronized-burst experiment to 64 tenants (20% duty / 60 s), half randomized and half aligned, all inside one 16-core pool with no isolation.

*Results.*

**Table 21** Physical host, 64-tenant fleet: random vs aligned phase (Sect. 8.3)

| Metric | Random phase | Aligned phase |
|---|---|---|
| Service P99 | 8.8 ms | 3.6 ms (mean) |
| Hot-spot timing | scattered (gaps 20–40 s) | strict 60 s period |
| Customer rate | slow erosion | cliff during bursts (quantified in Sect. 8.4) |

*Replication (Fig. 22 right).* We ran three rounds of each (r1–r3). All five hot-cluster gaps of the aligned rounds hit exactly 60 s, while random gaps scatter over 20–40 s with no fixed beat. The two damage signatures, periodic spikes and baseline lift, reproduce across repeats.

*Reading.* The two phases hurt differently. Synchronization gives a predictable periodic spike, with the whole group contending inside each 60 s window; randomization lifts the baseline. This refines Section 4.2: spikes are the signature of synchronization, not a monotone ordering in which sync is worse. It also motivates time-aligned admission. A periodic structure can be measured, exploited by avoiding peaks, or treated by anti-phase arrangement, while a random structure can only be absorbed by headroom.

## 8.4 Safe Sell Capacity (Fig. 23, core result)

![Fig. 23 Sell capacity on the physical host: customer experience and service side](figures/Fig23.png)

Safety definition (unified, pre-declared, applies to all sections). Every capacity statement is a triple of resource, quality constraint and risk budget epsilon.

(i) Service side. With window W in [30,120] s, a violation is window P99 > 10 ms or any timeout/error. Failures are not excluded. A statement reads "violation-window rate <= epsilon" and carries independent-round counts with Clopper-Pearson bounds (Section 5.3.2). The epsilon budget counts the rate of violating rounds across an ensemble, and it never weakens the within-round bar: a configuration reported as safe at epsilon must meet the customer P5 >= 70% gate in at least (1 - epsilon) of its rounds. The epsilon = 1 endpoint of the capacity-risk curve is a terminus, not a safe-admission point.

(ii) Customer side. The primary bar is customer work-rate P5 >= 70% of the solo baseline, a lower-tail quantile, not a worst decile.

(iii) Capacity oracle. The largest step satisfying both at a given epsilon. Knee (mean cliff), zero-violation capacity (epsilon = 0) and risk-budgeted capacity (epsilon > 0) are three distinct notions, and every mention says which.

Timeouts and errors always count as violations. They are never excluded to polish the successful-request P99.

*Question.* On an 8-core tenant pool with isolated services, and under a bar of service P99 ≤ 10 ms and no customer-experience degradation, how many 1-vCPU VPS can we sell?

*Quality bars (pre-declared, to prevent post-hoc selection).* The primary bar is service P99 ≤ 10 ms together with customer workout P5 ≥ 70% of the solo baseline. That is the low tail: the 5th percentile customer keeps at least 70% of solo, and P5 is a lower-tail quantile rather than the worst decile. Sensitivity bars P5 ≥ 90%, P5 ≥ 50% and median P50 ≥ 90% are reported side by side on the same data. Quantiles are estimated after aggregating per customer and per round, so per-customer-per-time samples are never pooled as iid; round-level uncertainty is resampled by round.

*Method.* We use a step ladder, L8→L64 for the random group and L4→L32 for the aligned group. Each step collects 60 s: pool busy (2 s), per-customer burner rate (10 s) and both service probes. Rates are normalized by the solo single-core baseline (25.9 M it/s). The random group pools 2 rounds (r1+r2, 13–117 per-customer samples). The aligned group also pools 2 rounds (r1+r2); its shuffled-order r3 is void because of a level-labeling defect and is kept only for the record.

*Results (Fig. 23; left customer experience, right services).*

- Services (right): P99 0.56–0.78 ms at every step in both groups, so under the isolation envelope even 8x oversubscription leaves the services untouched.
- Customers (left): same load (20% per tenant) and same pool. Safe capacity moves with the quality bar, from 3.5x to 4x:

**Table 22** Quality-bar capacities on the physical host: random vs aligned

| Quality bar | Random safe N | Aligned safe N | Ratio |
|---|---|---|---|
| P5 ≥ 90% (strict) | 28 | 8 | 3.5x |
| P5 ≥ 70% (primary) | 28 | 8 | 3.5x |
| P5 ≥ 50% (floor) | 56 | 14 | 4x |
| P50 ≥ 90% (median) | 40 | 10 | 4x |

Random per-step P5 declines gradually, from 99.7% at L16 to 42.8% at L64: L24 93.8%, L28 90.6%, L32 69.1%, L40 64.5%, L48 50.6% and L56 50.0%. The aligned group is a cliff: L8 98.8%, L10 62.2%, L12 53.5%, L14 54.2%, L16 48.6%. The four-round pools agree with Fig. 23, and the fine-scan boundary scans completed, which gives sync [8,10) and rand [28,32).

Round-level ranges of the per-round P5 are as follows. Sync: N=8 98.6–101.8% (4 rounds), N=10 61.0–70.8% (3), N=16 47.0–49.6% (4). Rand: N=28 88.7–99.4% (2), N=32 62.2–90.8% (4, a wide spread; the boundary statement takes the conservative round, 28). Formal intervals come from a customer-level bootstrap on the pooled samples (B=10,000, 95% CI): sync N=8 [98.6, 99.0], N=10 [61.0, 68.6], N=16 [47.1, 48.9]; rand N=28 [82.5, 99.3], N=32 [62.2, 75.5]; mix50 N=13 [90.5, 99.6], mix75 N=10 [98.7, 100.5]. The artifacts are `tools/bootstrap_ci.py` and `BOOTSTRAP_CI.md`. One caveat on independence: the customer-level bootstrap understates uncertainty when samples share host state, since VMs within a round are correlated and consecutive samples of a tenant are autocorrelated. The round-level ranges reported alongside are therefore the primary uncertainty statement, and for configurations with only 2-4 rounds the per-round values stand on their own. A stricter hierarchical or clustered bootstrap is future work.

*Convention robustness.* The customer bar "P5 $\geq$ 70%" depends on how per-customer samples are aggregated. We recompute it from the full 18-sample-per-VM series under four conventions: per-customer max, per-customer median, time-P5 or min, then cross-customer P5. This is structurally identical to the paper's per-round pooling. The sync boundary is identical under all four conventions at 8 seats, rand gives 28/28/26/26 and mix25 24/20/20/20, while mix50 and mix75 stay unchanged at 13 and 10. The aligned-end conclusion is convention-invariant, since all conventions give 98.8% at N=8, while the random end tightens by one fine-scan step under the strictest time-domain convention. The artifacts are `tools/p5_convention_check.py` and `P5_CONVENTION_CHECK.md`.

The capacity-risk curves (Fig. 24) use the round-level violation frequency as the risk measure, counting a round when its customer P5 < 70%. Safe capacity rises monotonically with the budget: at eps=0, rand 28 / sync 8 / mix25 20 / mix50 13 / mix75 10; at eps=0.5, rand 40; at eps=1, rand 64 / sync 32. All safe policy stops sit on the eps=0 edge (ours/ours_p: sync 8, rand 16-20), while the util80/audible sync stop (40) exceeds the curve's ceiling at any budget, since only 32 is available even at eps=1. No risk budget legitimizes it.

Scope note: this curve is the workload-side empirical capacity-risk frontier. Complete per-policy frontiers at matched risk budgets (each policy x many N x multiple seeds) are future work, and the eps=1 endpoint is merely the curve's terminal point, carrying no safe-admission meaning.

![Fig. 24 Capacity-risk curves (workload side; empirical risk: per-round violation frequency, n = rounds per level)](figures/Fig24.png)

*Four conclusions.*

1. Average utilization alone oversells capacity badly. The aligned group at 32 tenants is only ~35% busy on average, so the pool looks empty, yet customers already collapse to 25% during every burst.
2. At equal average load, phase structure sets capacity: 28 vs 8 at the primary bar (3.5x), and the ratio moves between 3.5x and 4x with the quality bar. Capacity has to be reported together with its quality bar, because "not degraded" must be measured at the tail (P5), which is exactly why this section re-calibrates.
3. The two failure modes have different shapes. Random failure is gradual, so a controller gets warning; aligned failure is a cliff (99%→49%) with no warning window, which explains why average and median monitors fail against synchronized workloads.
4. Isolation decouples the two damage channels. Services stay flat (0.7 ms) and the entire cost lands explicitly on customer rates, consistent with the Sect. 5 cost-pricing framework; the economy tier literally sells this degradation budget.

## 8.5 A Safe-Capacity Approximation: Mixed-Phase Validation (Fig. 25)

![Fig. 25 Safe-capacity approximation: mixed-phase validation (3 rounds)](figures/Fig25.png)

This model is an approximation under explicit assumptions, not a universal law. We assume (A1) that tenant phases are stable within the decision span, and (A2) that the aligned group's bursts coincide while the overlap with random tenants follows duty. The aggregate concurrency peak is then ≈ aligned group $\varphi N$ + random group $\rho(1-\varphi)N$, which gives the median-bar capacity

$$N^*_{\text{mid}} \;\approx\; \frac{C}{\varphi + (1-\varphi)\,\rho},$$

i.e., the concentration form $N^*_{\text{mid}} = C/(\rho\kappa)$. The model describes the mean/median bar. At the pure-random end it is markedly optimistic for the P5 tail bar (model 40 vs measured 28). There the tail is governed by the upper quantile of overlap counts instead: require $Q_p(\varphi N + \mathrm{Bin}((1-\varphi)N, \rho)) \le C/\theta$, which sits numerically below the median bar. In practice we take the safe value directly from the measured bar-qualified capacity (Sect. 8.4) and use the model only for cross-configuration extrapolation and as the admission prior.

Validation uses Fig. 25, an 8-core pool, $\rho$ = 0.20 and capmix pools of 3 rounds each:

**Table 23** Density law: model prediction vs measured primary-bar capacity

| Configuration | Model prediction N*_mid | Measured (primary P5 ≥ 70% bar) | Deviation |
|---|---|---|---|
| $\varphi=0.25$ | 20.0 | 24 passes (73%), 28 fails (54%) | conservative (half-step) |
| $\varphi=0.50$ | 13.3 | 13 passes (90%), 16 fails (49%) | break point hit |
| $\varphi=0.75$ | 10.0 | 10 passes (99%), 13 fails (52%) | break point hit |

Structural phases ($\varphi \ge 0.5$) hit the break point. The $\varphi=0.25$ prediction lands inside the passing region and is conservative, while the pure-random end is optimistic. The error directions match the tail-vs-median bar expectation.

*Boundaries.* (i) Each configuration pools three capmix rounds, and per-level P5 still carries non-monotone sampling noise, e.g. $\varphi=0.25$ L24 > L20. Larger round pools and a prediction-error distribution over more seeds are future work. (ii) The C5 anti-phase arrangement experiment, with the same tenants in two groups offset by 30 s and capacity x2, upgrades the claim that phase is arrangeable from observation to intervention. (iii) We claim a capacity approximation with explicit assumptions, used for extrapolation and admission priors under structural phases, with safe values taken from measured bars. No universal law is claimed.

## 8.6 Phase-Profile Convolution and the Marginal Illusion (Fig. 26)

![Fig. 26 Phase-Profile Convolution: iid blind vs PPC varying with phase structure](figures/Fig26.png)

*Proposition (marginal illusion).* The two experiments of Section 8.4 are a constructive proof. Two fleets with identical per-tenant demand marginals, same burner and same 20%/60 s duty and window shape, differ in safe capacity by 3.5x at the primary bar (28 vs 8; 40 vs 10 at the median bar). Any capacity method that consumes only per-tenant marginals, plus an independence assumption, therefore cannot distinguish the two fleets. For AUDIBLE-style independent convolution of marginals this is a provable blind spot, because the input is non-identifiable on exactly the axis that matters. It is the capacity-side analogue of the Section 3.3.1 estimation non-identifiability.

*Method (PPC).* The inputs are per-tenant phase profiles at one-second or one-minute resolution. PPC has three modes, each tied to a concrete artifact.

The first is parametric simulation (`ppc_sim.py`): synthetic (phi, duty) configurations in which the joint structure holds by construction, used for mixed-phase validation and extrapolation.

The second is the empirical joint block bootstrap (`ppc_bootstrap.py`) on real traces, with a strict three-way split. The first third trains, the middle third selects the block length by KS distance (B=1), and the last third is used for scoring only. Predictive blocks are drawn from the training third alone, never from validation or test, so this is not a self-resampling of the test segment. Blocks are resampled jointly across tenants to preserve co-occurrence, with an iid-shuffle control that keeps the marginals and destroys the joint.

Forward prediction is scored against the test third: joint predicted peaks P50/P95/max = 14/14/14 with P(peak>8)=99%, iid predicted 12/13/16 with P=100%, and the observed test peak is 12 with 8% of seconds above the pool. On this production schedule both predictors get the risk direction right, and the minute-level joint-vs-iid gap is small, which is consistent with the fleet's drifting-phase profile; the extreme-phase evidence lives in the synthetic experiments. Scope: the inputs are one-minute production duties plus an in-period activity model and contain no sub-minute phase structure, so this supports a minute-granularity replay model, not measured sub-minute structure.

Real-trace measurements over the 64-VM x 30-min replay schedules give a joint peak of 14 cores (P50=P95=max=14) against iid peaks of 12-15. On this low-correlation drifting fleet the two differ little, and the iid risk grows with phase alignment (extremes in C5 and the synchronized sells). Block-length selection chose B=1 with KS~0.16, and the spread across B in {1,2,5,10,15} is 0.16-0.21, weakly resolvable.

The online replay (replay1) drove the 64-tenant schedule for 30 minutes on the 8-core pool: mean pool busy 42.0% (3.4 cores), peak saturation 100% (>=8 cores concurrent), service P99 0.706-0.729 ms across five probes with one 1.599 ms tail. The predicted over-pool risk materializes at the peak while the isolation envelope keeps the service flat. The multi-window recheck sliced the same telemetry into five non-overlapping 30-minute windows, each with an independent forward prediction. Direction hit 5/5 (predicted P(peak>8)=98-100% versus observed over-pool 3.5-8.3%), and the peak magnitudes were of the same order (predicted P50 11-19 versus observed 12-16; per-window offsets +5/±1/-2/-1/0, variance reported). Scope: the second-level series is reconstructed from minute-level duties plus a within-period phase model, so this validates model-replay consistency, not independently measured second-level production truth.

Both methods predict over-pool on this deliberately low-correlation fleet, so the discrimination evidence lives in the synthetic configurations (iid blind versus PPC separating five structures) and in the online comparison (util80/audible collapsing in sync). Independent second-level truth, false-positive and false-negative rates, and multi-threshold behavior are future work.

The third mode is the online actuator: a Taligned-style peak envelope (60 one-second phase buckets plus a class prior), a low-cost online approximation of PPC rather than a resampler. Its comparison behavior (Section 7.4.1) is the evidence for that approximation. All three share one principle, accounting on the joint phase structure, at different resolutions and for different purposes, and the paper labels them separately.

*Results (Fig. 26).* With identical parameters, iid convolution predicts the same 24 for all five structures, which is total blindness, while PPC predicts 24 / 16 / 13 / 12 / 10 for rand / mix25 / mix50 / mix75 / sync, with 4/5 falling inside the measured coarse brackets. One caveat: falling inside a bracket is not hitting the exact oracle. The sync prediction of 10 sits exactly at the fine-scan first-fail step (boundary [8,10): 8 seats P5=98.8%, 10 seats P5=62.2%), and it is the online peak gate, not the offline prediction, that stops at 8; rand 24 is conservative by 4 once the fine scan pinned the bracket at [28,32). The random-end tail optimism matches Section 8.5 and is corrected by the measured bar.

We also report prediction-quality metrics, which are stricter than inside-the-bracket. For each configuration: over-admission (prediction >= first-fail; a safety veto, so it must be 0), unverified stretch (prediction - last-pass; >0 means the prediction reaches into unsurveyed steps), fail margin (first-fail - prediction) and conservatism (last-pass - prediction). Multi-round values: rand 24 vs [28,32), over 0 and conservative 4; mix25 16 vs [24,28), over 0 and conservative 8; mix50 13 vs [13,16), over 0 with margin 3; mix75 12 vs [10,13), over 0 with stretch +2 and margin 1; sync 10 vs [8,10), over 1 (first-fail) and vetoed online. That gives 4/5 zero over-admission, and the sync case is exactly why the online peak gate rather than the offline predictor carries the safety argument.

*Boundaries.* PPC needs phase history, and cold start degrades to priors or observation windows. The random end still needs the measured bar. Validation is offline forward prediction, with train-only resampling scored on the held-out third, plus the online comparison, in which the `ours` policy is the PPC actuator and stops on the synchronized oracle.

## 8.7 Consistency with BeroHost

**Table 24** Cross-testbed summary: nested bed vs physical host

| Result | BeroHost (4-vCPU nested) | Physical host (96 threads) |
|---|---|---|
| Knee at shared-pool saturation | 3→4 tenants (2-core pool) | all pools at saturation (fine scan L15→L16) |
| Isolation protects the tail | P99 ≈ 2.9–3.2 ms | P99 0.68–0.78 ms (0–2.5x oversubscription) |
| Sync → periodic spikes | 60 s period (6 tenants) | 60 s period (64 tenants, 3 rounds, gaps exactly 60 s) |
| Soft levers fail / hard caps work | verified | (runs on the physical host planned) |
| Safe sell capacity | qualitative (3 seats in budget) | quantified: 3.5x primary bar (28 vs 8), 3.5x–4x across bars |
| Density law predicts N*(φ) | — (nested bed) | three points hit (Fig. 25) |

## 8.8 Data and Artifacts

- Data: `research_data/phys8269_pilot/` (multi-scale sweeps, 4-round fine scan, 3-round sync raw, sell ladders, mixed-phase ladders, analysis docs).
- Figures: `figs/fig14_phys_knee.png`, `fig15_phys_sync.png` (with 3-round gap panel), `fig16_phys_sell.png`, `fig21_density_law.png` (one-click: `figs/make_phys_figs.py`, `figs/make_law_figs.py`).
- Tools: `tools/tb_sweep.py` (knee), `tools/tb_sync.py` (phase), `tools/tb_sell.py` (sell ladder), `tools/tb_capmix.py` (mixed-phase), `tools/tb_c5.py` (anti-phase arrangement); all host-side.


---

# 9 Resource-Efficiency Modules

> This section covers the no-regression resource-efficiency pillar (skeleton Sect. 9): per-resource precision control measured under three no-regression constraints, namely service P99 ≤ 10 ms, no customer-rate degradation and no reduction of tenant-visible memory. The Phase C experiments are complete (zram3b/ioctl2/FPR/canary3), and the sections below are filled (Figs. 27–31). Positioning: this section is a supporting extension. The main line is the Identify/Predict/Actuate chain of Sections 3/5/7/8; this section verifies that the no-regression principle extends across resources and provides density-ceiling context.

---

## 9.1 CPU: Micro-Period Quotas — a Self-Audit Correction (Fig. 27)

![Fig. 27 Micro-period self-audit: 2 ms and 1 s deliver identically (+35% withdrawn)](figures/Fig27.png)

*Background.* An early batch (qp2c: five pegged tenants at 50% quota, periods of 2/4/10/100 ms/1 s) reported that shrinking the period raised the tenant rate from 59% to 80%, a gain of +35%. That number entered the summary table.

*Audit and correction (qp2v1).* A pre-submission measurement audit found that qp2c's rate readings come from the burner's cumulative average within the current work phase, which is rewritten every ~2 s, while configs were only ~30 s apart. Later configs therefore read windows contaminated by earlier, faster ones, and the uncapped segment at 25.6M inflated the early readings. We re-measured cleanly with a fresh burner window per config, synchronized 60 s windows and guest `cpu.stat` delivery as ground truth:

**Table 25** Micro-period self-audit: delivered CPU, throttled time, rate per configuration

| Config | Delivered CPU | Throttled | Rate | Rate/core |
|---|---|---|---|---|
| uncapped | 1.000 cores | 0% | 25.8M | 25.8M |
| 2 ms (50% quota) | 0.500 cores | 50% | 13.2–13.4M | 26.4–26.8M |
| 1 s (50% quota) | 0.500 cores | ~50% | 13.3M | 26.6M |

*Corrected conclusion.* At 50% quota, 2 ms and 1 s deliver identically: 0.500 cores each, ~52% of baseline, with a difference below 1%. The +35% claim is withdrawn, and the summary table is corrected in step. Services are unaffected by the period (0.73–0.75 ms), and the qp2c service data remain valid. Two lessons are now fixed in `tb_qp2v.py`: throughput comparisons must (i) reset the cumulative window per config and (ii) cross-check against cgroup delivery rather than the rate file.

*Boundaries.* Pure CPU-pegged busy loops. Period effects on latency-sensitive or mixed workloads are untested; future work.

## 9.2 Memory: Balloon-Free Reclaim Trio (Figs. 29–31) — partial

*Done so far.*

- (i) KSM fleet dedup (ksm1; see the kernel documentation [21]): 64 same-image VMs share 21.4 GiB, 33.4% of fleet RAM, at ksmd ≈ 0.16 core, with service P99 0.73→0.76 ms and zero regression. Cost boundaries: write-CoW latency is untested, and cross-tenant dedup carries known side-channel concerns, so enable it per trust domain in production.
- (ii) Free-page reporting [20] (manual verification, 300 MB): host `memory.current` goes 315→629 MB with the guest allocation and returns 6–12 s after free, while guest `MemTotal` stays 973 MB throughout. Side finding: an idle "1 GB" VM holds only 156–315 MB of host RAM, so FPR has been returning free pages all along.
- (iii) Automated FPR (fpr5, 300 MB): host `memory.current` 571→875→570 MB (vm312) and 581→878→575 MB (vm313), with 303 MB reclaimed and guest `MemTotal` unchanged at 973 MB. This matches the manual result; fpr4 had failed because the balloc call lacked the `debian@` user prefix, and the fixed rerun is the one reported.
- (iv) zram absorption (zram3b, after a unit fix): allocation reached the 1120 GB target, with 176.8 GB of overflow fully absorbed by zram (3.1 GB physical memory after compression, `mem_used` 3.5 GB); these are compressible cold pages, and real workloads would compress less. Mid-storm service P99 stayed flat at 0.745 ms. The disk-swap arm aborted at 1044 GB, the 96 GB swapfile exhausting first, so the zram-absorbs / disk-insufficient contrast holds.
- (v) QoE canary (canary3): two independent canary VMs running a 200 ms wakeup loop show a max gap of 0.1 ms and zero >250 ms stalls across baseline / rand40 / sync32 / mix50_40. No scheduling stalls appear under either density or phase arrangement.

## 9.3 IO: Tenant Storms vs Service (Fig. 28)

![Fig. 28 Tenant 4K random storm: ~66k IOPS, service untouched (P99 0.74-0.76 ms)](figures/Fig28.png)

*Completed (ioc2, after fixing deployment).* Eight storm tenants run 4K random 70/30 O_DIRECT for 60 s per arm. Host ~98k IOPS, aggregate tenant ~66k IOPS (n=8), tenant per-op P99max 8.3 ms. Across the three arms (none / static / adaptive) the service HTTP P99 stays at 0.743–0.756 ms, so the tenant storm does not touch the service (isolation envelope). Arm differences are below 1%, so adaptive shows no advantage under this load.

## 9.4 Relation to the (Domain-Scoped) No-Regression Constraint

The per-mechanism ledger tracks density gain, hidden cost and tenant-visible regression. KSM, FPR and isolation are zero-visible-regression: customer rate distribution and visible configuration unchanged. The cost of zram is host-side compression work, so the service is unaffected, and the compression ratio is reported for compressible cold pages. Quotas and IO caps are explicitly priced on the throttled tenants, in rate and queueing, which closes the loop with Sect. 5's "economy tier = a priced degradation budget". Data sources: ksm1 (21.4 GiB = 33.4% dedup, ksmd ~0.16 core, service P99 0.73→0.76 ms); fpr1/fpr5 (idle "1 GB" VMs hold 156–315 MB, and a 300 MB allocation reclaims 303 MB with the guest-visible memory unchanged); zram3b (three arms: none aborts ~940 GB without swap / zram reaches 1120 GB with 176.8 GB absorbed and a flat P99 / the disk swapfile exhausts at 96 GB and aborts).


![Fig. 29 KSM fleet dedup: 21.4 GiB shared (33.4%), ksmd ~0.16 core](figures/Fig29.png)

![Fig. 30 Free-page reporting: 300 MB allocated, 303 MB reclaimed, guest memory unchanged](figures/Fig30.png)

![Fig. 31 Swap arms: zram absorbs 176.8 GB (P99 flat) vs the disk swapfile exhausting](figures/Fig31.png)

---

# 10 Discussion and Limitations

## 10.1 What transfers and what is environment-bound

Three findings should hold elsewhere. Tail latency is governed by instantaneous overlap rather than average
utilization, and that argument depends only on the runnable set periodically exceeding capacity, not on core
count or on virtualization depth. The censoring mechanism is equally portable: any platform that protects
itself with quotas makes usage underestimate demand, and throttle counters are a portable detector. The
ordering of the control primitives, isolation before hard caps before soft priorities, also has
mechanism-level explanations (lock-holder preemption, scheduling-credit dynamics, upstream dispatch) rather
than being an accident of our testbed.

The absolute numbers are bound to the equipment. The 3→4 knee belongs to 4 logical cores with 1-core pegged
tenants as the worst case; the memory cliff (about 13.8 GB of tenant residency with 1 GB of swap) belongs to
19.5 GiB of physical memory and to our swap layout; the IO figures belong to the virtual disk and to the
host's `none` scheduler, with no BFQ available. What transfers is the mechanism and the shape of the
limit-cost relation; readers should recompute the constants for their own cores and reserves.

## 10.2 SLO tiers and the capacity-quality curve

Every experiment here holds the strict tier, service P99 at or below 10 ms. Real cheap-VPS customers have no
formal SLO and tolerate tens of milliseconds, and our own data show that the ten-tenant mix which violates
the 10 ms tier would mostly be fine at about 30 ms. Sellable density is therefore a function of the tier
rather than a constant, a relation worth making explicit in the product, for instance an economy tier at a
P99 of 50 ms and a standard tier at 20 ms, instead of holding every customer to the strictest tier and
paying for it with idle cores. The sensitivity analysis is on our pre-submission list; the mechanism and the
initial data are in place.

## 10.3 Design implications

For a provider, isolation comes before density: one dedicated core for sensitive workloads does more than
any parameter tuning, and memory and IO are backed by the double gate and by caps. The nominal sales
envelope should be stated separately from the protection envelope, which is also the basis for tiered
pricing, and admission should be fed with evidence (throttle counters, time-aligned demand quantiles) rather
than with dashboard numbers.

For platform builders, several intuitive cgroup v2 semantics need empirical calibration. IO accounting binds
to the whole disk rather than to the mounted partition. `io.weight` only distributes bandwidth under an IO
scheduler that honors it; the IO-cost route `io.cost.*` exists but we did not exercise it. `memory.high`
spills reclaim pressure into host swap unless it is paired with `memory.swap.max` or with swap disabled,
and as a soft threshold it confers no OOM exemption. CPU weight is not a latency-protection tool. These gaps
deserve documentation and better default configurations.

## 10.4 Validity and threats

*Construct validity.* The business services are lightweight HTTP and Redis stand-ins. Real services such as
databases or gateways have longer and more syscall-dependent paths, which changes absolute numbers but not
the structure of overlap-driven tails. Tenant loads are synthetic duty-cycle loops without application slow
paths such as lock contention or garbage collection; replication with real application images is future work.

*Internal validity.* Nested virtualization adds a scheduling layer; randomized orders and replicates suppress
noise, and service-side metrics are stable across synthesis passes. The weight-failure mechanism is not yet
localized, a host-side packet-path hypothesis being unverified, and we keep it as an open question. The joint
validation exposed a further issue: instant sampling of a bursty background carries a phase bias. The full
controller, with phase profiles, censoring correction and pause guardrail, is implemented and evaluated in
the online comparison (Section 7.4.1); the j1 joint pilot is kept as a record of a design-implementation gap.
The customer-side canary shows that a tight `memory.high` gate can cause multi-second stalls, so gate sizing
has to be an explicitly calibrated product parameter.

*Control-history boundary (preliminary pilot).* The observation set validated here is sufficient for capacity
decisions in the tested workload family, but it does not identify work-preservation semantics. In a paired
pilot, one replaceable latest-state tenant against one persistent-queue tenant, with matched baseline
telemetry of 0.80 against 0.83 cores and an identical 20% quota for 3 min followed by release, the throttled
phase is indistinguishable from the host's point of view (0.200 against 0.200 cores, throttled 143.2 against
143.2 s). The released futures differ sharply. The replaceable tenant returns to baseline immediately, with a
recovery ratio $\kappa = E/D = 0.004$, because discarded work never returns; the persistent tenant stays
saturated for about 12 min while it drains the accumulated debt, $\kappa = 0.975$. Host-side history
collected before a control action therefore cannot predict the post-action load under both semantics.
Evidence validity after control actions is an open boundary of the argument, and a multi-workload, multi-run
study is future work (artifacts: `research_data/debt_pilot/`; model-level counterexamples in
`tools/control_history_tests.py`).

*External validity.* Two testbeds, a 4-vCPU nested host and a 96-thread bare-metal machine, with production
telemetry as an anchor. The production-schedule replay uses 64 real per-minute duty traces, a 30-minute
excerpt and five-window forward validation (Section 8.6). Production telemetry is minute-level, so the
multi-window phase-profile validation uses reconstructed second-level series, which is a model-replay
consistency check rather than independent truth; second-level ground truth and false-positive and negative
rates remain future work, as does extrapolation across hardware vendors.

*Statistics.* The key conclusions carry mass repeats: 50 rounds for the knee, 90 cycles in 30 rounds for
censoring, 24 for the combined stress. The admission comparison v2 covers 14 rounds, the boundary fine scans
use 2 rounds per step, and the mixed-phase repeats are still running. Zero-failure claims are reported with
Clopper-Pearson bounds and explicit trial counts, never as long-term guarantees.

## 10.5 Boundary to hyperscale approaches

This work does not replace AUDIBLE- or Coach-class methods at hyperscale, which solve capacity optimization
given long histories and scheduling freedom. It addresses how a host without history or migration freedom
avoids incidents when its measurement interface is structurally biased. The two compose: censoring
correction can produce clean demand evidence at the small-host edge before a platform-scale predictor does
the global planning.

# 11 Conclusion

Small VPS hosts sit outside the operating range that large-scale cloud research assumes. They pack cheap,
mostly idle, occasionally bursty tenants into a few physical cores, and they must decide capacity from
censored counters, short histories and no migration. This paper argues that the binding constraint is
observational rather than algorithmic, and it identifies the observation set that is necessary for a safe
decision and sufficient for the workload family we measured.

Two testbeds carry the evidence, a 4-vCPU nested host and a 96-thread bare-metal machine whose 64-VM fleet
reproduces the core results with isolation verified against the SMT and NUMA topology. Mass repeats at the
50, 90 and 24 round scale and read-only telemetry from two production hosts we operate anchor the numbers.
Of the three capabilities we identify, censoring identification and phase resolution are measured directly,
and time resolution is a construction with indirect evidence.

On identification, quota censoring makes demand unobservable in aggregate counters. The point estimate
equals the mean over the running stretch, exact if and only if the two stretch means agree, constant demand
being sufficient but not necessary; the floor $q(1+t)$ is conditional and, following the counterexample
above, an empirical conservative heuristic rather than a certified bound; aggregate non-identifiability is
constructed. Across 90 cycles in 30 independent clustered rounds, throttle-corrected estimates match the
truth while naive release decisions violate in 90 of 90. The mixed-occupancy ablation quantifies all five
estimators (naive -2.31, quota scaling +0.01 by coincidence, throttle correction -0.20, full-vCPU +2.70,
uncapped -0.16) and isolates the window-dilution effect that multi-resolution throttle sequences are meant to
fix.

On prediction, capacity is set by phase structure rather than by average utilization: 28 seats against 8 at
the primary bar of P5 at or above 70%, a ratio of 3.5x to 4x across bars, with the utilization counterexample
and the measured inversion in which the safe fleet reports 66.4-68.0% busy and the collapsing fleet 30.4%.
The approximation $N^* = C/(\varphi + (1-\varphi)\rho)$ is stated with its assumptions and with the direction
of the measured error. Phase-profile convolution exists in three artifact-backed modes: parametric simulation,
a strict three-way joint block bootstrap with a held-out third, and an online peak-envelope approximation.
Convolution over marginals is provably blind to the axis that decides safety, and the anti-phase intervention
shows that the axis is controllable, capacity changing 2x to 4x by phase arrangement alone.

On actuation, the 14-round comparison under identical arrival streams and evidence leaves the phase-aware
admission as the only policy that combines the verified aligned-phase bracket (8 seats, customer P5 about
99%) with competitive random-phase capacity (16-20). The audible-style and busy-threshold baselines sell 40 in
the aligned phase and collapse customer P5 to 16%, and the fixed-oversubscription baseline violates the
primary bar at 16. The resource-efficiency modules, a supporting extension in Section 9, show that
balloon-free reclaim (KSM at 33.4% of fleet RAM, free-page reporting returning 303 MB, zram absorbing 176.8 GB
of overflow) raises density without shrinking tenant-visible resources under the domain-scoped no-regression
definition, and that micro-period quotas, IO storms and the quality-of-experience canary each come with a
gain, a hidden cost and a visible regression to account for.

The limitations are those of the equipment. Two testbeds, one bare-metal host, synthetic duty-cycle loads as
the dominant workload, with the production-schedule replay (a 30-minute real schedule plus five-window forward
validation) as a scenario anchor. Real mixed application workloads and more arrival-order repeats remain
future work. Round-level ranges are reported throughout, and formal bootstrap intervals will be refreshed on
the frozen dataset. Joint sufficiency is an empirical statement for our workload family, not a theorem. What
the study offers small providers is a reproducible starting point for observation design, capacity estimation
and admission control, and two questions worth pursuing: which identifiability boundaries apply to other
control actions, and how far phase structure can be engineered at placement time.

# Appendix A Formal Statements and Executable Checks
> Companion to Sections 3.3.1 (Proposition A) and 3.6 (Propositions B1/B2/C). All constructions are
> numerically re-checked by `tools/theory_tests.py` (output archived in `research_data/theory_checks.txt`;
> reruns in seconds, no external dependencies).

## A.1 Proposition A (Censoring Impossibility)

*Model.* A single cgroup with bandwidth quota (period $P$, budget $qP$), observation window $W = P$;
observed quantities $(u, t)$.

*Construction.* $q = 0.2$. Process A: $d \equiv 5/9$; process B: $d = 1.0$ for 84% of the period,
0 otherwise.
*A:* the budget exhausts after $(q/d)P = 0.36P$; $t = 1 - q/d = 0.64$, $u = q = 0.2$, mean $5/9$.
*B:* inside the active stretch the budget exhausts after $0.2P$; throttling continues until the active
stretch ends ($0.84P$); $t = 0.64$, $u = 0.2$, mean $0.84$.
Hence $(u,t) = (0.2, 0.64)$ for both processes while the means differ by $0.284$: no estimator that
sees only the aggregate counters can be correct for both. This is an identifiability impossibility —
it holds for any deterministic function of the observations — and is stronger than statistical
unbiasedness. ∎

## A.2 Proposition B1 (Capacity Is Not Determined by Marginals)

*Construction.* $N$ tenants, each active for $w$ seconds per period (identical per-tenant marginals),
pool $C = 8$, $\rho = w/P$.
Aligned: peak concurrency $= N$, so the capacity is exactly $C$. Random: the mean concurrency is
$\rho N$, and any reasonable safety bar requires the time-average not to overload, i.e. $\rho N \le C$;
hence $N \le C/\rho$ is an upper bound (peak constraints only tighten it).
Therefore the capacity ratio is at most $1/\rho$ (i.e. 5 at $\rho = 0.2$) for the zero-loss notion. Scope of the bound. This bound assumes zero performance loss: it requires the time-average delivered demand not to overload the pool ($\rho N \le C$). The operational bar used in this paper (customer work-rate P5 $\ge$ 70% of the solo baseline) explicitly permits QoE degradation, so the measured primary-bar capacities are a different, bar-dependent object; $C/\rho$ bounds only the zero-loss notion and is cited as such. The measured primary-bar capacities are 28 vs 8 (3.5x) — inside that bound (~70% of it); stricter tail bars shrink the ratio further. ∎

## A.3 Proposition B2 (Threshold Impossibility; Theorem, Any Window Length)

*Theorem.* For an aligned fleet, the window-mean delivered utilization over any window of length $L$
(possibly spanning multiple periods) is at most
$U(L) = \big[w\lfloor L/P \rfloor + \min(L \bmod P, w)\big]/L$.

*Proof.* The activity set is periodic with period $P$ and $w$ active seconds per period. Any
$L$-second window contains $\lfloor L/P \rfloor$ full periods (each contributing $w$ seconds of
overlap) plus one residual window of length $r = L \bmod P$ (overlap at most $\min(r, w)$). Delivery
rate is at most $C$, so the window utilization is at most $U(L)$. ∎

*Special cases and corollary.* For $L \le P$, $U(L) = \min(w,L)/L$ (the 30-s rolling window used by
util80: $12/30 = 40\%$); for $L$ an integer multiple of $P$, $U = \rho$; for $L = kP + r$ with $r > 0$,
$U$ can slightly exceed $\rho$ (e.g. $L = 90$ s: $24/90 = 26.7\%$). Any rule "admit while windowed
utilization $< \theta$" with $\theta > U(L)$ admits unbounded $N$ on aligned fleets whose safe capacity
is only $C$ (util80: $40\% < \theta = 80\%$; it sold to the experiment cap of 40 — Section 7.4.1).

*Executable checks.* T-B3 (single-period caps) and T-B4 (multi-period formula verified numerically by
sliding windows; the earlier single-period formula is demonstrably wrong for $L \in \{90, 120, 150\}$).

## A.4 Proposition C (Sampling Insufficiency)

*Construction.* Sampler interval $\Delta$, burst width $w < \Delta$, burst window placed between two
samples (e.g. $\Delta = 30$ s, sample phase 3 s, burst $[15, 27)$): the bursty fleet and a benign
(all-idle) fleet produce identical all-zero sample sequences. Positive control: at $\Delta = 10$ s a
sample necessarily lands inside the burst. ∎
*Corollary.* The sampling rate must be at least $1/w$ (this paper's online history uses 1 s for
12-s bursts — a 12x margin).

## A.5 Scope of the Formal Results

The sufficiency of the minimal observation set is an empirical statement over the target workload
family (the 14-round comparison plus the C5 intervention), not a theorem; its direct checks (aligned-phase
customer evidence, anti-aliasing sampling comparison) are reported where available, with the
anti-aliasing experiment listed as future work.


---

# Statements and Declarations

**Funding.** Not applicable. This work received no external funding.

**Competing interests.** The author declares no competing interests.

**Ethics approval.** Not applicable. The study involved no human participants and no animals. The production telemetry was collected read-only on infrastructure operated by the author, with pseudonymized identifiers, and is reported only in aggregate form.

**Consent to participate.** Not applicable.

**Consent for publication.** Not applicable.

**Data availability.** All code, raw traces and analysis scripts are released in the paper repository (github.com/3257085208/Paper) under artifacts/: experiment drivers and analysis scripts, raw JSONL and per-request probe files, figure-generation scripts, and REPRODUCTION.md. Production telemetry was collected read-only on infrastructure we operate, anonymized (HMAC'd identifiers), and is released only in aggregate form.

**Code availability.** The same repository holds every experiment driver and analysis script that produced the reported results, including the executable counterexample checks for the formal statements of Appendix A.

**Author contributions.** Single-author work: conceptualization, methodology, software, experiments, analysis, writing – Kaixiang Nie.

**Use of AI-assisted tools.** AI assistants were used for language editing, code review and manuscript organization during preparation. All experiment design and execution, data verification and scientific claims are the author's own; every reported number was checked against the archived raw logs.

# References

1. Jandaghi, S.J., Mahdaviani, K., Mirhosseini, A., Elnikety, S., Amza, C., Schroeder, B.: AUDIBLE: a convolution-based resource allocator for oversubscribing burstable virtual machines. In: Proceedings of the 29th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '24), vol. 3, pp. 119–132. ACM, New York, NY (2024). https://doi.org/10.1145/3620666.3651376

2. Reidys, B., Zardoshti, P., Goiri, Í., Irvene, C., Berger, D.S., Ma, H., Arya, K., Cortez, E., Stark, T., Bak, E., Iyigun, M., Novaković, S., Hsu, L., Trueba, K., Pan, A., Bansal, C., Rajmohan, S., Huang, J., Bianchini, R.: Coach: exploiting temporal patterns for all-resource oversubscription in cloud platforms. In: Proceedings of the 30th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '25), vol. 1, pp. 164–181. ACM, New York, NY (2025). https://doi.org/10.1145/3669940.3707226

3. Wang, B., Zhao, G., Xu, H., Wu, S., Yu, Z., Liu, J., Lu, J., Xu, S., Meng, F.: Rethinking cloud optimization: volatility-driven for better outcomes (the Hestia framework; MCV volatility metric). In: Proceedings of the ACM SIGCOMM 2026 Conference (SIGCOMM '26), pp. 491–504. ACM, New York, NY (2026). https://doi.org/10.1145/3789240.3829141

4. Sajal, S.M., Marshall, L., Li, B., Zhou, S., Pan, A., Mellou, K., Narayanan, D., Zhu, T., Dion, D., Moscibroda, T., Menache, I.: Kerveros: efficient and scalable cloud admission control. In: Proceedings of the USENIX Symposium on Operating Systems Design and Implementation (OSDI '23), pp. 227–245. USENIX Association, Berkeley, CA (2023)

5. Wang, L., Das, M., Yang, F., Sheng, J., Qiao, B., Dong, H., Qin, S., Rühle, V., Bansal, C., Cortez, E., Goiri, Í., Rajmohan, S., Lin, Q., Zhang, D.: ProtoRAIL: a risk-cognizant imitation agent for adaptive vCPU oversubscription in the cloud. In: Proceedings of Machine Learning and Systems, vol. 7. MLSys (2025). Preprint: ProtoHAIL, arXiv:2401.07033. https://proceedings.mlsys.org/paper_files/paper/2025/hash/42e2b24104bc92d724ce45c0c2f91e1d-Abstract-Conference.html

6. Jacquet, P., Ledoux, T., Rouvoy, R.: SCROOGEVM: boosting cloud resource utilization with dynamic oversubscription. IEEE Trans. Sustain. Comput. 9(5), 754–765 (2024)

7. Chen, S., He, S., Sun, E.: Risk-bounded GPU resource oversubscription via conformal demand envelopes in production AI clusters. J. Adv. Comput. Syst. 4(5), 119–134 (2024)

8. Majd, M., Cheng, F., Pahlevan, A.: Right-sizing recommendations (RSR): cloud workload conformal prediction for virtual machines in data center operations. In: Proceedings of the IEEE/WIC/ACM International Conference on Web Intelligence and Intelligent Agent Technology (WI-IAT 2025). IEEE, Piscataway, NJ (2025). arXiv:2607.24773. https://arxiv.org/abs/2607.24773

9. He, S., Liu, T., Lama, P., Lee, J., Kim, I.K., Wang, W.: Performance testing for cloud computing with dependent data bootstrapping (the Metior methodology). In: Proceedings of the IEEE/ACM International Conference on Automated Software Engineering (ASE 2021), pp. 666–678. IEEE, Piscataway, NJ (2021)

10. InditexTech: k8s-overcommit-operator: Kubernetes oversubscription-class operator (Apache-2.0, v1.3.4). GitHub. https://github.com/InditexTech/k8s-overcommit-operator. Accessed 3 December 2026

11. Red Hat: ClusterResourceOverride: OpenShift admission plug-in controlling node density via request/limit ratios. OpenShift Container Platform documentation. https://docs.openshift.com/. Accessed 3 December 2026

12. KubeVirt: Per-VM CPU overcommitment configuration in KubeVirt (issue 15710; opened September 2025, closed February 2026: per-VM oversubscription ratios remain unsupported; global cpuAllocationRatio documentation). GitHub. https://github.com/kubevirt/kubevirt/issues/15710 (2026). Accessed 3 December 2026

13. Jacquet, P., Ledoux, T., Rouvoy, R.: SweetSpotVM: oversubscribing CPU without sacrificing VM performance. In: Proceedings of the IEEE/ACM International Symposium on Cluster, Cloud and Internet Computing (CCGrid 2024), pp. 148–157. IEEE, Piscataway, NJ (2024). Companion paper by the same authors: SlackVM: packing virtual machines in oversubscribed cloud infrastructures, HAL hal-04636648 / IEEE Xplore 10740881. https://hal.science/hal-04636648

14. Calabi: Host resource management / host memory oversubscription: Gold/Silver/Bronze slices, zram/KSM/THP combination, measured CPU oversubscription of 1.72:1. Engineering documentation. https://gprocunier.github.io/calabi/. Accessed 3 December 2026

15. Linux Kernel Documentation: Control group v2. https://docs.kernel.org/admin-guide/cgroup-v2.html. Accessed 3 December 2026

16. Linux Kernel Documentation: Pressure stall information (PSI). https://docs.kernel.org/accounting/psi.html. Accessed 3 December 2026

17. Linux Kernel Documentation: Control group v2: IO controller (io.max, io.weight, io.cost, io.latency; see the IO chapter of reference 15). https://docs.kernel.org/admin-guide/cgroup-v2.html#io. Accessed 3 December 2026

18. KVM Forum and Linux Kernel Mailing List: KVM scheduling under oversubscription: lock-holder preemption and vCPU spinning (KVM Forum 2021); and the kernel patch series "[PATCH v2 0/9] sched/kvm: semantics-aware vCPU scheduling for oversubscribed KVM" (vCPU debooster, IPI-aware directed yield). Linux Kernel Mailing List. https://lore.kernel.org/all/?q=%22Semantics-aware+vCPU+scheduling%22 (2026). Accessed 3 December 2026

19. Proxmox Server Solutions: Proxmox VE documentation: QEMU/KVM configuration and external metric server interface. https://pve.proxmox.com/pve-docs/. Accessed 3 December 2026

20. QEMU Project: Virtio-balloon free page reporting. https://wiki.qemu.org/Features/FreePageReporting. Accessed 3 December 2026

21. Linux Kernel Documentation: Kernel samepage merging (KSM). https://docs.kernel.org/admin-guide/mm/ksm.html; zram: compressed RAM-based block devices. https://docs.kernel.org/admin-guide/blockdev/zram.html. Accessed 3 December 2026

22. Lambert, S., Caron, E., Lefèvre, L., Grivel, R.: Consolidation of virtual machines to reduce energy consumption of data centers by using ballooning, sharing and swapping mechanisms (ORCA). Future Gener. Comput. Syst. 174, 107968 (2026). https://doi.org/10.1016/j.future.2025.107968

