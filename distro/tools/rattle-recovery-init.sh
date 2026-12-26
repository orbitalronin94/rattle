#!/bin/sh
# Minimal initramfs-first recovery environment.
# Never locate, mount, format, fsck, or write the installed root filesystem.
set -eu

PATH=/sbin:/bin:/usr/sbin:/usr/bin
export PATH

fail() {
  echo "RONIN_RECOVERY_INIT_FAILED: $1"
  exec /bin/sh -i
}

mkdir -p /proc /sys /dev
[ -c /dev/null ] || mknod -m 666 /dev/null c 1 3 || fail "create /dev/null"
mount -t sysfs -o noexec,nosuid,nodev sysfs /sys || fail "sysfs mount"
mount -t devtmpfs -o exec,nosuid,mode=0755,size=2M devtmpfs /dev || fail "devtmpfs mount"
mount -t proc -o noexec,nosuid,nodev proc /proc || fail "proc mount"

# Load common storage controllers only; no network modules or network setup.
for module in virtio_pci virtio_blk ahci sd_mod nvme usb_storage uas; do
  modprobe "$module" >/dev/null 2>&1 || true
done
mdev -s >/dev/null 2>&1 || true

echo
echo "Rattle Ronin — initramfs recovery"
echo "Installed filesystems are NOT mounted. Swap and networking are NOT enabled."
echo "No automatic repair, fsck, formatting, or disk writes are performed."
echo
echo "Detected block devices:"
for block in /sys/block/*; do
  [ -e "$block" ] || continue
  name=${block##*/}
  printf '  %s size_sectors=' "$name"
  cat "$block/size" 2>/dev/null || echo unknown
  if [ -r "$block/device/model" ]; then
    printf '    model='
    cat "$block/device/model"
  fi
  printf '    read_only='
  cat "$block/ro" 2>/dev/null || echo unknown
done
echo "RONIN_RECOVERY_INIT_READY"

exec /bin/sh -i </dev/console >/dev/console 2>&1
