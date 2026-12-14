#!/usr/bin/env python3
"""analyze8.py -- per-trial metrics + paired statistics for round 8.

Usage: analyze8.py <raw_dir> <out.csv> [--paired out.json] [--one-sided]
Metric conventions:
  open-loop / serial: total = done - scheduled, dispatch = send - scheduled, response = done - send
  closed-loop:        total = response = done - send (no schedule)
"""
import csv, glob, json, math, os, random, statistics, sys

def sched_burst(rate, period_ms, active_ms, warm, dur, seed):
    period = period_ms/1000.0; active = active_ms/1000.0
    per = max(1, int(round(rate*period))); rnd = random.Random(seed); ph = rnd.random()*period
    out = []; k = 0
    while True:
        base = ph + k*period
        if base > warm+dur: break
        for j in range(per):
            t = base + (j+0.5)*active/per
            if t <= warm+dur: out.append(t)
        k += 1
    return sorted(out)

def sched_poisson(rate, warm, dur, seed):
    rnd = random.Random(seed); out = []; t = 0.0
    while t <= warm+dur:
        t += rnd.expovariate(rate)
        if t <= warm+dur: out.append(t)
    return out

def sched_fixed(rate, warm, dur, seed):
    n = int(rate*(warm+dur)); return [(i+0.5)/rate for i in range(n)]

def sched_for(meta):
    pat = meta.get('pattern'); r = meta.get('rate_avg'); w = meta.get('warm',5); du = meta.get('duration',30); sd = meta.get('seed',1)
    if pat == 'burst': return sched_burst(r, meta.get('period_ms',200), meta.get('active_ms',40), w, du, sd)
    if pat == 'poisson': return sched_poisson(r, w, du, sd)
    if pat == 'fixed': return sched_fixed(r, w, du, sd)
    return None

def q(sorted_x, p):
    if not sorted_x: return 0.0
    i = min(len(sorted_x)-1, max(0, int(p*len(sorted_x))))
    return sorted_x[i]

def trial(d):
    rj = os.path.join(d, 'trial.json')
    if not os.path.exists(rj): return None
    m = json.load(open(rj))
    rp = os.path.join(d, 'requests.csv')
    if not os.path.exists(rp): return None
    rows = [r for r in csv.DictReader(open(rp)) if r.get('done_ns') and r.get('send_ns')]
    if not rows: return None
    if 'scheduled_ns' not in rows[0]:
        cm = os.path.join(d, 'client_meta.json')
        if os.path.exists(cm):
            meta = json.load(open(cm)); sch = sched_for(meta)
            if sch:
                t0 = meta['t0_ns']
                for r in rows:
                    r['scheduled_ns'] = str(t0 + int(sch[int(r['rid'])]*1e9))
    if 'scheduled_ns' in rows[0]:
        tot = sorted((int(r['done_ns'])-int(r['scheduled_ns']))/1e6 for r in rows)
        dis = sorted((int(r['send_ns'])-int(r['scheduled_ns']))/1e6 for r in rows)
        res = sorted((int(r['done_ns'])-int(r['send_ns']))/1e6 for r in rows)
    else:
        res = sorted((int(r['done_ns'])-int(r['send_ns']))/1e6 for r in rows)
        tot = res[:]; dis = [0.0]*len(res)
    n = len(tot)
    ch = m['child_after']; cb = m['child_before']; pa = m['parent_after']; pb = m['parent_before']
    return {'run': os.path.basename(d), 'case': m['case'], 'n': n,
            'total_p50': q(tot,.5), 'total_p99': q(tot,.99), 'total_p999': q(tot,.999), 'total_max': tot[-1],
            'disp_p50': q(dis,.5), 'disp_p99': q(dis,.99), 'resp_p50': q(res,.5), 'resp_p99': q(res,.99), 'resp_p999': q(res,.999),
            'frac35': sum(1 for x in tot if x > 35)/n, 'frac50': sum(1 for x in tot if x > 50)/n,
            'wall': m['wall_s'], 'child_thr': ch['nr_throttled']-cb['nr_throttled'],
            'child_thr_us': ch['throttled_usec']-cb['throttled_usec'],
            'child_usage_s': (ch['usage_usec']-cb['usage_usec'])/1e6,
            'parent_thr': pa['nr_throttled']-pb['nr_throttled'],
            'rps': n/m['wall_s']}

def boot(v, n=50000, seed=424242, lo=2.5, hi=97.5):
    rnd = random.Random(seed); b=[]
    for _ in range(n):
        s=[v[rnd.randrange(len(v))] for _ in range(len(v))]; b.append(sum(s)/len(s))
    b.sort(); return b[int(lo/100*n)], b[int(hi/100*n)], b[int(5/100*n)]

def sign_test(d):
    pos = sum(1 for x in d if x > 0); neg = sum(1 for x in d if x < 0); n = pos+neg
    if n == 0: return 1.0
    # two-sided binomial
    k = min(pos, neg)
    p = sum(math.comb(n, i) for i in range(0, k+1)) / (2**n) * 2
    return min(1.0, p)

def paired(rows, a='T0', b='T6'):
    by = {}
    for r in rows:
        try: blk = int(r['run'].split('_')[1][:2])
        except Exception: continue
        by.setdefault(blk, {})[r['case']] = r
    keep = [(k, v) for k, v in by.items() if a in v and b in v]
    if not keep: return {}
    def series(field):
        return [v[b][field]/v[a][field] for _, v in keep if v[a][field] > 0]
    def diff(field):
        return [v[b][field]-v[a][field] for _, v in keep]
    rat = series('total_p99'); lr = [math.log(x) for x in rat]
    out = {'blocks': len(keep),
           'p99_ratio_mean': statistics.mean(rat), 'p99_ratio_median': statistics.median(rat),
           'p99_ratio_ci': boot(rat)[:2], 'p99_ratio_p5': boot(rat)[2],
           'geo_ratio': math.exp(statistics.mean(lr)),
           'd_p99': statistics.mean(diff('total_p99')),
           'd_p99_ci': boot(diff('total_p99'))[:2],
           'd_resp_p99': statistics.mean(diff('resp_p99')),
           'd_resp_p99_ci': boot(diff('resp_p99'))[:2],
           'd_disp_p99': statistics.mean(diff('disp_p99')),
           'd_frac35': statistics.mean(diff('frac35')),
           'd_frac35_ci': boot(diff('frac35'))[:2],
           'rps_ratio': statistics.mean([v[b]['rps']/v[a]['rps'] for _, v in keep]),
           'rps_ratio_ci': boot([v[b]['rps']/v[a]['rps'] for _, v in keep])[:2],
           'rps_ratio_p5': boot([v[b]['rps']/v[a]['rps'] for _, v in keep])[2],
           'sign_p': sign_test(diff('total_p99')),
           'n_b_worse': sum(1 for _, v in keep if v[b]['total_p99'] > v[a]['total_p99'])}
    return out

if __name__ == '__main__':
    root, out = sys.argv[1], sys.argv[2]
    prefix = None
    if '--prefix' in sys.argv: prefix = sys.argv[sys.argv.index('--prefix')+1]
    rows = []
    for d in sorted(glob.glob(os.path.join(root, '*'))):
        if prefix and not os.path.basename(d).startswith(prefix): continue
        t = trial(d)
        if t: rows.append(t)
    if not rows:
        print('no trials'); sys.exit(1)
    with open(out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); [w.writerow(r) for r in rows]
    res = paired(rows)
    print(json.dumps({'trials': len(rows), 'paired': res}, indent=1))
    if '--paired' in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index('--paired')+1], 'w'), indent=1)