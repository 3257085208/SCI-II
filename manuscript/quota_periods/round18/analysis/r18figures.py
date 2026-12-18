#!/usr/bin/env python3
"""Round 18 figures (SVG+PDF) from data/ CSVs."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLS = {"H5": "#555555", "H100": "#c44d11", "Original": "#155980", "Sparse": "#197452", "busy_only": "#7a3e9d"}
plt.rcParams.update({"svg.fonttype": "none", "font.family": "DejaVu Sans", "pdf.fonttype": 42, "font.size": 8})

def save(fig, out, name):
    out.mkdir(parents=True, exist_ok=True)
    for fmt in ("svg", "pdf"): fig.savefig(out / (name + "." + fmt), bbox_inches="tight")
    plt.close(fig)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--nodes", default="LEC-069,LEC-058")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    root = a.root; nodes = [x.strip() for x in a.nodes.split(",") if x.strip()]
    data = root / "data"; out = a.out; out.mkdir(parents=True, exist_ok=True)
    summary = __import__("json").loads((data / "stats_summary.json").read_text())
    # Fig1 primary block ratios busy_only/Original G4 p99
    fig, axes = plt.subplots(len(nodes), 1, figsize=(7.4, 3.6 * len(nodes)), layout="constrained")
    if len(nodes) == 1: axes = [axes]
    for ax, node in zip(axes, nodes):
        cm = pd.read_csv(data / node / "arm_block_metrics.csv")
        p = cm.pivot(index="block", columns="arm", values="G4_p99").sort_index()
        r = (p["busy_only"] / p["Original"]).values
        info = summary["nodes"][node]["primary_busy_only_vs_Original_G4_p99"]
        ax.axhline(1.0, color="#333333", ls="--", lw=1)
        ax.axhline(info["geo_mean_ratio"], color="#7a3e9d", lw=1.5, label="estimate %.3f" % info["geo_mean_ratio"])
        ax.fill_between([-0.5, len(r) - 0.5], info["ci95_lo"], info["ci95_hi"], color="#7a3e9d", alpha=.12, label="95%% CI [%.3f, %.3f]" % (info["ci95_lo"], info["ci95_hi"]))
        ax.scatter(np.arange(len(r)), r, color=["#197452" if x < 1 else "#c44d11" for x in r], s=22, zorder=3)
        ax.set_xticks(range(len(r))); ax.set_xticklabels(["b%d" % i for i in range(len(r))])
        ax.set_yscale("log"); ax.set_ylabel("G4 p99 ratio busy_only / Original")
        ax.set_title("%s primary (20 paired blocks; %.1f%% improved; upper 95%% %.3f %s 1)" % (node, 100 * info["improved_blocks"] / info["n_blocks"], info["ci95_hi"], "<" if info["ci95_hi"] < 1 else ">="))
        ax.legend(loc="best", fontsize=7); ax.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig1_primary_block_ratios")
    # Fig2 busy_only ratios to all baselines by stage
    fig, axes = plt.subplots(1, len(nodes), figsize=(5.2 * len(nodes), 3.6), layout="constrained", sharey=True)
    if len(nodes) == 1: axes = [axes]
    for ax, node in zip(axes, nodes):
        st = pd.read_csv(data / node / "stage_p99_summary.csv")
        labels = ["B350", "B200", "Closed16"]
        x = np.arange(3)
        for base in ["H5", "H100", "Original", "Sparse"]:
            g = st[st["arm"] == "busy_only/" + base].set_index("mode").reindex(["B350","B200","Closed16"]).reset_index()
            ax.plot(x, g["geo_mean_ratio"], marker="o", color=COLS[base], label="busy_only/" + base)
            ax.fill_between(x, g["ci95_lo"], g["ci95_hi"], color=COLS[base], alpha=.08)
        ax.axhline(1.0, color="#333", ls="--", lw=.9)
        ax.set_xticks(x); ax.set_xticklabels(labels, rotation=15)
        ax.set_yscale("log"); ax.set_title(node + ": per-stage p99 ratio")
        ax.set_ylabel("geometric mean ratio across blocks"); ax.legend(fontsize=7); ax.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig2_stage_ratios_vs_baselines")
    # Fig3 closed-loop NI vs H5
    fig, axes = plt.subplots(1, len(nodes), figsize=(5.0 * len(nodes), 3.4), layout="constrained")
    if len(nodes) == 1: axes = [axes]
    for ax, node in zip(axes, nodes):
        rt = pd.read_csv(data / node / "ratio_bootstrap.csv")
        cp = rt[(rt.contrast == "busy_only/H5") & (rt.metric == "Gc_closed_p99")].iloc[0]
        cr = rt[(rt.contrast == "busy_only/H5") & (rt.metric == "Gc_closed_rate")].iloc[0]
        bars = [0, 1]; ax.axhline(1.0, color="#333", ls="--", lw=.9)
        ax.errorbar([0], [cp.geo_mean_ratio], yerr=[[cp.geo_mean_ratio - cp.ci95_lo], [cp.ci95_hi - cp.geo_mean_ratio]], fmt="o", color="#7a3e9d", capsize=4, label="closed p99 ratio (95% CI)")
        ax.scatter([0], [cp.upper95_one_sided], marker="^", color="#c44d11", label="one-sided 95%% upper %.3f (limit 1.05)" % cp.upper95_one_sided)
        ax.errorbar([1], [cr.geo_mean_ratio], yerr=[[cr.geo_mean_ratio - cr.ci95_lo], [cr.ci95_hi - cr.geo_mean_ratio]], fmt="o", color="#197452", capsize=4, label="closed completion-rate ratio (95% CI)")
        ax.scatter([1], [cr.lower95_one_sided], marker="v", color="#155980", label="one-sided 95%% lower %.3f (limit 0.98)" % cr.lower95_one_sided)
        ax.axhline(1.05, color="#c44d11", ls=":", lw=1); ax.axhline(0.98, color="#155980", ls=":", lw=1)
        ax.set_xlim(-.6, 1.6); ax.set_xticks(bars); ax.set_xticklabels(["Closed16\np99 ratio", "Closed16\ncompletion-rate ratio"])
        ax.set_yscale("log"); ax.set_title(node + ": busy_only vs H5 non-inferiority"); ax.legend(fontsize=6.5, loc="best"); ax.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig3_closed_noninf_vs_H5")
    # Fig4 recovery of Closed16 H100 entry / ever
    fig, axes = plt.subplots(1, len(nodes), figsize=(5.0 * len(nodes), 3.3), layout="constrained")
    if len(nodes) == 1: axes = [axes]
    for ax, node in zip(axes, nodes):
        rs = pd.read_csv(data / node / "recovery_summary.csv")
        arms = [x for x in ["Original", "Sparse", "busy_only", "H100"] if x in set(rs["arm"])] or list(rs["arm"])
        rs = rs.set_index("arm").reindex(arms).reset_index()
        x = np.arange(len(arms)); w = .36
        ax.bar(x - w/2, rs["entered_H100_n"].fillna(0), w, label="entered Closed16 at H100", color="#c44d11", alpha=.75)
        ax.bar(x + w/2, rs["entered_H100_unrecovered_n"].fillna(0), w, label="entered H100, unrecovered", color="#333333")
        for i, r in rs.iterrows():
            if r["entered_H100_n"] > 0: ax.text(i, max(r["entered_H100_n"], r["entered_H100_unrecovered_n"]) + .4, "rec %.0f%%, med %.2fs" % (100 * (1 - r["unrecovered_prop_entry"]), r["entry_switchback_median_s"] if pd.notna(r["entry_switchback_median_s"]) else float("nan")), ha="center", fontsize=6.5)
        ax.set_xticks(x); ax.set_xticklabels(arms); ax.set_ylabel("Closed16 stages"); ax.set_title(node + ": closed-stage H100 entry and recovery")
        ax.legend(fontsize=7); ax.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig4_closed_recovery")
    # Fig5 CPU and late
    fig, axes = plt.subplots(1, 2 * len(nodes), figsize=(3.9 * 2 * len(nodes), 3.4), layout="constrained")
    for j, node in enumerate(nodes):
        ax = axes[2 * j]; cpu = pd.read_csv(data / node / "cpu_summary.csv")
        x = np.arange(len(cpu)); w = .38
        ax.bar(x - w/2, cpu["thread_cpu_s_mean"], w, label="driver thread CPU s", color="#155980")
        ax.bar(x + w/2, cpu["redis_cpu_s_mean"], w, label="Redis CPU s", color="#c44d11")
        ax.set_xticks(x); ax.set_xticklabels(cpu["arm"], rotation=20); ax.set_ylabel("seconds per arm-run"); ax.set_title(node + ": measured CPU (5 s warm + 224 s)")
        ax.legend(fontsize=7); ax.spines[["right", "top"]].set_visible(False)
        ax2 = axes[2 * j + 1]; late = pd.read_csv(data / node / "late_summary.csv"); mode_order = ["B350", "Closed16", "B200"]
        arms = list(dict.fromkeys(late["arm"])); g = late.groupby("arm")[["late_replies", "total_requests"]].sum().reindex(arms)
        vals = (g["late_replies"] / g["total_requests"].clip(lower=1) * 1e6).values
        ax2.bar(np.arange(len(arms)), vals, color=[COLS.get(str(a), "#777") for a in arms])
        ax2.set_xticks(np.arange(len(arms))); ax2.set_xticklabels(arms, rotation=20); ax2.set_ylabel("late (>250 ms) per million requests")
        ax2.set_title(node + ": late replies across four stages"); ax2.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig5_cpu_late")
    # Fig6 switches and rollbacks by arm
    fig, axes = plt.subplots(1, len(nodes), figsize=(5.0 * len(nodes), 3.3), layout="constrained")
    if len(nodes) == 1: axes = [axes]
    for ax, node in zip(axes, nodes):
        sws = pd.read_csv(data / node / "switches.csv")
        arms = [a for a in ["Original", "Sparse", "busy_only"] if a in set(sws["arm"])]
        x = np.arange(len(arms)); w = .36
        tot = [int((sws["arm"] == a).sum()) for a in arms]
        rb = [int(((sws["arm"] == a) & (sws["rollback"].astype(str).str.lower() == "true")).sum()) for a in arms]
        ax.bar(x - w/2, tot, w, label="writes (20 blocks)", color="#155980"); ax.bar(x + w/2, rb, w, label="H100->H5 rollbacks", color="#c44d11")
        ax.set_xticks(x); ax.set_xticklabels(arms); ax.set_title(node + ": actual live switches"); ax.legend(fontsize=7); ax.spines[["right", "top"]].set_visible(False)
    save(fig, out, "R18_Fig6_switches_rollbacks")
    print("figures written", out)

if __name__ == "__main__":
    main()