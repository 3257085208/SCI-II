# Cover letter — resubmission to the Journal of Grid Computing

Kaixiang Nie
Fujian Chuanzheng Communications College, Fuzhou, Fujian, China
me@niekaixiang.com

Dear Dr Ullah,

Thank you for the editorial assessment of our manuscript "Observation-Calibrated Safe Capacity for
Oversubscribed Cloud Hosts" (Ref: 4aaa863e-2f66-4629-bc54-a000e0ecf58b). We have revised the manuscript
substantially and ask that it be considered again for the Journal of Grid Computing. Each point of the
decision letter has been addressed, and the revision also adds one new piece of interventional evidence.

**Length.** The manuscript has been cut from 49 to 24 pages (main text, appendix and references). Three
components account for the reduction: the eleven-chapter structure has been reorganised into eleven
sections with the number of subsections roughly halved; repeated descriptions of experiments that served
the same claim have been merged; and the formal statements have been moved to a compact Appendix A, with
their proofs and executable re-checks. The evidence base is unchanged: every number, round count and
statistical bound of the previous version is preserved, with the figures and tables reduced from 31 and 25
to 9 and 9 by citing each remaining figure for a claim that the text needs it to carry.

**Structure and formatting.** Section 7 no longer uses italic run-in headings or italic emphasis, and the
same cleanup was applied throughout: the text now uses plain prose with numbered headings at most two
levels deep. Non-decimal sub-numbering (4.1b, 4.3b) has been removed. Figures and tables are numbered in
order of citation, and captions follow the journal's convention.

**Citations.** All 22 references were checked against Crossref, arXiv, DBLP and the publisher pages.
Their bibliographic records are correct, and the reference entries have been rewritten in Springer Basic
style without the informal parenthetical descriptors of the previous version (for example, the entries
previously annotated as the Hestia framework and the Metior methodology now carry only their proper
bibliographic data). In the text, citations are now plain numeric references; informal constructions such
as "Hestia [3] (SIGCOMM 2026)" have been removed, and every attributed claim was checked against the cited
paper. The dependent-data caution of the ASE 2021 paper is now used exactly for the point it makes, in the
methodology paragraph, and the volatility-driven SIGCOMM 2026 work is described by its actual content
rather than by a framework name.

**New contribution.** The revision adds a controlled intervention to Section 6, "Phase Arrangement as a
Control Knob". With identical tenants, identical duty cycle (20% of a 60 s period) and an unchanged 8-core
pool, changing only the number of anti-phase groups raises measured safe capacity by a factor of 2 (two
groups of 8) and 4 (four groups of 8), while fleet-size controls at fixed grouping stay at half rate.
Capacity therefore follows the number of groups rather than the number of tenants: each disjoint window
delivers a full cohort, with two saturation boundaries (windows must tile the period, k <= 1/rho; a group
larger than the pool runs at C/g). This turns the phase-concentration parameter from a measured property
into an actuation lever, and it yields a zero-hardware recommendation for small providers that control
when customer VMs start and when periodic jobs fire. The new figure is the last of the phase figures, and
the abstract, introduction and conclusion have been updated to reflect the result.

We believe the revision answers the concerns in the decision letter while keeping the paper's evidence
intact: censoring identification validated over 90 cycles, the phase-aware admission comparison over 14
rounds, the safe-capacity ladders on the 96-thread host, and read-only production telemetry from two
hosts. The manuscript is original, is not published elsewhere and is not under consideration by another
journal; the author declares no competing interests; telemetry was collected read-only, pseudonymised and
is reported only in aggregate form.

Yours sincerely,
Kaixiang Nie
