<!-- Journal of Grid Computing — front matter (Springer, hybrid) -->

# Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts

**Kaixiang Nie**

Fujian Chuanzheng Communications College, Fuzhou, Fujian, China

*Corresponding author:* Kaixiang Nie, me@niekaixiang.com

## Abstract

Small providers sell cheap virtual private servers (VPS) by packing many mostly idle tenants onto a few physical cores, so oversubscription is the arithmetic of the business rather than an option. Capacity decisions rest on three numbers: reported usage, average host utilization, and a static oversubscription ratio; each fails here for a structural reason. A binding quota truncates demand, so reported usage is only a lower bound; we characterize when a throttle-corrected estimate recovers demand, and show that no estimator seeing only aggregate usage and throttle counters can be correct for all workloads. Tenant bursts share phase structure, so two fleets with the same average duty differ several-fold in capacity, 28 against 8 seats at 20% duty and a customer bar of P5 at or above 70%, and the same axis is a control knob: with identical tenants and an unchanged pool, splitting a fleet into k anti-phase groups multiplies safe capacity by k, 2x and 4x in a controlled intervention. Sampling resolution then decides whether the bursts are visible at all. We combine the three into a capacity procedure, a corrected demand estimate, a phase-aware admission rule and a sampling requirement, implemented as a controller and evaluated on a nested host, a 96-thread machine carrying a 64-VM fleet, and read-only telemetry from two production hosts. The controller holds the customer bar at 16-20 tenants under randomized phases and stops at 8 under aligned phases, where a utilization-based baseline oversells to 40 and drops customer P5 to 16%.

**Keywords:** Cloud resource management; Oversubscription; Admission control; Phase arrangement; Censored demand; Tail latency

**Mathematics Subject Classification (MSC 2020):** 68M14; 68M20; 90B18; 62G15

---

# 1 Introduction

Cheap virtual private servers are sold on the assumption that most tenants stay idle most of the time. A provider buys a few physical cores and sells a much larger number of small VMs, so oversubscription is not an optimization the provider may adopt but the arithmetic of the business: "1 core, 2 GB" is affordable because the tenant rarely asks for its core. Two hosts we operate show the scale. One carries 64 customer VMs (70 virtual CPUs (vCPUs) configured) on 4 physical cores and 8 logical threads. The other configures 285 VMs, 276 of them running, on 50 cores, an 8.3x vCPU and 2.0x memory oversubscription in steady state.

The provider's question is therefore not whether to oversubscribe but how far, and the answer must come from data the provider actually has. That data is poorer than it looks. Reported usage, average utilization and a static oversubscription ratio are the three numbers such decisions usually rest on, and each of them fails in this operating regime for a different structural reason.

The first failure is censoring. CPU quotas are standard here and they protect the host, but they also destroy the signal the provider needs. Once a tenant reaches its cap, its usage stops tracking its demand: a tenant throttled at 50% while asking for 100% looks, in aggregate counters, like a tenant that wants half a core. Better aggregation does not remove the ambiguity, because two demand processes can produce identical (usage, throttle) observations with different means; what can be certified is narrower, a point estimate of the mean over the running stretch together with a floor $q(1+t)$ that holds under continuous saturation.

The second failure is phase. Capacity is governed by when tenants work, not by how much they work on average. At the same 20% duty, 64 tenants in random phase safely sell 28 seats at the customer bar (P5 $\geq$ 70% of the solo baseline, fine-scanned boundary [28,32)), while the same tenants fully aligned sell 8 (boundary [8,10)). The reverse ordering also appears: a fleet that is 35% busy overall collapses while a fleet that is 98% busy stays healthy. Utilization cannot separate these cases, but one-second per-tenant history can, and the relative phase of incoming tenants can to some extent be arranged at provisioning time.

The third failure is resolution. The sampling rate has to resolve the bursts whose collisions the controller prices. A monitor averaging over a window longer than the burst reports the mean of a signal it never saw, which is why the same policy can look safe in one configuration and oversell in another.

We treat these as one design problem rather than three modelling ones: the host observes less than it needs, so we ask what observation set is necessary and how small it can be while still supporting a safe admission decision. The answer is a controller built from throttle evidence, one-second phase profiles and an explicit statistical protocol, evaluated on a nested host, a 96-thread bare-metal machine carrying a 64-VM fleet, and read-only telemetry from two production hosts. A controlled intervention in which only the phase arrangement changes shows that the phase axis is not merely observable but controllable, and raises safe density 2x to 4x with identical tenants.

The contributions are as follows.

Identification of censoring, validated across batches: the running-stretch-mean estimator and the conditions under which it is exact, a conditional floor, a construction showing aggregate non-identifiability, and validation over 180 cycles and 60 independent rounds in two batches.

A phase-aware admission controller with interventional evidence: the full specification (pseudocode, parameters, calibration protocol), the 14-round comparison against six policies under identical arrival streams, the phase-arrangement intervention that changes capacity 2x to 4x with identical tenants, and fine-scanned boundaries (synchronized [8,10), random [28,32)).

Two supporting results. The safe-capacity approximation and its three prediction artifacts (parametric simulation, empirical forward prediction, online peak envelope) are reported at the quality the measurements support, 4 of 5 cases with zero over-admission, the optimistic synchronized case being vetoed by the online gate; prediction ranks risk here, the gate carries safety. A per-resource efficiency ledger separates gains that tenants cannot see from costs that they can.

Both testbeds, the production telemetry, every script and all raw traces are released.

The capacity law, the censoring estimator and the phase-arrangement lever are each validated at mass-repeat scale, with the numbers reported in Sects. 4, 6 and 7-8; the abstract carries the headline results.

Organization. Sect. 2 reviews related work. Sect. 3 gives the model, the metrics and the observability results. Sect. 4 reports the measurement study, Sect. 5 specifies the controller and the shaping playbook, and Sect. 6 presents the phase-arrangement intervention. Sect. 7 evaluates admission and the protection envelope in operation, Sect. 8 validates the capacity law on the bare-metal host, and Sect. 9 reports the resource-efficiency ledger. Sect. 10 discusses validity and Sect. 11 concludes.

# 2 Related Work

Oversubscription is central to cloud resource efficiency. The AUDIBLE allocator [1] controls server capacity violations with per-tenant empirical distributions combined convolutionally, and substantially improves packing at hyperscale. Coach [2] exploits long-term temporal patterns across all resources, then monitors and mitigates contention. The volatility-driven approach of [3] aggregates workloads by temporal complementarity, using a volatility metric to stabilize oversubscription ratios. All three assume long, rich, correlatable history, and all three target platform-side capacity accounting.

Our setting exposes two blind spots in that line when the provider is small. The first is synchronization. Temporal complementarity works because tenant loads are out of phase; when they synchronize (hourly jobs, batch deployments, attacks), aggregation aligns the spikes, and our one-minute periodic spike timeline is direct evidence. The second is the observability gap. Hyperscalers aggregate over billing windows, whereas small providers protect themselves with hard quotas; once a quota binds, usage becomes a censored observation, and decisions based on it systematically overestimate headroom.

On the admission side, Kerveros [4] reports production capacity bookkeeping and buffering in a large public cloud. ProtoRAIL [5] learns risk-aware adaptive vCPU oversubscription ratios through prototypical imitation learning with a human in the loop. Conformal demand envelopes for GPU clusters [7] turn oversubscription into calibrated risk envelopes. SCROOGEVM [6] adjusts oversubscription ratios from detected host quiescence, and right-sizing recommendations [8] use calibrated interval prediction to size individual VMs. These works are strong on prediction and calibration, but their evaluation targets are platform-side capacity violations or single-VM sizing. None of them asks which control mechanism actually protects business tail latency on a small host. Our controlled comparisons of CPU quotas, CPU weights, core isolation, memory double-gates and IO caps and weights answer that question, and they yield the ordering "isolation first, hard caps second, no soft priorities".

Resource-control primitives and scheduling. Cgroup v2 supplies the entire control surface we use: `cpu.max` and `cpu.weight`, `memory.high` and `memory.max`, `memory.swap.max`, `io.max` and `io.weight` and `io.latency`, and Pressure Stall Information (PSI) [15-17]. The documentation defines each knob but leaves their combined behavior under multi-tenant oversubscription open, and our measurements add facts that matter operationally: block-IO accounting may bind to the whole-disk device rather than the mounted partition; `io.weight` distributes bandwidth only when an IO scheduler such as BFQ honors it, so the default `none` makes it a no-op; CPU quotas protect averages and manufacture pulse trains that hurt tail latency; and even 100x CPU weight does not protect short tails on a saturated host. On the KVM scheduling side, the community has long studied lock-holder preemption and vCPU spinning under oversubscription, and recent semantics-aware scheduling work continues that line with a vCPU debooster and IPI-aware directed yield [18]. These results agree with ours: the reliable way to bring tails under control is to remove the critical workload from the contention set rather than to fine-tune priorities within it.

Industrial practice and tools. The Kubernetes ecosystem expresses differentiated policies as overcommit classes: the k8s-overcommit-operator [10] rewrites resource requests per workload label, and OpenShift's ClusterResourceOverride [11] controls node density through request-to-limit ratios. KubeVirt [12] exposes a global `cpuAllocationRatio`, and its community still requests per-VM overcommit overrides, so per-customer oversubscription tiers remain poorly supported. Research prototypes such as SweetSpotVM [13] demonstrate multi-level oversubscription templates with local schedulers, and the Calabi host configuration [14] stacks Gold/Silver/Bronze slices and uses KSM and zram for memory oversubscription. Our work complements these artifacts with quantitative boundaries: on the memory path, for instance, compression and swap are the failure path our measurements recommend keeping off by default, since uncapped trials OOM-killed two tenants and capped trials drained host swap, while the double gate bounds oversubscription without killing tenants or polluting host swap.

Measurement methodology and positioning. The dependent-data analysis of [9] warns that adjacent time-series samples are not independent, so quantile comparisons must be estimated in time blocks or independent runs; all our controlled comparisons therefore use a fixed SLO, identical arrival sequences and open-loop generators that log planned and actual send times, timeouts and errors, and every key conclusion is replicated. The distinction from temporal-pattern work is mechanistic. Coach [2] and the volatility-driven approach of [3] exploit temporal structure, but their mechanisms presuppose mobility or arrangability: Coach relies on long-term prediction and VM types with guaranteed and oversubscribed partitions, and [3] aggregates complementary workloads into groups and schedules them with a control-plane budget. Our regime, one or few small hosts with no migration freedom, no long history and quota-censored demand, forbids these mechanisms. Phase-profile convolution is therefore a read-only, measurement-driven estimator: a joint block bootstrap over per-tenant one-second phase profiles that convolves the measured joint structure rather than the marginals, paired with a decision rule that combines the identifiability boundary of Sect. 3.2 with "point estimate plus tail bar plus zero over-admission". Prior work schedules workloads to smooth volatility; this paper predicts safe capacity and enforces it online when scheduling is unavailable.



# 3 System Model and Observability

This section formalizes only what the later experiments use, and it separates claims by evidence level: constructions and theorems are proved in Appendix A and re-checked numerically, while statements about the target workload family are empirical and labelled as such.

## 3.1 Platform, workload and quality bars

