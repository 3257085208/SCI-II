#!/usr/bin/env python3
"""controller4.py -- round-4 prospective prediction controller.

Per run: fresh cgroups, fresh workload process, 1 ms counter sampling during a 3 s
warm-up and a 10 s measurement.  At 2800 ms (inside warm-up) the frozen predictor is
evaluated on the samples collected so far and appended to predictions.jsonl with fsync;
the workload keeps running and the measurement data are written separately.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import predictor  # frozen module (project root)

CGROOT = '/sys/fs/cgroup/cqstudy5'
BIN = '/root/cpu-quota-study-round5a/src/cpu_load4.elf'
PREDICT_AT_MS = 2800.0


def wfile(path, val):
    with open(path, 'w') as f:
        f.write(val)


def read_text(path):
    try:
        return open(path).read().strip()
    except OSError:
        return ''


def proc_stat():
    with open('/proc/stat') as f:
        lines = f.readlines()
    names = ['user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal', 'guest', 'guest_nice']
    vals = [int(x) for x in lines[0].split()[1:]] + [0] * 10
    d = dict(zip(names, vals))
    for line in lines[1:]:
        if line.startswith('ctxt'):
            d['ctxt'] = int(line.split()[1])
    return d


def read_stat(path):
    d = {}
    try:
        for line in open(os.path.join(path, 'cpu.stat')):
            k, v = line.split()
            d[k] = int(v)
    except (OSError, ValueError):
        return None
    return d


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def append_jsonl(path, rec, do_fsync=True):
    line = json.dumps(rec, sort_keys=True)
    with open(path, 'a') as f:
        f.write(line + '\n')
        f.flush()
        if do_fsync:
            os.fsync(f.fileno())


class Monitor(threading.Thread):
    def __init__(self, parent, child, out_tsv, pred_ctx):
        super().__init__(daemon=True)
        self.parent = parent; self.child = child; self.out = out_tsv
        self.stop_evt = threading.Event(); self.samples = []; self.ctx = pred_ctx
        self.prediction = None; self.prediction_mono = None; self.error = None
        self.pid = None; self.migrations = None; self._last_mig = 0.0

    def run(self):
        try:
            os.sched_setaffinity(0, {1})
        except OSError:
            pass
        head = ['t_before_ns', 't_parent_ns', 't_child_ns', 'p_periods', 'p_throttled',
                'p_throttled_usec', 'c_periods', 'c_throttled', 'c_throttled_usec']
        lines = ['\t'.join(head)]
        t0 = self.ctx['t0']
        while not self.stop_evt.is_set():
            tb = time.monotonic_ns() - t0
            ps = read_stat(self.parent) or {}
            tp = time.monotonic_ns() - t0
            cs = read_stat(self.child) or {}
            tc = time.monotonic_ns() - t0
            s = {'t_before_ns': tb, 't_parent_ns': tp, 't_child_ns': tc,
                 'p_periods': ps.get('nr_periods', -1), 'p_throttled': ps.get('nr_throttled', -1),
                 'p_throttled_usec': ps.get('throttled_usec', -1),
                 'c_periods': cs.get('nr_periods', -1), 'c_throttled': cs.get('nr_throttled', -1),
                 'c_throttled_usec': cs.get('throttled_usec', -1)}
            self.samples.append(s)
            if self.pid and (tb / 1e9 - self._last_mig) > 1.0:
                self._last_mig = tb / 1e9
                try:
                    for line in open('/proc/%d/sched' % self.pid):
                        if 'nr_migrations' in line:
                            self.migrations = int(line.split(':')[1].strip().split()[0])
                except OSError:
                    pass
            lines.append('%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d' % (
                tb, tp, tc, s['p_periods'], s['p_throttled'], s['p_throttled_usec'],
                s['c_periods'], s['c_throttled'], s['c_throttled_usec']))
            if self.prediction is None and tb / 1e6 >= PREDICT_AT_MS:
                try:
                    rec = predictor.predict(self.samples, {**self.ctx, 'cutoff_mono_ns': t0 + tb})
                    rec['prediction_mono_ns'] = time.monotonic_ns()
                    rec['prediction_wall'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
                    rec['predictor_sha256'] = self.ctx['predictor_sha256']
                    rec['frozen_config_sha256'] = self.ctx['frozen_sha256']
                    rec['prev_predictions_sha256'] = (sha256_file(self.ctx['pred_path'])
                                                      if os.path.exists(self.ctx['pred_path']) else '')
                    append_jsonl(self.ctx['pred_path'], rec)
                    self.prediction = rec
                    self.prediction_mono = rec['prediction_mono_ns']
                except Exception as e:  # never backfill silently
                    self.error = repr(e)
                    rec = {'run_id': self.ctx['run_id'], 'case': self.ctx['case'],
                           'prediction': 'FAILED', 'error': repr(e),
                           'prediction_mono_ns': time.monotonic_ns(), 'prediction_wall': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                           'predictor_sha256': self.ctx['predictor_sha256']}
                    append_jsonl(self.ctx['pred_path'], rec)
                    self.prediction = rec
            time.sleep(0.001)
        with open(self.out, 'w') as f:
            f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frozen', required=True)
    ap.add_argument('--predictions', required=True)
    args = ap.parse_args()
    frozen = json.load(open(args.frozen))
    pred_sha = sha256_file(os.path.join(ROOT, 'predictor.py'))
    if pred_sha != frozen['predictor_sha256']:
        print('FATAL: predictor.py hash mismatch', pred_sha, frozen['predictor_sha256']); return 2
    frozen_sha = sha256_file(args.frozen)
    os.makedirs(args.out, exist_ok=False)
    os.makedirs(os.path.dirname(args.predictions) or '.', exist_ok=True)
    plan = json.load(open(args.plan))
    os.makedirs(CGROOT, exist_ok=True)
    if 'cpu' not in read_text(os.path.join(CGROOT, 'cgroup.subtree_control')).split():
        wfile(os.path.join(CGROOT, 'cgroup.subtree_control'), '+cpu')
    logf = open(os.path.join(args.out, 'controller.log'), 'a')
    def log(msg):
        line = '%.3f %s' % (time.time(), msg)
        print(line, flush=True); logf.write(line + '\n'); logf.flush()
    json.dump(plan, open(os.path.join(args.out, 'plan_executed.json'), 'w'), indent=1)
    log('plan=%s runs=%d' % (args.plan, len(plan['runs'])))
    ok = fail = 0
    for i, spec in enumerate(plan['runs']):
        rid = spec.get('run_id') or 'r%04d' % i
        outdir = os.path.join(args.out, rid)
        os.makedirs(outdir, exist_ok=False)
        base = os.path.join(CGROOT, rid); parent = os.path.join(base, 'parent'); child = os.path.join(parent, 'child')
        meta = {'run_id': rid, 'index': i, 'spec': spec, 'kernel': os.uname().release,
                'started_wall': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
        proc = None; mon = None; t0 = time.monotonic_ns()
        try:
            os.makedirs(child, exist_ok=True)
            wfile(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
            wfile(os.path.join(parent, 'cpu.max'), spec['parent_max'])
            wfile(os.path.join(child, 'cpu.max'), spec['child_max'])
            meta['effective'] = {'parent_cpu_max': read_text(os.path.join(parent, 'cpu.max')),
                                 'child_cpu_max': read_text(os.path.join(child, 'cpu.max')),
                                 'parent_burst': read_text(os.path.join(parent, 'cpu.max.burst')),
                                 'child_burst': read_text(os.path.join(child, 'cpu.max.burst'))}
            ps0 = read_stat(parent); cs0 = read_stat(child); sys0 = proc_stat()
            ctx = {'run_id': rid, 'case': spec['case'], 'parent_max': spec['parent_max'],
                   'child_max': spec['child_max'], 't0': t0,
                   'predictor_sha256': pred_sha, 'frozen_sha256': frozen_sha, 'pred_path': args.predictions,
                   'mono_start_ns': t0}
            mon = Monitor(parent, child, os.path.join(outdir, 'statmon.tsv'), ctx)
            mon.start()
            cmd = [BIN, '--cpu', '0', '--warmup-ms', str(spec.get('warmup_ms', 3000)),
                   '--idle-ms', '0', '--measure-ms', str(spec.get('measure_ms', 10000)),
                   '--cycles', '1', '--mode', 'direct', '--out-prefix', os.path.join(outdir, 'load'),
                   '--warm-prefix', os.path.join(outdir, 'warm'),
                   '--beacon', os.path.join(outdir, 'beacon.txt'),
                   '--label', spec['case'], '--id', rid, '--cgroup', child]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            meta['pid'] = proc.pid
            mon.pid = proc.pid
            out, err = proc.communicate(timeout=(spec.get('warmup_ms', 3000) + spec.get('measure_ms', 10000)) / 1000.0 + 30)
            meta['stdout'] = out.strip(); meta['stderr'] = err.strip(); meta['returncode'] = proc.returncode
            if proc.returncode != 0:
                raise RuntimeError('workload rc=%d %s' % (proc.returncode, err[:200]))
            time.sleep(0.05)
            meta['proc_stat'] = {'before': sys0, 'after': proc_stat()}
            meta['nr_migrations'] = mon.migrations
            meta['parent_stat'] = {'before': ps0, 'after': read_stat(parent)}
            meta['child_stat'] = {'before': cs0, 'after': read_stat(child)}
            bpath = os.path.join(outdir, 'beacon.txt')
            if os.path.exists(bpath):
                beacon = {}
                for line in open(bpath):
                    if '=' in line:
                        k, v = line.strip().split('=', 1); beacon[k] = int(v)
                meta['beacon'] = beacon
            if mon.prediction is None:
                meta['prediction_status'] = 'missing'
            else:
                p_mono = mon.prediction.get('prediction_mono_ns')
                m_start = meta.get('beacon', {}).get('mono_meas_start_ns')
                meta['prediction_status'] = ('early' if (p_mono is not None and m_start is not None and p_mono < m_start)
                                             else ('late' if m_start is not None else 'unknown'))
                meta['prediction_lead_ns'] = (m_start - p_mono) if (p_mono is not None and m_start is not None) else None
            meta['status'] = 'ok'; ok += 1
        except Exception as e:
            meta['status'] = 'error'; meta['error'] = repr(e); fail += 1
            log('ERROR %s: %r' % (rid, e))
            if proc is not None and proc.poll() is None:
                proc.kill()
        finally:
            if mon is not None:
                mon.stop_evt.set(); mon.join(timeout=2)
            for d in (child, parent, base):
                try: os.rmdir(d)
                except OSError: pass
            meta['duration_s'] = round((time.monotonic_ns() - t0) / 1e9, 2)
            json.dump(meta, open(os.path.join(outdir, 'run.json'), 'w'), indent=1)
            log('run %s case=%s blk=%s pos=%s status=%s pred=%s lead_ms=%s dur=%.1fs' % (
                rid, spec.get('case'), spec.get('block'), spec.get('pos'), meta['status'],
                (mon.prediction or {}).get('prediction') if mon else None,
                (round(meta['prediction_lead_ns'] / 1e6, 1) if meta.get('prediction_lead_ns') else None),
                meta['duration_s']))
    json.dump({'ok': ok, 'fail': fail}, open(os.path.join(args.out, 'summary.json'), 'w'))
    log('DONE ok=%d fail=%d' % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())