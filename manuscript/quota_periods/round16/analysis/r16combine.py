#!/usr/bin/env python3
"""Combine two host primary transition rows and apply Holm across the two predeclared host comparisons."""
import csv, json, sys
from pathlib import Path
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
rows = []
for h in ("LEC-069", "LEC-058"):
    p = root / "data" / h / "paired_transition.csv"
    for r in csv.DictReader(open(p)):
        if r["contrast"] == "Sparse/H100" and r["mode"] == "COMPOSITE" and r["metric"] == "p99":
            rows.append(r)
for r in rows:
    r["host"] = r["host"]
ps = [float(r["signflip_p_two_sided"]) for r in rows]
m = len(ps)
order = sorted(range(m), key=lambda i: ps[i])
adj = [0.0] * m
run = 0.0
for rank, i in enumerate(order):
    val = min(1.0, (m - rank) * ps[i])
    run = max(run, val)
    adj[i] = run
fields = ["host", "contrast", "mode", "metric", "n_blocks", "geo_mean_ratio", "ci95_lo", "ci95_hi", "median_ratio", "iqr", "improved_blocks", "worsened_blocks", "worst_block", "worst_ratio", "best_block", "best_ratio", "signflip_p_two_sided", "signflip_p_one_sided_improve", "holm_adj_p_two_hosts", "per_block_ratios"]
out = []
for r, a in zip(rows, adj):
    d = {k: r.get(k, "") for k in fields}
    d["holm_adj_p_two_hosts"] = "%.6f" % a
    out.append(d)
(root / "data" / "combined").mkdir(parents=True, exist_ok=True)
with open(root / "data" / "combined" / "primary_twohost.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(out)
print(json.dumps(out, indent=1))
