#!/usr/bin/env python3
"""linux_budget.py -- M1/M2: two-level budget model with per-CPU local runtime.

Source basis: Linux v6.18 kernel/sched/fair.c (lines quoted in reports/05):
  * __refill_cfs_bandwidth_runtime(): runtime += quota, capped at quota+burst;
  * assign_cfs_rq_runtime(): top the local runtime up to one 5 ms slice from the pool;
  * distribute_cfs_runtime(): at refill a throttled cfs_rq gets -local+1 (1 ns);
  * return_cfs_rq_runtime(): when the cfs_rq goes idle it returns local-1ms to the pool
    (min_cfs_rq_runtime = 1 ms);
  * a level with local=0 and pool=0 blocks the whole subtree until its refill.

M1 = carry on (no return on stall).  M2 = return slack above 1 ms when the task stops.
"""


class SimL:
    def __init__(self, qp=50_000_000, pp=100_000_000, qc=25_500_000, pc=50_000_000,
                 phi=25_000_000, slice_ns=5_000_000, min_local=1_000_000,
                 return_on_stall=True, init_local=0,
                 warmup=3_000_000_000, measure=10_000_000_000):
        self.qp, self.pp, self.qc, self.pc = qp, pp, qc, pc
        self.phi = phi % pc
        self.slice = slice_ns
        self.min_local = min_local
        self.return_on_stall = return_on_stall
        self.init_local = init_local
        self.warmup, self.measure = warmup, measure

    def run(self, horizon=None):
        qp, pp, qc, pc, sl, ml = self.qp, self.pp, self.qc, self.pc, self.slice, self.min_local
        end = horizon if horizon is not None else self.warmup + self.measure
        t = 0
        np_ = self.phi if self.phi > 0 else pp
        nc = pc
        pg, cg = qp, qc
        pl, cl = self.init_local, self.init_local
        running = pl > 0 and cl > 0
        stalls = []
        while t < end:
            cand = [np_, nc]
            if running:
                cand.append(t + min(pl, cl))
            nt = min(cand)
            if nt > end: nt = end
            d = nt - t
            if running:
                pl -= d; cl -= d
            t = nt
            if t == np_:
                pg = min(pg + qp, qp); np_ += pp
            if t == nc:
                cg = min(cg + qc, qc); nc += pc
            changed = True
            while changed:
                changed = False
                if pl <= 0 and pg > 0:
                    a = min(pg, sl); pl += a; pg -= a; changed = True
                if cl <= 0 and cg > 0:
                    a = min(cg, sl); cl += a; cg -= a; changed = True
            now = pl > 0 and cl > 0
            if running and not now:
                stalls.append([t, None])
                if self.return_on_stall:
                    for lvl in ('p', 'c'):
                        loc = pl if lvl == 'p' else cl
                        if loc > ml:
                            slack = loc - ml
                            if lvl == 'p':
                                pg += slack; pl -= slack
                                pg = min(pg, qp)
                            else:
                                cg += slack; cl -= slack
                                cg = min(cg, qc)
            if (not running) and now:
                if stalls and stalls[-1][1] is None:
                    stalls[-1][1] = t - stalls[-1][0]
            running = now
            if t >= end:
                break
        if (not running) and stalls and stalls[-1][1] is None:
            stalls[-1][1] = end - stalls[-1][0]
        return stalls


def summarize(stalls, warmup, measure):
    durs = [d for s, d in stalls if d is not None and s >= warmup]
    secs = measure / 1e9
    if not durs:
        return {'n': 0, 'max_ms': 0.0, 'mean_ms': 0.0, 'rate35': 0.0, 'util': 0.0}
    return {'n': len(durs), 'max_ms': max(durs)/1e6, 'mean_ms': sum(durs)/len(durs)/1e6,
            'rate35': sum(1 for d in durs if d > 35e6)/secs,
            'util': (measure - sum(durs))/measure}


if __name__ == '__main__':
    for ret in (False, True):
        for qc in (25_000_000, 25_500_000):
            row = []
            x = 0.0
            while x <= 50.0001:
                s = SimL(qc=qc, phi=int(round(x*1e6)), return_on_stall=ret)
                r = summarize(s.run(), s.warmup, s.measure)
                row.append((x, r['max_ms'], r['rate35']))
                x += 1.0
            hi = [a[0] for a in row if a[2] >= 6]
            print('return=%s Qc=%.1f HIGH %s' % (ret, qc/1e6, (min(hi), max(hi)) if hi else None));
            print('   ', ' '.join('%.0f:%.0f' % (a[0], a[1]) for a in row))
