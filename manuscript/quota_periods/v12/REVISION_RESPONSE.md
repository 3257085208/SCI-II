# Point-by-Point Revision Summary (v12 Major Revision)

This revision directly addresses all five Major Comments and six Minor Comments raised during internal peer review prior to *Journal of Systems Architecture* (`JSA`) submission. Every statistical update and replay bound below is derived directly from the verified `Round 8--12` experimental logs (`v12/extract_r12_data.py`, `v12/data/r12_derived.json`), and `paper.pdf` compiles cleanly (`27` pages, `47/47` bibliography entries resolved, `0` LaTeX errors, `0` undefined references).

---

## Response to Major Comments

### Major Comment 1: Mathematical Rigor of Proposition 2 and Extension to Finite-Window Arrivals
* **Critique:** Specify initial quota/arrival phase cleanly, eliminate stray $\Delta_{\mathrm{align}}$ when $W \leq Q_c$, and generalize beyond instantaneous impulses to finite-window request arrival rates $A(t)$.
* **Changes Applied (`sections/02_background_model.tex`, Page 4):**
  * Reformulated **Proposition 2 (`prop:burst_slicing`)** using explicit arrival residual quota $r_0 \in [0, Q_c]$ and time to next period tick $\tau_0 \in (0, P_c]$, defining the first contiguous execution allowance $r_{\mathrm{init}}(r_0, \tau_0)$ (Eq.~(2)) and exact first stall duration $w_0$.
  * Rewrote Eq.~(3) as a strict piecewise expression so $T_{\mathrm{comp}} = W$ identically whenever $W \leq r_{\mathrm{init}}$, demonstrating that idle arrival ($r_0 = Q_c$) forces $r_{\mathrm{init}} \geq Q_c$ at every phase $e = P_c - \tau_0 \in [0, P_c)$ and thus removes all residual alignment penalties.
  * Added **Corollary 1 (`cor:finite_arrivals`, Eq.~(4))** modeling open-loop finite-window arrivals $A(t) = \min(\alpha t, W_{\mathrm{burst}})$ over $[0, T_{\mathrm{arr}}]$ against periodic supply envelope $S(t; r_0, \tau_0)$ and unfinished work backlog $B(t) = \sup_{0 \leq s \leq t}[(A(t)-A(s))-(S(t)-S(s))]$, proving convergence to the inverse cumulative supply bound when $\alpha \geq 1$.

### Major Comment 2: Observational Telemetry Correlation vs. Causal Mechanism Attribution
* **Critique:** Do not rely on pooled correlation ($r = 0.878$, $n=4$ blocks) as causal proof without accounting for within-block repeated measures; soften causal verbs across prose.
* **Changes Applied (`v12/extract_r12_data.py`, `sections/06_mechanism_scope.tex`, `fig_r12_validation.pdf`, `sections/08_related_work.tex`, `sections/09_threats_conclusion.tex`):**
  * Computed fixed-effects block-demeaned within-block repeated-measures correlation across Track `A2` ($4\text{ blocks} \times 5\text{ arms}$, $N=20$), yielding $r_{\mathrm{rm}} = 0.8905$ ($\mathrm{df} = 15$, $t = 7.581$, two-sided $p = 1.66 \times 10^{-6}$; `nr_throttled` $r_{\mathrm{rm}} = 0.700$), updated in Section 6.2, Section 9, Abstract, Highlights, and Figure 6c (`Within-block r_rm = 0.891`, harmonized consistently across prose and vector plots).
  * Explicitly acknowledged that observational telemetry correlation alone does not prove causality, while anchoring causal attribution in the interventional `A3` (`cpu.max.burst`) and Round 10 hierarchy ablations. Removed over-strong `"prove"` phrasing across `Sections 01, 06, 08, 09`.

### Major Comment 3: External Validity Scope Boundaries
* **Critique:** Converge claims away from universal multi-core Kubernetes prescriptions given single-core pinned single-threaded workers.
* **Changes Applied (`sections/09_threats_conclusion.tex`, `sections/01_introduction.tex`, `paper.tex` Abstract & Title):**
  * Refined **External Validity (`Section 9.1`)** and **Conclusion (`Section 9.2`)** to distinguish cross-ISA (`x86_64` / `aarch64`), cross-scheduler (`6.1 CFS` / `6.12`–`6.18 EEVDF`), cross-service (`Redis Lua`, native `SORT`, `C11 HTTP`), and aperiodic jitter robustness from unmeasured multi-core `cfs_rq` slice borrowing and multi-tenant shared-parent sibling burst interactions.