We consider a single multi-tenant host, the typical small-provider setup, with $C$ logical CPUs, $M$ bytes of physical memory and one shared block device, with throttling and accounting keyed to the whole-disk device. Two classes of workloads run on it. Sensitive services are $s$ lightweight VMs, for example status monitoring, gateway and static serving, whose end-to-end latency must meet a service-level objective (SLO); we instrument one HTTP and one Redis service. Customer VMs (tenants) are $n$ oversubscribed customer machines, typically 1 vCPU and a few GiB of memory, and are the revenue source. A tenant's load is described by a class: duty cycle $\rho$ (fraction of time working), period $P$, phase $\phi$ (aligned or randomized), resident memory and IO intensity. We cover four classes: pegged ($\rho{=}1$), bursty ($\rho{\approx}1/3$), idle ($\rho{\approx}1/10$) and synchronized (aligned phase).

Each tenant VM $i$ can be constrained by a control vector $a_i = (\mathrm{pin}_i, q_i, w_i, g_i, b_i, \mathrm{swapmax}_i)$, all of it through the cgroup v2 interface [15]: core set, CPU quota (`cpu.max`), CPU weight (`cpu.weight`), memory soft limit (`memory.high`), block-IO cap (`io.max`) and per-cgroup swap limit (`memory.swap.max`). Controls never change the sold configuration, so there is no migration and no down-sizing, which matches the operational envelope of small providers.

Service SLO. Within an evaluation window of length $W \in [30,120]$ s, the $P_{99}$ of request completion latency must satisfy $P_{99} \le L$, with $L = 10$ ms. Thresholds are fixed before the runs and never adjusted afterwards; a window that violates is counted as a violation window. Requests are injected at a fixed rate by an open-loop generator that records planned send time, actual send time and completion. Timeouts (>2 s) and errors are counted separately and, where relevant, as violations; they are never excluded to polish the successful-request $P_{99}$.

Customer-side experience. The work rate of a tenant is its measurable busy-loop iteration rate (it/s), compared against the unconstrained full-speed baseline, roughly 55-75 M it/s depending on load shape. A fleet is summarized by the 5th percentile of this ratio across its tenants, written P5. The primary bar is service $P_{99} \le 10$ ms together with customer P5 $\ge$ 70% of the solo baseline; sensitivity bars at P5 $\ge$ 90%, P5 $\ge$ 50% and median P50 $\ge$ 90% are reported alongside. Quantiles are estimated after aggregating per customer and per round, so per-customer-per-time samples are never pooled as iid; round-level ranges are the primary uncertainty statement.

Host-side evidence. We read per-cgroup `cpu.stat` (`usage_usec`, `nr_throttled`, `throttled_usec`), `memory.current`/`memory.events` and `io.stat`, plus host-level `MemAvailable`/swap, the 3-second CPU busy fraction and Pressure Stall Information (PSI) counters [16].



Scope. Tenant load is not adversarial; the "pegged tenant" is legitimate but extreme (mining, compilation), and malicious behavior is out of scope. There is no live migration, no killing of tenants and no re-configuring of already-sold resources. The nested testbed reflects a topology isomorphic to small-provider production but does not substitute for the bare-metal extrapolation of Sect. 8, and the 10 ms SLO is a strict default whose sensitivity is discussed in Sect. 10.

## 3.2 Censoring: what counters can and cannot recover

The true demand $d_i(t)$ of tenant $i$ is the CPU it would consume without quota and without contention truncation. The observable usage satisfies

$$u_i(t) \;\le\; \min\big(d_i(t),\; q_i\big),$$

since usage is truncated either by an explicit quota ($q_i$ binding) or by contention, as all tenants shrink proportionally when the host saturates. Both hide demand from a usage dashboard. We focus on quota censoring and detect it through throttle evidence: a tenant is counted as censored in a window when either `throttled_usec` or `nr_throttled` grew in that window, and the throttle fraction $t_i$ is the throttled time over the window.

Two estimators follow. The naive estimator takes usage as demand, $\hat d_i^{\text{naive}} = u_i$. The censoring-aware estimator uses, when censoring is detected, $\hat d_i = \min(\text{vCPU},\, u_i/(1-t_i))$. The formula assumes that the tenant would keep burning at its unthrottled rate during throttled time; it is near-unbiased for saturated demand, our primary workload family, where the ground-truth error is at most 9% (Sect. 7.2). It over-estimates bursty demand, with a counterexample in the unit tests (true demand 0.3, quota 0.2, estimate 1.0), and may under-estimate intermittent saturation. It is therefore an empirical estimator characterized per workload family, not a distribution-free bound, and "at least its full vCPU" remains the conservative fallback.

Three identities govern what these counters can deliver; formal statements and proofs are in Appendix A. First, when the budget is exhausted the point estimate $\hat d = q/(1-t)$ equals the mean demand over the running stretch, and it is exact if and only if the throttled and running stretch means agree; peaks inside the running stretch followed by decay (the typical burst) over-estimate, demand rising during throttle under-estimates, and the sign is shape-dependent and not identifiable from aggregates. Second, if $d(t) \ge q$ throughout the window then $\bar d \ge q(1+t)$, a conditional floor that holds only for continuously saturated tenants and is therefore used as an empirical conservative backstop rather than a certified bound. Third, there exist two demand processes with identical $(u,t,q)$ but different window means, so no function of the aggregate counters can be correct for all processes; better aggregation cannot remove the ambiguity, and recovering the structure of demand requires time resolution (a per-window $t$ sequence or one-second history), which motivates the phase-profiled aggregation of Sect. 5. Under-estimation, the unsafe direction, needs an explicit backstop: for continuously saturated tenants the design uses $\hat d = \mathrm{vCPU}$.
Empirical characterization. On the saturated family the error is at most 9% across three quota levels. In the 90-cycle batch (450 tenant-windows including 90 offline), throttle detection plus the vCPU backstop gives exactly 1.00; the 360 online windows average $t = 0.470$ and the bare formula gives 0.943, a 5.7% gap that reflects the residual between the bandwidth model and real CFS accounting (period boundaries, throttled-state timing) and that the backstop removes. The bursty family exposes the other side: the backstop reports 1.0 for a true 0.3, conservative by design, and for the intermittent family the no-double-promise and pause monitors cover the under-estimation.

## 3.3 Phase and sampling: capacity is not a function of the marginals

Three constructions show that capacity decisions inherit the observability limits. Appendix A states them formally and checks them numerically; each also has a measured counterpart.

Proposition B1 (capacity is not determined by marginals). Take $N$ tenants each working $w$ seconds per period $P$, with identical per-tenant marginals and $\rho = w/P$. Aligned phases give peak concurrency $N$, so the aligned fleet is safe exactly when $N \le C$; random phases give mean concurrency $\rho N$, so the time-average condition bounds random capacity above by $C/\rho$, a capacity ratio of at most $1/\rho = 5$ at $\rho = 0.2$. This bound assumes zero performance loss, while the operational bar used here permits a 30% degradation, so measured capacities are a different, bar-dependent object that sits inside the zero-loss bound (28 against 8, about 70% of it at the primary bar); the physical realization in Sect. 8.2 reports the unsafe fleet with lower utilization (30.4%) than the safe one (66.4-68.0%).

Proposition B2 (threshold impossibility; theorem, any window length). Let the monitoring window be $L$ seconds. An aligned fleet's windowed delivered utilization is capped at $U(L) = [w\lfloor L/P \rfloor + \min(L \bmod P, w)] / L$, because the total overlap of an $L$-second window with the burst windows is at most that quantity and delivery is at most $C$ times the overlap. For $L \le P$, $U(L) = \min(w,L)/L$, which gives 12/30 = 40% for the 30-second rolling window of the synchronized experiments; for $L$ a multiple of $P$, $U = \rho$; for $L = kP + r$, $U$ can slightly exceed $\rho$. Hence any rule of the form "admit while windowed utilization $< \theta$" with $\theta > U(L)$ admits unbounded $N$ on aligned fleets whose safe capacity is only $C$; util80 ($L{=}30$ s, $\theta{=}80\% > 40\%$) sells to the experiment cap of 40 in the aligned phase while its criterion reads 20-40% (Sect. 7.1).

Proposition C (sampling insufficiency). Let a monitor sample utilization at a fixed interval $\Delta$ with burst width $w < \Delta$. There exist benign and dangerous fleets whose sample sequences are identical, for example all zeros while the safe capacities differ, by placing the bursts between samples. This is a formal construction with indirect measured support: util80's stop alternates 28 versus 40 across identical runs, which is sampling-moment sensitive (Sect. 7.1). The direct experiment, fixed phases with the sampling interval varied, remains future work, so the proposition is cited as a construction with indirect evidence only. Its corollary is the design rule: the sampling rate must resolve the burst shape of interest. Our online history uses one second, and a 12-second aligned burst is one phase-bucket wide.

## 3.4 The observation set

The three constructions above are why capacity decisions in this regime are observation-limited. Table 1 states the observation set this paper implements, the failure axis each capability covers, and the measured consequence when it is missing.

**Table 1** Observation capabilities: the failure axis each covers, the mechanism used, and the measured consequence when missing

| Capability | Failure axis it covers | Mechanism | Measured consequence when missing |
|---|---|---|---|
| (1) Censoring identification: quota plus throttle evidence | hidden demand | point estimate with conservative floor | naive and quantile policies: 90/90 release violations |
| (2) Phase resolution: joint structure from at least one-second history | overlap averaged away | phase profiles and phase-profile convolution | iid and marginal methods: 40 seats in sync, P5 = 16% |
| (3) Time resolution: sampling rate at least the burst width | bursts sampled away | one-second history and aligned sampling | single-point busy: 28/40 stop drift across identical runs |

Evidence levels. A, B1, B2 and C are formal constructions or theorems, B2 being provable, and each has measured counterparts: A at 90/90, B1 and B2 in Sect. 8.2 and the util80 synchronized record, C as a construction plus the util80 drift as indirect evidence. Executable re-checks are in Appendix A (`tools/theory_tests.py`, output archived in `research_data/theory_checks.txt`). "Jointly sufficient" is an empirical statement for our target workload family and quality bars, not a theorem: in the 14 rounds, the policy with all three is the only one with no service-side violation in either phase and random-phase customer compliance. The anti-aliasing direct experiment remains future work.

# 4 Measurement Study

The measurement study motivates the design and is the empirical core of the paper (Figs. 2-5). All numbers come from the archived pilot data plus the mass-repeat campaigns, and each subsection ends with explicit boundaries. Settings are shared: the service SLO is P99 $\le$ 10 ms, probes inject 100 req/s in open loop and log the planned and actual send time and the completion time of every request, host busy fraction comes from 3-second `/proc/stat` windows, and customer rate counts busy-loop iterations per second against a full-speed baseline of about 55-75 M it/s.

## 4.1 The knee: instantaneous overlap, not average utilization

![Fig. 1 Knee curve: service latency versus pegged co-tenants on the nested bed](figures/Fig1.png)

Setup. Two services, one HTTP and one Redis at 1 vCPU each, are held constant while pegged neighbors (1 vCPU busy loops) are added from 0 to 5. Each level is probed for 20 s per service at 100 req/s after a 10 s settle; five rounds run in randomized order. The automated engine then repeated the whole procedure 50 times in two batches: a v2 campaign in which an OOM-killed neighbor forced the runs to be regrouped by neighbors actually running, and a v3 rework in which all five neighbors stayed online throughout.

