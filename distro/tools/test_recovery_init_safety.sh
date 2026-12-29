#!/bin/sh
# Static safety contract for the dedicated recovery initramfs entry.
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
INIT="$ROOT/distro/tools/rattle-recovery-init.sh"
BUILDER="$ROOT/distro/tools/build_installable_image.sh"
ROOTFS_BUILDER="$ROOT/distro/tools/build_alpine_rootfs.sh"
WORKFLOW="$ROOT/.github/workflows/ronin-uefi-image.yml"
HARNESS="$ROOT/distro/tools/test_emergency_boot.py"

sh -n "$INIT"
sh -n "$BUILDER"
sh -n "$ROOTFS_BUILDER"

# Recovery may mount only the three kernel pseudo-filesystems.
[ "$(grep -Ec '^[[:space:]]*mount -t (proc|sysfs|devtmpfs)([[:space:]]|$)' "$INIT")" -eq 3 ]
grep -Fq 'mount -t sysfs' "$INIT"
grep -Fq 'mount -t devtmpfs' "$INIT"
grep -Fq 'mount -t proc' "$INIT"

# No root discovery, partitioning, filesystem repair, swap, or network setup.
if grep -E '^[[:space:]]*(swapon|swapoff|fsck|e2fsck|mkfs([.][[:alnum:]_-]+)?|mke2fs|sfdisk|fdisk|parted|wipefs|dd|blkid|findfs|nlplug-findfs|udhcpc|dhclient|ip|ifconfig|route)([[:space:]]|$)' "$INIT"; then
  echo "Forbidden mutating, root-discovery, swap, or network command in recovery init" >&2
  exit 1
fi
if grep -Eq '^[[:space:]]*mount .* (ext[234]|vfat|xfs|btrfs)([[:space:]]|$)|root=|switch_root' "$INIT"; then
  echo "Recovery init must not mount an installed filesystem or switch to an installed root" >&2
  exit 1
fi

grep -Fq '/bin/busybox --install -s' "$INIT"
grep -Fq 'mknod -m 600 /dev/console c 5 1' "$INIT"
grep -Fq 'mknod -m 666 /dev/null c 1 3' "$INIT"
grep -Fq 'RONIN_RECOVERY_INIT_READY' "$INIT"
grep -Fq 'Detected partitions (read-only sysfs inventory)' "$INIT"
grep -Fq 'cat /proc/partitions' "$INIT"
if grep -Eq '^[[:space:]]*mdev([[:space:]]|$)' "$INIT"; then
  echo "Recovery init must not execute mdev rules or hotplug helpers" >&2
  exit 1
fi
grep -Fq 'for module in virtio_pci virtio_blk ahci sd_mod nvme usb_storage uas; do' "$INIT"
grep -Fq 'Storage module availability:' "$INIT"
grep -Fq 'unavailable or built-in' "$INIT"
grep -Fq 'for attribute in wwid serial vendor model transport; do' "$INIT"
grep -Fq 'for attribute_path in "$block/$attribute" "$block/device/$attribute"; do' "$INIT"
grep -Fq 'cat "$attribute_path"' "$INIT"
grep -Fq 'cat "$block/dev"' "$INIT"
grep -Fq 'cat "$partition/start"' "$INIT"
python3 -m py_compile "$HARNESS"
grep -Fq 'whole_disk_identity_reported' "$HARNESS"
grep -Fq 'partition_geometry_reported' "$HARNESS"
grep -Fq 'diskless_inventory_reported' "$HARNESS"
grep -Fq 'RONIN_RECOVERY_INITRAMFS_OK' "$HARNESS"
if grep -Eq '^[[:space:]]*modprobe[[:space:]].*(virtio_net|e1000|igb|ixgbe|r8169|rtl[0-9]+)' "$INIT"; then
  echo "Recovery init must not load network drivers" >&2
  exit 1
