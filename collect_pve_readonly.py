#!/usr/bin/env python3
"""Collect low-rate, read-only PVE CPU/memory telemetry over SSH.

The SSH password is entered at the OpenSSH prompt and is never stored here.
The collector does not list or save guest names, IP addresses, or VM IDs.
Guest IDs are HMAC-pseudonymized in memory with a per-run random key.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shlex
import subprocess
import sys
import time


REMOTE_PYTHON = r'''import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
import time

salt = secrets.token_bytes(32)
interval = int(sys.argv[1])
duration = int(sys.argv[2])
deadline = time.monotonic() + duration

def pve(path, *options):
    raw = subprocess.check_output(
        ["pvesh", "get", path, "--output-format", "json", *options],
        text=True, stderr=subprocess.DEVNULL, timeout=25
    )
    return json.loads(raw)

def anon(value):
    return hmac.new(salt, str(value).encode(), hashlib.sha256).hexdigest()[:20]

def linux_cpu_counters():
    with open("/proc/stat", encoding="ascii") as f:
        fields = f.readline().split()
    labels = ("user", "nice", "system", "idle", "iowait", "irq", "softirq", "steal")
    values = [int(x) for x in fields[1:9]]
    return {**dict(zip(labels, values)), "total": sum(values)}

def linux_cpu_pressure():
    result = {}
    with open("/proc/pressure/cpu", encoding="ascii") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            result[parts[0]] = {
                key: (float(value) if key.startswith("avg") else int(value))
                for item in parts[1:]
                for key, value in [item.split("=", 1)]
            }
    return result

while True:
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    sample = {"timestamp_utc": stamp, "nodes": [], "guests": [], "host_cpu_counters": None, "host_cpu_pressure": None, "error": None}
    try:
        sample["host_cpu_counters"] = linux_cpu_counters()
        try:
            sample["host_cpu_pressure"] = linux_cpu_pressure()
        except OSError:
            sample["host_cpu_pressure"] = None
        nodes = pve("/nodes")
        for node in nodes:
            name = node.get("node", "")
            status = pve(f"/nodes/{name}/status")
            cpu = status.get("cpuinfo", {})
            memory = status.get("memory", {})
            sample["nodes"].append({
                "node_hash": anon(name),
                "status": node.get("status"),
                "cpu_fraction_raw": status.get("cpu"),
                "logical_cpus": cpu.get("cpus"),
                "physical_cores": cpu.get("cores"),
                "memory_total_bytes": memory.get("total"),
                "memory_used_bytes": memory.get("used"),
            })
        guests = pve("/cluster/resources", "--type", "vm")
        for guest in guests:
            if guest.get("status") != "running":
                continue
            sample["guests"].append({
                "guest_hash": anon(guest.get("vmid", "")),
                "node_hash": anon(guest.get("node", "")),
                "type": guest.get("type"),
                "status": guest.get("status"),
                "vcpus_configured": guest.get("maxcpu"),
                "cpu_fraction_raw": guest.get("cpu"),
                "memory_used_bytes": guest.get("mem"),
                "memory_limit_bytes": guest.get("maxmem"),
            })
    except Exception as exc:
        sample["error"] = type(exc).__name__
    print(json.dumps(sample, separators=(",", ":")), flush=True)
    if time.monotonic() >= deadline:
        break
    time.sleep(interval)
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="PVE host IP or DNS name")
    parser.add_argument("--user", default="root")
    parser.add_argument("--port", type=int, default=22, help="SSH port on the PVE host")
    parser.add_argument(
        "--identity",
        help="SSH private key path; if set, key auth is used instead of a password prompt",
    )
    parser.add_argument("--interval-seconds", type=int, default=60)
    parser.add_argument("--hours", type=int, default=168)
    parser.add_argument(
        "--output",
        default="research_data/ovh_readonly/pve_metrics_v2.jsonl",
        help="Local output path; file permissions are restricted to this user",
    )
    args = parser.parse_args()
    if args.interval_seconds < 30 or args.hours < 1:
        parser.error("use a sampling interval of at least 30 seconds and hours >= 1")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(output.parent, 0o700)
    fd = os.open(output, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600)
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
        "python3", "-u", "-", str(args.interval_seconds), str(args.hours * 3600),
    ]
    # SSH's password prompt uses the controlling terminal; credentials are
    # never added to this command line or written to the output file.
    proc = subprocess.Popen(
        ssh, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1
    )
    assert proc.stdin is not None and proc.stdout is not None
    proc.stdin.write(REMOTE_PYTHON)
    proc.stdin.close()

    count = 0
    start = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    try:
        with os.fdopen(fd, "a", encoding="utf-8", buffering=1) as sink:
            for line in proc.stdout:
                try:
                    sample = json.loads(line)
                except json.JSONDecodeError:
                    continue
                sink.write(json.dumps(sample, separators=(",", ":")) + "\n")
                count += 1
                if sample.get("error"):
                    print(f"sample {count}: PVE read error {sample['error']}", file=sys.stderr, flush=True)
                elif count == 1 or count % 60 == 0:
                    running = len(sample.get("guests", []))
                    print(f"samples={count}; running_guests={running}; output={output}", file=sys.stderr, flush=True)
        code = proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        proc.wait(timeout=10)
        code = 130
    print(f"collection ended: samples={count}; started={start}; output={output}", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
