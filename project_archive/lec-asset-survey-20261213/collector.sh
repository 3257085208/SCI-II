#!/bin/sh
# collector.sh - read-only Linux host inventory collector
# Emits "KEY|VALUE" lines grouped by "@SECTION|name". No writes, no restarts, no stress.
# Usage on target: sh -s < collector.sh     (or)  ./collector.sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$PATH
export LC_ALL=C

p() { printf "%s|%s\n" "$1" "$2"; }
sec() { printf "@SEC|%s\n" "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
rd() { [ -r "$1" ] && head -c 4096 "$1" 2>/dev/null | tr -d "\r" | tr "\n" " "; }
val() { v=$(rd "$1"); v=$(printf "%s" "$v" | sed "s/[[:space:]]*$//"); echo "$v"; }

sec meta
p hostname "$(hostname 2>/dev/null)"
p date_utc "$(date -u +%Y-%m-%dT%H:%M:%SZ 2>/dev/null)"
p kernel "$(uname -r 2>/dev/null)"
p arch "$(uname -m 2>/dev/null)"
p uname_all "$(uname -srmo 2>/dev/null | tr -d "\n")"
if [ -r /etc/os-release ]; then
  . /etc/os-release 2>/dev/null
  p os_name "${NAME:-}"
  p os_version "${VERSION:-}"
  p os_id "${ID:-}"
  p os_pretty "${PRETTY_NAME:-}"
fi
p uptime_sec "$(cut -d. -f1 /proc/uptime 2>/dev/null)"
p uptime_human "$(uptime 2>/dev/null | sed "s/^ *//")"

sec virt
if have systemd-detect-virt; then p virt_detect "$(systemd-detect-virt 2>/dev/null)"; fi
p virt_container "$(systemd-detect-virt --container 2>/dev/null)"
p proc1_env_hint "$(tr "\\0" "\\n" </proc/1/environ 2>/dev/null | grep -ciE "container|lxc|docker" 2>/dev/null)"
p dockerenv "$([ -f /.dockerenv ] && echo yes || echo no)"
p hypervisor_sys "$(ls /sys/hypervisor/ 2>/dev/null | tr "\n" ",")"
p hv_type "$(val /sys/hypervisor/type)"
p kvm_module "$(grep -c "^kvm" /proc/modules 2>/dev/null)"
p dev_kvm "$([ -e /dev/kvm ] && echo present || echo absent)"
p dev_kvm_perm "$(ls -l /dev/kvm 2>/dev/null | awk "{print \$1 \" \" \$3 \":\" \$4}")"
p cgroup_version "$(stat -fc %T /sys/fs/cgroup 2>/dev/null)"
p cgroup_self "$(cat /proc/self/cgroup 2>/dev/null | tr "\n" ",")"
p cgroup_controllers "$(cat /sys/fs/cgroup/cgroup.controllers 2>/dev/null)"
p cgroup_subtree "$(cat /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null)"
p numa_online "$(cat /sys/devices/system/node/online 2>/dev/null)"
p numa_nodes "$(ls -d /sys/devices/system/node/node[0-9]* 2>/dev/null | wc -l | tr -d " ")"

sec cpu
p cpu_count_total "$(grep -c "^processor" /proc/cpuinfo 2>/dev/null)"
p cpu_model "$(grep -m1 "^model name" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_models_distinct "$(grep "^model name" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sort -u | wc -l | tr -d " ")"
p cpu_vendor "$(grep -m1 "^vendor_id" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_family "$(grep -m1 "^cpu family" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_model_num "$(grep -m1 "^model[[:space:]]*:" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_stepping "$(grep -m1 "^stepping" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_mhz_sample "$(grep "^cpu MHz" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//" | sort -u | head -8 | tr "\n" ",")"
p cpu_flags "$(grep -m1 "^flags" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_features_arm "$(grep -m1 "^Features" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cpu_bogomips "$(grep -m1 "^bogomips" /proc/cpuinfo 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p nproc "$(nproc 2>/dev/null)"
p affinity_allowed "$(grep Cpus_allowed_list /proc/self/status 2>/dev/null | cut -d: -f2- | sed "s/^ *//")"
p cgroup_cpu_max "$(cat /sys/fs/cgroup/cpu.max 2>/dev/null)"
p cgroup_cpu_max_self "$(cat /sys/fs/cgroup/cpu.max 2>/dev/null)"
p cgroup_cpu_weight "$(cat /sys/fs/cgroup/cpu.weight 2>/dev/null)"
p cpushares "$(cat /proc/self/cpuset 2>/dev/null)"
if have lscpu; then
  p lscpu_summary "$(lscpu 2>/dev/null | grep -E "^(Architecture|CPU\(s\)|On-line|Thread|Core|Socket|NUMA|Vendor|Model name|Virtualization|Hypervisor|BogoMIPS|Flags|Caches|L1d|L1i|L2|L3|CPU max|CPU min|Scala)" | sed "s/  */ /g" | tr "\n" ";")"
fi
p cache_l1d "$(val /sys/devices/system/cpu/cpu0/cache/index0/size)"
p cache_l1i "$(val /sys/devices/system/cpu/cpu0/cache/index1/size)"
p cache_l2 "$(val /sys/devices/system/cpu/cpu0/cache/index2/size)"
p cache_l3 "$(val /sys/devices/system/cpu/cpu0/cache/index3/size)"
p topology_sockets "$(for c in /sys/devices/system/cpu/cpu[0-9]*/topology/physical_package_id; do cat $c 2>/dev/null; echo; done | sort -u | grep -c . 2>/dev/null)"
p topology_pkg_ids "$(for c in /sys/devices/system/cpu/cpu[0-9]*/topology/physical_package_id; do cat $c 2>/dev/null; done | sort -u | tr "\n" ",")"
p topology_core_ids "$(for c in /sys/devices/system/cpu/cpu[0-9]*/topology/core_id; do cat $c 2>/dev/null; done | sort -u | wc -l | tr -d " ")"
p topology_thread_siblings "$(val /sys/devices/system/cpu/cpu0/topology/thread_siblings_list)"
p cpufreq_driver "$(val /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver)"
p cpufreq_cur "$(val /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq)"
p cpufreq_max "$(val /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq)"
p cpufreq_governor "$(val /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"
p psi_cpu_some "$(grep "^some" /proc/pressure/cpu 2>/dev/null | tr "\n" " ")"
p cpu_stat_cg "$(grep -E "nr_throttled|throttled_usec" /sys/fs/cgroup/cpu.stat 2>/dev/null | tr "\n" " ")"
# 1s sample: steal / idle share (delta of /proc/stat), no load generated
S1=$(grep "^cpu " /proc/stat 2>/dev/null); sleep 1; S2=$(grep "^cpu " /proc/stat 2>/dev/null)
p cpu_steal_pct "$(printf '%s\n%s\n' "$S1" "$S2" | awk 'NR==1{for(i=2;i<=9;i++)a[i]=$i} NR==2{t=0;s=0; for(i=2;i<=9;i++){d=$i-a[i]; t+=d; if(i==9)s=d} if(t>0) printf "%.2f", s*100/t; else print "0"}')"
p cpu_idle_pct "$(printf '%s\n%s\n' "$S1" "$S2" | awk 'NR==1{for(i=2;i<=9;i++)a[i]=$i} NR==2{t=0;s=0; for(i=2;i<=9;i++){d=$i-a[i]; t+=d; if(i==5)s=d} if(t>0) printf "%.2f", s*100/t; else print "0"}')"
p lscpu_model "$(lscpu 2>/dev/null | grep -E "^(Model name|Vendor ID|Architecture|Virtualization|Hypervisor vendor|Virtualization type):" | sed "s/  */ /g" | tr "\n" ";")"
p lscpu_caches "$(lscpu 2>/dev/null | grep -E "^Caches:|^L[0-9]" | sed "s/  */ /g" | tr "\n" ";")"
p kvm_host_mods "$(grep -cE "^kvm_(intel|amd)" /proc/modules 2>/dev/null)"
p dev_kvm_writable "$([ -w /dev/kvm ] && echo yes || echo no)"
p psi_supported "$([ -r /proc/pressure/cpu ] && echo yes || echo no)"
p dmi_sys_vendor "$(val /sys/class/dmi/id/sys_vendor)"
p dmi_product "$(val /sys/class/dmi/id/product_name)"
p dmi_bios "$(val /sys/class/dmi/id/bios_vendor)"
p kernel_cmdline "$(cat /proc/cmdline 2>/dev/null)"
p swap_devices "$(cat /proc/swaps 2>/dev/null | tail -n +2 | awk "{print \$1\"(\"\$3\"KB)\"}" | tr "\n" ";")"

sec mem
p mem_total_kb "$(awk "/^MemTotal/{print \$2}" /proc/meminfo 2>/dev/null)"
p mem_free_kb "$(awk "/^MemFree/{print \$2}" /proc/meminfo 2>/dev/null)"
p mem_available_kb "$(awk "/^MemAvailable/{print \$2}" /proc/meminfo 2>/dev/null)"
p mem_buffers_kb "$(awk "/^Buffers/{print \$2}" /proc/meminfo 2>/dev/null)"
p mem_cached_kb "$(awk "/^Cached:/{print \$2}" /proc/meminfo 2>/dev/null)"
p swap_total_kb "$(awk "/^SwapTotal/{print \$2}" /proc/meminfo 2>/dev/null)"
p swap_free_kb "$(awk "/^SwapFree/{print \$2}" /proc/meminfo 2>/dev/null)"
p hugepages_total "$(awk "/^HugePages_Total/{print \$2}" /proc/meminfo 2>/dev/null)"
p hugepages_free "$(awk "/^HugePages_Free/{print \$2}" /proc/meminfo 2>/dev/null)"
p hugepages_size_kb "$(awk "/^Hugepagesize/{print \$2}" /proc/meminfo 2>/dev/null)"
p thp_enabled "$(val /sys/kernel/mm/transparent_hugepage/enabled)"
p psi_mem_some "$(grep "^some" /proc/pressure/memory 2>/dev/null | tr "\n" " ")"

sec disk
if have lsblk; then
  p lsblk "$(lsblk -d -n -o NAME,SIZE,ROTA,TYPE,MODEL,TRAN 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
  p lsblk_tree "$(lsblk -n -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
fi
p df "$(df -hT -x tmpfs -x devtmpfs 2>/dev/null | tail -n +2 | awk "{print \$1\"|\"\$2\"|\"\$3\"|\"\$4\"|\"\$5\"|\"\$6\"|\"\$7}" | tr "\n" ";")"
p mdstat "$(grep -E "^md|^[a-z]+ : (active|inactive)" /proc/mdstat 2>/dev/null | tr "\n" ";")"
p lvm_pv "$(have pvs && pvs --noheadings 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
p lvm_vg "$(have vgs && vgs --noheadings 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
p lvm_lv "$(have lvs && lvs --noheadings 2>/dev/null | sed "s/  */ /g" | tr "\n" ";")"
p zfs "$(have zpool && zpool list -H -o name,size,alloc,health 2>/dev/null | tr "\n" ";")"
p btrfs "$(have btrfs && btrfs filesystem show 2>/dev/null | head -6 | tr "\n" ";")"
p diskstats_raw "$(grep -E " (sd|vd|nvme|hd|xvd|md)" /proc/diskstats 2>/dev/null | awk "{print \$3\":\"\$6\":\"\$10}" | tr "\n" ";")"
p psi_io_some "$(grep "^some" /proc/pressure/io 2>/dev/null | tr "\n" " ")"
p mount_count "$(grep -c " /" /proc/mounts 2>/dev/null)"
p fs_readonly_root "$(mount 2>/dev/null | grep " on / " | grep -c "(ro" 2>/dev/null)"

sec net
p ifaces "$(for i in /sys/class/net/*; do n=$(basename $i); echo "$n:$([ -e $i/device ] && echo phys || echo virt):$(cat $i/mtu 2>/dev/null):$(cat $i/operstate 2>/dev/null):$(cat $i/type 2>/dev/null)"; done | tr "\n" ";")"
p v4_addrs "$(ip -4 -o addr show 2>/dev/null | awk "{print \$2\"|\"\$4}" | tr "\n" ";")"
p v6_addrs "$(ip -6 -o addr show scope global 2>/dev/null | awk "{print \$2\"|\"\$4}" | tr "\n" ";")"
p v6_default "$(ip -6 route show default 2>/dev/null | head -3 | tr "\n" ";")"
p v4_default "$(ip -4 route show default 2>/dev/null | head -3 | tr "\n" ";")"
p v6_support "$([ -r /proc/net/if_inet6 ] && echo kernel_ipv6 || echo none)"
p routes_count "$(ip route 2>/dev/null | wc -l | tr -d " ")"
p listen_ports "$(ss -Hltn 2>/dev/null | awk "{print \$4}" | sed "s/.*://" | sort -un | tr "\n" "," )"
p listen_count "$(ss -Hltn 2>/dev/null | wc -l | tr -d " ")"
p sock_summary "$(ss -s 2>/dev/null | tr "\n" " " | sed "s/  */ /g")"
p conn_established "$(ss -Htn state established 2>/dev/null | wc -l | tr -d " ")"
p bgp_179 "$(ss -Hltn 2>/dev/null | grep -c ":179 " 2>/dev/null)"
p iface_speed "$(for i in /sys/class/net/*/speed; do echo "$(basename $(dirname $i))=$(cat $i 2>/dev/null)"; done | tr "\n" ",")"
p link_kinds "$(ip -d -o link show 2>/dev/null | awk "{for(i=1;i<=NF;i++) if(\$i ~ /^(veth|tun|tap|gre|gretap|ipip|sit|wireguard|vxlan|bridge|bond|dummy|ppp|nlmon)$/) printf \"%s:%s;\", \$2, \$i}")"
p tunnel_count "$(ip -o link show type gre 2>/dev/null | wc -l | tr -d " ");$(ip -o link show type tun 2>/dev/null | wc -l | tr -d " ");$(ip -o link show type wireguard 2>/dev/null | wc -l | tr -d " ")"

sec biz
p loadavg "$(cat /proc/loadavg 2>/dev/null)"
p top_procs "$(ps -eo pcpu,pmem,rss,comm --sort=-pcpu 2>/dev/null | head -8 | sed "s/  */ /g" | tr "\n" ";")"
p proc_count "$(ps -e 2>/dev/null | wc -l | tr -d " ")"
p services_running "$(systemctl list-units --type=service --state=running --no-legend --no-pager 2>/dev/null | awk "{print \$1}" | tr "\n" ",")"
p services_all_count "$(systemctl list-units --type=service --no-legend --no-pager 2>/dev/null | wc -l | tr -d " ")"
p failed_units "$(systemctl list-units --failed --no-legend --no-pager 2>/dev/null | wc -l | tr -d " ")"
p timers_count "$(systemctl list-timers --no-legend --no-pager 2>/dev/null | wc -l | tr -d " ")"
p cron_root "$(crontab -l 2>/dev/null | grep -vc "^#" 2>/dev/null)"
p cron_system "$(ls /etc/cron.d 2>/dev/null | wc -l | tr -d " ")"
p docker_present "$(have docker && echo yes || echo no)"
p docker_running "$(docker ps -q 2>/dev/null | wc -l | tr -d " ")"
p docker_all "$(docker ps -aq 2>/dev/null | wc -l | tr -d " ")"
p docker_images "$(docker images -q 2>/dev/null | sort -u | wc -l | tr -d " ")"
p podman_running "$(have podman && podman ps -q 2>/dev/null | wc -l | tr -d " ")"
p libvirt_vms "$(have virsh && virsh list --all 2>/dev/null | grep -cE "running|shut off|paused" 2>/dev/null)"
p qemu_procs "$(pgrep -c qemu 2>/dev/null)"
p lxc_containers "$(have lxc-ls && lxc-ls 2>/dev/null | wc -w | tr -d " ")"
p zfs_arc "$(have arc_summary && echo yes)"
p web_nginx "$(pgrep -c nginx 2>/dev/null)"
p web_apache "$(pgrep -cE "apache2|httpd" 2>/dev/null)"
p web_caddy "$(pgrep -c caddy 2>/dev/null)"
p db_mysql "$(pgrep -cE "mysqld|mariadbd" 2>/dev/null)"
p db_pg "$(pgrep -c postgres 2>/dev/null)"
p db_redis "$(pgrep -c redis-server 2>/dev/null)"
p db_mongo "$(pgrep -c mongod 2>/dev/null)"
p mq_kafka "$(pgrep -c java 2>/dev/null)"
p bgp_bird "$(pgrep -cE "bird|bird2" 2>/dev/null)"
p bgp_frr "$(pgrep -cE "bgpd|frr" 2>/dev/null)"
p vpn_wireguard "$(pgrep -c wireguard 2>/dev/null);$(ip -o link show type wireguard 2>/dev/null | wc -l | tr -d " ")"
p vpn_xray "$(pgrep -cE "xray|v2ray|sing-box|trojan|ss-server|hysteria" 2>/dev/null)"
p proxy_squid "$(pgrep -c squid 2>/dev/null)"
p panel_proc "$(pgrep -fc "lowend|idc|panel|daemon" 2>/dev/null)"
p cgroup_procs_self "$(cat /sys/fs/cgroup/cgroup.procs 2>/dev/null | wc -l | tr -d " ")"
p done_collect "1"