Results. Cross-round means for the five-round batch are in Table 2 and the shape is in Fig. 1; the 50-round batches reproduce the same ordering. With the fourth pegged neighbor in the first batch, HTTP P50 jumps from 1.9 to 11.0 ms and P99 from 4.9 to 23.8 ms, tightly across five rounds. Grouped by neighbors actually running, the v2 batch gives P99 means of 2.92, 3.42, 4.47, 7.36 and 24.44 ms at 0-4 neighbors, with all 48 four-neighbor rounds at P99 $\ge$ 20.7 ms while 93/98 three-neighbor rounds stay below 12 ms; the two distributions do not overlap. The v3 rework shows L2 clean (all $\le$ 8.0 ms), L3 at 45/50 rounds violating (median 16.0 ms) and L4 at 100% ([93%, 100%] Clopper-Pearson), so the L4 collapse replicates while the risk budget at L3 is batch-sensitive (7% versus 90% violation at the same 87% busy); capacity claims therefore use the $\epsilon{=}0$ bar of two neighbors.

**Table 2** Knee curve: service latency versus number of pegged co-tenants (five rounds, nested bed)

| Neighbors | HTTP P50 | HTTP P99 | HTTP P999 | Redis P99 | Host busy |
|---|---|---|---|---|---|
| 0 | 1.39 | 2.57 | 4.0 | 2.40 | ~3% |
| 1 | 1.44 | 3.00 | 6.3 | 2.68 | ~42% |
| 2 | 1.59 | 3.38 | 13.7 | 3.19 | ~67% |
| 3 | 1.92 | 4.86 | 26.8 | 4.95 | ~86% |
| 4 | 11.0 | 23.8 | 27.4 | 20.8 | 100% |
| 5 | 6.9 | 21.5 | 25.9 | 18.5 | 100% |

Observations. The knee sits stably at 3 to 4 neighbors. The tail warns before the median collapses: P999 already fluctuates at 2-3 neighbors (14-27 ms), one or two levels earlier. The 4-versus-5 comparison is non-monotonic in P50 (11.0 against 6.9 ms), and there were no timeouts anywhere: by error rate or mean the service looks healthy while its tail has more than doubled.

Interpretation. Once the runnable set persistently exceeds the logical core count (here $C=4$: the fourth pegged tenant plus service and probe threads), short requests begin queueing for scheduling shares. Collapse is an event of instantaneous concurrency crossing the capacity line, not of average utilization reaching a threshold; at three neighbors the host is already 86% busy and still healthy, which is why fixed-utilization thresholds fail here and why the design manages instantaneous concurrency.

Boundaries. One host with four logical cores, neighbors continuously pegged (the worst case), no quotas or isolation. Absolute numbers do not extrapolate to other core counts; the mechanism does not depend on the count, and the v2 and v3 baseline drift is recorded rather than smoothed.

## 4.2 Synchronized bursts and phase clustering

Setup. The tenant mix is six synchronized tenants (working during the first six seconds of every wall-clock minute), two bursty and two pegged, with a 120 s probe recording per-second latency. Two phase controls follow: ten idle-class customers with clustered phases (near-simultaneous starts) against fully randomized phases, and randomized phases plus a single pegged tenant.

Results. The synchronized scenario has a strict periodic timeline: quiet stretches at P99 of 2-3 ms, bursts where P50 rises to 4-8 ms and P99 to 14-22 ms (max 33 ms), then recovery, repeating every 60 s. Four replicates give aggregate P99 13.1-22.6 ms, all violating. Ten idle tenants with clustered phases give P99 10.2-17.3 ms, violating, while fully randomized phases give 2.7-3.8 ms in two clean rounds; randomized phases plus one pegged tenant give P99 14.0-20.8 ms over four rounds, all violating.

Interpretation. "Mostly idle" and "clean tail" are different properties. An idle population still has a nonzero probability of several members being awake at the same moment, and synchronization, whether intentional or an incidental co-start, turns that probability into a regular event. The realistic production mix is closer to randomized phases plus a few persistent heavy tenants; combined with Sect. 4.1, one persistently pegged tenant plus random overlaps already breaks a strict SLO, which is the cold-start problem: at arrival time we cannot know whether a newcomer is idle or is that pegged tenant.

Boundaries. Aligned bursts are synthetic, and clustered phases arise from a simultaneous first boot; production tenants boot at dispersed times, so the fully randomized case is the optimistic and realistic one, and loads are synthetic duty-cycle loops rather than real applications.

## 4.3 Censoring under CPU quotas

![Fig. 2 Censoring: usage panel versus true demand, quota phase and released phase](figures/Fig2.png)

Setup. Five tenants are pegged, each with a true demand of 1.0 core, and capped at `cpu.max = 30000/100000`, which is 30% on average. Two phases are measured: quota, with the caps in effect, and released, with the caps lifted to simulate an operator who trusts the usage dashboard. Seven cycles run in the pilot; the mass-repeat campaign reran the procedure as 30 rounds of three cycles at a 50% quota with four tenants actually running.

Results. In the pilot, observed combined usage under quota is 1.50 cores (0.30 each). Throttle evidence (`nr_throttled` growing by about 440-450 per 63 s window; throttled fraction 0.3-0.7) reveals a true demand of 5.00 cores, a 3.3x underestimate identical in 7 of 7 runs. Service P99 is 9.2-14.0 ms (HTTP) and 8.8-13.8 ms (Redis) in the quota phase at about 57% host busy, and 16.7-25.0 ms and 15.0-20.9 ms in the released phase at 100% busy; customer rates after release fall to 27-32 M it/s, about half of full speed, and service P99 violates in 7 of 7 runs. In the 90-cycle repeat the usage panel reports 2.00 cores in 90/90 cycles while throttle evidence recovers exactly 4.00 cores, the truth; the quota phase already averages 11.4 ms HTTP P99 (98% of cycles across the 10 ms line) and the released phase averages 24.7 ms with 90/90 violations, the lowest released cycle still above the quota phase's 95th percentile.

Interpretation. Censoring has two stacked consequences: estimation bias, where the dashboard shows "2.5 cores of headroom" while the host is already 25% over capacity, and a pulse tax, where quotas protect averages while manufacturing periodic bursts that hurt tails by themselves. The censoring-aware estimate turns throttle evidence plus the throttle fraction into $u/(1-t)$, near-exact for saturated demand and known-biased for bursty patterns; here it yields 5.00 cores and correctly reports "no headroom, capacity action required", avoiding the self-inflicted release. A causal clarification matters: the quota-kept phase already fluctuates around the SLO line, so a release decision worsens an existing overload rather than moving a compliant host to its first violation.

Boundaries. One quota level (30%) and synthetic pegged tenants in the pilot, with the 50% repeat running four tenants, one offline. The quota-phase SLO outcome fluctuates around the line and should be read as "this host already sits at the overload boundary"; the correct next action is beyond online decision-making here.

## 4.4 Which control primitive protects the tail

We test five candidate levers against the service tail: CPU quotas, CPU weights, core isolation, memory double-gates and IO caps, with an IO-weight counterexample. Table 3 summarizes the outcome.

**Table 3** Shaping comparison: measured safe limit and customer cost per configuration

| Shaping | Safe limit (measured) | Fourth tenant violates? | Customer rate (of full speed) |
|---|---|---|---|
| No controls | 3 | yes (22.7/20.7 ms) | 100% |
| Quota 0.75 core | 3 | yes (14.0/11.2 ms) | ~72-78% |
| Quota 0.50 core | 3 | yes (15.2/11.3 ms) | ~48-53% |
| Core isolation | at least 5 (tested to 5) | no violations at 1-5 (P99 2.9-3.2 ms) | shares remaining cores (~44% at five) |

CPU quotas. Re-running the neighbor sweep with newcomers capped at 0.75 and 0.50 cores improves nothing: the fourth tenant violates regardless (P99 14.0/11.2 and 15.2/11.3 ms), while customers slow to about 72-78% and 48-53% of full speed. Quotas buy no additional safe seats; they only slow customers and sharpen peaks.

CPU weights. Raising the service VMs' `cpu.weight` to 1000 (10x) and to 10000 (100x) against default-100 tenants under five pegged tenants gives service P99 of 25.4/22.8 and 24.0/22.7 ms, worse than no weights at all (21.6/19.5 ms historic) and opposite to the intuition that weights favor the service; IO weights (50 against 500) are equally inert. Soft priorities are not tail-latency protections.

Core isolation. Pinning services and probe to cores 0-1 and tenants to cores 2-3 yields zero violations at 1-5 pegged neighbors (P99 2.9-3.2 ms), with tenants sharing the remaining two cores (about 44% of full speed each at five tenants). The cost is explicitly relocated to the economy tier: protected services no longer compete.

Memory. With unbounded growth (10 tenants, progressive ballast) the host's 1 GB swap is exhausted at about 13.8 GB of combined tenant residency: two customer VMs are killed by the out-of-memory (OOM) killer and several tenants' SSH goes unresponsive, while the small services survive. Adding `memory.high` (1000/800 MB) eliminates the deaths but the reclaim lands almost entirely on anonymous-page swap-out, and the small swap drains within seconds and becomes a global bottleneck. Adding `memory.swap.max = 0` forms the double gate and stops swap pollution, so oversubscription is throttled in place; with ballooning disabled, touched tenant memory returns to the host only on VM restart.

Block IO. Ten tenants running 4K 70/30 random read/write with O_DIRECT push the host to about 16.5k IO operations per second (IOPS) and drag service P99 to 12.1 ms, a violation although services perform almost no disk IO. Applying `io.max = 300 riops / 150 wiops` per tenant caps exactly as configured, drops the host to 2.6k IOPS and returns service P99 to 2.7 ms, with the capped tenants' read completion P99 rising to about 96 ms from queueing at the throttle. IO accounting in cgroups keys to the whole-disk device (8:0) rather than the partition, and `io.weight` is a no-op because the host's IO scheduler is `none`.

Section boundaries. Service VMs being lightweight is a precondition of the isolation result. The mechanism behind the weight failure, whether a host-side packet path or scheduling-credit dynamics, is left as an open question. The memory numbers are tied to the 1 GB swap environment.

# 5 Design: Risk-Calibrated Admission and a Shaping Playbook

This section turns the measurement findings into a decision framework a small provider can execute. Two principles guide it. First, we do not rely on mechanisms our own measurements falsified: soft priorities, average utilization, uncorrected usage. Second, protection and business stay separate: isolation guards the service SLO, and density is bought with evidence. The framework has two layers, one for each operational action. Shaping decides the competitive form of each admitted tenant and thereby defines the host's protection envelope: which resources are held, under what conditions, and to what degree. Sect. 4 condenses to one sentence: isolation first, hard caps second, soft priorities never. Admission decides whether an arriving tenant may enter, estimating the headroom left inside the protection envelope from censoring-corrected demand evidence and returning allow or defer with reasons. Both layers share one set of monitors: service tail latency, host pressure, per-VM throttle and censoring evidence, and data quality; the same monitors act as the pause trigger for admission.

## 5.1 The shaping playbook

CPU. The only step validated under every storm on this testbed is to carve out dedicated cores for sensitive services: pin service and probe threads to $c_{\text{svc}}$ logical cores (two on our testbed) and give the rest to tenants using `taskset` or cpuset. An optional second step is per-tenant `cpu.max` quotas, understood as business tiering and cost control: quotas do not move the safe knee (Sect. 4.4), only the tenant's own speed. Do not use `cpu.weight` as a protection mechanism; 100x weight still fails.

Memory. Double gate plus reserve. For each tenant set `memory.high`, a hot-memory budget with $\sum \text{high} \le M_{\text{hot}}$, leaving room for host and service reserves, and set `memory.swap.max = 0` so over-users cannot consume host swap. Sect. 4.4 shows that swap amplifies the reclaim tax, while the double gate converts overuse into in-place throttling. If the product promises "no compression", the sales language must state the rest as well: with ballooning off, touched tenant memory is not returned until the VM restarts, so the hot-memory budget is the memory a provider can actually deliver.

