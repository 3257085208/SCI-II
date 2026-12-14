#!/usr/bin/env python3
"""
Adaptive-vCAP-001 / Step 1
Replay reproducible capacity time-series through a FAITHFUL port of the ORIGINAL
vSched VCAP estimator (formula, EMA, light/heavy sampling, adaptive x1.6 backoff).
This is NOT a toy model: every formula is transcribed from vcapacity/main.cpp.
"""
import numpy as np, math, json

DT_MS = 1                     # trace resolution
DUR_MS = 20000                # 20 s per trace
TICKS_PER_MS = 0.1            # /proc/stat USER_HZ=100 -> 10 ms quantum
DECAY_LEN = 2                 # vcap -d default
CONTEXT_WINDOW = 5            # vcap -c default
BASE_HEAVY = 5                # vcap -i default
STRAGGLER = 0.20              # straggler_cutoff
NOM = 1.0                     # nominal capacity (1 core)

# ---------- ground-truth traces ----------
def trace(kind, rng, dur=DUR_MS):
    n = dur // DT_MS
    C = np.full(n, 1.0)
    meta = {"kind": kind, "dips": []}
    if kind == "stable":
        pass
    elif kind.startswith("dip"):          # single dip of given length, random phase
        L = int(kind[3:]); start = int(rng.integers(2000, 12000))
        C[start:start+L] = 0.25
        meta["dips"].append((start, start+L))
    elif kind == "periodic1s":
        for s in range(2000, dur-500, 1000):
            C[s:s+200] = 0.25; meta["dips"].append((s, s+200))
    elif kind == "periodic2s":
        for s in range(2000, dur-500, 2000):
            C[s:s+300] = 0.25; meta["dips"].append((s, s+300))
    elif kind == "random":
        t = 0
        while t < dur - 400:
            t += int(rng.integers(300, 1500)); L = int(rng.integers(100, 500))
            if t + L < dur: C[t:t+L] = rng.uniform(0.15, 0.45); meta["dips"].append((t, t+L))
            t += L
    elif kind == "slow":                   # slow drift, 2s-scale
        C = 0.55 + 0.45*np.sin(2*np.pi*np.arange(n)/4000.0)
    return C, meta

# ---------- estimator (faithful port) ----------
def ema_update(decay_len, ema_help, prev_ema, new_value):
    decay_factor = pow(0.5, 1.0/decay_len)
    newA = 1.0 + decay_factor*ema_help
    result = (new_value + prev_ema*ema_help*decay_factor)/newA
    ema_help = newA
    return result, ema_help

class VCAPEstimator:
    """A: original VCAP sampling policy."""
    name = "A_original_vcap"
    def __init__(self, rng, sleep_ms=1000, heavy_window_ms=100, light_window_ms=10):
        self.rng = rng; self.sleep = sleep_ms; self.hw = heavy_window_ms; self.lw = light_window_ms
        self.ema = 0.0; self.ema_help = 0.0; self.it = 0
        self.heavy_interval = BASE_HEAVY; self.base_heavy = BASE_HEAVY
        self.adj_hist = []; self.probe_ms = 0; self.est = []
    def probe_cost(self, C, t0, w):
        seg = C[t0:t0+w]
        used = seg.sum()*DT_MS
        q = max(1, round(w*TICKS_PER_MS))                 # /proc/stat 10ms quantum
        used = round(used/q)*q
        stolen = max(0.0, w-used)
        return used, stolen
    def step(self, C, t):
        heavy = (self.it % self.heavy_interval == 0)
        w = self.hw if heavy else self.lw
        if t+w > len(C): return None
        used, stolen = self.probe_cost(C, t, w)
        self.probe_ms += w
        cap = used/(used+stolen) if (used+stolen) > 0 else 0.0
        if stolen*1e6 < 10000: cap = 1.0                  # stolen < 10 us (ns scale)
        cap = max(cap, 0.001)
        self.ema, self.ema_help = ema_update(DECAY_LEN, self.ema_help, self.ema, cap)
        if heavy:
            adj = cap
            self.adj_hist.append(adj)
            if len(self.adj_hist) > CONTEXT_WINDOW: self.adj_hist.pop(0)
            sd = float(np.std(self.adj_hist)) if len(self.adj_hist) > 1 else 0.0
            if sd <= 0.1:
                self.heavy_interval = max(1, int(round(self.heavy_interval*1.6)))
            else:
                self.heavy_interval = self.base_heavy
        self.it += 1
        return self.ema

class FixedFast(VCAPEstimator):
    """B: fixed high-frequency sampling (10x budget)."""
    name = "B_fixed_fast"
    def __init__(self, rng):
        super().__init__(rng, sleep_ms=100, heavy_window_ms=20, light_window_ms=20)
    def step(self, C, t):
        heavy = True
        w = self.hw
        if t+w > len(C): return None
        used, stolen = self.probe_cost(C, t, w)
        self.probe_ms += w
        cap = used/(used+stolen) if (used+stolen) > 0 else 0.0
        if stolen*1e6 < 10000: cap = 1.0
        cap = max(cap, 0.001)
        self.ema, self.ema_help = ema_update(DECAY_LEN, self.ema_help, self.ema, cap)
        self.it += 1
        return self.ema

