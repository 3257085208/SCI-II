#!/bin/bash
set -u
tag=${1:?need B or C}
VMDIR=/root/bench/vm
RES=/root/results/virtbias10-20261213
if [ "$tag" = B ]; then CPU=host; else CPU=host,kvm=off,hypervisor=off; fi
RESULT_IMG="$VMDIR/results-$tag.img"
truncate -s 32M "$RESULT_IMG"
mkfs.ext4 -F -q -L VBRES10 "$RESULT_IMG"
cat > "$VMDIR/seed10/user-data" <<UD
#cloud-config
hostname: vbprobe
manage_etc_hosts: true
ssh_pwauth: false
disable_root: false
runcmd:
  - [ sh, -c, "mkdir -p /mnt/b; mount -o ro -L VBENCH10 /mnt/b; systemd-run --no-block --unit=virtbias-bench --property=Type=oneshot --setenv=GROUP=$tag /bin/bash /mnt/b/comp10-guest.sh; echo SERVICE_STARTED > /dev/ttyS0" ]
UD
printf 'instance-id: virtbias10-%s-%s\nlocal-hostname: vbprobe\n' "$tag" "$(date +%s)" > "$VMDIR/seed10/meta-data"
xorriso -as mkisofs -quiet -o "$VMDIR/seed10.iso" -V cidata -J -R "$VMDIR/seed10"
SERIAL="$VMDIR/linux-run10-$tag-serial.log"
rm -f "$SERIAL"
echo "START_GUEST group=$tag cpu=$CPU $(date -Is)"
if timeout 1800 qemu-system-x86_64 -name "virtbias10-$tag" -machine q35,accel=kvm -cpu "$CPU" \
    -smp 4,sockets=1,cores=4,threads=1 -m 4096 \
    -drive file="$VMDIR/probe.qcow2",if=none,id=d0,format=qcow2,snapshot=on \
    -device ahci,id=ahci -device ide-hd,bus=ahci.0,drive=d0 \
    -drive file="$VMDIR/seed10.iso",media=cdrom,readonly=on,if=none,id=cd1 -device ide-cd,bus=ahci.1,drive=cd1 \
    -drive file="$VMDIR/run10-media.iso",media=cdrom,readonly=on,if=none,id=cd2 -device ide-cd,bus=ahci.2,drive=cd2 \
    -drive file="$RESULT_IMG",if=none,id=dr,format=raw -device ide-hd,bus=ahci.3,drive=dr \
    -netdev user,id=n0 -device e1000,netdev=n0 \
    -display none -serial "file:$SERIAL" -monitor none -no-reboot; then RC=0; else RC=$?; fi
echo "END_GUEST group=$tag rc=$RC $(date -Is)"
e2fsck -fy "$RESULT_IMG" >/dev/null
mkdir -p /mnt/vbres10
mount -o loop,ro "$RESULT_IMG" /mnt/vbres10
cp -f "/mnt/vbres10/$tag.log" "$RES/guest-$tag-results.log" 2>/dev/null || true
umount /mnt/vbres10
wc -l "$RES/guest-$tag-results.log" 2>/dev/null || true
tail -6 "$RES/guest-$tag-results.log" 2>/dev/null || true
