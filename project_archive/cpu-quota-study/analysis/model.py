#!/usr/bin/env python3
"""model.py -- discrete-time reconstruction of the two-level CPU-quota model.

Parameters from the task statement:
  parent: period 100 ms, quota 50 ms, refills at t = 0, 100, 200, ...
  child : period  50 ms, quota 25 ms, refills at t = 25, 75, 125, ...
  1 ms steps, one core, one thread, both budgets are charged by the same
  executing millisecond, execution stops as soon as either budget hits 0,
  and a refill resets the budget to the full quota (leftovers do not
  accumulate).  Refills continue on the same grid before t = 0, otherwise
  the pre-history would be meaningless.

The statement reports a history dependence (25 ms stall after running,
50 ms after idling 25 ms, both at 50% utilisation).  This script rebuilds
the model from the stated parameters and reports what it actually does,
including the sensitivity to the assumption that matters most: the phase
of the child refill relative to the parent refill.
"""
import json
import os

P_QUOTA, P_PERIOD, P_PHASE = 50, 100, 0
C_QUOTA, C_PERIOD, C_PHASE = 25, 50, 25


def simulate(start=-3000, end=3000, p_phase=P_PHASE, c_phase=C_PHASE,
             idle_from=None, p0=P_QUOTA, c0=C_QUOTA):
    pb, cb = p0, c0
    states = []
    for t in range(start, end):
        if (t - p_phase) % P_PERIOD == 0:
            pb = P_QUOTA
        if (t - c_phase) % C_PERIOD == 0:
            cb = C_QUOTA
        run = pb > 0 and cb > 0
        if idle_from is not None and idle_from <= t < 0:
            run = False
        if run:
            pb -= 1
            cb -= 1
        states.append((t, run, pb, cb))
    return states


def stalls(states, lo, hi):
    out, cur, st = [], 0, None
    for t, r, _, _ in states:
        if not (lo <= t < hi):
            continue
        if not r:
            if cur == 0:
                st = t
            cur += 1
        elif cur:
            out.append((st, cur))
            cur = 0
    if cur:
        out.append((st, cur))
    return out


def stats(states, lo=0, hi=3000):
    st = stalls(states, lo, hi)
    run = sum(1 for t, r, _, _ in states if lo <= t < hi and r)
    return {"max_stall_ms": max([d for _, d in st], default=0),
            "stall_lengths_ms": sorted(set(d for _, d in st)),
            "n_stalls": len(st),
            "utilisation": run / (hi - lo),
            "first_stalls": st[:8]}


def main():
    out = {}
    st_run = simulate(idle_from=None)
    st_idle = simulate(idle_from=-25)
    out["stated_params_run_25ms"] = stats(st_run)
    out["stated_params_idle_25ms"] = stats(st_idle)

    # what actually drives the difference: relative refill phase
    sens = []
    for cph in range(0, 100):
        st = simulate(c_phase=cph)
        sens.append({"child_phase_ms": cph, **stats(st, 0, 3000)})
    out["child_phase_sensitivity"] = sens

    # cold starts at the measurement boundary
    out["cold_start_full_budgets"] = stats(simulate(start=0, end=3000), 0, 3000)
    out["cold_start_empty_budgets"] = stats(simulate(start=0, end=3000, p0=0, c0=0), 0, 3000)
    # timers re-anchored together at the measurement start (what Linux does
    # after an idle cgroup lets its period timers go inactive)
    out["reanchor_child_aligned"] = stats(simulate(c_phase=0), 0, 3000)
    out["reanchor_child_offset_25"] = stats(simulate(c_phase=25), 0, 3000)

    # observer window start: same orbit, different window alignment
    win = []
    for phi in range(0, 100):
        st = simulate(start=-300, end=1500)
        win.append({"window_start_ms": phi, **stats(st, phi, phi + 1000)})
    out["window_start_sensitivity"] = win

    here = os.path.dirname(os.path.abspath(__file__))
    dest = os.path.join(here, "..", "data", "processed", "model_results.json")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    json.dump(out, open(dest, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if not isinstance(v, list)}, indent=1))


if __name__ == "__main__":
    main()
