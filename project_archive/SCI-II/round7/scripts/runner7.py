#!/usr/bin/env python3
"""runner5b.py -- round-5B experiment runner.

Differences from round-5A controller:
  * no frozen predictor: the phase is computed directly from statmon (50 ms child period only);
  * optional stratified acceptance: abort a candidate at 2.85 s when its warm-up phase
    falls outside the required bins or the bin is full;
  * records the workload CPU affinity from /proc/<pid>/status;
  * every candidate (accepted or rejected) is recorded in candidates.csv.
"""
import argparse, csv, hashlib, json, math, os, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CGROOT = '/sys/fs/cgroup/cqstudy7t'
BIN = '/root/cpu-quota-study-round6/src/cpu_load4.elf'
PHASE_AT_MS = 2850.0
PERIOD_MS = 50.0
SAMPLE_S = float(os.environ.get('R6_SAMPLE_S', '0.001'))
NO_MON = os.environ.get('R6_NO_MONITOR', '') == '1'
W0, W1 = 500.0, 2800.0

def wfile(path, val):
    with open(path, 'w') as f: f.write(val)

def read_text(path):
    try: return open(path).read().strip()
    except OSError: return ''

def read_stat(path):
    d = {}
    try:
        for line in open(os.path.join(path, 'cpu.stat')):
            k, v = line.split(); d[k] = int(v)
    except (OSError, ValueError): return None
    return d

def proc_stat():
    with open('/proc/stat') as f: lines = f.readlines()
    names = ['user','nice','system','idle','iowait','irq','softirq','steal','guest','guest_nice']
    vals = [int(x) for x in lines[0].split()[1:]] + [0]*10
    d = dict(zip(names, vals))
    for line in lines[1:]:
        if line.startswith('ctxt'): d['ctxt'] = int(line.split()[1])
    return d

def sha256_file(path):
    h = hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda: f.read(1<<20), b''): h.update(b)
    return h.hexdigest()

def circ(times, period=PERIOD_MS):
    if not times: return None, 0.0
    tw = 2*math.pi
    s = sum(math.sin(tw*t/period) for t in times); c = sum(math.cos(tw*t/period) for t in times)
    r = math.hypot(s,c)/len(times)
    a = math.atan2(s,c)
    if a < 0: a += tw
    return a*period/tw, r

def phase_delta(samples):
    pe, ce, prev = [], [], None
    for s in samples:
        if prev is not None:
            if s['p']-prev['p'] == 1:
                t = (prev['tb']+s['tp'])/2/1e6
                if W0 <= t <= W1: pe.append(t)
            if s['c']-prev['c'] == 1:
                t = (prev['tp']+s['tc'])/2/1e6
                if W0 <= t <= W1: ce.append(t)
        prev = s
    pp, rp = circ(pe); cp, rc = circ(ce)
    if pp is None or cp is None: return None, 0.0, len(pe), len(ce)
    return ((pp-cp) % PERIOD_MS), min(rp, rc), len(pe), len(ce)

class Monitor(threading.Thread):
    def __init__(self, parent, child, out_tsv, decide=None):
        super().__init__(daemon=True)
        self.parent, self.child, self.out = parent, child, out_tsv
        self.stop_evt = threading.Event(); self.samples = []
        self.phase = None; self.decided = None; self.decide = decide
        self.pid = None; self.migrations = None; self._last = 0.0
    def run(self):
        try: os.sched_setaffinity(0, {1})
        except OSError: pass
        head = ['t_before_ns','t_parent_ns','t_child_ns','p_periods','p_throttled','p_throttled_usec','c_periods','c_throttled','c_throttled_usec']
        lines = ['\t'.join(head)]
        t0 = self.t0
        while not self.stop_evt.is_set():
            tb = time.monotonic_ns() - t0
            ps = read_stat(self.parent) or {}
            tp = time.monotonic_ns() - t0
            cs = read_stat(self.child) or {}
            tc = time.monotonic_ns() - t0
            s = {'tb':tb,'tp':tp,'tc':tc,'p':ps.get('nr_periods',-1),'c':cs.get('nr_periods',-1)}
            self.samples.append(s)
            if self.pid and (tb/1e9 - self._last) > 1.0:
                self._last = tb/1e9
                try:
                    for line in open('/proc/%d/sched' % self.pid):
                        if 'nr_migrations' in line: self.migrations = int(line.split(':')[1].strip().split()[0])
                except OSError: pass
            lines.append('%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d' % (tb,tp,tc,s['p'],ps.get('nr_throttled',-1),ps.get('throttled_usec',-1),s['c'],cs.get('nr_throttled',-1),cs.get('throttled_usec',-1)))
            if self.decide is not None and self.phase is None and tb/1e6 >= PHASE_AT_MS:
                d, conc, npe, nce = phase_delta(self.samples)
                self.phase = d; self.conc = conc; self.npe, self.nce = npe, nce
                self.decided = self.decide(d) if d is not None else ('reject', 'nophase')
            time.sleep(SAMPLE_S)
        open(self.out,'w').write('\n'.join(lines) + '\n')

