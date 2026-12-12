#!/usr/bin/env python3
"""Phase-intervention figure (C5): same tenants, same duty, only the phase
arrangement changed.

Reads the five single-record runs research_data/phys8269_pilot/c5_c5_*.jsonl
(c5_same_16, c5_anti2_16, c5_anti2_32, c5_anti4_32, c5_anti4_64).  Every run
keeps the fleet subset, the duty cycle (20% / 60 s) and the 8-core tenant pool
fixed and changes only how many anti-phase groups the tenants are split into
(work-window offsets 0/30 s for two groups, 0/15/30/45 s for four groups).

Definitions (all numbers recomputed from the raw per-VM fields, never from the
stored aggregates):
  P5 / P50   percentile / median of the per-tenant peak work rate, normalised
             by BASE_RATE (solo single-core baseline, 25.9 M it/s).  P5 uses
             the paper's lower-tail index int(0.05*(n-1)) exactly as tb_c5.py.
  capacity   N * P5/100, i.e. the number of full-rate tenant-equivalents the
             8-core pool actually delivers at the measured customer bar.

Panel (a): customer P5/P50 bars with the 70% primary bar.
Panel (b): delivered capacity against the number of anti-phase groups k; points
sit on capacity = k * C (C = 8 pool cores), and group size only moves the
per-tenant rate, not the capacity.

Run:  /usr/bin/python3 manuscript/figs/make_c5_fig.py
Output: manuscript/figs/fig_c5_intervention.png (400 dpi).
"""
from __future__ import annotations

import glob
import json
import os
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                    "research_data", "phys8269_pilot")
OUT = os.path.dirname(os.path.abspath(__file__))
BASE_RATE = 25.9e6          # solo single-core baseline (iterations/s)
POOL_CORES = 8              # tenant-pool size (cores 8-15)
BAR = 70.0                  # primary customer bar: P5 >= 70% of solo
GROUPS_IN_DATA_GLOB = "c5_c5_*.jsonl"

ORDER = ["c5_same_16", "c5_anti2_16", "c5_anti2_32", "c5_anti4_32", "c5_anti4_64"]
LABEL = {
    "c5_same_16": "16 tenants\n1 group",
    "c5_anti2_16": "16 tenants\n2 groups",
    "c5_anti2_32": "32 tenants\n2 groups",
    "c5_anti4_32": "32 tenants\n4 groups",
    "c5_anti4_64": "64 tenants\n4 groups",
}


def load():
    """One record per configuration; stop loudly if a file is missing/empty."""
    runs = {}
    for path in sorted(glob.glob(os.path.join(BASE, GROUPS_IN_DATA_GLOB))):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                runs[rec["round"]] = rec
    missing = [k for k in ORDER if k not in runs]
    if missing:
        raise SystemExit("missing C5 runs: %s (looked in %s)" % (missing, BASE))
    return runs


def stats(rec):
    """Recompute exact P5/P50 from the raw per-VM peak rates and cross-check."""
    vals = sorted(v["max_rate"] / BASE_RATE * 100.0 for v in rec["per_vm"].values())
    n = len(vals)
    p5 = vals[int(0.05 * (n - 1))]      # same lower-tail index as tools/tb_c5.py
    p50 = statistics.median(vals)
    # The stored aggregates must agree with the recomputation.
    for key, val in (("p5_pct", p5), ("p50_pct", p50)):
        if abs(rec[key] - val) > 1e-6:
            raise SystemExit("%s: stored %s=%.6f != recomputed %.6f"
                             % (rec["round"], key, rec[key], val))
    groups = rec["groups"]
    k = len(groups)
    gsize = groups[0]["count"]
    if any(g["count"] != gsize for g in groups):
        raise SystemExit("%s: unequal group sizes" % rec["round"])
    busy = [x["busy"] for x in rec["busy"] if x["busy"] is not None]
    return {
        "round": rec["round"],
        "n": n,
        "k": k,
        "g": gsize,
        "total": rec["total"],
        "p5": p5,
        "p50": p50,
        "capacity": rec["total"] * p5 / 100.0,
        "busy_mean": statistics.mean(busy),
        "http_p99": rec["http_p99"],
    }


def window_check(rec):
    """Robust phase validation: every sampled active phase lies inside the
    nominal 12 s work window of its own group."""
    groups = rec["groups"]
    vmids = sorted(rec["per_vm"], key=int)
    inside = total = 0
    idx = 0
    for g in groups:
        off = g["offset"]
        for vmid in vmids[idx:idx + g["count"]]:
            phases = rec["per_vm"][vmid]["active_phases"]
            total += 1
            if phases and all(((p - off) % 60.0) <= 12.0 for p in phases):
                inside += 1
        idx += g["count"]
    return inside, total


