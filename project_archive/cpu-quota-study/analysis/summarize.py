#!/usr/bin/env python3
"""summarize.py -- grouped summary tables from a metrics CSV (markdown)."""
import csv
import sys
from collections import OrderedDict
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from stats import mean, median, bootstrap_ci


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    path = sys.argv[1]
    key = sys.argv[2] if len(sys.argv) > 2 else "case"
    rows = list(csv.DictReader(open(path)))
    g = OrderedDict()
    for r in rows:
        g.setdefault(r[key], []).append(r)
    cols = [("util", "使用率"), ("work_per_s", "吞吐/s"), ("gap_p50_us", "P50 µs"),
            ("gap_p99_us", "P99 µs"), ("gap_p999_us", "P99.9 µs"),
            ("gap_max_ms", "最大间隔 ms"), ("stall_max_ms", "最大停顿 ms"),
            ("stall_mean_ms", "平均停顿 ms"), ("stall_episodes", "停顿次数"),
            ("parent_throttled", "父限流次数"), ("child_throttled", "子限流次数"),
            ("first_stall_ms", "首次停顿 ms")]
    print("| %s | n | " % key + " | ".join(c[1] for c in cols) + " |")
    print("|" + "---|" * (len(cols) + 2))
    for k, rs in g.items():
        cells = [str(k), str(len(rs))]
        for key2, _ in cols:
            vals = [num(r.get(key2)) for r in rs]
            vals = [v for v in vals if v is not None]
            if not vals:
                cells.append("")
            elif key2 in ("util", "work_per_s"):
                if key2 == "work_per_s":
                    cells.append("%.1f" % (mean(vals) / 1e6))
                else:
                    cells.append("%.4f" % mean(vals))
            elif key2 in ("gap_p50_us", "gap_p99_us", "gap_p999_us"):
                cells.append("%.0f" % mean(vals))
            elif key2 in ("parent_throttled", "child_throttled", "stall_episodes"):
                cells.append("%.0f" % mean(vals))
            else:
                cells.append("%.2f" % mean(vals))
        print("| " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
