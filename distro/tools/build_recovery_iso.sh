#!/bin/sh
# Build a standalone UEFI/BIOS recovery ISO. It never writes a block device.
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOTFS_TREE="${ROOTFS_TREE:-}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
RECOVERY_ISO="${RECOVERY_ISO:-}"

[ "$(id -u)" -eq 0 ] || { echo "Run as root to build the recovery initramfs" >&2; exit 2; }
[ -n "$ROOTFS_TREE" ] || { echo "Set ROOTFS_TREE to the built Alpine rootfs directory" >&2; exit 2; }
[ -d "$ROOTFS_TREE" ] && [ ! -L "$ROOTFS_TREE" ] || {
  echo "ROOTFS_TREE must be an existing non-symlink directory" >&2
  exit 2
}
ROOTFS_TREE="$(cd "$ROOTFS_TREE" && pwd -P)"
[ "$ROOTFS_TREE" != "/" ] || { echo "Refusing filesystem root as ROOTFS_TREE" >&2; exit 2; }

for tool in grub-mkrescue xorriso mktemp sha256sum ln cp mkdir chroot; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required tool: $tool" >&2; exit 2; }
done

GRUB_MODULES_DIR="${GRUB_MODULES_DIR:-/usr/lib/grub}"
[ -d "$GRUB_MODULES_DIR/i386-pc" ] || {
  echo "GRUB BIOS modules are missing; install grub-bios" >&2
  exit 2
}
[ -d "$GRUB_MODULES_DIR/x86_64-efi" ] || {
  echo "GRUB UEFI modules are missing; install grub-efi" >&2
  exit 2
}

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd -P)"
[ "$OUT_DIR" != "/" ] || { echo "Refusing filesystem root as OUT_DIR" >&2; exit 2; }
[ -n "$RECOVERY_ISO" ] || RECOVERY_ISO="$OUT_DIR/rattle-ronin-recovery.iso"
case "$RECOVERY_ISO" in
  /*) ;;
  */*) echo "Relative RECOVERY_ISO must be a filename directly inside OUT_DIR" >&2; exit 2 ;;
  *) RECOVERY_ISO="$OUT_DIR/$RECOVERY_ISO" ;;
esac
ISO_BASE="$(basename "$RECOVERY_ISO")"
[ "$ISO_BASE" != "." ] && [ "$ISO_BASE" != ".." ] && [ -n "$ISO_BASE" ] || {
  echo "Unsafe recovery ISO filename" >&2
  exit 2
}
ISO_PARENT="$(cd "$(dirname "$RECOVERY_ISO")" && pwd -P)"
[ "$ISO_PARENT" = "$OUT_DIR" ] || {
  echo "Recovery ISO must be created directly inside OUT_DIR" >&2
  exit 2
}
RECOVERY_ISO="$OUT_DIR/$ISO_BASE"
[ ! -e "$RECOVERY_ISO" ] && [ ! -L "$RECOVERY_ISO" ] || {
  echo "Refusing to overwrite existing recovery ISO: $RECOVERY_ISO" >&2
  exit 2
}

WORK_DIR="$(mktemp -d "$OUT_DIR/.rattle-recovery-iso-work.XXXXXX")"
ISO_TMP=""
ISO_PUBLISHED=0
BUILD_OK=0
cleanup() {
  [ -z "$WORK_DIR" ] || [ ! -d "$WORK_DIR" ] || rm -rf "$WORK_DIR"
  [ -z "$ISO_TMP" ] || [ ! -e "$ISO_TMP" ] || rm -f "$ISO_TMP"
  if [ "$BUILD_OK" -ne 1 ] && [ "$ISO_PUBLISHED" -eq 1 ]; then
    rm -f "$RECOVERY_ISO"
  fi
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

# Work on a private copy: the source rootfs tree remains unchanged on success or failure.
ROOTFS_STAGE="$WORK_DIR/rootfs"
mkdir -p "$ROOTFS_STAGE"
cp -a "$ROOTFS_TREE/." "$ROOTFS_STAGE/"
sh "$SCRIPT_DIR/build_recovery_initramfs.sh" "$ROOTFS_STAGE"
ISO_ROOT="$WORK_DIR/iso"
mkdir -p "$ISO_ROOT/boot/grub"
cp "$ROOTFS_STAGE/boot/vmlinuz-virt" "$ISO_ROOT/boot/vmlinuz-virt"
cp "$ROOTFS_STAGE/boot/initramfs-recovery-virt" "$ISO_ROOT/boot/initramfs-recovery-virt"

KERNEL_SHA256="$(sha256sum "$ISO_ROOT/boot/vmlinuz-virt" | awk '{print $1}')"
INITRAMFS_SHA256="$(sha256sum "$ISO_ROOT/boot/initramfs-recovery-virt" | awk '{print $1}')"
INIT_SCRIPT_SHA256="$(sha256sum "$SCRIPT_DIR/rattle-recovery-init.sh" | awk '{print $1}')"
cat > "$ISO_ROOT/RATTLE-RECOVERY-MANIFEST.txt" <<EOF
schema=rattle-ronin-standalone-recovery-iso-v1
boot=UEFI+BIOS via GRUB rescue ISO
kernel=vmlinuz-virt
kernel_sha256=$KERNEL_SHA256
initramfs=initramfs-recovery-virt
initramfs_sha256=$INITRAMFS_SHA256
init=rdinit:/init
init_script_sha256=$INIT_SCRIPT_SHA256
installed_root=not required; no root= argument
disk_writes=none; recovery init does not mount or modify disks
network=not configured; no network drivers included
EOF

cat > "$ISO_ROOT/boot/grub/grub.cfg" <<'EOF'
set timeout=3
set default=0
search --no-floppy --file --set=root /boot/vmlinuz-virt
serial --unit=0 --speed=115200
terminal_input console serial
terminal_output console serial
menuentry "Rattle Ronin recovery initramfs shell (no root mount)" {
    linux /boot/vmlinuz-virt rdinit=/init console=tty0 console=ttyS0,115200n8
    initrd /boot/initramfs-recovery-virt
}
EOF

ISO_TMP="$(mktemp "$OUT_DIR/.rattle-recovery-iso.XXXXXX")"
grub-mkrescue --modules="normal linux iso9660 search serial" -o "$ISO_TMP" "$ISO_ROOT"
[ -s "$ISO_TMP" ] || { echo "grub-mkrescue produced an empty ISO" >&2; exit 2; }
ln -T "$ISO_TMP" "$RECOVERY_ISO" || {
  echo "Recovery ISO output appeared during build; refusing overwrite" >&2
  exit 2
}
ISO_PUBLISHED=1
rm -f "$ISO_TMP"
ISO_TMP=""
BUILD_OK=1

echo "Standalone recovery ISO created: $RECOVERY_ISO"
sha256sum "$RECOVERY_ISO"
