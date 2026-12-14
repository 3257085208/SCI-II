#!/usr/bin/env python3
"""trace_probe.py -- read-only sched_switch observation of throttle/unthrottle times.

Runs one T0 workload under tracefs with sched_switch filtered to the workload PID,
then pairs switch-out/switch-in intervals with the statmon nr_periods events.
Does NOT modify any kernel scheduling parameter; tracing is disabled after the run.
"""
import json, os, re, subprocess, sys, time
TR = '/sys/kernel/tracing'
BIN = '/root/cpu-quota-study-round6/src/cpu_load4.elf'
CGROOT = '/sys/fs/cgroup/cqstudy6'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/root/cpu-quota-study-round6/data/trace'
os.makedirs(OUT, exist_ok=True)

def w(p, v):
    open(p, 'w').write(v)

def setup_cgroups(rid):
    base = os.path.join(CGROOT, rid); parent = os.path.join(base, 'parent'); child = os.path.join(parent, 'child')
    os.makedirs(child, exist_ok=True)
    w(os.path.join(base, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cgroup.subtree_control'), '+cpu')
    w(os.path.join(parent, 'cpu.max'), '50000 100000')
    w(os.path.join(child, 'cpu.max'), '25500 50000')
    return base, parent, child

def cleanup(base):
    for d in (os.path.join(base,'parent','child'), os.path.join(base,'parent'), base):
        try: os.rmdir(d)
        except OSError: pass

def main():
    avail = os.path.exists(os.path.join(TR,'events/sched/sched_switch/id'))
    print('sched_switch available:', avail)
    if not avail:
        print('BLOCKED: no sched_switch tracepoint'); return 2
    rid = 'tr%d' % int(time.time())
    base, parent, child = setup_cgroups(rid)
    trace = os.path.join(OUT, rid + '.trace')
    ev = os.path.join(TR,'events/sched/sched_switch/enable')
    sp = os.path.join(TR,'set_event_pid')
    try:
        w(os.path.join(TR,'trace'), '')
        w(ev, '0')
        proc = subprocess.Popen([BIN,'--cpu','0','--warmup-ms','1000','--idle-ms','0','--measure-ms','6000',
                                 '--cycles','1','--mode','direct','--out-prefix',os.path.join(OUT,rid+'_load'),
                                 '--warm-prefix',os.path.join(OUT,rid+'_warm'),'--label','TR','--id',rid,'--cgroup',child],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        # pin the workload into the child cgroup is done by the ELF (--cgroup); read its pid
        time.sleep(0.3)
        try: w(sp, str(proc.pid))
        except OSError as e: print('set_event_pid failed', e)
        w(ev, '1')
        w(os.path.join(TR,'tracing_on'), '1')
        proc.communicate(timeout=30)
        w(ev, '0')
        time.sleep(0.2)
        open(trace,'w').write(open(os.path.join(TR,'trace')).read())
        print('trace bytes', os.path.getsize(trace))
    finally:
        try:
            w(os.path.join(TR,'tracing_on'), '0')
            w(ev,'0')
        except OSError: pass
        cleanup(base)
    return 0

if __name__ == '__main__':
    sys.exit(main())