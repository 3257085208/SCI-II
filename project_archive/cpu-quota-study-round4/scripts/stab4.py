#!/usr/bin/env python3
"""stab4.py -- Phase 11 stability experiment (separate from the main validation set).

conditions:
  keep_all    : parent and child cgroups stay alive between runs
  keep_parent : parent stays alive, child is recreated for every run
  fresh       : both cgroups are recreated for every run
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
import predictor  # noqa: E402

CGROOT = '/sys/fs/cgroup/cqstudy4'
BIN = '/root/cpu-quota-study-round4/src/cpu_load4.elf'
PREDICT_AT_MS = 2800.0


def wfile(path, val):
    with open(path, 'w') as f:
        f.write(val)


def read_text(path):
    try:
        return open(path).read().strip()
    except OSError:
        return ''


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


def append_jsonl(path, rec):
    with open(path, 'a') as f:
        f.write(json.dumps(rec, sort_keys=True) + '\n'); f.flush(); os.fsync(f.fileno())


class Monitor(threading.Thread):
    def __init__(self, parent, child, out_tsv, ctx):
        super().__init__(daemon=True)
        self.parent = parent; self.child = child; self.out = out_tsv; self.ctx = ctx
        self.stop_evt = threading.Event(); self.samples = []; self.prediction = None

    def run(self):
        try:
            os.sched_setaffinity(0, {1})
        except OSError:
            pass
        lines = ['t_before_ns\tt_parent_ns\tt_child_ns\tp_periods\tp_throttled\tp_throttled_usec\tc_periods\tc_throttled\tc_throttled_usec']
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
            lines.append('%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d' % (tb, tp, tc, s['p_periods'], s['p_throttled'], s['p_throttled_usec'], s['c_periods'], s['c_throttled'], s['c_throttled_usec']))
            if self.prediction is None and tb / 1e6 >= PREDICT_AT_MS:
                try:
                    rec = predictor.predict(self.samples, {**self.ctx, 'cutoff_mono_ns': t0 + tb})
                    rec['prediction_mono_ns'] = time.monotonic_ns()
                    rec['prediction_wall'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
                    rec['predictor_sha256'] = self.ctx['predictor_sha256']
                    append_jsonl(self.ctx['pred_path'], rec)
                    self.prediction = rec
                except Exception as e:
                    rec = {'run_id': self.ctx['run_id'], 'case': self.ctx['case'], 'prediction': 'FAILED', 'error': repr(e)}
                    append_jsonl(self.ctx['pred_path'], rec)
                    self.prediction = rec
            time.sleep(0.001)
        with open(self.out, 'w') as f:
            f.write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--condition', required=True, choices=['keep_all', 'keep_parent', 'fresh'])
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--out', required=True)
    ap.add_argument('--predictions', required=True)
    ap.add_argument('--frozen', required=True)
    args = ap.parse_args()
    frozen = json.load(open(args.frozen))
    pred_sha = sha256_file(os.path.join(ROOT, 'predictor.py'))
    assert pred_sha == frozen['predictor_sha256'], 'predictor hash mismatch'
    os.makedirs(args.out, exist_ok=False)
    base = os.path.join(CGROOT, 'stab_' + args.condition)
    parent = os.path.join(base, 'parent'); child = os.path.join(parent, 'child')
    os.makedirs(CGROOT, exist_ok=True)
    if 'cpu' not in read_text(os.path.join(CGROOT, 'cgroup.subtree_control')).split():
        wfile(os.path.join(CGROOT, 'cgroup.subtree_control'), '+cpu')
    def ensure_parent():
        os.makedirs(parent, exist_ok=True)
        wfile(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
        wfile(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
        wfile(os.path.join(parent, 'cpu.max'), '50000 100000')
    def ensure_child():
        os.makedirs(child, exist_ok=True)
        wfile(os.path.join(child, 'cpu.max'), '25500 50000')
    def drop(p):
        try: os.rmdir(p)
        except OSError: pass
    if args.condition in ('keep_all', 'keep_parent'):
        ensure_parent()
    ok = 0
    for i in range(args.n):
        rid = 'stab_%s_%02d' % (args.condition, i)
        outdir = os.path.join(args.out, rid)
        os.makedirs(outdir)
        if args.condition in ('keep_all', 'keep_parent'):
            ensure_parent()
        else:
            ensure_parent()
        if args.condition == 'keep_all' and i > 0:
            pass
        else:
            ensure_child()
        t0 = time.monotonic_ns()
        ctx = {'run_id': rid, 'case': 'STAB_' + args.condition, 'parent_max': '50000 100000',
               'child_max': '25500 50000', 't0': t0, 'predictor_sha256': pred_sha, 'pred_path': args.predictions}
        mon = Monitor(parent, child, os.path.join(outdir, 'statmon.tsv'), ctx); mon.start()
        cmd = [BIN, '--cpu', '0', '--warmup-ms', '3000', '--idle-ms', '0', '--measure-ms', '10000',
               '--cycles', '1', '--mode', 'direct', '--out-prefix', os.path.join(outdir, 'load'),
               '--warm-prefix', os.path.join(outdir, 'warm'), '--beacon', os.path.join(outdir, 'beacon.txt'),
               '--label', 'STAB', '--id', rid, '--cgroup', child]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = proc.communicate(timeout=45)
        time.sleep(0.05)
        mon.stop_evt.set(); mon.join(timeout=2)
        meta = {'run_id': rid, 'condition': args.condition, 'index': i, 'status': 'ok' if proc.returncode == 0 else 'error',
                'returncode': proc.returncode, 'stdout': out.strip(), 'stderr': err.strip(),
                'prediction': mon.prediction, 'parent_stat': {'after': read_stat(parent)}, 'child_stat': {'after': read_stat(child)}}
        bpath = os.path.join(outdir, 'beacon.txt')
        if os.path.exists(bpath):
            b = {}
            for line in open(bpath):
                if '=' in line:
                    k, v = line.strip().split('=', 1); b[k] = int(v)
            meta['beacon'] = b
            p_mono = (mon.prediction or {}).get('prediction_mono_ns')
            if p_mono and 'mono_meas_start_ns' in b:
                meta['prediction_lead_ns'] = b['mono_meas_start_ns'] - p_mono
        json.dump(meta, open(os.path.join(outdir, 'run.json'), 'w'), indent=1)
        ok += 1 if proc.returncode == 0 else 0
        if args.condition == 'keep_all' and i == 0:
            pass
        if args.condition == 'fresh':
            drop(child); drop(parent)
        elif args.condition == 'keep_parent':
            drop(child)
        print('%s %s rc=%d pred=%s lead=%s' % (rid, args.condition, proc.returncode,
              (mon.prediction or {}).get('prediction'), meta.get('prediction_lead_ns')), flush=True)
    print('DONE', args.condition, ok, '/', args.n)


if __name__ == '__main__':
    main()
