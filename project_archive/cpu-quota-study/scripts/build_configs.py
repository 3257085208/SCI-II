#!/usr/bin/env python3
"""build_configs.py -- generate the experiment plans (JSON) deterministically."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "..", "configs")
D_PARENT = "50000 100000"
D_CHILD = "25000 50000"


def write(name, obj):
    path = os.path.join(CFG, name + ".json")
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)
        f.write("\n")
    print("wrote", path, len(obj["cases"]), "cases")


def phase4():
    cases = []
    # (a) pre-measurement idle sweep, configuration D
    for idle in [0, 1, 2, 5, 10, 15, 20, 23, 24, 25, 26, 27, 30, 40, 50, 75, 100, 200]:
        cases.append({"case": "idle%03d" % idle, "parent_max": D_PARENT,
                      "child_max": D_CHILD, "warmup_ms": 3000, "idle_ms": idle,
                      "measure_ms": 5000, "mode": "idle"})
    # (b) history behaviours
    cases += [
        {"case": "H1_direct_continuous", "parent_max": D_PARENT, "child_max": D_CHILD,
         "warmup_ms": 3000, "idle_ms": 0, "measure_ms": 5000, "mode": "direct"},
        {"case": "H2_run_then_idle10", "parent_max": D_PARENT, "child_max": D_CHILD,
         "warmup_ms": 3000, "idle_ms": 10, "measure_ms": 5000, "mode": "idle"},
        {"case": "H3_idle3s_then_run", "parent_max": D_PARENT, "child_max": D_CHILD,
         "warmup_ms": 0, "idle_ms": 3000, "measure_ms": 5000, "mode": "idle"},
        {"case": "H4_bursty_then_continuous", "parent_max": D_PARENT, "child_max": D_CHILD,
         "warmup_ms": 3000, "idle_ms": 0, "measure_ms": 5000, "mode": "bursty",
         "burst_on_ms": 10, "burst_off_ms": 10},
        {"case": "H5_pause_one_parent_period", "parent_max": D_PARENT, "child_max": D_CHILD,
         "warmup_ms": 3000, "idle_ms": 100, "measure_ms": 5000, "mode": "idle"},
    ]
    write("phase4_history", {"name": "history", "seed": 424242, "cpu": 0,
                              "monitor_cpu": 1, "repeat": 1, "cases": cases})


def phase5():
    cases = []
    for period in [10, 20, 25, 30, 40, 49, 50, 51, 60, 75, 80, 90, 98, 99, 100,
                   101, 102, 110, 125, 150, 200]:
        quota = period * 1000 // 2
        cases.append({"case": "cyc%03d" % period, "parent_max": "50000 100000",
                      "child_max": "%d %d" % (quota, period * 1000),
                      "warmup_ms": 3000, "idle_ms": 0, "measure_ms": 5000,
                      "mode": "direct"})
    write("phase5_cycles", {"name": "cycles", "seed": 909090, "cpu": 0,
                             "monitor_cpu": 1, "repeat": 3, "cases": cases})


def phase6():
    """Verification batch: >=20 independent repetitions per candidate condition."""
    cases = []
    for idle in [0, 25, 50]:
        for i in range(20):
            cases.append({"case": "D_idle%03d" % idle, "parent_max": D_PARENT,
                          "child_max": D_CHILD, "warmup_ms": 3000, "idle_ms": idle,
                          "measure_ms": 5000, "mode": "idle"})
    for i in range(20):
        cases.append({"case": "B_direct", "parent_max": "50000 100000",
                      "child_max": "max 100000", "warmup_ms": 3000, "idle_ms": 0,
                      "measure_ms": 5000, "mode": "direct"})
    write("phase6_verify", {"name": "verify", "seed": 13579, "cpu": 0,
                            "monitor_cpu": 1, "repeat": 1, "cases": cases})
    # phase-control probe: does the warmup length decide the refill phase?
    cases = []
    for w in [3000, 3025, 3050, 3075, 3100]:
        for i in range(4):
            cases.append({"case": "w%d" % w, "parent_max": D_PARENT,
                          "child_max": D_CHILD, "warmup_ms": w, "idle_ms": 0,
                          "measure_ms": 2000, "mode": "direct"})
    write("phase6_probe", {"name": "probe", "seed": 24680, "cpu": 0,
                           "monitor_cpu": 1, "repeat": 1, "cases": cases})


if __name__ == "__main__":
    phase4()
    phase5()
    phase6()
