#!/bin/bash
# Removes only explicitly named Round19 work/subtree on this host after verifying no r19 runner process.
set -euo pipefail
WORK="${R19_WORK:-/tmp/r19_work}"; SUB="${R19_SUBTREE:-/sys/fs/cgroup/r19_delegated}"; ROOT19="${R19_ROOT_DIR:-/root/r19}"
if pgrep -af 'r19run\.py|r19xrun\.py|r19drun\.py|mechanism_runner\.py' | grep -v pgrep >/dev/null; then echo "refusing cleanup: runner process exists"; exit 2; fi
if [ -d "$SUB" ] && [ "$(find "$SUB" -mindepth 1 -maxdepth 1 -type d | wc -l)" -ne 0 ]; then echo "refusing cleanup: subtree not empty"; exit 2; fi
rm -rf "$WORK" "$ROOT19"; rmdir "$SUB" 2>/dev/null || true
echo "cleanup checked: work_exists=$(test -d "$WORK" && echo 1 || echo 0) root19_exists=$(test -d "$ROOT19" && echo 1 || echo 0) subtree_exists=$(test -d "$SUB" && echo 1 || echo 0)"