### Major Comment 4: Honest Positioning of Adaptive Control and Trace-Driven Rate Replay
* **Critique:** Both 5 s (`APC`) and 400 ms (`APC_400ms`) live controllers failed to beat fixed baselines; reframe Section 7 around failure diagnosis + design requirements (or test rate-decoupled logic without fabricating live runs).
* **Changes Applied (`sections/07_adaptive_control.tex`, Table 10 `tab:r12_cfast`, Fig. 6d, `paper.tex` Title & Abstract):**
  * Retitled the paper to highlight *Workload-Dependent Effects and Control Boundaries* and Section 7 to *Control Pitfalls, Counterfactual Replay, and Design Requirements*.
  * Framed live `APC` (`0.959x`, $3.793\times$ overshoot) and live `APC_400ms` (`1.014x` raw, `1.151x` steady, $93$ false `q99 < 45 ms` resets) unambiguously as diagnostic failure analyses.
  * Added **Section 7.3** (`Trace-Driven Counterfactual Replay of Rate-Decoupled Switching`) and updated **Table 10** and **Fig. 6d**: over the empirical `C_fast` static-arm packet logs (strictly labeled as *offline simulation bounds*, $+0.3$~ms actuation penalty), decoupling mode detection (`rps <= 3800` for burst, closed guard `rps > 4200`) eliminates all `93` false burst rollbacks (`0` burst rollbacks), recovering `0.696x` steady burst / `0.838x` steady combined (`88.6%` of steady oracle) at $0.8$~s lag and `0.671x` / `0.821x` (`98.7%` of steady oracle) at $0.4$~s lag.

### Major Comment 5: Six-Dimension Engineering Decision & Control Framework
* **Critique:** Clarify exact operational criteria for workload identification, metrics, switching triggers, anti-flap protection, CPU capacity invariance, and parent-cgroup coupling.
* **Changes Applied (`sections/07_adaptive_control.tex` Section 7.4, Table 11 `tab:decision_framework`):**
  * Added structured **Table 11** explicitly addressing all 6 operational criteria: (1) workload taxonomy, (2) separation of arrival/concurrency mode detectors from latency health monitors, (3) frame-aligned lag conditions matching Eq.~(8), (4) symmetric confirmation + asymmetric safety anti-flap hysteresis, (5) atomic $\rho_c = Q_c / P_c$ invariance, and (6) parent slack / sibling burst-credit constraints.

---

## Response to Minor Comments

1. **Acronym / Track Code Consolidation:** Added **Appendix A (`sections/10_appendix.tex`, Tables `A.13` & `A.14`)** consolidating the full 15-track cross-round codebook (`R5`–`R12`) and 11-node preflight audit ledger, trimming acronym load in Sections 1 and 3.
2. **Tightened Abstract:** Condensed Abstract to ~180 words centering cleanly on three primary discoveries (`paper.tex`).
3. **Unified Period Comparison Baselines:** Explicitly documented the `5/50 ms` historical `R8` baseline vs. `5/100 ms` extended span in Sections 3, 5, and Appendix A.
4. **Clearer Transition-Lag Condition (`(1 - 0.99)`):** Derived **Eq.~(8)** ($\delta = L_{\mathrm{lag}} / D < 1 - q \iff L_{\mathrm{lag}} < (1 - q)D$) in Section 7.2, specifying exact sub-second windows ($<0.30$~s at $p99$, $<0.03$~s at $p99.9$ over $D=30$~s stages).
5. **Data Availability:** Retained post-acceptance archival DOI commitment and author availability statement without leaking private draft links.
6. **Author Metadata & Build Hygiene:** Verified sole author (`Kaixiang Nie`, `me@niekaixiang.com`, `Fujian Chuanzheng Communications College, Fuzhou, China`), non-funded statement, PDF `/Author`/`/Title` metadata, 5 concise JSA `highlights.txt` bullets (all $\leq 84$ characters), and zero placeholders or unresolved references across all 27 pages.
