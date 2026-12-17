# v16 working manuscript

Derived from v15 at SCI-II 7520eeb. This is an internal revision. No new live measurements, public release or submission occurred. The main article has 18 pages and the supplement has five. The bibliography contains 47 cited entries. Confirm authorship, affiliation, competing interests, funding, journal AI-use disclosure and retention commitments before submission.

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