fi
grep -Fq 'add alpine-base openrc linux-virt mkinitfs evtest doas' "$ROOTFS_BUILDER"
RECOVERY_BUILDER="$ROOT/distro/tools/build_recovery_initramfs.sh"
ISO_BUILDER="$ROOT/distro/tools/build_recovery_iso.sh"
sh -n "$RECOVERY_BUILDER"
sh -n "$ISO_BUILDER"
grep -Fq 'grub-mkrescue' "$ISO_BUILDER"
grep -Fq 'GRUB_MODULES_DIR/i386-pc' "$ISO_BUILDER"
grep -Fq 'GRUB_MODULES_DIR/x86_64-efi' "$ISO_BUILDER"
grep -Fq 'rdinit=/init console=tty0 console=ttyS0,115200n8' "$ISO_BUILDER"
if grep -Eq '^[[:space:]]*linux .*root=' "$ISO_BUILDER"; then
  echo "Standalone recovery ISO must not reference an installed root" >&2
  exit 1
fi
if grep -E '^[[:space:]]*(dd|mkfs([.][[:alnum:]_-]+)?|sfdisk|fdisk|parted|wipefs|mount|umount)([[:space:]]|$)' "$ISO_BUILDER"; then
  echo "Standalone ISO builder must not modify or mount block devices" >&2
  exit 1
fi
grep -Fq 'ronin-recovery-virtio.modules' "$RECOVERY_BUILDER"
grep -Fq 'kernel/drivers/block/virtio*' "$RECOVERY_BUILDER"
grep -Fq 'ronin-recovery-base.files' "$RECOVERY_BUILDER"
grep -Fq '/bin/busybox' "$RECOVERY_BUILDER"
grep -Fq '/sbin/modprobe' "$RECOVERY_BUILDER"
grep -Fq 'ronin-recovery-scsi.modules' "$RECOVERY_BUILDER"
grep -Fq 'kernel/drivers/scsi/sd_mod.ko*' "$RECOVERY_BUILDER"
grep -Fq -- '-F "ata nvme ronin-recovery-base ronin-recovery-scsi ronin-recovery-virtio usb"' "$RECOVERY_BUILDER"
if grep -Eq -- '-F "[^"]*([[:space:]]|^)base([[:space:]]|")' "$RECOVERY_BUILDER"; then
  echo "Recovery must not enable Alpine's broad base module feature" >&2
  exit 1
fi
if grep -Fq 'ext4' "$RECOVERY_BUILDER"; then
  echo "Recovery initramfs must not include filesystem drivers" >&2
  exit 1
fi
if grep -Eq -- '-F "[^"]*([[:space:]]|^)scsi([[:space:]]|")' "$RECOVERY_BUILDER"; then
  echo "Recovery must not enable Alpine's broad SCSI/iSCSI feature" >&2
  exit 1
fi
if grep -Eq -- '-F "[^"]*([[:space:]]|^)virtio([[:space:]]|")' "$RECOVERY_BUILDER"; then
  echo "Recovery must not enable Alpine's broad virtio feature" >&2
  exit 1
fi
if grep -Fq 'kernel/drivers/net/virtio_net' "$RECOVERY_BUILDER"; then
  echo "Storage-only virtio feature must not include virtio networking" >&2
  exit 1
fi
if grep -Fq 'kernel/drivers/scsi/iscsi_tcp' "$RECOVERY_BUILDER"; then
  echo "Storage-only SCSI feature must not include iSCSI-over-network" >&2
  exit 1
fi
grep -Fq 'rdinit=/init' "$BUILDER"
grep -Fq 'initramfs-recovery-virt' "$BUILDER"
grep -Fq 'STANDALONE_RECOVERY_ISO_CONTENT_AND_HASHES_OK' "$WORKFLOW"
grep -Fq 'RATTLE-RECOVERY-MANIFEST.txt' "$WORKFLOW"
grep -Fq 'xorriso -osirrox on -indev out/rattle-ronin-recovery.iso' "$WORKFLOW"
grep -Fq 'out/recovery-iso-inspection/manifest.txt' "$WORKFLOW"
grep -Fq 'out/recovery-iso-inspection/grub.cfg' "$WORKFLOW"

echo "RATTLE_RECOVERY_INIT_SAFETY_TESTS_OK"
