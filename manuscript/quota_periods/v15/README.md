# Manuscript `v15` — JSA Round 3 Revision Bundle

Final camera-ready submission package for *Fewer CPU Stalls, Higher Tail Latency? Workload-Dependent Effects and Control Boundaries of Hierarchical cgroup v2 Quota Periods* (**Author:** Kaixiang Nie, `me@niekaixiang.com`), resolving all Round 3 JSA peer-review critiques (`P0-1` through `P0-4` and Sections 3.1–3.3) while preserving full Round 14 integration (`C_ablation` + dual-host 10-block `C_live_10`).

## Verified Deliverables (`v15/`)

| Artifact | Purpose | Verified Build / Metrics |
|---|---|---|
| `paper.pdf` ([paper.tex](paper.tex)) | JSA main manuscript (`elsarticle`) | **20 pages** (`preprint,11pt`), **15 pages** (`5p,times,twocolumn`), 8,463 prose words, 47 refs, 0 build errors |
| `supplementary.pdf` ([supplementary.tex](supplementary.tex)) | Companion Online Supplementary Material | **5 pages**, Tables S1–S13 (adds **Table S13** `C_live_10` dispatch vs.\ `resp_p99` decomposition), 0 clipping |
| `REVISION_RESPONSE_R3.md` | Round 3 point-by-point response | Covers `P0-1`..`P0-4` and secondary points 3.1–3.3 |
| `highlights.txt` | JSA Research Highlights | 5 bullets, each $\le 85$ characters including bullet prefix |
| `figures/*.{pdf,svg}` | Compact vector figures (`gen_figs.py`) | 8 figure pairs (`fig_budget_model` .. `fig_r14_live_control` + `graphical_abstract`) |
| `data/r14_derived.json`, `data/global_trace_audit.json` | Derived Round 14 + cumulative trace ledger | `298,423,879` generated / `295,026,417` formally analyzed requests across `1,927` runs |
| Public artifact archive | Synchronized reproducibility repo | `https://github.com/3257085208/cgroup-period-tail-latency` (release tag `v1.5.0`) |

> **Submission Reminder:** Upload **both** `v15/paper.pdf` (Main Manuscript) and `v15/supplementary.pdf` (Online Supplementary Material, Tables S1–S13) to Elsevier Editorial Manager. Enable the Zenodo GitHub integration on tag `v1.5.0` of `3257085208/cgroup-period-tail-latency` if minting an archival DOI prior to final proofs.
