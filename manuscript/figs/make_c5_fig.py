#!/usr/bin/env python3
"""Phase-intervention figure (C5): same tenants, same duty, only the phase
arrangement changed. Reads research_data/phys8269_pilot/c5_*.jsonl.

Each run keeps the fleet, the duty cycle (20%/60 s) and the 8-core pool fixed and
changes only how many anti-phase groups the tenants are split into. Customer work
rate P5 (5th percentile across tenants, % of the solo baseline) is the bar; the
70% bar is the primary quality bar used throughout the paper.
"""
import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                    "research_data", "phys8269_pilot")
OUT = os.path.dirname(os.path.abspath(__file__))
BAR = 70.0

ORDER = ["c5_same_16", "c5_anti2_16", "c5_anti2_32", "c5_anti4_32", "c5_anti4_64"]
LABEL = {
    "c5_same_16": "16 tenants\n1 group",
    "c5_anti2_16": "16 tenants\n2 groups",
    "c5_anti2_32": "32 tenants\n2 groups",
    "c5_anti4_32": "32 tenants\n4 groups",
    "c5_anti4_64": "64 tenants\n4 groups",
}


def load():
    runs = {}
    for path in sorted(glob.glob(os.path.join(BASE, "c5_*.jsonl"))):
        with open(path) as fh:
            for line in fh:
                rec = json.loads(line)
                runs[rec["round"]] = rec
    return runs


def main():
    runs = load()
    rows = [runs[k] for k in ORDER if k in runs]
    labels = [LABEL[r["round"]] for r in rows]
    p5 = [r["p5_pct"] for r in rows]
    p50 = [r["p50_pct"] for r in rows]

    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    x = range(len(rows))
    w = 0.38
    colors = ["#2e7d32" if v >= BAR else "#c0392b" for v in p5]
    ax.bar([i - w / 2 for i in x], p5, width=w, color=colors, label="customer P5")
    ax.bar([i + w / 2 for i in x], p50, width=w, color="#9e9e9e", alpha=0.75,
           label="customer P50")
    for i, v in enumerate(p5):
        ax.text(i - w / 2, v + 2, "%.0f%%" % v, ha="center", fontsize=8)
    ax.axhline(BAR, color="black", linestyle="--", linewidth=1)
    ax.text(len(rows) - 0.45, BAR + 2, "70% bar", fontsize=7.5, ha="right")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("customer work rate (% of solo)", fontsize=9)
    ax.set_ylim(0, 118)
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=7.5, loc="lower left", ncol=2, framealpha=0.95)

    # the two doublings, annotated on the pairs that differ only in grouping
    for a, b, txt in ((0, 1, "x2.0"), (2, 3, "x2.0")):
        if a < len(rows) and b < len(rows):
            ax.annotate("", xy=(b - w / 2, p5[b] + 12), xytext=(a - w / 2, p5[a] + 12),
                        arrowprops=dict(arrowstyle="->", color="#1c3a5e", lw=1.1))
            ax.text((a + b) / 2 - w / 2, p5[b] + 15, txt, ha="center", fontsize=8,
                    color="#1c3a5e", fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_c5_intervention.png"), dpi=400)
    plt.close(fig)
    print("fig_c5 ok")


if __name__ == "__main__":
    main()
