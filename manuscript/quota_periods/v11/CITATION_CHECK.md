# Citation verification (v1.1)

Method: each BibTeX key was matched against the local record table (`data/citations.csv`) and, where a DOI exists,
against the publisher record through the DOI resolver. Entries without a DOI are marked **limited** and carry a URL only.
No entry was added, rewritten or invented during this check.

| Key | DOI / URL | Local record | Title | Year | Status |
|-----|-----------|--------------|-------|------|--------|
| `cedule` | 10.1109/icac.2018.00024 | L03 | match | match | verified |
| `autothrottle` | 10.48550/arxiv.2212.12180 | L04 | match | match | verified (preprint version) |
| `ugedal` | 10.1109/sbac-pad55451.2022.00044 | R01, L01 | match | match | verified |
| `periodic` | 10.1109/real.2003.1253249 | R08, L11 | match | match | verified |
| `lipari` | 10.1109/rttas.2001.929863 | R11 | match | match | verified |
| `qcsf` | 10.1109/access.2021.3120743 | R18 | match | match | verified |
| `auto` | 10.1109/pimrc59610.2024.10817283 | R02 | match | match | verified |
| `tail` | 10.1145/2408776.2408794 | L12 | match | match | verified |
| `issue` | github.com/kubernetes/kubernetes/issues/67577 | L28 | match | — | limited (issue thread, no DOI) |
| `open` | usenix.org (NSDI 2006) | — | — | — | **limited**: URL only, not in local table |
| `bandwidth` | docs.kernel.org/admin-guide/cgroup-v2.html | — | — | — | limited (documentation) |
| `cgroup` | docs.kernel.org/scheduler/sched-bwc.html | — | — | — | limited (documentation) |
| `resp` | redis.io/docs/latest/develop/reference/protocol-spec/ | — | — | — | limited (documentation) |
| `source` | kernel.org source tree | — | — | — | **limited**: line numbers depend on the kernel version |

## Open items before submission

1. `open` (Schroeder, Wierman, Harchol-Balter, NSDI 2006) should be checked against the USENIX proceedings page.
2. `autothrottle` is cited as an arXiv preprint; if a peer-reviewed version exists, cite that instead.
3. Kernel documentation and source URLs point to the versions used (6.12/6.18); confirm the section anchors.
4. Author list, affiliations, funding, competing interests and data-availability statement must be confirmed by the authors.
