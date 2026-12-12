# Figure manifest — Journal of Grid Computing submission

Figures are numbered in order of first citation in the text and are submitted as
separate files named `Fig<number>.png` (Springer artwork guidance). Captions live in the
manuscript, never inside the artwork.

## Files

| Fig. | File | Pixel size | Effective dpi at 174 mm | Source dpi | Caption |
|---|---|---|---|---|---|
| 1 | `Fig1.png` | 4000 x 1520 | 584 | 400.0 | Knee curve: service latency versus pegged co-tenants on the nested bed |
| 2 | `Fig2.png` | 3800 x 1520 | 555 | 400.0 | Censoring: usage panel versus true demand, quota phase and released phase |
| 3 | `Fig3.png` | 4200 x 1560 | 613 | 400.0 | Phase arrangement as a capacity knob: customer work rate and delivered capacity versus number of anti-phase groups |
| 4 | `Fig4.png` | 4200 x 1560 | 613 | 400.0 | Online admission comparison: policy stops versus measured capacity brackets over 14 rounds |
| 5 | `Fig5.png` | 4200 x 1560 | 613 | 400.0 | Physical host multi-scale knee: isolation versus shared pool across five pool sizes |
| 6 | `Fig6.png` | 4400 x 1440 | 642 | 400.0 | Sixty-four tenant fleet: synchronized versus random phase, timeline and three-round repeat |
| 7 | `Fig7.png` | 4200 x 1560 | 613 | 400.0 | Sell capacity on the physical host: customer experience and service side per ladder step |
| 8 | `Fig8.png` | 4200 x 1560 | 613 | 400.0 | Safe-capacity approximation: mixed-phase validation over three rounds per configuration |
| 9 | `Fig9.png` | 2100 x 780 | 307 | 200.0 | Phase-profile convolution: independent convolution is blind while phase-profile convolution tracks the five structures |

## Artwork checks

- All 9 files are RGB PNG; at 174 mm print width the effective resolution is at least 300 dpi (minimum 307 dpi, Fig. 9).
- Springer prefers >= 600 dpi for line art; 3 files sit between 300 and 600 dpi (Figs. 1, 2, 9). They were exported from vector sources, so a 600 dpi re-export is possible if the editor asks.
- No figure carries a title, caption or figure number inside the artwork. Annotations inside the plots are data labels, not titles.
- Colour is redundant with markers and line styles, so the figures stay readable in greyscale.

## Online Resource split (not used)

The manuscript carries 9 figures and 9 tables, within the journal's usual length, so no
supplementary split is prepared. If the editor asks for a shorter version, Figs. 5, 6 and 9 (physical-host
knee replication, 64-tenant phase comparison, phase-profile convolution) can move to Supplementary
Information as `ESM_1` ... `ESM_3` without weakening any claim; the build renumbers the remaining figures
automatically.
