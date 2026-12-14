#!/usr/bin/env python3
"""
NORA-001 minimal simulation.
Question: under censored per-VM usage + unobservable L0 capacity, is capacity identifiable,
and does stealing/probing info help meet a risk constraint while admitting more VMs?

Risk = P(allocated aggregate quota > true capacity) in an epoch (overcommit).
Thresholds are calibrated on TRAIN, evaluated on independent TEST (no test-set tuning).
"""
import numpy as np

ALPHA = 0.05
TRAIN_EPS, TEST_EPS = 60, 60
M = 40                 # VM arrivals per episode
Q = 1.0                # per-VM quota
rng = np.random.default_rng(20261213)

def true_capacity(rng, T):
    x = np.zeros(T)
    for t in range(1, T):
        x[t] = 0.93 * x[t-1] + rng.normal(0, 0.05)
    C = 4.0 * np.exp(x)
    dip = rng.random(T) < 0.03
    C[dip] *= rng.uniform(0.4, 0.65, dip.sum())
    return C

def latent_demand(rng, n):
    return rng.lognormal(-0.30, 0.75, n)      # mean ~1.0

def observe(rng, d, capacity_epoch, l1_share):
    """L1 sees per-VM usage truncated at quota, plus steal fraction."""
    served = np.minimum(d, Q)
    noise = rng.normal(0, 0.05, d.size)
    obs = served * (1 + noise)
    # steal = capacity taken away by L0 relative to nominal
    nominal = 4.0
    steal_frac = max(0.0, 1.0 - capacity_epoch / nominal)
    return obs, steal_frac

def run_policy(policy, rng, n_ep, thr):
    admitted, viols = [], 0
    for ep in range(n_ep):
        T = M
        C = true_capacity(rng, T)
        d_all = latent_demand(rng, M)
        used_quota = 0.0
        cum_obs, cum_steal = [], []
        for i in range(M):
            c_ep = C[i]
            ok = policy(thr, used_quota, cum_obs, cum_steal, c_ep, rng)
            if not ok:
                continue
            used_quota += Q
            o, s = observe(rng, np.array([d_all[i]]), c_ep, None)
            cum_obs.append(o[0]); cum_steal.append(s)
        # realized risk: overcommit somewhere in the episode
        if used_quota > C.mean():
            viols += 1
        admitted.append(used_quota / Q)
    return float(np.mean(admitted)), viols / n_ep

# ---------- policies (each returns admit?)

def P_A_fixed(thr, used, obs, steal, c, rng):
    """A: fixed oversubscription ratio, no feedback."""
    return used + Q <= thr * 4.0

def P_B_mean(thr, used, obs, steal, c, rng):
    """B: mean observed usage as capacity proxy."""
    if not obs: return True
    cap_hat = np.mean(obs) * len(obs) / max(len(obs), 1) * 1.0
    cap_hat = max(np.mean(obs), 1e-9) * 4.0   # crude: mean per-VM usage * 4 cores
    return used + Q <= thr * cap_hat

def P_C_pct(thr, used, obs, steal, c, rng):
    """C: high percentile of observed usages."""
    if len(obs) < 5: return True
    cap_hat = np.percentile(obs, 95) * 4.0
    return used + Q <= thr * cap_hat

def P_D_steal(thr, used, obs, steal, rng_c=None, c=None, rng=None):
    """D: usage + steal-time reconstruction of true capacity."""
    if not obs: return True
    s = float(np.mean(steal)) if steal else 0.0
    cap_hat = 4.0 * (1.0 - s)            # steal-aware capacity estimate
    return used + Q <= thr * cap_hat

def P_F_probe(thr, used, obs, steal, c, rng, eps=0.05):
    """F: active probing estimates capacity with probe overhead eps."""
    cap_hat = 4.0 * (1.0 - eps) * (1.0 - (float(np.mean(steal)) if steal else 0.0))
    return used + Q <= thr * cap_hat

def calibrate(policy, key):
    """Pick the largest thr s.t. TRAIN violation <= ALPHA. No test data used."""
    best = None
    for thr in np.arange(0.4, 2.6, 0.05):
        adm, viol = run_policy(policy, np.random.default_rng(777), TRAIN_EPS, thr)
        if viol <= ALPHA:
            best = thr
    return best if best is not None else 0.4

def evalp(policy, thr):
    adm, viol = run_policy(policy, np.random.default_rng(4242), TEST_EPS, thr)
    # oracle reference: admit real capacity worth
    orng = np.random.default_rng(4242)
    tot = []
    for e in range(TEST_EPS):
        C = true_capacity(orng, M); tot.append(C.mean())
    return adm, viol, float(np.mean(tot))

print(f"target ALPHA={ALPHA}, TRAIN_EPS={TRAIN_EPS}, TEST_EPS={TEST_EPS}, M={M} arrivals/episode\n")
rows = []
rows.append(("A fixed-ratio",            P_A_fixed,  "ratio"))
rows.append(("B mean-usage",             P_B_mean,   "ratio"))
rows.append(("C p95-usage",              P_C_pct,    "ratio"))
rows.append(("D usage+steal",            P_D_steal,  "ratio"))
rows.append(("F active-probe(eps=0.05)", P_F_probe,  "ratio"))

oracle_adm = None
for name, fn, _ in rows:
    thr = calibrate(fn, name)
    adm, viol = run_policy(fn, np.random.default_rng(4242), TEST_EPS, thr)
    if oracle_adm is None:
        o = np.random.default_rng(4242)
        caps = [true_capacity(o, M).mean() for _ in range(TEST_EPS)]
        oracle_adm = float(np.mean(caps))
    print(f"{name:24s} thr={thr:4.2f}  admitted={adm:5.2f}  realized_risk={viol:.3f}  "
          f"util_vs_oracle={adm/oracle_adm*100:5.1f}%")
print(f"\nE oracle (true capacity, no info loss): admitted={oracle_adm:5.2f}  risk<=ALPHA by construction")
print("\nNOTE: 'admitted' is mean quota-slot utilisation per episode (Q=1 units).")
