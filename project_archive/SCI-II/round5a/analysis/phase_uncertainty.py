import csv, math, os, json
RAW = 'data/historical/raw4/data/raw'
PERIOD = 50.0; W0, W1 = 500.0, 2800.0
def circ(times):
    if not times: return None
    tw = 2*math.pi
    s = sum(math.sin(tw*t/PERIOD) for t in times); c = sum(math.cos(tw*t/PERIOD) for t in times)
    a = math.atan2(s, c)
    if a < 0: a += tw
    return a*PERIOD/tw
def est(samples, mode):
    pe, ce = [], []
    prev = None
    for s in samples:
        if prev is not None:
            if s['p'] - prev['p'] == 1:
                lo, hi = prev['tb'], s['tp']
                t = {'mid': (lo+hi)/2, 'lo': lo, 'hi': hi}[mode]
                if W0 <= t/1e6 <= W1: pe.append(t/1e6)
            if s['c'] - prev['c'] == 1:
                lo, hi = prev['tp'], s['tc']
                t = {'mid': (lo+hi)/2, 'lo': lo, 'hi': hi}[mode]
                if W0 <= t/1e6 <= W1: ce.append(t/1e6)
        prev = s
    p = circ(pe); c = circ(ce)
    return (p - c) % PERIOD if p is not None and c is not None else None
rows = [r for r in csv.DictReader(open('data/historical/round4_reanalysis.csv')) if r['delta_phase'] != '']
out = []
for r in rows:
    fn = os.path.join(RAW, r['batch'], r['run_id'], 'statmon.tsv')
    lines = open(fn).read().strip().split('\n')[1:]
    samples = []
    for l in lines:
        if not l.strip(): continue
        f = l.split('\t')
        samples.append({'tb': int(f[0]), 'tp': int(f[1]), 'tc': int(f[2]), 'p': int(f[3]), 'c': int(f[6])})
    d = {m: est(samples, m) for m in ('mid','lo','hi')}
    out.append((r['run_id'], r['case'], float(r['delta_phase']), d['mid'], d['lo'], d['hi']))
spread = [max(abs(x[3]-x[4]), abs(x[3]-x[5])) for x in out]
print('n', len(out), 'max |mid-lo|/|mid-hi| %.3f ms' % max(spread))
print('mean %.3f' % (sum(spread)/len(spread)))
miss = {'r089','r056','r043','r125','r194','r150','r259','r110'}
print('misses: run mid lo hi  (lo/hi are one-sided extremes, not a joint estimate)')
for x in out:
    if x[0] in miss:
        print('  %s mid %.3f lo %.3f hi %.3f' % (x[0], x[3], x[4], x[5]))
# do any of the misses cross 25.5 under lo or hi?
cross = [x for x in out if x[0] in miss and min(x[4], x[5]) <= 25.5]
print('misses whose extreme estimate <=25.5:', [(x[0], round(min(x[4],x[5]),2)) for x in cross])