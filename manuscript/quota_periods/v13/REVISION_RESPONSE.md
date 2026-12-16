# Point-by-Point Revision Response to Journal of Systems Architecture (JSA) Review Report

**Manuscript:** *Fewer CPU Stalls, Higher Tail Latency? Workload-Dependent Effects and Control Boundaries of Hierarchical cgroup v2 Quota Periods*  
**Revised Version:** `v13/` (incorporating Round 13 full-suite experimental validation across `LEC-069`, `LEC-058`, `LEC-018`, and `LEC-039`)  
**Public Artifact Repository:** <https://github.com/3257085208/cgroup-period-tail-latency>

---

## Executive Summary of Major Revisions (`M1–M6`)

| ID | Summary of Editorial / Reviewer Critique | Action Taken in Revised Manuscript (`v13`) |
|---|---|---|
| **M1** | **Prop. 3 kernel version & burst semantics** (`cpu.max.burst` write validation vs. upstream `cpu.max.runtime` decoupling proposal) | Executed Round 13 **`Order-A / Order-B / Order-C`** burst matrix across all 4 reachable kernels (**Linux 6.1.0-47 ARM64, 6.1.0-50 x86_64, 6.12.105, 6.12.107**). Quantified exact write-time rejection (`errno 22` / `EINVAL` for `burst = Q_c + 1` and atomic rejection when shrinking `cpu.max` below existing burst) alongside runtime token consumption (`first_stall_cpu_ns` deferred with `nr_bursts = 2–5`, `burst_usec = 5.0–12.5 ms`). Scoped Proposition 3 explicitly to tested LTS releases while citing upstream RFC (`cpu.max.runtime` [Sieber, 2026]) and disclosing Linux 6.18 (`LEC-005`) as unmeasured. (`02_background_model.tex`, `04_microbenchmark.tex`, `08_related_work.tex`, `09_threats_conclusion.tex`) |
| **M2** | **Cross-platform, quota-geometry, memory/mixed-load & sibling validation** | Fixed `LEC-039` (`x86_64` 6.1.0-50 CFS) and added full Round 13 **`micro13+micro1`** cross-ISA Linux 6.1 CFS validation. Executed **`Q_sens`** across 4 quota geometries ($\rho_p \in \{50\%,60\%,80\%\}$, $\rho_c \in \{40\%,50\%,51\%\}$, $P_p \in \{50,100\}$~ms), **`B_mix`** (`http_mem` 4 MiB RAM + `redis_mix` LPUSH/RPOP/SORT), and **`H_sib`** (two 35% siblings sharing a 60% parent, revealing a $6.300\times$ burst inflation under coarse 100~ms compute siblings). Tightly scoped external validity to pinned single-core virtualized hosts since bare-metal hardware was unavailable. (`03_methodology.tex`, `05_application_reversal.tex`, `06_mechanism_scope.tex`, `09_threats_conclusion.tex`) |
| **M3** | **Analytical model correspondence with real telemetry & finite bursts** | Added formal assumptions **A1–A4** and **`M_model`** validation ($n=136$ runs per host): single impulses fit within **2.520~ms MAE** (`LEC-069`) / **2.609~ms MAE** (`LEC-058`), whereas 40~ms finite waves expose $+18.30$ to $+37.01$~ms dispersion/serialization residuals (`LEC-069`) and $-25.44$~ms step-boundary sensitivity (`LEC-058` `P100`). Executed **`W_ratio`** (`rpf=100..800`) demonstrating the predicted $W_{\mathrm{burst}}/Q_c$ scaling valley (`H100/H5 = 0.115 [0.033, 0.404]` at `rpf=250`). Executed **`K_burst`** across all 4 kernels and openly reported `se.wait_sum = None`. (`02_background_model.tex`, `04_microbenchmark.tex`, `06_mechanism_scope.tex`, `fig_r13_mechanisms.pdf`) |
| **M4** | **Statistical disclosure, causal rigor & global trace accounting** | Softened causal overclaims (`disproves` $\to$ `rules out parent exhaustion as sole cause`). Added **Global Data Audit Table** (`tab:global_audit`) accounting for **223,202,506 generated** vs. **219,805,044 formally analyzed** requests across 1,817 experimental units (`audit_global_traces.py`). Disclosed exact per-block randomization, matched block-bootstrap estimators ($B=50{,}000$ primary / $B=10{,}000$ R12–R13), and repeated-measures block demeaning ($r_{\mathrm{rm}} = 0.8905, \mathrm{df}=15$). (`03_methodology.tex`, `06_mechanism_scope.tex`, `09_threats_conclusion.tex`) |
| **M5** | **Public reproducibility archive (JSA Research Data Policy Option C)** | Populated and synchronized <https://github.com/3257085208/cgroup-period-tail-latency> with Round 8–13 harnesses, C11 workers, `audit_global_traces.py`, `verify_repro.py`, `gen_figs.py`, anonymized summaries spanning all 223.2M generated traces, SHA-256 verification manifests, `ENVIRONMENT.md`, and `REPRODUCE.md`. Updated **Data availability** in `paper.tex` with the live public URL before submission. (`paper.tex`, `REPRODUCE.md`, `SHA256SUMS.txt`) |
| **M6** | **Live hardware controller proof vs. offline counterfactual boundary** | Kept strict distinction between Round 12 **offline counterfactual replay** (`C_fast`: $88.6\%$–$98.7\%$ steady oracle) and **new Round 13 hardware-in-the-loop live control (`C_live_rate`)** on `LEC-069` ($896$ windows/arm/mode). Live 20~ms slot-occupancy switching cuts burst rollbacks from **88** (`APC_400ms`) to **1** (`APC_rate_1w`) / **0** (`APC_rate_2w`), reaching **$0.895\times$** / **$0.743\times$** live steady burst and **$0.943\times$ $[0.898, 0.985]$** joint steady $p99$, while transparently reporting identical $w_1$–$w_2$ undrained seam spikes ($422.7$–$458.7$~ms) on whole-stage windows. (`07_adaptive_control.tex`, `fig_r13_live_control.pdf`, `09_threats_conclusion.tex`) |

