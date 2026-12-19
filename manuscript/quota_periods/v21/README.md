# v21 | Journal of Systems Architecture working submission

Read REVIEW_ZH.md before submission. Paper 19 pages, supplement 10. The review ZIP is for private use. The source ZIP contains only the LaTeX manuscript, bibliography and PDF figures. Supply the cover letter and highlights separately.

Build using TeX Live with elsarticle. Run pdflatex paper, bibtex paper, pdflatex paper twice and pdflatex supplementary three times. Editable vectors are Page001–Page012. The current bibliography is defined by paper.bbl. The historical diagnostics directory contains earlier analyses, not a current publisher verification.

Evidence map in the private SCI-II repository under manuscript/quota_periods
- Through Round 14 use the public v1.5.0 release and the retained historical material. See the v20 README for legacy diagnostics.
- Round 15 and 16 use diagnostics/round15.py and diagnostics/round16.py with the corresponding private inputs.
- Round 17 uses round17/run.sh to reconstruct Round 16 paths. No new samples.
- Round 18 uses r18check/formal.py and audit.py with the archived formal data. The prospective joint verdict failed.
- Round 19 uses r19check/check.py and plot.py with archive 88ea8c5, including the runs.csv files excluded from its lightweight ZIP. Page012 is the post hoc S3/S2 comparison. Counts use the e7c697d correction. No candidate was eligible. No new trials or new public data release.

Verify the private review package after extraction with sha256sum -c SHA256SUMS.txt. Checksums apply before rebuilding.