Block IO. Per-tenant `io.max` (riops, wiops or bandwidth per sold tier) [17] is the only remedy we measured against an IO explosion: host IOPS and business latency snap back immediately, and the cost lands on the throttled tenant's own queueing delay (Sect. 4.4). Cgroup accounting keys to the whole-disk device, so partition numbers may be inert, and `io.weight` and `io.latency` depend on an IO scheduler honoring them, with the default `none` making weights no-ops; `io.cost` offers a scheduler-independent cost model, but we did not evaluate it here.

Envelope language. "Selling 16 vCPU / 48 GiB / 400 GiB" is the nominal sales envelope; the protection envelope is the SLO commitment on dedicated cores plus each tenant's hot-memory budget and IO cap, and the difference between the two is the economy-tier product space and the basis for tiered pricing.

## 5.2 Risk-calibrated admission

Inputs visible at decision time are per-VM history (usage series), censoring evidence (`nr_throttled`/`throttled_usec` deltas), cohort priors from same-configuration tenants and the arrival batch size, together with host state: busy fraction, pressure signals and the latest full service-tail window.

Demand estimation. For each admitted tenant we first check for censoring evidence and, where present, compute $\hat d_i = \min(\text{vCPU},\, u_i/(1-t_i))$ from the observable throttle fraction. The estimator is empirical: near-unbiased for saturated demand (at most 9% on the three cells of Sect. 7.2), over-estimating bursty demand and possibly under-estimating intermittent saturation, with "at least full vCPU" as the fallback. Without censoring evidence we take a windowed history quantile, P95 over per-window $u/(1-t)$, and an optional staggered relaxation probe releases one tenant at a time for a bounded 2 s to supply direct samples. For an arriving tenant with no history the prior is the censoring-corrected estimate of same-configuration tenants; when the cohort is too small, degrade to "full vCPU", so cold-start risk is priced at worst case first and relaxed after an observation window.

Decision rule and time-aligned aggregation. Maintain one-second per-VM history. For the admitted set we predict aggregate demand over the decision horizon from wall-clock phase profiles, with per-second demand envelopes that preserve synchronization, and reserve capacity at a quantile of the measured aggregate demand. Each new candidate is charged the class prior: the median of the admitted tenants' mean rates, or 0.2 when there is no history. The quota is only a period-average bound: `cpu.max` limits the CPU-time budget per quota period, not the instantaneous rate, so a throttled tenant can still reach a full vCPU until its period budget runs out. The per-second envelopes are therefore built from measured usage and capped at one full vCPU, $\min(\text{vCPU}, u f)$, which doubles as the full-vCPU fallback for continuously saturated tenants (Sect. 3.2). Admit only if reserve plus candidate caps stay within the effective tenant-core capacity times the utilization budget. Batch arrivals reserve capacity first, and the same spare must not be promised twice.

```
Algorithm A (risk-calibrated admission; runs on arrival or every Delta minutes)
Input: admitted set S with 1-s usage history u_s(t) (last 120 s), throttle evidence t_s,
       host busy counters, capacity C (tenant cores), utilization budget 0.9
1  for each s in S:
     f_s <- min(2.5, 1/(1 - t_s)) if t_s > 0.02 else 1.0   # censoring correction
     p_s[b] <- max over the last 120 s of min(vCPU_s, u_s(t) * f_s), bucket b = t mod 60
2  peak <- max_b sum_{s in S} p_s[b]                       # phase-profile aggregate peak
   residual <- host-busy cores (independent counter) - sum_s mean30(u_s)
   bg <- max(0, Q95(last 20 residuals) - 0.2)              # measured background reserve
3  pi <- median of admitted tenants' mean rates (0.2 if no history)
   low-history guard: if more than a third of the admitted tenants (minimum 2)
     have < 30 samples: defer
4  if peak + |B| * pi + bg <= 0.9 * C: allow; else defer (log which term binds)
Guardrail (parallel): service P99 window violation OR canary wakeup stall > 250 ms
   OR customer P5 < 70% => pause admission; hysteretic recovery after 3 stable windows
Calibration: 0.9 and the hysteresis are fixed on a validation split; report one-sided
   Clopper-Pearson bounds and the trials required for a target bound.
```


Calibration and pausing. The safety margin is calibrated on independent validation windows against a measured violation budget, and we report measured coverage rather than distribution-free guarantees. New admission pauses and resumes with hysteresis after consecutive stable windows on any of: a breach of the service-tail monitor; a customer-side canary breach; estimation uncertainty that is too large; a data-quality event such as missing data or counter resets; drift or new configuration classes; sustained host pressure. Thresholds are fixed on training and validation sets only, and the decision horizon defaults to five minutes with sensitivity runs at one and fifteen minutes.

## 5.3 A certification protocol for safety statements

For any configuration and workload family we report a one-sided 95% Clopper-Pearson upper bound on the round-level violation rate, and the minimum number of independent rounds the claimed bound requires (Table 4). Rounds share host state, so independence is an optimistic assumption: the protocol asks for the effective sample size computed by time-block or round clustering and reported as effective rounds below nominal, block-level worst-window sensitivity, and the round count with every zero-violation statement.

**Table 4** Zero-failure budget: Clopper-Pearson upper bound versus the number of independent rounds

| Independent rounds n | Violation-rate upper bound |
|---|---|
| 10 | 25.9% |
| 30 | 9.5% |
| 50 | 5.8% |
| 90 | 3.3% |
| 299 | 1.0% |

The protocol defines how safety statements are phrased; for example, 29 of 30 envelope passes carry an optimistic one-sided bound of about 14.9%, which does not constitute a 1% risk certificate. Every capacity statement in this paper therefore names its round count and its measured bound.

Table 5 contrasts the naive alternatives with the design at the level of what each can see.

**Table 5** Naive capacity policies: what each cannot see and the measured consequence

| Policy | What it cannot see | Consequence (measured) |
|---|---|---|
| Fixed oversubscription ratio | any host or tenant state | admits 5/5, four violation windows (Sect. 7) |
| Average-utilization threshold | instantaneous overlap; censoring | signs off under phase-clustered or synchronized load (Sects. 4.1-4.2) |
| Uncorrected historical quantile | censoring; synchronization | throttled tenants read as idle (Sect. 4.3) |
| This design | manages both explicitly and pauses on uncertainty | phase-aware stops at the verified brackets (Sect. 7) |

# 6 Phase Arrangement as a Control Knob

The phase-concentration parameter $\varphi$ has so far been a measured property of a tenant mix. This section tests whether it is also a control knob, using a controlled intervention in which only the relative timing of identical tenants changes. The answer is affirmative, and it is the cheapest capacity lever we measured: no additional cores, no quotas, no isolation hardware, only the timing of bursts.

![Fig. 3 Phase arrangement as a capacity knob: customer work rate and delivered capacity versus number of anti-phase groups](figures/Fig3.png)

Setup. Five configurations share one bare-metal host, an 8-core tenant pool, identical 1-vCPU burners and an HTTP probe. All tenants keep the same duty cycle, 20% of a 60 s period (a 12 s window), and aligned start; only the number of anti-phase groups and their offsets change. Two controlled pairs hold the tenant set fixed: 16 identical tenants in one group versus two groups of 8 offset by 30 s, and 32 identical tenants in two groups of 16 versus four groups of 8 offset by 15 s. Two controls double the fleet at fixed grouping (32 in two groups, 64 in four). Each run samples 25 timestamped rate points per tenant, the pool-busy series and HTTP P99, with rates normalized by the solo baseline (25.9 M it/s).

Results. Fig. 3 reports the two panels; the numbers are as follows. The same-phase anchor sits at P5 = 50.3% (P50 51.9%): 16 vCPUs share 8 cores inside one window, every tenant runs at half rate, and the delivered capacity, $N \times \text{P5}/100$, is 8.05 full-rate tenant-equivalents, exactly the eight cores. Splitting the identical 16 tenants into two groups 30 s apart restores P5 = 101.5% and capacity 16.24, a factor of 2.02. Four groups of 8 at 0/15/30/45 s give 32 tenants P5 = 100.9% and capacity 32.28, a factor of 4.01 over the anchor. The fleet-size controls stay at P5 = 49.8% (32 tenants, two groups of 16) and 50.0% (64 tenants, four groups of 16), with capacities 15.94 and 32.00, within 2% of their group-count values. Mean pool busy rises 17.2, 43.4, 41.6, 83.3 and 83.8%, close to the $k \times 20\%$ signature of disjoint windows, and HTTP P99 stays at 0.738-0.752 ms throughout. Window membership is verified per tenant: all 160 per-VM series keep every active sample inside their group's nominal 12 s window, group centres match the configured centres within one 3.6 s sampling step (maximum 2.39 s), and inter-group separations are 30.5-31.0 s (target 30) and 13.7-16.6 s (target 15).

Mechanism. Capacity follows windows, not tenants. Only one group is active in each window, so its $g$ tenants share $C = 8$ cores: if $g \le C$ each runs at solo rate; if $g > C$ each sees about $C/g$, which is 50% at $g = 16$. With $k$ disjoint windows the pool delivers $k$ full cohorts per period, that is $N^* = kC$. Two boundaries saturate the effect. Windows must tile the period, $k \cdot w \le P$, so $k \le 1/\rho = 5$ at 20% duty and the pool caps at $C/\rho = 40$ full-rate equivalents. Per-tenant quality needs $g \le C$ for full rate and $g \le C/0.7 \approx 11$ for the 70% bar, which is consistent with the measured full rate at $g = 8$ and half rate at $g = 16$. In the density law, $\varphi$ is thus promoted from observation to actuation: each group keeps its own alignment, but the fleet's peak-time share is $1/k$, and because the other groups are idle rather than randomized, the residual term drops and $N^* = kC$ remains.

Implication. Staggering boot storms, cron and backup windows across $k$ cohorts turns one synchronized fleet into $k$ full-rate ones, and a phase-aware controller can sell $kC$ seats at the bar instead of $C$. On the same 8-core pool, this yields 8 seats when synchronized, 28 at the random end (Sect. 8.2), and 32 as four staggered cohorts, moving most of the way to the $C/\rho$ ceiling without new hardware; the lever is available to any provider that controls when customer VMs start and when periodic jobs fire.

Boundaries. One testbed, one 8-core pool, one round per configuration, 20% duty on a 60 s period, group sizes of 8 and 16, and $k \in \{1,2,4\}$; $k = 5$ is the arithmetic ceiling, not a measurement. Tenants are synthetic aligned burners with controllable windows, whereas production bursts drift and some are externally triggered, so the result is an upper bound for cooperating structural phases, not an average-case claim. Differences of 1-2% between configurations are sampling and calibration noise, not precision in the lever. Larger pools, other duty cycles, more groups and hierarchical phase structures remain untested: the intervention shows that $\varphi$ is controllable, not that capacity is unbounded.

# 7 Evaluation

The evaluation runs in four groups: the online admission comparison, the censoring-corrected decision and estimator validation, the protection envelope under combined stress, and the production workload portrait. The common SLO is service P99 $\le$ 10 ms. Admission comparisons run a closed loop: candidate tenants arrive one at a time, a policy decides allow or defer from evidence visible at that moment, and allowed candidates are actually started and measured. Shaping comparisons use the neighbor sweep plus the combined stress. Every key conclusion replicates at least twice: the knee over five rounds and two 50-round batches, censoring over seven cycles and 90 cycles, synthesis over four and 26 passes.

