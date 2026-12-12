#!/usr/bin/env python3
"""Ultra-light read-only host telemetry collector (host-only, no PVE API).

Reads ONLY in-memory procfs files on the remote host:
  /proc/stat, /proc/pressure/cpu, /proc/loadavg, /proc/meminfo, /proc/uptime
No PVE API calls, no remote file writes: the remote side is a pure reader and
the JSONL is written locally on this machine. Default interval 300 s (5 min).

The SSH session is restarted automatically if the connection drops, until the
target duration (default 168 h) has elapsed.

Usage:
  python3 collect_pve_light.py --host <addr> --port 2828 --identity ~/.ssh/sci2_key \
      --interval-seconds 300 --hours 168 --output research_data/vps2_readonly/pve_host_light.jsonl
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

REMOTE = r'''import datetime as dt
import json
import sys
import time

interval = int(sys.argv[1])
deadline = time.monotonic() + int(sys.argv[2])

def read(path):
    try:
        with open(path, encoding="ascii") as fh:
            return fh.read()
    except OSError:
        return None

while True:
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    counters = None
    stat = read("/proc/stat")
    if stat:
        fields = stat.splitlines()[0].split()
        if fields and fields[0] == "cpu":
            names = ("user", "nice", "system", "idle", "iowait", "irq",
                     "softirq", "steal", "guest", "guest_nice")
            counters = dict(zip(names, (int(x) for x in fields[1:11])))
            counters["total"] = sum(counters.values())
    psi = {}
    for ln in (read("/proc/pressure/cpu") or "").splitlines():
        parts = ln.split()
        if parts:
            psi[parts[0]] = {k: (float(v) if k.startswith("avg") else int(v))
                             for k, v in (p.split("=", 1) for p in parts[1:])}
    mem = {}
    for ln in (read("/proc/meminfo") or "").splitlines():
        parts = ln.split()
        if parts and parts[0] in ("MemTotal:", "MemAvailable:", "SwapFree:"):
            mem[parts[0][:-1]] = int(parts[1]) * 1024
    sample = {
        "timestamp_utc": stamp,
        "host_cpu_counters": counters,
        "host_cpu_pressure": psi or None,
        "loadavg": (read("/proc/loadavg") or "").strip() or None,
        "mem_total_bytes": mem.get("MemTotal"),
        "mem_available_bytes": mem.get("MemAvailable"),
        "swap_free_bytes": mem.get("SwapFree"),
        "uptime_s": float((read("/proc/uptime") or "0 0").split()[0]),
    }
    print(json.dumps(sample, separators=(",", ":")), flush=True)
    if time.monotonic() >= deadline:
        break
    time.sleep(interval)
'''


def one_session(args, seconds_left, sink) -> int:
    ssh = ["ssh", "-T", "-p", str(args.port)]
    if args.identity:
        ssh += ["-i", args.identity, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes"]
    else:
        ssh += [
            "-o", "PreferredAuthentications=password",
            "-o", "PubkeyAuthentication=no",
            "-o", "PasswordAuthentication=yes",
            "-o", "KbdInteractiveAuthentication=no",
            "-o", "NumberOfPasswordPrompts=1",
        ]
    ssh += [
        "-o", "ConnectTimeout=15",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=3",
        "-o", "StrictHostKeyChecking=accept-new",
        f"{args.user}@{args.host}",
        "python3", "-u", "-", str(args.interval_seconds), str(int(seconds_left)),
    ]
    proc = subprocess.Popen(ssh, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            text=True, bufsize=1, errors="replace")
    assert proc.stdin is not None and proc.stdout is not None
    proc.stdin.write(REMOTE)
    proc.stdin.close()
    count = 0
    for line in proc.stdout:
        try:
            sample = json.loads(line)
        except json.JSONDecodeError:
            continue
        sink.write(json.dumps(sample, separators=(",", ":")) + "\n")
        sink.flush()
        count += 1
        if count == 1 or count % 12 == 0:
            print(f"samples={count}", file=sys.stderr, flush=True)
    proc.wait()
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", default="root")
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--identity", help="SSH private key; disables password auth")
    parser.add_argument("--interval-seconds", type=int, default=300)
    parser.add_argument("--hours", type=int, default=168)
    parser.add_argument("--retry-wait-seconds", type=int, default=20)
    parser.add_argument("--output",
                        default="research_data/vps2_readonly/pve_host_light.jsonl")
    args = parser.parse_args()
    if args.interval_seconds < 60 or args.hours < 1:
        parser.error("use interval >= 60 s and hours >= 1")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(output.parent, 0o700)
    deadline = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=args.hours)
    total = 0
    with open(output, "a", encoding="utf-8", buffering=1) as sink:
        while dt.datetime.now(dt.timezone.utc) < deadline:
            seconds_left = (deadline - dt.datetime.now(dt.timezone.utc)).total_seconds()
            got = one_session(args, seconds_left, sink)
            total += got
            if dt.datetime.now(dt.timezone.utc) >= deadline:
                break
            print(f"session ended after {got} samples; reconnecting in "
                  f"{args.retry_wait_seconds}s", file=sys.stderr, flush=True)
            import time as _t
            _t.sleep(args.retry_wait_seconds)
    print(f"collection ended: total new samples={total}; output={output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
