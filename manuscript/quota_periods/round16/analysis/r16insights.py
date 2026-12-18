#!/usr/bin/env python3
"""Round 16 mechanism summaries: composite arm values, closed-loop residency and Sparse trap diagnostics.
Usage: r16insights.py --results <results_root with LEC-069,LEC-058> --out <data_root>"""
import argparse, math
from pathlib import Path
import numpy as np
import pandas as pd


def geo(x):
    x = np.asarray(x, float)
    return float(np.exp(np.mean(np.log(x))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    for h in ("LEC-069", "LEC-058"):
        s = pd.read_csv(a.results / h / "tracks" / "transition" / "stages.csv")
        w = pd.read_csv(a.results / h / "tracks" / "transition" / "windows.csv")
        od = a.out / h
        od.mkdir(parents=True, exist_ok=True)
        # composite arm values per block
        rows = []
        for (b, arm), g in s.groupby(["block", "arm"]):
            vals = {}
            for m in ("B350", "B200", "Closed16"):
                vals[m] = geo(g[g["mode"] == m].lat_p99)
            vals["COMPOSITE"] = float(np.exp(np.mean([math.log(vals[m]) for m in ("B350", "B200", "Closed16")])))
            rows.append({"host": h, "block": int(b), "arm": arm, **vals})
        pd.DataFrame(rows).to_csv(od / "composite_arm_values.csv", index=False)
        # trap summary over transition Closed16 windows and all modes residency
        trows = []
        rrows = []
        bands = []
        for arm in ("H100", "H5", "Original", "Sparse"):
            g = w[w.arm == arm]
            for m in ("B350", "B200", "Closed16"):
                gm = g[g["mode"] == m]
                h100 = gm[gm.actual_setting.astype(str).str.startswith("51000")]
                trows.append({"host": h, "track": "transition", "arm": arm, "mode": m, "windows": int(len(gm)),
                              "h100_target_windows": int((gm.target == "H100").sum()),
                              "h100_residency_windows": int(len(h100)),
                              "h100_residency_share": float(len(h100) / len(gm)) if len(gm) else float("nan"),
                              "median_active_frac_when_H100": float(h100.active_slot_frac.median()) if len(h100) else float("nan"),
                              "mean_active_frac_when_H100": float(h100.active_slot_frac.mean()) if len(h100) else float("nan"),
                              "median_slot_cv_when_H100": float(h100.slot_cv.median()) if len(h100) else float("nan"),
                              "median_sched_rps_when_H100": float(h100.sched_rps.median()) if len(h100) else float("nan")})
            # closed windows detail for adaptive arms
            if arm in ("Original", "Sparse"):
                cl = g[g["mode"] == "Closed16"]
                h100 = cl[cl.actual_setting.astype(str).str.startswith("51000")]
                trows.append({"host": h, "track": "transition", "arm": arm, "mode": "Closed16-H100-actual", "windows": int(len(cl)),
                              "h100_target_windows": int((cl.target == "H100").sum()),
                              "h100_residency_windows": int(len(h100)),
                              "h100_residency_share": float(len(h100) / len(cl)),
                              "median_active_frac_when_H100": float(h100.active_slot_frac.median()) if len(h100) else float("nan"),
                              "mean_active_frac_when_H100": float(h100.active_slot_frac.mean()) if len(h100) else float("nan"),
                              "median_slot_cv_when_H100": float(h100.slot_cv.median()) if len(h100) else float("nan"),
                              "median_sched_rps_when_H100": float(h100.sched_rps.median()) if len(h100) else float("nan")})
                # counts among actual H100 closed windows by occupancy band and inferred mode
                if len(h100):
                    bands.append({"host": h, "arm": arm, "windows_H100_actual": int(len(h100)),
                                  "frac_active_le_072": float((h100.active_slot_frac <= 0.72).mean()),
                                  "frac_active_072_085": float(((h100.active_slot_frac > 0.72) & (h100.active_slot_frac < 0.85)).mean()),
                                  "frac_active_ge_085": float((h100.active_slot_frac >= 0.85).mean()),
                                  "frac_inferred_burst": float((h100.inferred_mode == "burst").mean()),
                                  "frac_inferred_closed": float((h100.inferred_mode == "closed").mean()),
                                  "frac_sched_rps_ge_4200": float((h100.sched_rps >= 4200).mean()),
                                  "frac_target_H100": float((h100.target == "H100").mean()),
                                  "frac_target_H5": float((h100.target == "H5").mean()),
                                  "median_active_frac": float(h100.active_slot_frac.median()), "min_active_frac": float(h100.active_slot_frac.min()), "max_active_frac": float(h100.active_slot_frac.max()),
                                  "n_rollback_windows": int(h100.rollback.sum())})
                for b, gb in g.groupby("block"):
                    clb = gb[gb["mode"] == "Closed16"]
                    hh = clb[clb.actual_setting.astype(str).str.startswith("51000")]
                    rrows.append({"host": h, "block": int(b), "arm": arm, "closed_windows": int(len(clb)), "closed_h100_windows": int(len(hh)),
                                  "closed_h100_share": float(len(hh) / len(clb)),
                                  "closed_switches": int(((gb.switched == True) & (gb.shadow == False) & (gb["mode"] == "Closed16")).sum()),
                                  "closed_rollbacks": int(gb[gb["mode"] == "Closed16"].rollback.sum()),
                                  "all_writes": int(((gb.switched == True) & (gb.shadow == False)).sum()), "all_rollbacks": int(gb.rollback.sum()),
                                  "h100_target_share_all": float((gb.target == "H100").mean())})
        pd.DataFrame(trows).to_csv(od / "closed_trap_summary.csv", index=False)
        pd.DataFrame(bands).to_csv(od / "closed_h100_occupancy_bands.csv", index=False)
        pd.DataFrame(rrows).to_csv(od / "closed_residency_by_block.csv", index=False)
        print("insights written", h)


if __name__ == "__main__":
    main()