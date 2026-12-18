#!/usr/bin/env python3
"""Direct CPU microbenchmark of the passive online Meter (monitoring CPU cost).
Pure local CPU calibration, not a service/experiment measurement."""
import argparse, json, time
from online_meter import Meter
from policy import Policy

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", type=int, default=2000000)
    ap.add_argument("--steps", type=int, default=200000)
    ap.add_argument("--out", type=str, default="")
    a = ap.parse_args()
    m = Meter(start=0)
    emitted = 0
    t0 = time.thread_time_ns()
    for i in range(a.events):
        t_us = i * 50
        delta = 1 if i % 2 == 0 else -1
        emitted += len(m.event(t_us, delta))
    cpu_event = time.thread_time_ns() - t0
    assert m.pending == 0
    # advance with no events (timer purge path), measure separately
    m2 = Meter(start=0)
    n_adv = 200000
    t0 = time.thread_time_ns()
    for g in range(n_adv):
        m2.advance((g + 1) * 400000)
    cpu_adv = time.thread_time_ns() - t0
    # policy decision cost on varied synthetic completed-window features (no labels)
    p = Policy("busy_only", threshold=.95)
    t0 = time.thread_time_ns()
    for i in range(a.steps):
        rate = 2500.0 + (i % 1000)
        active = (i % 100) / 100.0
        cv = 0.5 + (i % 50) / 100.0
        busy = (i % 101) / 100.0
        p.step(rate, active, cv, busy, i % 2 == 0)
    cpu_pol = time.thread_time_ns() - t0
    out = {
        "events": a.events, "event_cpu_ns": cpu_event, "ns_per_event": cpu_event / a.events, "windows_emitted": emitted,
        "advance_calls": n_adv, "advance_cpu_ns": cpu_adv, "ns_per_advance": cpu_adv / n_adv,
        "policy_steps": a.steps, "policy_cpu_ns": cpu_pol, "ns_per_policy_step": cpu_pol / a.steps,
    }
    print(json.dumps(out, sort_keys=True))
    if a.out:
        open(a.out, "w").write(json.dumps(out, sort_keys=True) + "\n")

if __name__ == "__main__":
    main()