## 7.1 Online admission comparison

![Fig. 4 Online admission comparison: policy stops versus measured capacity brackets over 14 rounds](figures/Fig4.png)

Protocol. Fig. 4 plots the outcome. Seven policies run on the 8-core tenant pool: `worstcase` quota-conservative, `fixed` 2x, `util80` busy-80%, `quantile` history-quantile, `audible`-style Monte-Carlo convolution, `ours` phase-profile, and `ours_p` phase-profile plus pause guardrail. Each runs in two phases (random and aligned) on an identical arrival stream (two tenants per step, 25 s settle, 15 s dual-service probes), with identical available evidence and a tenant duty of 20% over a 60 s period. The quality bar is service P99 $\le$ 10 ms together with customer P5 $\ge$ 70%. The capacity oracle is the measured bar-qualified capacity (random 28, aligned 8; fine-scan brackets [28,32) and [8,10)). The comparison covers 14 rounds, one per policy and phase.

Results. Table 6 gives the stops and the violation evidence per policy and phase.

**Table 6** Online admission comparison: stops per policy and phase, with violation evidence (14 rounds)

| Policy | Random stop | Aligned stop | Aligned violation evidence |
|---|---|---|---|
| worstcase | 8 OK | 8 OK (service and customer P5 about 99% at N=8) | none (vCPU-ceiling only) |
| quantile | 8 OK | 8 OK (both bars, as above) | none |
| fixed 2x | 16 OK | 16 VIOL (service OK; customer P5 = 48.6%) | beyond fine-scan bracket [8,10); 4-round ladder P5 = 48.6% at N=16 |
| audible-style | 16 OK | 40 (cap) VIOL | independence erases phase; P5 = 16% from n = 18; rerun 8/8 active customers below 70% at 40 |
| ours (phase profile) | 16 OK | 8 OK (customer P5 about 99%) | stops inside the fine-scan bracket [8,10) |
| ours_p (plus pause) | 20 OK | 8 OK (both bars, as above) | same |
| util80 | 28 OK (P5 = 78%) | 40 (cap) VIOL | P5 = 16% from n = 18; rerun 8/8 active customers below 70% at 40 |

Three conclusions follow. First, the phase-aware controller is the only policy that combines the aligned-phase 8-seat bracket with competitive random-phase capacity of 16-20; worstcase and quantile stop at 8 in both phases and fixed stops at 16 in both, so the conservative policies waste 2-3x capacity under random phases. The fine scan pins the aligned boundary at [8,10): 10 seats give customer P5 = 62.2%, the first failure. Second, utilization-based criteria are phase-dependent: util80 sells 28 safely under random phases and 40 under aligned phases, where customer P5 collapses to 16%, and the audible-style convolution collapses likewise because its independence assumption erases phase correlation. Third, the observation-axis attribution is exact: naive and quota-scaling policies fail the censoring axis, audible-style the phase axis, and util80 the time axis, and only the policy with all three axes is safe on both bars.

Implementation scope and repeats. The `ours` arm implements the phase-resolution gate of Algorithm A (one-second history, 60 phase buckets, peak counting, a 10% margin) plus the `ours_p` customer-P5 pause; the full chain, `ours_full`, adds censoring-aware demand correction, the background-residual Q95 reserve and dual pause guards and stops at 8 aligned and 16 random with customer P5 = 100.2% at the stop, so the corrections preserve the operating point. A second arrival order reproduces the aligned column exactly, and two further orders keep the aligned stops of worstcase, ours and ours_p at 8 in every order while random-phase stops vary within about 25%. Component ablations confirm that the phase gate is the aligned-phase safety-critical component: removing it reproduces the 32-seat failure, and two 80%-cap arms differ by four random-phase seats from run-to-run phase placement. A probation variant that observes candidates at 5% quota for 40 s raises the random stop to 24 with no aligned violation, but with the background reserve charged the integrated controller stops at random 12-16 and aligned 6, so the unified operating point remains random 16 and aligned 8.

## 7.2 Censoring-corrected decisions and the estimator's empirical validation

The censoring scenario of Sect. 4.3 becomes a decision comparison over seven cycles: the same state (five tenants capped at 30%, true demand 5.0 cores) goes to two estimators. The naive decision trusts usage (1.50 cores used, "2.5 cores spare") and releases the caps, which brings P99 to 16.7-25.0 ms with 7/7 violations. The censoring-aware decision reads throttle evidence as a demand of at least 5.00 cores, refuses the release, reports "no headroom, capacity action required", and introduces no new load; the quota state holds near the SLO line (P99 9-14 ms). Both decisions consume the same data and differ only in estimation: the naive one hallucinates half the host as empty, and the aware one pins the demand lower bound above the quota from throttle evidence.

For the estimator itself, five pegged tenants are measured at quotas of 20, 40 and 60%. The estimate $\hat d = \min(1, u/(1-t))$ uses only observable counters, the quota and the throttled time fraction; ground truth is measured by lifting one tenant's quota at a time and leaving the rest capped, so five-way contention cannot pollute the reference. Errors are +0.9%, -3.3% and -8.6% at quotas of 0.20, 0.40 and 0.60 with mean $t$ of 0.80, 0.58 and 0.32 (Fig. 6). This validates the estimator on the saturated-demand family within 9%, and it is not a general guarantee: the same counters over-estimate bursty demand, with the unit-test counterexample of true 0.3 and quota 0.2 giving 1.0, and may under-estimate intermittent saturation, so the method is positioned as an empirical estimator with a cross-pattern characterization left as future work.



## 7.3 The protection envelope under combined stress

We run a CPU storm, a memory ballast and 4K random-write fio simultaneously against the full protection envelope: services and probe pinned to cores 0-1, 16 tenants to 2-3, per tenant `memory.high = 800 MiB`, `memory.swap.max = 0` and `io.max = 200/100` IOPS, with service probes at 100 req/s for 60 s each. Table 7 gives the four pilot passes.

**Table 7** Triple-storm synthesis: service percentiles, errors and host state per pass

| Pass | HTTP P50/P99/P999 (ms) | Redis P50/P99/P999 (ms) | Timeouts/errors | Host state |
|---|---|---|---|---|
| syn1 | 1.38 / 2.54 / 4.90 | 1.09 / 2.07 / 3.92 | 0 / 0 | available at least 3.0 GB, swap stable |
| syn2 | 1.51 / 2.82 / 5.37 | 1.21 / 7.55 / 27.45 | 0 / 0 | same (pegged tenants survive the whole run) |
| syn3 | - / 3.01 / - | - / 2.70 / - | 0 / 0 | completed cleanly (customer-side 13/16 collected) |
| syn4 | - / 3.46 / - | - / 3.35 / - | 0 / 0 | same (pegged tenants alive throughout) |

All four pilot passes hold service P99 at or below 10 ms, with an HTTP margin of about 3-4x; Redis in syn2 shows a heavier tail (P999 27.5 ms, max 74 ms at single-response level, no timeouts), reported as measured. The suite defuses all three storms at once, against the unprotected cases of Sect. 4: a CPU storm at 21-23 ms, a disk storm at 12 ms, and a memory storm that killed two customer VMs. The customer-side cost matches design expectations: memory and IO caps throttle over-users first, so some tenants are briefly unresponsive over SSH, which is the normal operating state of the economy tier; customer-side detail under hard throttling collects incompletely (13/16 in syn3), so service-side metrics carry the protection conclusion.

A rework repeat ran the same storm end to end with 20 s probes and fresh state per round: 25 of 26 rounds pass. HTTP P99 has mean 4.82 ms (median 4.02, range 2.95-25.26), Redis mean 3.34 ms (2.53-4.13, always compliant). One round violates at 25.3 ms, in a degraded state where eight tenants returned no rate samples. The envelope has held across 29 of 30 passes, and the optimistic independent-binomial one-sided bound for 29/30 is about 14.9%; since rounds share host state and are time-correlated, the bound is indicative and "near-zero violations" is not a long-term guarantee.

A joint admission-and-shaping run exercises both layers inside the same envelope, with four background tenants (three idle, one bursty) and six candidates capped at 50% on admission. Pinning and caps keep the service safe under both policies with zero violations, so in joint operation the admission policy decides how many seats are committed, not service safety. Two measured facts bound the economy tier. The dominant customer-side pain comes from the tight memory gate: a canary's multi-second stalls are nearly identical at one and three seats, so `memory.high = 800 MB` is too tight for a 3 GB guest and the experience ceiling is a product parameter rather than a policy defect. Throttle-corrected estimation also carries a phase bias: with a bursty background, instant sampling underestimates demand (0.01-1.90 cores), making the aware policy over-conservative at one seat against the naive policy's three; the time-aligned aggregation of Sect. 5 is the fix, measured in Sect. 7.1.

## 7.4 Production telemetry: workload portrait

Both production hosts are infrastructure we operate ourselves and offer as free VPS to external users; telemetry runs on our own facility, read-only, with anonymized user VMs (no names, no IPs, no business content). The portrait comes from one of them: Xeon Gold 6248 (50 cores, no SMT, single NUMA), 251.7 GiB RAM plus 64 GiB swap, one 1.1 TB SSD (393 GB used), PVE 9.2.21. A one-shot read-only inventory gives 285 VMs configured and 276 running, sum vCPU 417 (8.3x), sum RAM 500 GB (2.0x), and sum disk 5.38 TB thin-allocated on a 1.1 TB volume (4.9x, 36% actually used); the 60 s telemetry window saw 210 running VMs (sum vCPU 288, 5.8x), and running counts fluctuate between 210 and 276 over the lifecycle. The classes are idle (below 5%) at 71.9%, light (5-30%) at 27.1% and heavy (above 30%) at 1.0%, which matches the "mostly idle, a few heavy" modeling premise; oversubscription anchors are 5.76x for vCPU, 1.12x for the memory limit, and about 95 GiB of actual memory in use. Burst structure: 4268 active runs of at least 5% consecutive load, median length one minute and 3550 single-minute, so short bursts dominate, value-level autocorrelation is about zero across 1-30 min while the state layer persists (Markov self-transitions 0.85/0.37/0.26), and saturated instances (at least 95% vCPU) occupy 0.046% of VM-samples.

The classes are idle (below 5%) at 71.9%, light (5-30%) at 27.1% and heavy (above 30%) at 1.0%, which matches the "mostly idle, a few heavy" modeling premise. The oversubscription anchors are 5.76x for vCPU, 1.12x for the memory limit, and about 95 GiB of actual memory in use, so the testbed's 5x scale comes from real practice rather than inflation. Burst structure: 4268 active runs of at least 5% consecutive load, median length one minute and 3550 of them single-minute, so short bursts dominate. Value-level autocorrelation is about zero across 1-30 min, so there is no minute-scale persistence and no clock period, while the state layer persists (Markov self-transitions 0.85/0.37/0.26): real bursts are runs of varying length with drifting phase, neither i.i.d. nor clocked. Saturated instances (at least 95% vCPU) occupy 0.046% of VM-samples, so genuinely heavy tenants are rare but present. Four implications follow. A 1% heavy class plus instantaneous overlap is the entire risk source, echoing the single-pegged-neighbor collapse of Sect. 4.1. Real bursts drift rather than tick, so the synthetic strict 60 s alignment is a worst-case upper bound and the mixed-phase concentration $\varphi$ should be read low on production hosts, with safe capacity near the random end, consistent with 5.76x oversubscription running in the field. The read-only interface lacks throttle counters, so the censoring share is proxied by the saturated-instance fraction as a lower bound. Inter-tenant correlation at minute granularity over 204 active VMs and 20706 pairs is weakly positive rather than independent (mean Pearson r = 0.12, median 0.07, P95 0.45, 15.7% of pairs above 0.3), so phase structure is not an artifact of synthetic loads, while the random-end assumption of the capacity model is only an approximation and sub-minute synchrony stays invisible at this granularity.