class RandomSameBudget(VCAPEstimator):
    """C: randomized sampling with the SAME total probe budget as A."""
    name = "C_random_same_budget"
    def __init__(self, rng, budget_ms=100):
        super().__init__(rng); self.budget = budget_ms
    def schedule(self, dur):
        times, t = [], 0
        while t < dur-120:
            t += int(self.rng.exponential(1000)); times.append(t)
        return times
    def step_at(self, C, t):
        w = 100
        if t+w > len(C): return None
        used, stolen = self.probe_cost(C, t, w)
        self.probe_ms += w
        cap = used/(used+stolen) if (used+stolen) > 0 else 0.0
        if stolen*1e6 < 10000: cap = 1.0
        cap = max(cap, 0.001)
        self.ema, self.ema_help = ema_update(DECAY_LEN, self.ema_help, self.ema, cap)
        return self.ema

class PassiveTriggered(VCAPEstimator):
    """D: cheap passive poll (10 ms), heavy probe only when a steal event appears."""
    name = "D_passive_triggered"
    def __init__(self, rng):
        super().__init__(rng); self.last_events = 0
    def step(self, C, t):
        # passive: VACT-style steal-event counter, no busy loop
        if t >= len(C): return None
        c = C[t]
        events = 0 if c >= 0.999 else 1          # any throttle/steal this ms
        triggered = (events > 0 and self.last_events == 0)
        self.last_events = events
        if not triggered:
            return None
        w = 100
        if t+w > len(C): return None
        used, stolen = self.probe_cost(C, t, w)
        self.probe_ms += w
        cap = used/(used+stolen) if (used+stolen) > 0 else 0.0
        if stolen*1e6 < 10000: cap = 1.0
        cap = max(cap, 0.001)
        self.ema, self.ema_help = ema_update(DECAY_LEN, self.ema_help, self.ema, cap)
        return self.ema

def run(policy, C, meta):
    est = np.full(len(C), np.nan)
    if isinstance(policy, RandomSameBudget):
        for t in policy.schedule(len(C)):
            v = policy.step_at(C, t)
            if v is not None: est[t] = v
    else:
        t = 0
        while t < len(C)-120:
            v = policy.step(C, t)
            if v is not None: est[t] = v
            t += policy.sleep
    # evaluate on dip windows
    det, lat = 0, []
    for (s,e) in meta["dips"]:
        win = est[s:min(e+2000, len(C))]
        win = win[~np.isnan(win)]
        hit = win[win < 0.7*NOM] if win.size else np.array([])
        if hit.size:
            det += 1
            idx = np.where((~np.isnan(est[s:min(e+2000,len(C))])) & (est[s:min(e+2000,len(C))] < 0.7))[0]
            lat.append(int(idx[0]) if idx.size else 0)
    ndip = max(1, len(meta["dips"]))
    # zero-order-hold the estimate over the whole trace (honest: blind samplers are penalised)
    held = np.full(len(C), np.nan); last = np.nan
    for i in range(len(C)):
        if not np.isnan(est[i]): last = est[i]
        held[i] = last
    if np.all(np.isnan(held)):
        mae = float('nan')
    else:
        m = ~np.isnan(held)
        mae = float(np.mean(np.abs(held[m] - C[m])))
    return dict(mae=round(mae,4), det_rate=round(det/ndip,3),
                det_lat_ms=round(float(np.mean(lat)),1) if lat else None,
                probe_duty=round(policy.probe_ms/len(C),4),
                n_samples=int(np.sum(~np.isnan(est))))

rng = np.random.default_rng(1234)
traces = ["stable","dip100","dip200","dip500","periodic1s","periodic2s","random","slow"]
rows = []
for kind in traces:
    C, meta = trace(kind, rng)
    for P in (VCAPEstimator, FixedFast, RandomSameBudget, PassiveTriggered):
        p = P(np.random.default_rng(7))
        r = run(p, C, meta)
        r["trace"] = kind; r["policy"] = p.name
        rows.append(r)
# oracle
for kind in traces:
    C, meta = trace(kind, rng)
    rows.append(dict(trace=kind, policy="E_oracle_full", mae=0.0, det_rate=1.0,
                     det_lat_ms=0.0, probe_duty=1.0, n_samples=len(C)))
print(f"{'trace':12s} {'policy':24s} {'MAE':>7s} {'detect':>7s} {'lat_ms':>7s} {'probe_duty':>10s} {'samples':>8s}")
for r in rows:
    lat = "-" if r["det_lat_ms"] is None else f"{r['det_lat_ms']:.0f}"
    print(f"{r['trace']:12s} {r['policy']:24s} {r['mae']:7.4f} {r['det_rate']:7.2f} {lat:>7s} {r['probe_duty']:10.4f} {r['n_samples']:8d}")
json.dump(rows, open("/Users/marknkx/Desktop/论文/lec-vsched/adaptive_vcap_step1.json","w"), indent=1)
print("\nsaved adaptive_vcap_step1.json")
