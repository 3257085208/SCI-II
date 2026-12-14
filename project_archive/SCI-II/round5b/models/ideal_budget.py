#!/usr/bin/env python3
"""ideal_budget.py -- M0: exact event-driven two-level periodic budget model.

Events: parent boundary, child boundary, budget exhaustion. Time is integer ns.
Rules: budget resets to quota at its own boundary (no carry-over); the task runs
iff both budgets are > 0; both budgets decrease at 1 ns/ns.
"""


class Sim:
    def __init__(self, qp=50_000_000, pp=100_000_000, qc=25_500_000, pc=50_000_000,
                 phi=25_000_000, init_parent='full', init_child='full',
                 warmup=3_000_000_000, measure=10_000_000_000):
        self.qp, self.pp, self.qc, self.pc = qp, pp, qc, pc
        self.phi = phi % pc
        self.init_parent = init_parent
        self.init_child = init_child
        self.warmup, self.measure = warmup, measure

    def run(self, horizon=None):
        qp, pp, qc, pc, phi = self.qp, self.pp, self.qc, self.pc, self.phi
        end = horizon if horizon is not None else self.warmup + self.measure
        t = 0
        np_ = phi if phi > 0 else pp          # next parent boundary
        nc = pc                                # next child boundary
        bp = qp if self.init_parent == 'full' else 0
        bc = qc if self.init_child == 'full' else 0
        running = bp > 0 and bc > 0
        stalls = []
        while t < end:
            cand = [np_, nc]
            if running:
                cand.append(t + min(bp, bc))
            nt = min(cand)
            if nt > end:
                nt = end
            d = nt - t
            if running:
                bp -= d; bc -= d
            t = nt
            if t == np_:
                bp = qp; np_ += pp
            if t == nc:
                bc = qc; nc += pc
            now = (bp > 0 and bc > 0)
            if running and not now:
                stalls.append([t, None])
            if (not running) and now:
                if stalls and stalls[-1][1] is None:
                    stalls[-1][1] = t - stalls[-1][0]
            running = now
            if t >= end:
                break
        if running is False and stalls and stalls[-1][1] is None:
            stalls[-1][1] = end - stalls[-1][0]
        return stalls


def summarize(stalls, warmup, measure):
    durs = [d for s, d in stalls if d is not None and s >= warmup]
    secs = measure / 1e9
    if not durs:
        return {'n': 0, 'max_ms': 0.0, 'mean_ms': 0.0, 'rate30': 0.0, 'rate35': 0.0,
                'rate40': 0.0, 'rate45': 0.0, 'util': 0.0}
    on = measure - sum(durs)
    return {'n': len(durs), 'max_ms': max(durs) / 1e6, 'mean_ms': sum(durs) / len(durs) / 1e6,
            'rate30': sum(1 for d in durs if d > 30e6) / secs,
            'rate35': sum(1 for d in durs if d > 35e6) / secs,
            'rate40': sum(1 for d in durs if d > 40e6) / secs,
            'rate45': sum(1 for d in durs if d > 45e6) / secs,
            'util': on / measure}


if __name__ == '__main__':
    for qc in (25_000_000, 25_500_000):
        for phi in (0, 10_000_000, 20_000_000, 25_000_000, 30_000_000, 40_000_000):
            s = Sim(qc=qc, phi=phi)
            st = s.run()
            r = summarize(st, s.warmup, s.measure)
            print('Qc=%.1f phi=%2d max=%6.2f mean=%6.2f rate35=%5.2f n=%3d util=%.4f' % (
                qc/1e6, phi/1e6, r['max_ms'], r['mean_ms'], r['rate35'], r['n'], r['util']))
