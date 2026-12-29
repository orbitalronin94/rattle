#!/bin/sh
# Minimal initramfs-first recovery environment.
# Never locate, mount, format, fsck, or write the installed root filesystem.
set -eu

PATH=/sbin:/bin:/usr/sbin:/usr/bin
export PATH

# The custom init replaces Alpine's initramfs-init, so install BusyBox applet links.
# mkinitfs base.files guarantees /bin/busybox is present.
[ -x /bin/busybox ] || { echo "Recovery initramfs is missing BusyBox"; exit 1; }
/bin/busybox --install -s

fail() {
  printf 'RONIN_RECOVERY_INIT_FAILED: %s\n' "$1" >/dev/console 2>&1 || true
  exec /bin/sh -i </dev/console >/dev/console 2>&1
}

mkdir -p /proc /sys /dev
# Provide a console before mounting devtmpfs so early failures remain visible.
[ -c /dev/console ] || mknod -m 600 /dev/console c 5 1 || exit 1
[ -c /dev/null ] || mknod -m 666 /dev/null c 1 3 || exit 1
mount -t sysfs -o noexec,nosuid,nodev sysfs /sys || fail "sysfs mount"
mount -t devtmpfs -o exec,nosuid,mode=0755 devtmpfs /dev || fail "devtmpfs mount"
[ -c /dev/console ] || mknod -m 600 /dev/console c 5 1 || fail "restore console device"
[ -c /dev/null ] || mknod -m 666 /dev/null c 1 3 || fail "restore null device"
mount -t proc -o noexec,nosuid,nodev proc /proc || fail "proc mount"

# Load common storage controllers only; no network modules or network setup.
# Report unavailable modules without aborting: some may be built into the kernel.
echo "Storage module availability:"
for module in virtio_pci virtio_blk ahci sd_mod nvme usb_storage uas; do
  if modprobe "$module" >/dev/null 2>&1; then
    printf '  %s: available\n' "$module"
  else
    printf '  %s: unavailable or built-in\n' "$module"
  fi
done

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
  printf '    major_minor='
  cat "$block/dev" 2>/dev/null || echo unknown
  # Kernel versions and transports expose identity attributes at different
  # sysfs levels: WWID is commonly on /sys/block/<disk>/wwid, while
  # serial/vendor/model may live below /device. Print the first readable value.
  for attribute in wwid serial vendor model transport; do
    for attribute_path in "$block/$attribute" "$block/device/$attribute"; do
      if [ -r "$attribute_path" ]; then
        printf '    %s=' "$attribute"
        cat "$attribute_path"
        break
      fi
    done
  done
  printf '    read_only='
  cat "$block/ro" 2>/dev/null || echo unknown
done

echo
echo "Detected partitions (read-only sysfs inventory):"
for block in /sys/block/*; do
  [ -d "$block" ] || continue
  for partition in "$block"/*; do
    [ -f "$partition/partition" ] || continue
    printf '  %s partition=' "${partition##*/}"
    cat "$partition/partition" 2>/dev/null || echo unknown
    printf '    start_sectors='
    cat "$partition/start" 2>/dev/null || echo unknown
    printf '    size_sectors='
    cat "$partition/size" 2>/dev/null || echo unknown
    printf '    major_minor='
    cat "$partition/dev" 2>/dev/null || echo unknown
    printf '    read_only='
    cat "$partition/ro" 2>/dev/null || echo unknown
  done
done
echo
echo "Kernel partition table view:"
cat /proc/partitions 2>/dev/null || true
echo "RONIN_RECOVERY_INIT_READY"

exec /bin/sh -i </dev/console >/dev/console 2>&1
