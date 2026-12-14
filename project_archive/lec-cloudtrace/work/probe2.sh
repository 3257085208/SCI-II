echo "@A"
ls -1 /usr/bin/python* /usr/local/bin/python* 2>/dev/null | head
ls -1 /usr/lib/python3* -d 2>/dev/null | head
for c in perl gcc cc awk mawk gawk busybox tcc clang; do printf "%s=%s\n" "$c" "$(command -v $c 2>/dev/null)"; done
echo "osrel=$(tr "\n" " " < /etc/os-release)"
echo "@B"
echo "cgroup_self=$(cat /proc/self/cgroup)"
for f in /sys/fs/cgroup/cpu.max /sys/fs/cgroup/cpu.stat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control; do printf "%s=[%s]\n" "$f" "$(cat $f 2>/dev/null | tr "\n" " ")"; done
echo "cpu_v1_quota=$(cat /sys/fs/cgroup/cpu/cpu.cfs_quota_us 2>/dev/null) $(cat /sys/fs/cgroup/cpu/cpu.cfs_period_us 2>/dev/null)"
echo "psi=$(cat /proc/pressure/cpu 2>/dev/null)"
echo "stat_line=$(grep '^cpu ' /proc/stat)"
echo "@C"