def proc_snapshot(pid):
    d = {}
    try:
        for line in open('/proc/%d/status' % pid):
            if line.startswith('Cpus_allowed_list'):
                d['cpus_allowed_list'] = line.split(':',1)[1].strip()
    except OSError:
        pass
    try:
        st = open('/proc/%d/stat' % pid).read().split()
        d['observed_cpu'] = int(st[38])
        d['state'] = st[2]
    except (OSError, IndexError, ValueError):
        pass
    try:
        d['cgroup'] = open('/proc/%d/cgroup' % pid).read().strip()
    except OSError:
        pass
    return d

def affinity_of(pid):
    try:
        for line in open('/proc/%d/status' % pid):
            if line.startswith('Cpus_allowed_list'): return line.split(':')[1].strip()
    except OSError: pass
    return ''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--stratify', default=''); ap.add_argument('--max-candidates', type=int, default=0)
    ap.add_argument('--time-budget-s', type=float, default=0.0)
    args = ap.parse_args()
    strat = json.load(open(args.stratify)) if args.stratify else None
    os.makedirs(args.out, exist_ok=False)
    plan = json.load(open(args.plan))
    os.makedirs(CGROOT, exist_ok=True)
    if 'cpu' not in read_text(os.path.join(CGROOT,'cgroup.subtree_control')).split():
        wfile(os.path.join(CGROOT,'cgroup.subtree_control'), '+cpu')
    logf = open(os.path.join(args.out,'runner.log'),'a')
    def log(m):
        line = '%.3f %s' % (time.time(), m); print(line, flush=True); logf.write(line+'\n'); logf.flush()
    cand_path = os.path.join(args.out, 'candidates.csv')
    cand_f = open(cand_path,'w', newline='')
    cand_w = csv.writer(cand_f); cand_w.writerow(['run_id','phase_ms','concentration','bin','decision','reason','wall'])
    filled = {}; bins = []
    if strat:
        bins = strat['bins']
    t_start = time.monotonic()
    ok = rej = fail = 0
    i = 0
    while True:
        if strat and args.max_candidates and i >= args.max_candidates: log('candidate cap'); break
        if args.time_budget_s and (time.monotonic()-t_start) > args.time_budget_s: log('time budget'); break
        if strat and all(filled.get(b['name'],0) >= b['target'] for b in bins): log('all bins full'); break
        spec = plan['runs'][i] if (not strat and i < len(plan['runs'])) else (plan['template'] if strat else None)
        if spec is None: break
        rid = ('c%04d' % i) if strat else spec['run_id']
        outdir = os.path.join(args.out, rid)
        os.makedirs(outdir, exist_ok=True)
        base = os.path.join(CGROOT, rid); parent = os.path.join(base,'parent'); child = os.path.join(parent,'child')
        meta = {'run_id':rid,'index':i,'spec':spec,'kernel':os.uname().release,'started_wall':time.strftime('%Y-%m-%dT%H:%M:%S%z')}
        proc = None; mon = None; t0 = time.monotonic_ns(); accepted = False; reason = ''
        def decide(d):
            if not strat: return ('accept','')
            for b in bins:
                if b['lo'] <= d < b['hi']:
                    if filled.get(b['name'],0) < b['target']: return ('accept', b['name'])
                    return ('reject', 'bin_full')
            return ('reject','out_of_bins')
        try:
            os.makedirs(child, exist_ok=True)
            wfile(os.path.join(base,'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent,'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent,'cpu.max'), spec['parent_max'])
            wfile(os.path.join(child,'cpu.max'), spec['child_max'])
            meta['effective'] = {'parent_cpu_max':read_text(os.path.join(parent,'cpu.max')),
                                 'child_cpu_max':read_text(os.path.join(child,'cpu.max'))}
            ps0 = read_stat(parent); cs0 = read_stat(child); sys0 = proc_stat()
            mon = None if NO_MON else Monitor(parent, child, os.path.join(outdir,'statmon.tsv'), decide if strat else None)
            if mon is not None:
                mon.t0 = t0
                mon.start()
            cmd = [BIN,'--cpu','0','--warmup-ms',str(spec.get('warmup_ms',3000)),'--idle-ms','0',
                   '--measure-ms',str(spec.get('measure_ms',10000)),'--cycles','1','--mode','direct',
                   '--out-prefix',os.path.join(outdir,'load'),'--warm-prefix',os.path.join(outdir,'warm'),
                   '--beacon',os.path.join(outdir,'beacon.txt'),'--label',spec['case'],'--id',rid,'--cgroup',child]
            if spec.get('burst_on_ms') is not None:
                cmd += ['--burst-on-ms',str(spec['burst_on_ms']),'--burst-off-ms',str(spec['burst_off_ms'])]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            meta['pid'] = proc.pid
            if mon is not None: mon.pid = proc.pid
            snap = {}
            def _snap(pid=proc.pid):
                time.sleep(1.0)
                snap.update(proc_snapshot(pid))
            th = threading.Thread(target=_snap, daemon=True); th.start()
            if strat:
                while proc.poll() is None and mon.decided is None and (time.monotonic()-t_start) < 3600:
                    time.sleep(0.005)
                if mon.decided is not None and mon.decided[0] == 'reject':
                    reason = mon.decided[1]
                    proc.kill(); proc.wait(timeout=5)
                else:
                    proc.communicate(timeout=spec.get('warmup_ms',3000)/1000+spec.get('measure_ms',10000)/1000+30)
            else:
                proc.communicate(timeout=spec.get('warmup_ms',3000)/1000+spec.get('measure_ms',10000)/1000+30)
            th.join(timeout=2)
            meta['affinity'] = snap.get('cpus_allowed_list', '')
            meta['proc_snapshot_1s'] = dict(snap)
            if reason:
                meta['status'] = 'rejected'; rej += 1
                for f in ('load.bin','warm.bin'):
                    try: os.unlink(os.path.join(outdir,f))
                    except OSError: pass
            else:
                if proc.returncode != 0: raise RuntimeError('rc=%d %s' % (proc.returncode, (proc.stderr.read() or '')[:200]))
                time.sleep(0.05)
                meta['proc_stat'] = {'before':sys0,'after':proc_stat()}
                meta['nr_migrations'] = (mon.migrations if mon is not None else None)
                meta['parent_stat'] = {'before':ps0,'after':read_stat(parent)}
                meta['child_stat'] = {'before':cs0,'after':read_stat(child)}
                bp = os.path.join(outdir,'beacon.txt'); beacon = {}
                if os.path.exists(bp):
                    for line in open(bp):
                        if '=' in line:
                            k,v = line.strip().split('=',1)
                            try: beacon[k] = int(v)
                            except ValueError: pass
                meta['beacon'] = beacon
                meta['phase'] = (mon.phase if mon is not None else None); meta['phase_concentration'] = (getattr(mon,'conc',None) if mon is not None else None)
                meta['n_events_parent'] = (getattr(mon,'npe',None) if mon is not None else None); meta['n_events_child'] = (getattr(mon,'nce',None) if mon is not None else None)
                meta['status'] = 'ok'; ok += 1; accepted = True
                if strat and mon.decided and mon.decided[0]=='accept':
                    filled[mon.decided[1]] = filled.get(mon.decided[1],0)+1
        except Exception as e:
            meta['status'] = 'error'; meta['error'] = repr(e); fail += 1
            log('ERROR %s %r' % (rid, e))
            if proc is not None and proc.poll() is None: proc.kill()
        finally:
            if mon is not None: mon.stop_evt.set(); mon.join(timeout=2)
            for d in (child, parent, base):
                try: os.rmdir(d)
                except OSError: pass
            meta['duration_s'] = round((time.monotonic_ns()-t0)/1e9, 2)
            json.dump(meta, open(os.path.join(outdir,'run.json'),'w'), indent=1)
            if strat:
                cand_w.writerow([rid, mon.phase if mon else '', getattr(mon,'conc','') if mon else '',
                                 (mon.decided[1] if mon and mon.decided and mon.decided[0]=='accept' else ''),
                                 'accept' if accepted else ('reject' if reason else 'error'), reason, meta['started_wall']])
                cand_f.flush()
            log('run %s case=%s status=%s phase=%s dur=%.1fs' % (rid, spec.get('case'), meta['status'],
                (round(mon.phase,3) if mon is not None and mon.phase is not None else None), meta['duration_s']))
        i += 1
    cand_f.close()
    json.dump({'ok':ok,'rejected':rej,'fail':fail,'filled':filled}, open(os.path.join(args.out,'summary.json'),'w'), indent=1)
    log('DONE ok=%d rejected=%d fail=%d filled=%s' % (ok, rej, fail, filled))
    return 0

if __name__ == '__main__': sys.exit(main())