A second, independent production host reproduces the structure at similar density: a six-hour dense window (60 s samples, 344 points) on a Xeon E5-1630 v4 (4 cores, 8 threads, 62.7 GiB RAM) with 66 running guests and sum vCPU 73 (9.1x) shows host busy mean 30.9% (peak 44.6%), CPU PSI (some) avg300 mean 7.2, PSI (full) 0.0 throughout, guest CPU consumption 1.84 of 8 threads (23%) and a heavy share of 2.2%. The dense window is a night-time quiet segment, while the light stream on the first host covers 42 hours of day and night (host busy mean 37.3%, P95 55.3%, peak 66.1%, guests consuming 14.8% of host CPU, memory available never below 63.7 GB, no reboot), so the two-state anchor brackets the real load range while one-minute granularity cannot resolve sub-minute synchrony.

# 8 Physical-Host Validation and the Density Law

The concern behind this section is external validity: one nested testbed is too small to generalize, so we repeat the core conclusions on a bare-metal host (2x Xeon Platinum 8259CL, 48 physical cores and 96 threads, 991 GiB memory in Intel Optane DC persistent memory (DCPMM) Memory Mode, PVE 9.2.20 [19], no nesting) with a fleet of 64 customer VMs: one HTTP service, one Redis service, one probe (open loop, 100 req/s) and 64 customer VMs (1 vCPU, 1 GiB, Debian 12). Tenant load comes from the same duty-cycle burner, and per-tenant rate logs give the per-customer metrics. Services and probe are core-isolated on cores 2/3/4 and the tenant pool is pinned to 2-32 configurable cores; the isolation claim is topology-verified, since the simultaneous-multithreading (SMT) siblings of the service cores (50/52/54) do not intersect the sibling set of the tenant pool 8-23 (56-71) and both sets sit on non-uniform-memory-access (NUMA) node 0, which is physical-core isolation rather than disjoint logical numbering.

## 8.1 Testbed and replication

![Fig. 5 Physical host multi-scale knee: isolation versus shared pool across five pool sizes](figures/Fig5.png)

We repeat the knee experiment (Fig. 5) at five pool sizes (2, 4, 8, 16 and 32 physical cores), once with services isolated and once shared inside the pool. Isolated, service P99 stays at 0.68-0.78 ms across all five scales and ratios from 0 to 2.5x, including 48 pegged neighbors on a 32-core pool, so the isolation claim survives the jump to a 96-thread host. Shared, every scale cliffs exactly at saturation: a 2-core pool jumps from L2 to L4 (4.1 to 10.2 ms), a 4-core pool from L3 to L4 and a 16-core pool from L13 to L16 (1.0 to 12.0 ms), with the four-round fine scan giving L15 = 2.13 ms still flat and L16 = 10.95 ms. Scale changes the ticks, not the shape, and isolation flattens the whole curve.

![Fig. 6 Sixty-four tenant fleet: synchronized versus random phase, timeline and three-round repeat](figures/Fig6.png)

We also scale the synchronized-burst experiment to 64 tenants at 20% duty over a 60 s period, half randomized and half aligned, all inside one 16-core pool with no isolation. Synchronization gives a predictable periodic spike, with all five hot-cluster gaps at exactly 60 s across three rounds and the whole group contending inside each window; randomization lifts the baseline, with hot-spot gaps scattering over 20-40 s and no fixed beat. The two damage signatures reproduce across repeats (Fig. 6). This refines Sect. 4.2, where spikes are the signature of synchronization rather than a monotone ordering: a periodic structure can be measured, exploited by avoiding peaks, or treated by anti-phase arrangement (Sect. 6), while a random structure can only be absorbed by headroom.

## 8.2 Safe sell capacity

![Fig. 7 Sell capacity on the physical host: customer experience and service side per ladder step](figures/Fig7.png)

Safety definition. Every capacity statement is a triple of resource, quality constraint and risk budget $\epsilon$. On the service side, with window $W \in [30,120]$ s, a violation is window P99 above 10 ms or any timeout or error; failures are not excluded; a statement reads "violation-window rate at most $\epsilon$" and carries independent-round counts with Clopper-Pearson bounds (Sect. 5.3). The within-round bar is never weakened: a configuration reported safe at $\epsilon$ must meet the customer P5 $\ge$ 70% gate in at least $(1-\epsilon)$ of its rounds. On the customer side the primary bar is work-rate P5 at least 70% of the solo baseline. The capacity oracle is the largest step satisfying both at a given $\epsilon$; knee, zero-violation capacity and risk-budgeted capacity are three distinct notions and every mention says which.

Question and quality bars. On an 8-core tenant pool with isolated services, how many 1-vCPU VPS can we sell under service P99 $\le$ 10 ms and no customer-experience degradation? The primary bar and three sensitivity bars (P5 at least 90%, P5 at least 50%, median P50 at least 90%) are pre-declared and reported on the same data, and quantiles are estimated after aggregating per customer and per round, with round-level resampling.

Method. A step ladder runs from level $N=8$ to $N=64$ (L8-L64) for the random group and L4-L32 for the aligned group; each step collects 60 s of pool busy, per-customer burner rate and both service probes, with rates normalized by the solo single-core baseline (25.9 M it/s). The random group pools two rounds (13-117 per-customer samples) and the aligned group pools two rounds, its shuffled-order round being void because of a level-labeling defect and kept only for the record.

Results. Fig. 7 shows the ladders. Services hold P99 at 0.56-0.78 ms at every step in both groups, so under the isolation envelope even 8x oversubscription leaves the services untouched. Capacity moves with the quality bar (Table 8). Random per-step P5 declines gradually, from 99.7% at L16 to 42.8% at L64 (L24 93.8%, L28 90.6%, L32 69.1%, L40 64.5%, L48 50.6%, L56 50.0%), while the aligned group is a cliff: L8 98.8%, L10 62.2%, L12 53.5%, L14 54.2%, L16 48.6%. The four-round pools agree with the two-round ladder, and the fine-scan boundary scans give consecutive brackets of synchronized [8,10) and random [28,32).

**Table 8** Quality-bar capacities on the physical host: random versus aligned phase

| Quality bar | Random safe N | Aligned safe N | Ratio |
|---|---|---|---|
| P5 at least 90% (strict) | 28 | 8 | 3.5x |
| P5 at least 70% (primary) | 28 | 8 | 3.5x |
| P5 at least 50% (floor) | 56 | 14 | 4x |
| P50 at least 90% (median) | 40 | 10 | 4x |

Round-level ranges of the per-round P5 are as follows: synchronized N=8 98.6-101.8% (four rounds), N=10 61.0-70.8% (three), N=16 47.0-49.6% (four); random N=28 88.7-99.4% (two), N=32 62.2-90.8% (four, a wide spread, and the boundary statement takes the conservative round of 28). A customer-level bootstrap on the pooled samples (B=10,000, 95% confidence interval) gives synchronized N=8 [98.6, 99.0], N=10 [61.0, 68.6] and random N=28 [82.5, 99.3], N=32 [62.2, 75.5]; since VMs within a round are correlated and consecutive samples of a tenant are autocorrelated, the round-level ranges reported alongside are the primary uncertainty statement.

Convention robustness. Recomputing the bar under four per-customer aggregation conventions (max, median, time-P5 or min, then cross-customer P5) leaves the synchronized boundary identical at 8 seats under all four, while the random end gives 28/28/26/26: the aligned-end conclusion is convention-invariant and the random end tightens by one fine-scan step under the strictest time-domain convention.

Four conclusions follow. Average utilization oversells capacity badly: the aligned group at 32 tenants is about 35% busy on average, yet customers collapse to 25% during every burst. At equal average load phase structure sets capacity, 28 against 8, a ratio of 3.5x to 4x across bars, so capacity must be reported with its quality bar. The two failure modes differ in shape, random failure being gradual and aligned failure a cliff with no warning window, which explains why average and median monitors fail against synchronized workloads. Isolation decouples the two damage channels, leaving services flat and pricing the entire cost on customer rates.

## 8.3 The density law and mixed-phase validation

![Fig. 8 Safe-capacity approximation: mixed-phase validation over three rounds per configuration](figures/Fig8.png)

This model is an approximation under explicit assumptions, not a universal law. We assume that tenant phases are stable within the decision span, and that the aligned group's bursts coincide while the overlap with random tenants follows duty. The aggregate concurrency peak is then about $\varphi N + \rho(1-\varphi)N$, which gives the median-bar capacity

$$N^*_{\text{mid}} \;\approx\; \frac{C}{\varphi + (1-\varphi)\,\rho} = \frac{C}{\rho\kappa},$$

the concentration form with $\kappa = \varphi + (1-\varphi)\rho$ per unit duty. The model describes the mean and median bars. At the pure-random end it is optimistic for the P5 tail bar (model 40 against measured 28); there the tail is governed by the upper quantile of overlap counts instead, requiring $Q_p(\varphi N + \mathrm{Bin}((1-\varphi)N, \rho)) \le C/\theta$, which sits numerically below the median bar. In practice we take the safe value directly from the measured bar-qualified capacity and use the model only for cross-configuration extrapolation and as the admission prior.

Validation uses the 8-core pool (Fig. 8), $\rho = 0.20$ and mixed-phase pools of three rounds each (Table 9). Structural phases with $\varphi \ge 0.5$ hit the break point, and the $\varphi = 0.25$ prediction lands inside the passing region and is conservative, while the pure-random end is optimistic; the error directions match the tail-versus-median bar expectation.

**Table 9** Density law: model prediction versus measured primary-bar capacity

| Configuration | Model prediction $N^*_{\text{mid}}$ | Measured (primary bar, P5 at least 70%) | Deviation |
|---|---|---|---|
| $\varphi=0.25$ | 20.0 | 24 passes (73%), 28 fails (54%) | conservative (half-step) |
| $\varphi=0.50$ | 13.3 | 13 passes (90%), 16 fails (49%) | break point hit |
| $\varphi=0.75$ | 10.0 | 10 passes (99%), 13 fails (52%) | break point hit |

Boundaries. Each configuration pools three rounds and per-level P5 still carries non-monotone sampling noise (for example $\varphi=0.25$ L24 above L20); larger pools and a prediction-error distribution over more seeds are future work. The phase-arrangement intervention of Sect. 6 upgrades the claim that phase is arrangeable from observation to intervention. We claim a capacity approximation with explicit assumptions, used for extrapolation and admission priors, with safe values taken from measured bars and no universal law.

## 8.4 Phase-profile convolution and the marginal illusion

![Fig. 9 Phase-profile convolution: independent convolution is blind while phase-profile convolution tracks the five structures](figures/Fig9.png)

Marginal illusion. The two experiments above are a constructive proof: two fleets with identical per-tenant demand marginals, the same burner, the same 20%/60 s duty and the same window shape differ in safe capacity by 3.5x at the primary bar (28 against 8; 40 against 10 at the median bar). Any capacity method that consumes only per-tenant marginals plus an independence assumption therefore cannot distinguish the two fleets. For independent convolution of marginals, as in the AUDIBLE allocator [1], this is a provable blind spot, because the input is non-identifiable on exactly the axis that matters; it is the capacity-side analogue of the estimation non-identifiability of Sect. 3.2. Temporal-pattern methods such as Coach [2] and the volatility-driven approach of [3] also use temporal structure, but their mechanisms presuppose mobility or arrangability, and they target platform-side accounting rather than a single small host.

