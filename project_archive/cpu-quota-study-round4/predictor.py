#!/usr/bin/env python3
"""predictor.py -- FROZEN prospective phase predictor (round 4).

Rule (frozen before the experiment):
  * estimate the parent and child budget-period phase from nr_periods increments
    observed during 500-2800 ms of warm-up;
  * circular mean at a 50 ms period, phases in ms;
  * delta = (parent_phase - child_phase) mod 50;
  * 10 <= delta <= 30  -> HIGH_STALL, otherwise LOW_STALL;
  * fewer than MIN_EVENTS events at either level -> UNAVAILABLE.

The module never opens workload files; it only consumes counter samples that the
controller passes in, and it only keeps samples with t <= WINDOW_END_MS.
"""
import hashlib
import math
import os

VERSION = '1.0'
WINDOW_START_MS = 500.0
WINDOW_END_MS = 2800.0
PERIOD_MS = 50.0
LO_MS = 10.0
HI_MS = 30.0
MIN_EVENTS = 8


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def circular_phase(times_ms, period_ms=PERIOD_MS):
    n = len(times_ms)
    if n == 0:
        return None, 0.0
    twopi = 2.0 * math.pi
    s = sum(math.sin(twopi * t / period_ms) for t in times_ms)
    c = sum(math.cos(twopi * t / period_ms) for t in times_ms)
    r = math.hypot(s, c) / n
    ang = math.atan2(s, c)
    if ang < 0:
        ang += twopi
    return ang * period_ms / twopi, r


def events_from_samples(samples, level):
    """samples: list of dicts with t_before_ns, t_parent_ns, t_child_ns and
    p_periods/c_periods.  Returns (times_ms, n_pairs) using only t <= WINDOW_END."""
    times = []
    prev = None
    for s in samples:
        t_mid = (s['t_before_ns'] + s['t_child_ns']) / 2.0 / 1e6
        if t_mid > WINDOW_END_MS:
            break
        if prev is not None:
            t_start = prev['t_before_ns'] if level == 'parent' else prev['t_parent_ns']
            t_stop = s['t_parent_ns'] if level == 'parent' else s['t_child_ns']
            delta = s['p_periods' if level == 'parent' else 'c_periods'] - prev['p_periods' if level == 'parent' else 'c_periods']
            if delta == 1:
                t_ms = (t_start + t_stop) / 2.0 / 1e6
                if WINDOW_START_MS <= t_ms <= WINDOW_END_MS:
                    times.append(t_ms)
        prev = s
    return times


def predict(samples, meta):
    parent_times = events_from_samples(samples, 'parent')
    child_times = events_from_samples(samples, 'child')
    pp, rp = circular_phase(parent_times)
    cp, rc = circular_phase(child_times)
    rec = {
        'run_id': meta.get('run_id'),
        'case': meta.get('case'),
        'parent_max': meta.get('parent_max'),
        'child_max': meta.get('child_max'),
        'warmup_start_mono_ns': meta.get('mono_start_ns'),
        'data_cutoff_mono_ns': meta.get('cutoff_mono_ns'),
        'parent_phase_ms': None if pp is None else round(pp, 4),
        'child_phase_ms': None if cp is None else round(cp, 4),
        'delta_phase_ms': None,
        'concentration_parent': round(rp, 4),
        'concentration_child': round(rc, 4),
        'n_events_parent': len(parent_times),
        'n_events_child': len(child_times),
        'prediction': 'UNAVAILABLE',
        'predictor_version': VERSION,
    }
    if pp is None or cp is None or len(parent_times) < MIN_EVENTS or len(child_times) < MIN_EVENTS:
        rec['reason'] = 'insufficient_events'
        return rec
    delta = (pp - cp) % PERIOD_MS
    rec['delta_phase_ms'] = round(delta, 4)
    rec['prediction'] = 'HIGH_STALL' if (LO_MS <= delta <= HI_MS) else 'LOW_STALL'
    rec['rule'] = {'lo_ms': LO_MS, 'hi_ms': HI_MS, 'period_ms': PERIOD_MS, 'min_events': MIN_EVENTS,
                   'window_ms': [WINDOW_START_MS, WINDOW_END_MS]}
    return rec


if __name__ == '__main__':
    import sys
    print('predictor', VERSION, 'sha256', sha256_file(os.path.abspath(__file__)))
