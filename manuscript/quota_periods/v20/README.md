# v20 working manuscript

Based on v19 and private Round 16 archive 44c219f. Main text 20 pages, supplement 9 pages. Confirm institutional and authorship statements, author AI disclosures and bibliography before submission.

Build with TeX Live including elsarticle and BibTeX. Run pdflatex paper, bibtex paper, pdflatex paper twice, then pdflatex supplementary three times. Page001 through Page005 are the original v15 vector pairs in article order. Page006 uses the state diagram from revision_v15, regenerated with Graphviz from figures/state.dot. Page007 is new. The v15 plotting tools and experimental archive remain in their original locations.

## Analysis

Use the public v1.5.0 artifact, commit 88dbb8a, and the SCI-II round14 harness at 7520eeb. From diagnostics with Python, NumPy, pandas and Matplotlib, run

    python realign.py /path/to/public/data
    python compare.py /path/to/round14 /path/to/public/data/round14_results >summary.txt
    python figure.py

realign.py verifies source hashes and records original labels beside time-based groupings. For a mixed interval, mode is the starting mode only. Exclude those intervals from pure-mode counts. Only complete monitoring windows exist. Uncovered end times are missing, not zero. The historical stage p99 values have not been replaced. The earlier review_v15/check.py supplies the block sign-flip analysis.

compare.py instantiates the original combined one-window rule and a derived variant. The latter requests H100 when occupancy is at most 0.72 despite the rate guard. It is a post-hoc candidate, not a validated patch. The uniform prefix in synthetic.csv refers to a time-homogeneous Poisson process with the indicated mean rate. Each simulation uses 150 windows and starts at H5. Periodic offsets span a period every 5 ms. Mixed arrivals combine two streams (150 and 250 ms) with 40 relative offsets. Each Poisson rate uses 40 seeds. shadow.csv holds fixed the observed offered counts and rounded slot statistics. The simulated decisions cannot reconstruct feedback through queueing, socket pressure or different requests. No shadow output estimates latency. Low-rate and high-rate sparse traffic can defeat this heuristic.

## Review status

- R1: the model now defines usable service, renewal and the equality case. The burst cap remains limited to tested configurations. Bibliographic comparisons need external verification.
- R2: Table 4 normalizes ratios. The manuscript separates whole-stage estimates, closed costs, independent block counts and sensitivity tests. Application results still concern pinned services on guests.
- R3: Section 7 reports the implemented algorithm, decision clock, count-based exceedance condition, capacity check, window audit, stress tests and shadow replay. See the supplement for original logged telemetry.
- Remaining: no multicore or isolated controller CPU-overhead experiment was performed. No failure-safe write recovery was demonstrated. Use the prospective comparisons in revision_v15/TASKS.md. The external Crossref lookup failed. diagnostics/references.csv inventories attempted entries and does not validate citations. BibTeX flags missing pages for zhang2022alibaba, ugedal2022mitigating, lipari2001hierarchical, georges2007rigorous, lozi2016wasted, lo2015heracles, ali2018cedule and kuranage2024auto. Verify pages or article identifiers with publishers before finalizing.

## Round 15 additions

Run python diagnostics/round15.py PATH_TO_EXTRACTED_ROUND15_REVIEW from this directory, followed by python diagnostics/supp15.py. The first script checks independent estimates in data/paired.csv from review_round15 and creates Page008 and block ratios. The second regenerates Table S14. data/global_trace_audit.json retains its historical R5–14 scope. Round 15 adds 86,292,000 analyzed requests, bringing the combined count to 381,318,417. No complete raw archive is claimed. The proposed follow-up in ../round16_design supersedes the historical LIVE_VALIDATION plan. No post-Round-14 data have been released publicly here.

## Round 16 additions

The transition study described in the earlier prospective plan was executed and archived separately. Run python diagnostics/audit.py PATH_TO_EXTRACTED_ROUND16_REVIEW in data/ using the relative path ../diagnostics/audit.py. Then run python diagnostics/round16.py from v18. The public v1.5.0 release predates the two latest rounds. The historical JSON excludes both. See the private review_round16 report for checks and limitations. The new article figure and S15 use the independently recomputed block summaries, with separate reporting of the original two-host Holm adjustment.

## v19 changes

Section r17 and the final supplementary section reuse Round 16 requests. No increase in sample size. See ../round17/README.md for reconstruction and Page010. The live evaluation was pending at v19. BibTeX reports eight missing page fields, listed in bibliography-warnings.txt. Verify against publisher records before submission.

## v20 changes

Round 18 formal live trial at c7dab6a, including the negative joint verdict. See ../r18check for numerical checks and Page011. The historical request totals exclude this trial. No public artifact update is implied.