Method. Phase-profile convolution takes per-tenant phase profiles at one-second or one-minute resolution and has three artifact-backed modes. Parametric simulation uses synthetic configurations in which the joint structure holds by construction, for mixed-phase validation and extrapolation. An empirical joint block bootstrap on real traces uses a strict three-way split: the first third trains, the middle third selects the block length by Kolmogorov-Smirnov (KS) distance (B=1), and the last third is used for scoring only; predictive blocks are drawn from the training third alone, never from validation or test, so this is not self-resampling of the test segment, and blocks are resampled jointly across tenants to preserve co-occurrence with an iid-shuffle control that keeps the marginals and destroys the joint. On the production schedule the joint prediction peaks at P50/P95/max of 14/14/14 with P(peak > 8) = 99% against 12/13/16 for iid, the observed test peak is 12 with 8% of seconds above the pool, and the online replay of the 64-tenant schedule on the 8-core pool gives mean busy 42.0%, peak saturation 100% and service P99 0.706-0.729 ms, so the predicted over-pool risk materializes while the isolation envelope keeps the service flat; a five-window forward recheck hits the direction 5/5 (predicted P(peak > 8) 98-100% against observed over-pool 3.5-8.3%). The inputs are one-minute production duties plus an in-period activity model and contain no sub-minute phase structure, so this supports a minute-granularity replay model, not measured sub-minute structure; independent second-level truth and error rates remain future work. The third mode is the online actuator, a phase-aligned peak envelope of 60 one-second buckets plus a class prior, whose comparison behavior (Sect. 7.1) is the evidence for that approximation. All three modes account on the joint phase structure at different resolutions for different purposes.

Results. With identical parameters, independent convolution predicts the same 24 for all five structures, total blindness, while phase-profile convolution predicts 24, 16, 13, 12 and 10 for random, mixed 25%, mixed 50%, mixed 75% and synchronized, with 4 of 5 falling inside the measured coarse brackets (Fig. 9). Falling inside a bracket is not hitting the exact oracle: the synchronized prediction of 10 sits at the fine-scan first-fail step (8 seats at P5 98.8%, 10 seats at 62.2%), and it is the online peak gate, not the offline prediction, that stops at 8, while the random prediction of 24 is conservative by 4 once the fine scan pinned the bracket at [28,32). Stricter prediction-quality metrics (over-admission, unverified stretch, fail margin and conservatism) give 4 of 5 cases with zero over-admission, the synchronized case being vetoed online, which is why the gate rather than the offline predictor carries the safety argument. Boundaries: phase-profile convolution needs phase history, cold start degrades to priors or observation windows, the random end still needs the measured bar, and validation is offline forward prediction on a held-out third plus the online comparison.



# 9 Resource-Efficiency Ledger

This section reports the supporting resource-efficiency results, kept short because they extend rather than define the paper's argument. The ledger tracks, per mechanism, a density gain, a hidden cost and a tenant-visible regression.

Micro-period quotas, including a self-audit correction. An early batch with five pegged tenants at a 50% quota and periods of 2, 4, 10, 100 ms and 1 s reported that shrinking the period raised the tenant rate from 59% to 80%, a gain of 35%. A pre-submission audit found that the early readings came from the burner's cumulative average within the current work phase, which is rewritten every 2 s while configurations were only 30 s apart, so later configurations read contaminated windows. A clean re-measurement with a fresh burner window per configuration and guest `cpu.stat` delivery as ground truth shows that at a 50% quota, 2 ms and 1 s deliver identically: 0.500 cores each, about 52% of baseline, within 1%. The +35% claim is withdrawn, and services are unaffected by the period (0.73-0.75 ms). Boundaries: pure CPU-pegged busy loops, with period effects on latency-sensitive or mixed workloads untested.

Memory, balloon-free reclaim trio. Kernel Samepage Merging [21] on a 64-VM same-image fleet shares 21.4 GiB, 33.4% of fleet RAM, at ksmd cost of about 0.16 cores, with service P99 moving from 0.73 to 0.76 ms and zero visible regression; write-CoW latency is untested and cross-tenant dedup carries side-channel concerns, so it should be enabled per trust domain. Free-page reporting [20] returns memory without ballooning: a 300 MB verification moves host `memory.current` from 315 to 629 MB and returns it 6-12 s after free while guest `MemTotal` stays 973 MB, the automated version reclaims 303 MB, and a side finding is that an idle "1 GB" VM holds only 156-315 MB of host RAM. zram absorption reaches the 1120 GB target with 176.8 GB of overflow absorbed in 3.1 GB of physical memory, mid-storm service P99 staying at 0.745 ms; the disk-swap arm aborted at 1044 GB when its 96 GB swapfile exhausted, so the zram-absorbs versus disk-insufficient contrast holds. A quality-of-experience canary shows a maximum gap of 0.1 ms and zero stalls above 250 ms across baseline, random-40, synchronized-32 and mixed-50. ORCA [22] reports complementary production experience combining consolidation prediction with memory oversubscription; our result is the host-side boundary of the same trade-off.

IO storms and the no-regression accounting. Eight storm tenants running 4K random 70/30 O_DIRECT for 60 s per arm drive the host to about 98k IOPS and the tenants to about 66k IOPS, with tenant per-operation P99 up to 8.3 ms; across the three arms (none, static, adaptive) service HTTP P99 stays at 0.743-0.756 ms, so the tenant storm does not touch the service inside the isolation envelope and adaptive control shows no advantage under this load. In the ledger, KSM, free-page reporting and isolation are zero-visible-regression; the cost of zram is host-side compression work; and quotas and IO caps are explicitly priced on the throttled tenants, which closes the loop with the "economy tier equals a priced degradation budget" framing of Sect. 5.

# 10 Discussion and Limitations

What transfers and what is environment-bound. Three findings should hold elsewhere: tail latency is governed by instantaneous overlap rather than average utilization, and the argument depends only on the runnable set periodically exceeding capacity; the censoring mechanism is portable, since any platform that protects itself with quotas makes usage underestimate demand and throttle counters are a portable detector; and the ordering of the control primitives has mechanism-level explanations rather than being an accident of the testbed. The absolute numbers are bound to the equipment: the 3-to-4 knee belongs to 4 logical cores, the memory cliff to 19.5 GiB of physical memory and our swap layout, and the IO figures to the virtual disk and the `none` scheduler; what transfers is the mechanism and the shape of the limit-cost relation.

SLO tiers and the capacity-quality curve. Every experiment here holds the strict tier, service P99 at or below 10 ms, but real cheap-VPS customers have no formal SLO and tolerate tens of milliseconds, and our data show that the ten-tenant mix violating the 10 ms tier would mostly be fine at about 30 ms. Sellable density is therefore a function of the tier rather than a constant, a relation worth making explicit in the product instead of holding every customer to the strictest tier and paying for it with idle cores.

Design implications. For a provider, isolation comes before density: one dedicated core for sensitive workloads does more than any parameter tuning, and memory and IO are backed by the double gate and by caps. The nominal sales envelope should be stated separately from the protection envelope, admission should be fed with evidence rather than dashboard numbers, and phase arrangement is the one lever that improves capacity without trading against customer experience, so staggering provisioning is the first thing to try before buying hardware. For platform builders, several intuitive cgroup v2 semantics need empirical calibration: IO accounting binds to the whole disk rather than the partition; `io.weight` only works under a scheduler that honors it; `memory.high` spills reclaim pressure into host swap unless paired with `memory.swap.max` or disabled swap; and CPU weight is not a latency-protection tool.

Validity and threats. Construct validity: the business services are lightweight HTTP and Redis stand-ins; real services such as databases or gateways have longer, more syscall-dependent paths, which changes absolute numbers but not the structure of overlap-driven tails, and tenant loads are synthetic duty-cycle loops without application slow paths, with replication on real images left to future work. Internal validity: nested virtualization adds a scheduling layer, randomized orders and replicates suppress noise, and service-side metrics are stable across synthesis passes; the weight-failure mechanism is not yet localized, a host-side packet-path hypothesis being unverified, so it stays an open question; instant sampling of a bursty background carries a phase bias that the full controller addresses with phase profiles and time-aligned aggregation; and the customer-side canary shows that a tight `memory.high` gate can cause multi-second stalls, so gate sizing must be an explicitly calibrated product parameter. A control-history boundary deserves mention: the observation set is sufficient for capacity decisions in the tested family, but it does not identify work-preservation semantics. In a paired pilot, one replaceable latest-state tenant against one persistent-queue tenant, with matched baseline telemetry of 0.80 against 0.83 cores and an identical 20% quota for 3 min followed by release, the throttled phase is indistinguishable from the host's point of view (0.200 against 0.200 cores, 143.2 against 143.2 s throttled), while the released futures differ sharply: the replaceable tenant returns to baseline immediately because discarded work never returns (recovery ratio 0.004), and the persistent tenant drains accumulated debt for about 12 min (ratio 0.975). Host-side history before a control action therefore cannot predict the post-action load under both semantics, and a multi-workload study is future work (artifacts in `research_data/debt_pilot/`). External validity rests on two testbeds and read-only production telemetry: production telemetry is minute-level, so the multi-window phase-profile validation uses reconstructed second-level series and is a model-replay consistency check rather than independent truth, with second-level ground truth, error rates and cross-vendor extrapolation left open. Statistics: the key conclusions carry mass repeats, 50 rounds for the knee, 90 cycles in 30 rounds for censoring, 24 for the combined stress and 14 for the admission comparison, and zero-failure claims are reported with Clopper-Pearson bounds and explicit trial counts.

Boundary to hyperscale approaches. This work does not replace AUDIBLE- or Coach-class methods at hyperscale, which solve capacity optimization given long histories and scheduling freedom; it addresses how a host without history or migration freedom avoids incidents when its measurement interface is structurally biased, and the two compose: censoring correction can produce clean demand evidence at the small-host edge before a platform-scale predictor does the global planning.

# 11 Conclusion

Small VPS hosts sit outside the operating range that large-scale cloud research assumes: they pack cheap, mostly idle, occasionally bursty tenants into a few physical cores, and they must decide capacity from censored counters, short histories and no migration. This paper argues that the binding constraint is observational rather than algorithmic, and it identifies the observation set that is necessary for a safe decision and sufficient for the workload family we measured. Two testbeds carry the evidence, a 4-vCPU nested host and a 96-thread bare-metal machine whose 64-VM fleet reproduces the core results with isolation verified against the SMT and NUMA topology, and mass repeats at the 50, 90 and 24 round scale plus read-only telemetry from two production hosts anchor the numbers.

Two testbeds carry the evidence, a 4-vCPU nested host and a 96-thread bare-metal machine whose 64-VM fleet reproduces the core results with isolation verified against the SMT and NUMA topology. Mass repeats at the 50, 90 and 24 round scale and read-only telemetry from two production hosts we operate anchor the numbers. Of the three capabilities we identify, censoring identification and phase resolution are measured directly, and time resolution is a construction with indirect evidence.

