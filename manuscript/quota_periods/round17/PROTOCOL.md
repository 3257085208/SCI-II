# Round 17 retrospective analysis plan

We know the Round 16 summaries and the identities of the 11 all-H100 closed episodes. The rules below are specified before calculating request-level occupancy. Neither guest is a blind holdout. No new live measurements.

For each 400 ms window measure busy fraction B as the fraction of time with at least one outstanding client request (send <= t < observed completion). Carry across windows and stages. Use the archived microsecond clock. This is a client signal, including replies awaiting handling. It does not directly measure server backlog. Do not use future completions or mode labels for action selection.

Candidate: retain the v16 Sparse-priority classifier and Round 14 one-window state machine, overriding with an immediate H5 request at B >= 0.95. The 20 ms permitted idle time corresponds to one slot, not a fitted optimum. Report sensitivity for 0.80, 0.90, 0.99 and 1.00 without selecting another rule. Compare Original, Sparse, occupancy only (H5 at B >= 0.95, otherwise H100), and a boundary-only proxy (override Sparse if outstanding at the end of the window). Preserve cooldown. Start each run at H5. Retain observed input paths even after a decision divergence.

Primary diagnostics on transition runs per guest:
1. In each previously identified Sparse trap, did the candidate request H5 in the first two completed windows? Report all 11, including failures. These are repeated stages within blocks.
2. Across all four recorded arms, report H5 target fraction in closed windows and H100 target fraction in B200 and B350, change counts within stages, plus exposure on both fixed-arm traces. A matching target is a static reference proxy, never proof that a live choice is optimal.
3. Recreate logged adaptive decisions and check every request count, send and completion window count. Report coverage and discrepancies. Use all three tracks for integrity tests. Do not pool unlike protocols for performance claims.

Decision to recommend a live pilot only if all 11 traces show an H5 request within two windows, and the candidate assigns H5 in at least 95% of closed windows and H100 in at least 95% of each burst mode on each guest in the transition study (pooled arms, also show breakdown). No live p99, recovery, throughput or overhead claim follows from this screen. Compare simpler baselines before selecting a live experiment. Test low-rate, overloaded open and client think-time counterexamples before considering deployment.