---

## Detailed Point-by-Point Responses

### Reviewer 1: Linux Kernel, OS Semantics, and Theoretical Model

- **R1-1 (Prop. 2 assumptions `A1–A4` & empirical error bounds):**  
  *Response:* Section 2.2 now lists explicit assumptions **A1–A4** (single-core pinned domain eliminating per-CPU runtime silo borrowing skew, sub-slice timing vs. bandwidth refill granularity, non-depleting vs. saturating parent quota cases, and zero concurrent siblings in the single-group baseline). Section 6.5 adds **`M_model`** directly evaluating $|T_{\mathrm{meas}} - T_{\mathrm{pred}}|$: impulses achieve **2.520~ms MAE** (`LEC-069`) / **2.609~ms MAE** (`LEC-058`), while 40~ms dispersed arrival waves deviate by $+18.30$ to $+37.01$~ms (`LEC-069`) and $-25.44$~ms at `P100` threshold crossing (`LEC-058`). We explicitly treat zero-dispersion waves as an analytical lower-bound mechanism rather than an exact end-to-end predictor under network/Redis dispersion.

- **R1-2 (Prop. 3 `cpu.max.burst` write vs. runtime semantics & upstream `cpu.max.runtime`):**  
  *Response:* Section 2.3 and Table `tab:r13_burst_matrix` distinguish **configuration-time validation** (`Order-A`: `burst = Q_c + 1` returns `EINVAL`; `Order-B`: shrinking `cpu.max` below current `cpu.max.burst` atomically fails with `EINVAL` preserving prior quota/burst) from **runtime enforcement** (`Order-C`: `burst = Q_c` consumes `2–5` burst events totaling `5.0–12.5 ms`, shifting `first_stall_cpu_ns` forward across Linux 6.1.0-47, 6.1.0-50, 6.12.105, and 6.12.107). We explicitly cite the upstream `cpu.max.runtime` proposal (`sieber2026runtime`) and note that Proposition 3 reflects current LTS 6.1/6.12 validation while any upstream decoupling still preserves the $\rho_c P_c$ effective headroom cap during burst replenishment.