def main():
    runs = load()
    rows = [stats(runs[k]) for k in ORDER]

    print("C5 phase-arrangement runs (recomputed from per-VM fields)")
    print("%-14s %2s %2s %3s %7s %7s %7s %7s %7s"
          % ("round", "n", "k", "g", "P5%", "P50%", "capacity", "busy%", "http"))
    for r in rows:
        print("%-14s %2d %2d %3d %7.2f %7.2f %7.2f %7.1f %7.3f"
              % (r["round"], r["n"], r["k"], r["g"], r["p5"], r["p50"],
                 r["capacity"], r["busy_mean"], r["http_p99"]))
    tot_inside = 0
    tot_vms = 0
    for key in ORDER:
        a, b = window_check(runs[key])
        tot_inside += a
        tot_vms += b
    print("active samples inside the nominal 12 s window: %d/%d VM series"
          % (tot_inside, tot_vms))

    fig = plt.figure(figsize=(10.5, 3.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.55, 1.0], wspace=0.30)
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    # ---------------------------------------------------------------- panel (a)
    xpos = [0.0, 1.0, 2.45, 3.45, 4.90]     # extra gaps between tenant families
    w = 0.34
    p5 = [r["p5"] for r in rows]
    p50 = [r["p50"] for r in rows]
    colors = ["#2e7d32" if v >= BAR else "#c0392b" for v in p5]
    ax.bar([x - 0.19 for x in xpos], p5, width=w, color=colors, zorder=3,
           label="customer P5")
    ax.bar([x + 0.19 for x in xpos], p50, width=w, color="#9e9e9e", alpha=0.75,
           zorder=3, label="customer P50")
    for x, vp5 in zip(xpos, p5):
        ax.text(x - 0.19, vp5 + 2.5, "%.0f%%" % vp5, ha="center", fontsize=8.5)
    ax.axhline(BAR, color="black", linestyle="--", linewidth=1.0, zorder=4)
    ax.text(4.98, BAR + 2.5, "70% bar", fontsize=8, ha="right")
    ax.set_xticks(xpos)
    ax.set_xticklabels([LABEL[r["round"]] for r in rows], fontsize=8.5)
    ax.set_ylabel("customer work rate (% of solo)", fontsize=9.5)
    ax.set_ylim(0, 118)
    ax.set_xlim(-0.75, 5.45)
    ax.grid(alpha=0.3, axis="y", zorder=0)
    from matplotlib.patches import Patch
    handles = [Patch(color="#2e7d32", label="customer P5 $\\geq$ 70%%"),
               Patch(color="#c0392b", label="customer P5 < 70%%"),
               Patch(color="#9e9e9e", alpha=0.75, label="customer P50")]
    ax.legend(handles=handles, fontsize=7.5, loc="upper left", ncol=3,
              framealpha=0.95, borderpad=0.4, handlelength=1.2,
              columnspacing=1.2, handletextpad=0.5)
    ax.text(-0.095, 1.02, "(a)", transform=ax.transAxes, fontsize=11,
            fontweight="bold")

    # ---------------------------------------------------------------- panel (b)
    ax2.plot([1, 4], [POOL_CORES, 4 * POOL_CORES], "--", color="#555555",
             linewidth=1.1, zorder=2)
    jitter = {8: -0.075, 16: 0.075}
    for r in rows:
        x = r["k"] + jitter[r["g"]]
        marker = "o" if r["g"] == 8 else "s"
        ax2.scatter([x], [r["capacity"]], marker=marker, s=46, zorder=5,
                    facecolor="#1c3a5e", edgecolor="white", linewidth=0.8)
        if r["k"] == 1:
            off, ha = (-9, 0), "right"     # keep clear of the rising ladder line
        elif r["g"] == 8:
            off, ha = (0, 8), "center"
        else:
            off, ha = (0, -12), "center"
        ax2.annotate("%.1f" % r["capacity"], (x, r["capacity"]),
                     textcoords="offset points", xytext=off, ha=ha,
                     va="center", fontsize=8)
    ax2.set_xticks([1, 2, 4])
    ax2.set_xlim(0.65, 4.35)
    ax2.set_ylim(0, 37)
    ax2.set_yticks([0, 8, 16, 24, 32])
    ax2.set_xlabel("number of anti-phase groups k", fontsize=9.5)
    ax2.set_ylabel("delivered capacity\n(full-rate tenant-equivalents)",
                   fontsize=9.5)
    ax2.grid(alpha=0.3, zorder=0)
    from matplotlib.lines import Line2D
    handles2 = [
        Line2D([], [], color="#555555", linestyle="--", linewidth=1.1,
               label="capacity = k × C  (C = 8 cores)"),
        Line2D([], [], color="#1c3a5e", marker="o", linestyle="none",
               markersize=6, label="group size 8 (= C)"),
        Line2D([], [], color="#1c3a5e", marker="s", linestyle="none",
               markersize=6, label="group size 16 (> C)"),
    ]
    ax2.legend(handles=handles2, loc="lower right", fontsize=7.5,
               framealpha=0.95, handletextpad=0.5, borderpad=0.4,
               labelspacing=0.45)
    ax2.text(-0.14, 1.02, "(b)", transform=ax2.transAxes, fontsize=11,
             fontweight="bold")

    fig.subplots_adjust(left=0.055, right=0.985, top=0.94, bottom=0.15)
    out = os.path.join(OUT, "fig_c5_intervention.png")
    fig.savefig(out, dpi=400)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
