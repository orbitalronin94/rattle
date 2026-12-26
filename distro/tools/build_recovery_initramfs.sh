#!/bin/sh
# Generate a storage-only recovery initramfs inside an Alpine linux-virt rootfs.
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOTFS_TREE="${1:-}"
[ -n "$ROOTFS_TREE" ] || { echo "Usage: $0 ROOTFS_TREE" >&2; exit 2; }
[ -d "$ROOTFS_TREE" ] && [ ! -L "$ROOTFS_TREE" ] || {
  echo "ROOTFS_TREE must be an existing non-symlink directory" >&2
  exit 2
}
ROOTFS_TREE="$(cd "$ROOTFS_TREE" && pwd -P)"
[ -x "$ROOTFS_TREE/sbin/mkinitfs" ] || {
  echo "Alpine mkinitfs is missing from ROOTFS_TREE" >&2
  exit 2
}
[ -f "$ROOTFS_TREE/boot/vmlinuz-virt" ] || {
  echo "linux-virt kernel is missing from ROOTFS_TREE" >&2
  exit 2
}
set -- "$ROOTFS_TREE"/lib/modules/*
[ "$#" -eq 1 ] && [ -d "$1" ] || {
  echo "Expected exactly one installed kernel module directory" >&2
  exit 2
}
KERNEL_VERSION="${1##*/}"

RECOVERY_INIT="$ROOTFS_TREE/usr/local/sbin/rattle-recovery-init"
mkdir -p "$(dirname "$RECOVERY_INIT")"
cp "$SCRIPT_DIR/rattle-recovery-init.sh" "$RECOVERY_INIT"
chmod 0755 "$RECOVERY_INIT"

# Select storage-only virtio modules; the broad Alpine feature also includes
# virtio_net and is intentionally not used by the rescue image.
mkdir -p "$ROOTFS_TREE/etc/mkinitfs/features.d"
cat > "$ROOTFS_TREE/etc/mkinitfs/features.d/ronin-recovery-virtio.modules" <<'EOF'
kernel/drivers/block/virtio*
kernel/drivers/virtio
EOF
# Avoid Alpine's broad base feature (loop, simpledrm, overlayfs) and include
# only the command/runtime files required by this serial-only recovery init.
cat > "$ROOTFS_TREE/etc/mkinitfs/features.d/ronin-recovery-base.files" <<'EOF'
/bin/busybox
/bin/sh
/sbin/modprobe
/etc/modprobe.d/*.conf
EOF
# Avoid Alpine's broad scsi feature, which also bundles iSCSI-over-network modules.
cat > "$ROOTFS_TREE/etc/mkinitfs/features.d/ronin-recovery-scsi.modules" <<'EOF'
kernel/drivers/scsi/sd_mod.ko*
EOF

FEATURES_TMP="$(mktemp)"
trap 'rm -f "$FEATURES_TMP"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
chroot "$ROOTFS_TREE" /sbin/mkinitfs -L > "$FEATURES_TMP"
for feature in ata nvme ronin-recovery-base ronin-recovery-scsi ronin-recovery-virtio usb; do
  grep -Fxq "$feature" "$FEATURES_TMP" || {
    echo "Required recovery initramfs feature is unavailable: $feature" >&2
    exit 2
  }
done

chroot "$ROOTFS_TREE" /sbin/mkinitfs \
  -F "ata nvme ronin-recovery-base ronin-recovery-scsi ronin-recovery-virtio usb" \
  -i /usr/local/sbin/rattle-recovery-init \
  -o /boot/initramfs-recovery-virt "$KERNEL_VERSION"
[ -s "$ROOTFS_TREE/boot/initramfs-recovery-virt" ] || {
  echo "Dedicated recovery initramfs was not generated" >&2
  exit 2
}

echo "Recovery initramfs: $ROOTFS_TREE/boot/initramfs-recovery-virt"
sha256sum "$ROOTFS_TREE/boot/initramfs-recovery-virt"