- **R1-3 (CFS vs. EEVDF scope & `K_burst` scheduler telemetry):**  
  *Response:* Replaced generalized "cross-scheduler invariance" phrasing with an empirical observation claim across tested kernels (**Linux 6.1 CFS** on `aarch64` `LEC-018` and `x86_64` `LEC-039`, and **Linux 6.12 EEVDF** on `LEC-069` / `LEC-058`). Added Round 13 Track **`K_burst`** reporting `cpu.stat` throttled microseconds, voluntary (`0`) and non-voluntary (`134–1585`) context switches, and KVM steal (`0.00%–0.55%`), while openly noting `se.wait_sum` was unavailable (`None`) in `/proc/<pid>/sched` on these four kernels.

- **R1-4 (Full quota parameter space & multi-child shared parent):**  
  *Response:* Added **`Q_sens`** across four geometries (`P50C50_100`, `P80C40_100`, `P50C51_50`, `P60C51_100`) on both `LEC-069` and `LEC-058`, plus **`H_sib`** (`childA` 35% + `childB` 35% under 60%/100~ms parent) on both hosts showing a **$6.300\times$** (`149.64 -> 1007.92 ms`) burst explosion when co-scheduled alongside a 100~ms compute sibling vs. **$1.682\times$** when `childA` itself runs at 100~ms. Multi-core SMP clusters remain clearly bounded as future work.

---

### Reviewer 2: Systems Experiments, Workloads, and Statistical Rigor

- **R2-1 (Independent physical host & KVM disclosure):**  
  *Response:* Re-calibrated `LEC-039` (`x86_64` Linux 6.1.0-50 CFS) and integrated it into Round 13 alongside `LEC-018` (`aarch64`), `LEC-058` (Xeon KVM), and `LEC-069` (EPYC KVM). Explicitly state in Abstract, Methodology (`tab:testbeds`), Threats to Validity, and Appendix (`tab:app_preflight`) that all four active nodes are KVM virtualized guests (`0.00%–0.55%` steal in `K_burst`, up to `1.96%` steal at `LEC-018` preflight), and no physical bare-metal host was available (`--profile baremetal` unexecuted; Linux 6.18 `LEC-005` skipped due to active ambient CPU load).

- **R2-2 (Memory-intensive & mixed-operation workloads):**  
  *Response:* Added Round 13 Track **`B_mix`**: `http_mem` (4~MiB random buffer sweep + SHA256) and `redis_mix` (`LPUSH`/`RPOP`/`SORT`), confirming coarse-period burst superiority on both hosts (`LEC-069` `H100/H5`: `0.764 [0.615, 0.881]` for `http_mem` and `0.798 [0.637, 0.955]` for `redis_mix`, while preserving closed benefits on `http_mem` `4.957x` and neutral behavior on light `redis_mix` `1.011x`), while tightening our conclusion scope to single-threaded event-loop compute/memory services.

- **R2-3 (Block randomization, bootstrap alignment, multiplicity & temporal telemetry):**  
  *Response:* Methodology Section 3.3 now states exact intra-block arm permutation, strict block-unit resampling ($B=50{,}000$ primary / $B=10{,}000$ exploratory R12–R13), retention of all pre-registered blocks (zero outlier trimming), repeated-measures fixed-effects demeaning for `A2` ($r_{\mathrm{rm}} = 0.8905, \mathrm{df}=15, p=1.66\times 10^{-6}$), and explicit separation between post-hoc discovery (`F1` vs. `F4` $I=1.439$) and prospective replications (`R9–R13`).

