#!/bin/bash
# One-click environment check (safe read-only). Optional: check_env.sh --ssh TARGET (alias/IP supplied by caller, never stored).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
echo "== local environment"; uname -a; python3 --version; g++ --version | head -1; command -v redis-server || true
python3 - <<'PY'
import importlib
for m in ('numpy','pandas','matplotlib'):
 try:
  mod=importlib.import_module(m); print(m,getattr(mod,'__version__','?'))
 except Exception as e: print(m,'MISSING',e)
PY
if [ "${1:-}" = "--ssh" ] && [ -n "${2:-}" ]; then
  echo "== read-only remote check: $2"
  ssh -n -o BatchMode=yes -o ConnectTimeout=10 "$2" 'uname -a; nproc; cut -d" " -f1-3 /proc/loadavg; cat /sys/fs/cgroup/cgroup.controllers 2>/dev/null; test -d /sys/fs/cgroup/r19_delegated && echo r19_subtree_exists=1 || echo r19_subtree_exists=0; command -v redis-server; python3 --version; g++ --version | head -1; pgrep -c redis-server || true'
fi
