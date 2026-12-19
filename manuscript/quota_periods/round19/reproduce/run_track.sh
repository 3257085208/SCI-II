#!/bin/bash
# Safe runner wrapper. Does NOT contain any host/IP/port/password. Requires explicit env opt-in R19_REAL_CONFIRM=YES.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PLAN="${1:?plan path}"; NODE="${2:?authorized node alias}"; TRACK="${3:?track id}"; OUT="${4:-results/$NODE}"; RAW="${5:-raw/$NODE}"; WORK="${R19_WORK:-/tmp/r19_work}"; SUB="${R19_SUBTREE:-/sys/fs/cgroup/r19_delegated}"
if [ "${R19_REAL_CONFIRM:-}" != "YES" ]; then echo "SAFE MODE: set R19_REAL_CONFIRM=YES only on an authorized idle node with fresh delegated subtree"; echo "command would be: python3 -u harness/r19run.py --plan $PLAN --node $NODE --track $TRACK --out $OUT --raw-dir $RAW --work $WORK --subtree $SUB"; exit 0; fi
echo "load=$(cut -d' ' -f1-3 /proc/loadavg)"; test "$(find "$SUB" -mindepth 1 -maxdepth 1 -type d | wc -l)" -eq 0 || { echo "subtree not empty"; exit 2; }
exec python3 -u harness/r19run.py --plan "$PLAN" --node "$NODE" --track "$TRACK" --out "$OUT" --raw-dir "$RAW" --work "$WORK" --subtree "$SUB"