- **R2-4 (Global audit table reconciling "219.8M analyzed / 223.2M generated"):**  
  *Response:* Added Table `tab:global_audit` backed by reproducible script `analysis/audit_global_traces.py`, reconciling every round (`R5–R6` 634 CPU gap runs, `R8` 299 runs / 23.03M formal, `R9` 120 / 14.40M, `R10` 400 / 44.03M, `R11` 60 / 62.14M, `R12` 120 / 37.99M, `R13` 184 / 38.22M, totaling **1,817 units**, **223,202,506 generated**, **3,397,462 excluded warm-up/pilot**, and **219,805,044 formally analyzed**; `F6` buggy `GET` audited separately and excluded).

- **R2-5 (JSA Research Data Policy Option C — public archive before submission):**  
  *Response:* All code, harnesses, deterministic plans, global audit manifests, anonymized summaries/traces, and SHA-256 verification scripts are live at <https://github.com/3257085208/cgroup-period-tail-latency> (`paper.tex` Data availability updated accordingly).

---

### Reviewer 3: Systems Architecture Positioning & Adaptive Control Claims

- **R3-1 (Streamlined contributions):**  
  *Response:* Section 1 now elevates the two foundational findings (`C1`: arrival- and concurrency-dependent latency inversion across `F1–F4`, `Q_sens`, `B_mix`; `C2`: causal attribution to sub-period burst slicing + `cpu.max.burst <= Q_c` + sibling amplification) while framing phase-resolved analytical bounds (`E1`) and live rate-decoupled control boundaries (`E2`) as supporting enablers rather than equal independent claims.

- **R3-2 (Clear boundary between offline replay & live control):**  
  *Response:* Kept Section 7.3 explicitly labeled as an *offline counterfactual feasibility bound* and added Section 7.4 reporting Round 13's **`C_live_rate`** real kernel hardware test (`APC_rate_1w`: **$0.895\times$** steady burst, **$0.992\times$** closed, **$0.943\times$ $[0.898, 0.985]$** joint steady; `APC_rate_2w`: **$0.743\times$** steady burst, **0** burst rollbacks), alongside candid disclosure of the shared $w_1$–$w_2$ carry-over seam (`422.7–458.7 ms`) keeping whole-stage ratios near `0.987–1.062x` without socket draining.

- **R3-3 (Framework naming & unvalidated multi-core scope):**  
  *Response:* Renamed Table `tab:decision_framework` to *"An empirically derived design framework for workload-aware hierarchical CPU quota-period management (calibrated on pinned KVM servers)"* and explicitly stated multi-core and multi-tenant Kubernetes cluster validation remain future work.

- **R3-4 (Related Work abstraction-layer comparison):**  
  *Response:* Added `luu2021throttling` (Linux container throttling/period trade-offs), `zhang2021sinan` (microservice cluster queue-inertia capacity control), and `sieber2026runtime` (`cpu.max.runtime` RFC), and restructured `tab:related_compare` by architectural layer (*Kernel / RTOS / Cluster / Kernel-Bypass / Intra-Period*).

---

## JSA Technical & Formatting Compliance Checklist (Section VI)

- **Abstract word count:** Trimmed strictly to **207 words** (`<= 250`-word JSA limit).
- **Highlights:** Updated `v13/highlights.txt` (5 concise bullets reflecting Round 13 cross-kernel burst semantics, sibling contention, and live rate-control validation, each $\leq 85$ characters where appropriate and crisp for Elsevier submission).
- **Graphical Abstract:** Created clean publication vector `v13/figures/graphical_abstract.pdf` / `.svg`.
- **Cross-references:** Eliminated every duplicate `Appendix Appendix A` instance (`\ref{app:codebook}` only, verified against `elsarticle` auto-prefixing).
- **Author & Metadata:** Verified `Kaixiang Nie`, `Fujian Chuanzheng Communications College`, `Fuzhou`, `Fujian`, `China`, `me@niekaixiang.com`, CRediT, Conflict of Interest, Funding ("none"), and complete live Data Availability URL.