On identification, quota censoring makes demand unobservable in aggregate counters. The point estimate equals the mean over the running stretch, exact if and only if the two stretch means agree, with constant demand sufficient but not necessary; the floor $q(1+t)$ is conditional and, following the counterexample above, an empirical conservative heuristic rather than a certified bound; aggregate non-identifiability is constructed. Across 90 cycles in 30 independent clustered rounds, throttle-corrected estimates match the truth while naive release decisions violate in 90 of 90.

On prediction, capacity is set by phase structure rather than average utilization: 28 seats against 8 at the primary bar, a ratio of 3.5x to 4x across bars, with the utilization counterexample in which the safe fleet reports 66.4-68.0% busy and the collapsing fleet 30.4%. The approximation $N^* = C/(\varphi + (1-\varphi)\rho)$ is stated with its assumptions and the direction of the measured error, phase-profile convolution exists in three artifact-backed modes, and convolution over marginals is provably blind to the axis that decides safety.

On actuation, the 14-round comparison under identical arrival streams and evidence leaves the phase-aware admission as the only policy that combines the verified aligned-phase bracket (8 seats, customer P5 about 99%) with competitive random-phase capacity (16-20), while the audible-style and busy-threshold baselines sell 40 in the aligned phase and collapse customer P5 to 16%. The phase-arrangement intervention shows that the deciding axis is not only observable but controllable: with identical tenants, duty and an unchanged 8-core pool, splitting the fleet into $k$ anti-phase groups multiplies measured safe capacity by $k$, 2x and 4x on the physical host, saturating at the window-tiling ceiling. The resource-efficiency ledger shows that balloon-free reclaim raises density without shrinking tenant-visible resources under the domain-scoped no-regression definition, and that micro-period quotas, IO storms and the quality-of-experience canary each come with a gain, a hidden cost and a visible regression to account for.

The limitations are those of the equipment: two testbeds, one bare-metal host, synthetic duty-cycle loads as the dominant workload and the production-schedule replay as a scenario anchor, with real mixed application workloads and more arrival-order repeats left to future work. Joint sufficiency is an empirical statement for our workload family, not a theorem. What the study offers small providers is a reproducible starting point for observation design, capacity estimation and admission control, and two questions worth pursuing: which identifiability boundaries apply to other control actions, and how far phase structure can be engineered at placement time.

# Appendix A Formal Statements and Executable Checks

All constructions in this appendix are re-checked numerically by `tools/theory_tests.py`; the output is archived in `research_data/theory_checks.txt` and reruns in seconds without external dependencies.

## A.1 Proposition A (Censoring Impossibility)

Model. A single cgroup with bandwidth quota (period $P$, budget $qP$) and observation window $W = P$; observed quantities $(u,t)$.

Construction. $q = 0.2$. Process A: $d \equiv 5/9$; process B: $d = 1.0$ for 84% of the period, 0 otherwise. For A, the budget exhausts after $(q/d)P = 0.36P$; $t = 1 - q/d = 0.64$, $u = q = 0.2$ and the mean is $5/9$. For B, inside the active stretch the budget exhausts after $0.2P$ and throttling continues until the active stretch ends at $0.84P$; $t = 0.64$, $u = 0.2$ and the mean is $0.84$. Hence $(u,t) = (0.2, 0.64)$ for both processes while the means differ by 0.284: no estimator that sees only the aggregate counters can be correct for both. This is an identifiability impossibility, holding for any deterministic function of the observations, and is stronger than statistical unbiasedness.

## A.2 Proposition B1 (Capacity Is Not Determined by Marginals)

Construction. $N$ tenants, each active for $w$ seconds per period (identical per-tenant marginals), pool $C = 8$, $\rho = w/P$. Aligned phases give peak concurrency $N$, so capacity is exactly $C$. Random phases give mean concurrency $\rho N$, so any time-average safety condition requires $\rho N \le C$, giving the upper bound $N \le C/\rho$; the capacity ratio is therefore at most $1/\rho$, that is 5 at $\rho = 0.2$. Scope: this bound assumes zero performance loss, since it requires the time-average delivered demand not to overload the pool; the operational bar used in this paper explicitly permits a 30% degradation, so the measured primary-bar capacities of 28 and 8 (3.5x) are a different, bar-dependent object and sit inside the bound at about 70% of it.

## A.3 Proposition B2 (Threshold Impossibility; Theorem, Any Window Length)

Theorem. For an aligned fleet, the window-mean delivered utilization over any window of length $L$ is at most $U(L) = [w\lfloor L/P \rfloor + \min(L \bmod P, w)] / L$.

Proof. The activity set is periodic with period $P$ and $w$ active seconds per period. Any $L$-second window contains $\lfloor L/P \rfloor$ full periods, each contributing $w$ seconds of overlap, plus one residual window of length $r = L \bmod P$ whose overlap is at most $\min(r, w)$. Delivery rate is at most $C$, so the window utilization is at most $U(L)$.

Special cases and corollary. For $L \le P$, $U(L) = \min(w,L)/L$, the 30-second rolling window used by util80 gives $12/30 = 40\%$; for $L$ an integer multiple of $P$, $U = \rho$; for $L = kP + r$ with $r > 0$, $U$ can slightly exceed $\rho$, for example $24/90 = 26.7\%$ at $L = 90$ s. Any rule "admit while windowed utilization $< \theta$" with $\theta > U(L)$ admits unbounded $N$ on aligned fleets whose safe capacity is only $C$; util80 with $40\% < \theta = 80\%$ sold to the experiment cap of 40 (Sect. 7.1). Executable checks T-B3 (single-period caps) and T-B4 (multi-period formula verified numerically by sliding windows; the earlier single-period formula is demonstrably wrong for $L \in \{90, 120, 150\}$).

## A.4 Proposition C (Sampling Insufficiency)

Construction. Sampler interval $\Delta$, burst width $w < \Delta$, burst window placed between two samples (for example $\Delta = 30$ s, sample phase 3 s, burst $[15,27)$): the bursty fleet and a benign all-idle fleet produce identical all-zero sample sequences. Positive control: at $\Delta = 10$ s a sample necessarily lands inside the burst. Corollary: the sampling rate must be at least $1/w$; this paper's online history uses one second for 12-second bursts, a 12x margin.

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

3. Wang, B., Zhao, G., Xu, H., Wu, S., Yu, Z., Liu, J., Lu, J., Xu, S., Meng, F.: Rethinking cloud optimization: volatility-driven for better outcomes. In: Proceedings of the ACM SIGCOMM 2026 Conference (SIGCOMM '26), pp. 491–504. ACM, New York, NY (2026). https://doi.org/10.1145/3789240.3829141

4. Sajal, S.M., Marshall, L., Li, B., Zhou, S., Pan, A., Mellou, K., Narayanan, D., Zhu, T., Dion, D., Moscibroda, T., Menache, I.: Kerveros: efficient and scalable cloud admission control. In: Proceedings of the USENIX Symposium on Operating Systems Design and Implementation (OSDI '23), pp. 227–245. USENIX Association, Berkeley, CA (2023)

5. Wang, L., Das, M., Yang, F., Sheng, J., Qiao, B., Dong, H., Qin, S., Rühle, V., Bansal, C., Cortez, E., Goiri, Í., Rajmohan, S., Lin, Q., Zhang, D.: ProtoRAIL: a risk-cognizant imitation agent for adaptive vCPU oversubscription in the cloud. In: Proceedings of Machine Learning and Systems, vol. 7. MLSys (2025). https://proceedings.mlsys.org/paper_files/paper/2025/hash/42e2b24104bc92d724ce45c0c2f91e1d-Abstract-Conference.html

6. Jacquet, P., Ledoux, T., Rouvoy, R.: SCROOGEVM: boosting cloud resource utilization with dynamic oversubscription. IEEE Trans. Sustain. Comput. 9(5), 754–765 (2024)

7. Chen, S., He, S., Sun, E.: Risk-bounded GPU resource oversubscription via conformal demand envelopes in production AI clusters. J. Adv. Comput. Syst. 4(5), 119–134 (2024)

8. Majd, M., Cheng, F., Pahlevan, A.: Right-sizing recommendations (RSR): cloud workload conformal prediction for virtual machines in data center operations. In: Proceedings of the IEEE/WIC/ACM International Conference on Web Intelligence and Intelligent Agent Technology (WI-IAT 2025). IEEE, Piscataway, NJ (2025). https://arxiv.org/abs/2607.24773

9. He, S., Liu, T., Lama, P., Lee, J., Kim, I.K., Wang, W.: Performance testing for cloud computing with dependent data bootstrapping . In: Proceedings of the IEEE/ACM International Conference on Automated Software Engineering (ASE 2021), pp. 666–678. IEEE, Piscataway, NJ (2021)

10. InditexTech: k8s-overcommit-operator: Kubernetes oversubscription-class operator (Apache-2.0, v1.3.4). GitHub. https://github.com/InditexTech/k8s-overcommit-operator. Accessed 3 December 2026

11. Red Hat: ClusterResourceOverride: OpenShift admission plug-in controlling node density via request/limit ratios. OpenShift Container Platform documentation. https://docs.openshift.com/. Accessed 3 December 2026

12. KubeVirt: Per-VM CPU overcommitment configuration in KubeVirt (issue 15710; per-VM oversubscription ratios remain unsupported). GitHub. https://github.com/kubevirt/kubevirt/issues/15710 (2026). Accessed 3 December 2026

13. Jacquet, P., Ledoux, T., Rouvoy, R.: SweetSpotVM: oversubscribing CPU without sacrificing VM performance. In: Proceedings of the IEEE/ACM International Symposium on Cluster, Cloud and Internet Computing (CCGrid 2024), pp. 148–157. IEEE, Piscataway, NJ (2024). https://hal.science/hal-04636648

14. Calabi: Host resource management and host memory oversubscription. Engineering documentation. https://gprocunier.github.io/calabi/. Accessed 3 December 2026

15. Linux Kernel Documentation: Control group v2. https://docs.kernel.org/admin-guide/cgroup-v2.html. Accessed 3 December 2026

16. Linux Kernel Documentation: Pressure stall information (PSI). https://docs.kernel.org/accounting/psi.html. Accessed 3 December 2026

17. Linux Kernel Documentation: Control group v2: IO controller (io.max, io.weight, io.cost, io.latency). https://docs.kernel.org/admin-guide/cgroup-v2.html#io. Accessed 3 December 2026

18. KVM Forum and Linux Kernel Mailing List: KVM scheduling under oversubscription: lock-holder preemption and vCPU spinning; and the kernel patch series "[PATCH v2 0/9] sched/kvm: semantics-aware vCPU scheduling for oversubscribed KVM". https://lore.kernel.org/all/?q=%22Semantics-aware+vCPU+scheduling%22 (2026). Accessed 3 December 2026

19. Proxmox Server Solutions: Proxmox VE documentation: QEMU/KVM configuration and external metric server interface. https://pve.proxmox.com/pve-docs/. Accessed 3 December 2026

20. QEMU Project: Virtio-balloon free page reporting. https://wiki.qemu.org/Features/FreePageReporting. Accessed 3 December 2026

21. Linux Kernel Documentation: Kernel samepage merging (KSM). https://docs.kernel.org/admin-guide/mm/ksm.html; zram: compressed RAM-based block devices. https://docs.kernel.org/admin-guide/blockdev/zram.html. Accessed 3 December 2026

22. Lambert, S., Caron, E., Lefèvre, L., Grivel, R.: Consolidation of virtual machines to reduce energy consumption of data centers by using ballooning, sharing and swapping mechanisms. Future Gener. Comput. Syst. 174, 107968 (2026). https://doi.org/10.1016/j.future.2025.107968

