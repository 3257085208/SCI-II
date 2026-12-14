#!/bin/sh
# Alpine/busybox fallback collector fragment (read-only)
p() { printf "%s|%s\n" "$1" "$2"; }
if ! df -hT >/dev/null 2>&1; then
  p df_alt "$(df -h 2>/dev/null | tail -n +2 | awk "{print \$1\"|unknown|\"\$2\"|\"\$3\"|\"\$4\"|\"\$5\"|\"\$6}" | tr "\n" ";")"
fi
p df_alt "$(df -h 2>/dev/null | tail -n +2 | awk "{print \$1\"|unknown|\"\$2\"|\"\$3\"|\"\$4\"|\"\$5\"|\"\$6}" | tr "\n" ";")"
p lsblk_alt "$(lsblk -d -n -o NAME,SIZE,ROTA,TYPE,MODEL 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
p listen_ports_alt "$(awk "NR>1 && \$4==\"0A\" {split(\$2,a,\":\"); print strtonum(\"0x\" a[2])}" /proc/net/tcp /proc/net/tcp6 2>/dev/null | sort -un | tr "\n" ",")"
p conn_established_alt "$(awk "NR>1 && \$4==\"01\"" /proc/net/tcp /proc/net/tcp6 2>/dev/null | wc -l | tr -d " ")"
p services_alt "$(rc-status -a 2>/dev/null | grep -c started);$(ps -eo comm 2>/dev/null | sort -u | tr "\n" ",")"
p os_release_alt "$(cat /etc/os-release 2>/dev/null | tr "\n" " ")"
