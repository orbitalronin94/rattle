#!/bin/sh
# Build a bootable GPT/UEFI disk image from a verified rootfs tarball.
# This writer only creates a NEW regular image file; it never opens block devices.
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
DISK_IMG="${DISK_IMG:-$OUT_DIR/rattle-ronin-installable-uefi.img}"
DISK_SIZE_GIB="${DISK_SIZE_GIB:-4}"
ESP_SIZE_MIB=512
SECTOR_SIZE=512
MIB_BYTES=$((1024 * 1024))
GPT_BACKUP_RESERVE_SECTORS=34

[ "$(id -u)" -eq 0 ] || { echo "Run as root to preserve rootfs ownership" >&2; exit 2; }
case "$DISK_SIZE_GIB" in
  ''|*[!0-9]*) echo "DISK_SIZE_GIB must be a positive integer" >&2; exit 2 ;;
esac
# Strip leading zeroes before bounded comparisons to avoid shell arithmetic
# overflow on untrusted, arbitrarily long environment-variable input.
while [ "${DISK_SIZE_GIB#0}" != "$DISK_SIZE_GIB" ]; do
  DISK_SIZE_GIB="${DISK_SIZE_GIB#0}"
done
[ -n "$DISK_SIZE_GIB" ] || DISK_SIZE_GIB=0
case "$DISK_SIZE_GIB" in
  [4-9]|[1-5][0-9]|6[0-4]) ;;
  *) echo "DISK_SIZE_GIB must be between 4 and 64 GiB" >&2; exit 2 ;;
esac
[ -f "$ROOTFS_DIR/rattle-ronin-rootfs.tar.gz" ] || { echo "Missing rootfs tarball" >&2; exit 2; }
[ -f "$ROOTFS_DIR/SHA256SUMS" ] || { echo "Missing rootfs SHA256SUMS" >&2; exit 2; }
[ -f "$ROOTFS_DIR/rootfs-manifest.txt" ] || { echo "Missing rootfs manifest" >&2; exit 2; }
for tool in grub-mkstandalone mkfs.fat mmd mcopy mkfs.ext4 sfdisk dd truncate sha256sum blkid uuidgen tar mktemp ln chroot cp chmod; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required tool: $tool" >&2; exit 2; }
done

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd -P)"
[ "$OUT_DIR" != "/" ] || { echo "Refusing filesystem root as OUT_DIR" >&2; exit 2; }
case "$DISK_IMG" in
  /*) ;;
  *) DISK_IMG="$OUT_DIR/$(basename "$DISK_IMG")" ;;
esac
DISK_BASE="$(basename "$DISK_IMG")"
case "$DISK_BASE" in
  ""|"."|"..") echo "Refusing unsafe image basename: $DISK_BASE" >&2; exit 2 ;;
esac
DISK_PARENT_RAW="$(dirname "$DISK_IMG")"
[ -d "$DISK_PARENT_RAW" ] || { echo "Image parent directory must already exist: $DISK_PARENT_RAW" >&2; exit 2; }
DISK_PARENT="$(cd "$DISK_PARENT_RAW" && pwd -P)"
[ "$DISK_PARENT" = "$OUT_DIR" ] || {
  echo "Output image must be created directly inside OUT_DIR" >&2
  exit 2
}
DISK_IMG="$OUT_DIR/$DISK_BASE"
case "$DISK_IMG" in
  /dev/*) echo "Refusing block-device namespace; output must be a new regular image file" >&2; exit 2 ;;
esac
for output in "$DISK_IMG" "$OUT_DIR/install-partition-table.txt" "$OUT_DIR/install-image-manifest.txt" "$OUT_DIR/install-image-SHA256SUMS"; do
  [ ! -e "$output" ] && [ ! -L "$output" ] || {
    echo "Refusing to overwrite any existing output path: $output" >&2
    exit 2
  }
done

# Build into fresh regular temporary files, then publish with no-clobber.
DISK_BUILD_IMG="$(mktemp "$OUT_DIR/.rattle-installable-image.XXXXXX")"
[ -f "$DISK_BUILD_IMG" ] && [ ! -L "$DISK_BUILD_IMG" ] || {
  echo "Could not create a regular temporary image file" >&2
  exit 2
}
PARTITION_TMP=""
MANIFEST_TMP=""
SUMS_TMP=""
WORK_DIR=""
OUTPUT_PUBLISHED=0
PARTITION_PUBLISHED=0
MANIFEST_PUBLISHED=0
SUMS_PUBLISHED=0
BUILD_SUCCESS=0
cleanup() {
  [ -z "$WORK_DIR" ] || [ ! -d "$WORK_DIR" ] || rm -rf "$WORK_DIR"
  [ -z "$DISK_BUILD_IMG" ] || [ ! -e "$DISK_BUILD_IMG" ] || rm -f "$DISK_BUILD_IMG"
  [ -z "$PARTITION_TMP" ] || [ ! -e "$PARTITION_TMP" ] || rm -f "$PARTITION_TMP"
  [ -z "$MANIFEST_TMP" ] || [ ! -e "$MANIFEST_TMP" ] || rm -f "$MANIFEST_TMP"
  [ -z "$SUMS_TMP" ] || [ ! -e "$SUMS_TMP" ] || rm -f "$SUMS_TMP"
  if [ "$BUILD_SUCCESS" -ne 1 ]; then
    [ "$OUTPUT_PUBLISHED" -ne 1 ] || rm -f "$DISK_IMG"
    [ "$PARTITION_PUBLISHED" -ne 1 ] || rm -f "$OUT_DIR/install-partition-table.txt"
    [ "$MANIFEST_PUBLISHED" -ne 1 ] || rm -f "$OUT_DIR/install-image-manifest.txt"
    [ "$SUMS_PUBLISHED" -ne 1 ] || rm -f "$OUT_DIR/install-image-SHA256SUMS"
  fi
}
trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
WORK_DIR="$(mktemp -d)"
STAGE="$WORK_DIR/rootfs"
ESP_IMG="$WORK_DIR/esp.img"
ROOT_IMG="$WORK_DIR/root.ext4"
EFI_BIN="$WORK_DIR/BOOTX64.EFI"
GRUB_CFG="$WORK_DIR/grub.cfg"
PARTITION_TABLE="$WORK_DIR/partition-table.sfdisk"
mkdir -p "$STAGE"

(
  cd "$ROOTFS_DIR"
  sha256sum -c SHA256SUMS
)
# Read the complete member before checking it. Avoid a grep -q pipeline:
# an early grep exit can close the pipe and mask a tar read failure.
ARCHIVE_SHADOW="$WORK_DIR/archive-shadow"
tar -xOf "$ROOTFS_DIR/rattle-ronin-rootfs.tar.gz" ./etc/shadow > "$ARCHIVE_SHADOW"
grep -q '^root:!:' "$ARCHIVE_SHADOW" || {
  echo "Root account in rootfs archive is not locked" >&2
  exit 2
}
rm -f "$ARCHIVE_SHADOW"
tar --numeric-owner --same-owner -xzf "$ROOTFS_DIR/rattle-ronin-rootfs.tar.gz" -C "$STAGE"
[ -x "$STAGE/sbin/init" ] || { echo "Rootfs init is missing" >&2; exit 2; }
[ -f "$STAGE/boot/vmlinuz-virt" ] || { echo "Rootfs kernel is missing" >&2; exit 2; }
[ -f "$STAGE/boot/initramfs-virt" ] || { echo "Rootfs initramfs is missing" >&2; exit 2; }
grep -q '^root:!:' "$STAGE/etc/shadow" || { echo "Staged root account is not locked" >&2; exit 2; }

# Build a dedicated recovery initramfs with a custom /init. Unlike the normal
# initramfs, this script never searches for or mounts the installed root.
RECOVERY_INIT="$STAGE/usr/local/sbin/rattle-recovery-init"
mkdir -p "$(dirname "$RECOVERY_INIT")"
cp "$SCRIPT_DIR/rattle-recovery-init.sh" "$RECOVERY_INIT"
chmod 0755 "$RECOVERY_INIT"
set -- "$STAGE"/lib/modules/*
[ "$#" -eq 1 ] && [ -d "$1" ] || {
  echo "Expected exactly one installed kernel module directory" >&2
  exit 2
}
KERNEL_VERSION="${1##*/}"
# Keep the rescue initramfs storage-only: do not include Alpine's broad
# virtio feature, which also bundles virtio network drivers.
mkdir -p "$STAGE/etc/mkinitfs/features.d"
cat > "$STAGE/etc/mkinitfs/features.d/ronin-recovery-virtio.modules" <<'EOF'
kernel/drivers/block/virtio*
kernel/drivers/virtio
EOF
[ -x "$STAGE/sbin/mkinitfs" ] || {
  echo "Alpine mkinitfs is missing from the target rootfs" >&2
  exit 2
}
MKINITFS_FEATURES="$WORK_DIR/mkinitfs-features"
chroot "$STAGE" /sbin/mkinitfs -L > "$MKINITFS_FEATURES"
for feature in ata base ext4 nvme ronin-recovery-virtio scsi usb; do
  grep -Fxq "$feature" "$MKINITFS_FEATURES" || {
    echo "Required recovery initramfs feature is unavailable: $feature" >&2
    exit 2
  }
done
chroot "$STAGE" /sbin/mkinitfs \
  -F "ata base ext4 nvme ronin-recovery-virtio scsi usb" \
  -i /usr/local/sbin/rattle-recovery-init \
  -o /boot/initramfs-recovery-virt "$KERNEL_VERSION"
[ -s "$STAGE/boot/initramfs-recovery-virt" ] || {
  echo "Dedicated recovery initramfs was not generated" >&2
  exit 2
}

DISK_SIZE_BYTES=$((DISK_SIZE_GIB * 1024 * 1024 * 1024))
DISK_SECTORS=$((DISK_SIZE_BYTES / SECTOR_SIZE))
ESP_START_SECTORS=2048
ESP_SIZE_SECTORS=$((ESP_SIZE_MIB * MIB_BYTES / SECTOR_SIZE))
ROOT_START_SECTORS=$((ESP_START_SECTORS + ESP_SIZE_SECTORS))
ROOT_END_SECTORS=$(((DISK_SECTORS - GPT_BACKUP_RESERVE_SECTORS) / 2048 * 2048))
ROOT_SIZE_SECTORS=$((ROOT_END_SECTORS - ROOT_START_SECTORS))
ROOT_SIZE_BYTES=$((ROOT_SIZE_SECTORS * SECTOR_SIZE))
[ "$ROOT_SIZE_SECTORS" -gt 0 ] || { echo "Disk is too small for GPT/EFI/root layout" >&2; exit 2; }

ROOT_UUID="$(uuidgen | tr 'A-F' 'a-f')"
truncate -s "$((ESP_SIZE_MIB * MIB_BYTES))" "$ESP_IMG"
mkfs.fat -F 32 -n RONIN_EFI "$ESP_IMG" >/dev/null
ESP_UUID="$(blkid -s UUID -o value "$ESP_IMG")"
[ -n "$ESP_UUID" ] || { echo "Could not read ESP UUID" >&2; exit 2; }

cat > "$STAGE/etc/fstab" <<EOF
UUID=$ROOT_UUID / ext4 defaults 0 1
UUID=$ESP_UUID /boot/efi vfat defaults 0 2
proc /proc proc defaults 0 0
sysfs /sys sysfs defaults 0 0
devpts /dev/pts devpts gid=5,mode=620 0 0
tmpfs /run tmpfs mode=0755,nosuid,nodev 0 0
EOF
mkdir -p "$STAGE/boot/efi"

cat > "$GRUB_CFG" <<EOF
set timeout=5
set default=0
search --no-floppy --fs-uuid --set=root $ESP_UUID
# Expose the boot menu on the serial console so recovery selection is testable.
serial --unit=0 --speed=115200
terminal_input console serial
terminal_output console serial
menuentry "Rattle Ronin installed system" {
    linux /vmlinuz-virt root=UUID=$ROOT_UUID rootfstype=ext4 rw rootwait ip=dhcp console=tty0 console=ttyS0,115200n8
    initrd /initramfs-virt
}
# Dedicated recovery initramfs initializes proc/sys/devtmpfs and opens a local shell.
# It never searches for, mounts, or writes to the installed root filesystem.
menuentry "Rattle Ronin recovery initramfs shell (no root mount)" {
    linux /vmlinuz-virt rdinit=/init console=tty0 console=ttyS0,115200n8
    initrd /initramfs-recovery-virt
}
EOF
# Fail the image build if the recovery entry can target the installed root.
grep -Fq 'menuentry "Rattle Ronin recovery initramfs shell (no root mount)"' "$GRUB_CFG"
grep -Fq 'rdinit=/init console=tty0 console=ttyS0,115200n8' "$GRUB_CFG"
RECOVERY_ENTRY="$(sed -n '/menuentry "Rattle Ronin recovery initramfs shell (no root mount)"/,/^}/p' "$GRUB_CFG")"
[ -n "$RECOVERY_ENTRY" ] || { echo "Recovery GRUB entry is missing" >&2; exit 2; }
printf '%s\n' "$RECOVERY_ENTRY" | grep -Fq 'rdinit=/init' || {
  echo "Recovery entry must execute its shell from initramfs" >&2
  exit 2
}
if printf '%s\n' "$RECOVERY_ENTRY" | grep -Eq '(^|[[:space:]])root='; then
  echo "Recovery entry must not locate or mount any installed root filesystem" >&2
  exit 2
fi

grub-mkstandalone --format=x86_64-efi --output="$EFI_BIN" \
  --modules="part_gpt fat normal linux search search_fs_uuid serial" \
  "boot/grub/grub.cfg=$GRUB_CFG"
mmd -i "$ESP_IMG" ::/EFI
mmd -i "$ESP_IMG" ::/EFI/BOOT
mcopy -i "$ESP_IMG" "$EFI_BIN" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "$ESP_IMG" "$STAGE/boot/vmlinuz-virt" ::/vmlinuz-virt
mcopy -i "$ESP_IMG" "$STAGE/boot/initramfs-virt" ::/initramfs-virt
mcopy -i "$ESP_IMG" "$STAGE/boot/initramfs-recovery-virt" ::/initramfs-recovery-virt

truncate -s "$ROOT_SIZE_BYTES" "$ROOT_IMG"
mkfs.ext4 -F -q -U "$ROOT_UUID" -L RONIN_ROOT -d "$STAGE" "$ROOT_IMG"
[ "$(blkid -s UUID -o value "$ROOT_IMG")" = "$ROOT_UUID" ] || {
  echo "Root filesystem UUID does not match planned UUID" >&2
  exit 2
}

cat > "$PARTITION_TABLE" <<EOF
label: gpt
label-id: $(uuidgen | tr 'A-F' 'a-f')
unit: sectors
start=$ESP_START_SECTORS, size=$ESP_SIZE_SECTORS, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, name="RONIN_EFI"
start=$ROOT_START_SECTORS, size=$ROOT_SIZE_SECTORS, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, name="RONIN_ROOT"
EOF

truncate -s "$DISK_SIZE_BYTES" "$DISK_BUILD_IMG"
sfdisk "$DISK_BUILD_IMG" < "$PARTITION_TABLE"
dd if="$ESP_IMG" of="$DISK_BUILD_IMG" bs=512 seek="$ESP_START_SECTORS" conv=notrunc,sparse status=none
dd if="$ROOT_IMG" of="$DISK_BUILD_IMG" bs=512 seek="$ROOT_START_SECTORS" conv=notrunc,sparse status=none
sfdisk --verify "$DISK_BUILD_IMG"
PARTITION_TMP="$(mktemp "$OUT_DIR/.install-partition-table.XXXXXX")"
sfdisk --dump "$DISK_BUILD_IMG" > "$PARTITION_TMP"

ROOTFS_SHA256="$(sha256sum "$ROOTFS_DIR/rattle-ronin-rootfs.tar.gz" | awk '{print $1}')"
RECOVERY_INITRAMFS_SHA256="$(sha256sum "$STAGE/boot/initramfs-recovery-virt" | awk '{print $1}')"
RECOVERY_INIT_SCRIPT_SHA256="$(sha256sum "$SCRIPT_DIR/rattle-recovery-init.sh" | awk '{print $1}')"
MANIFEST_TMP="$(mktemp "$OUT_DIR/.install-image-manifest.XXXXXX")"
printf '%s\n' \
  "schema=rattle-ronin-installable-image-v1" \
  "scope=file-backed-install-image-not-physical-device-installer" \
  "architecture=x86_64" \
  "firmware=UEFI/OVMF" \
  "partition_table=GPT" \
  "disk_size_gib=$DISK_SIZE_GIB" \
  "esp=fat32,$ESP_SIZE_MIB MiB,UUID=$ESP_UUID,EFI/BOOT/BOOTX64.EFI" \
  "root=ext4,$((ROOT_SIZE_BYTES / MIB_BYTES)) MiB,UUID=$ROOT_UUID" \
  "rootfs_sha256=$ROOTFS_SHA256" \
  "rootfs=verified Alpine 3.25 + OpenRC + musl + RONIN Core" \
  "firstboot=interactive local user; root locked; doas authenticated" \
  "recovery=dedicated custom initramfs; installed root is not mounted; shares kernel and ESP" \
  "recovery_initramfs=initramfs-recovery-virt; init=rdinit:/init; features=ata,base,ext4,nvme,ronin-recovery-virtio,scsi,usb" \
  "recovery_initramfs_sha256=$RECOVERY_INITRAMFS_SHA256" \
  "recovery_init_script_sha256=$RECOVERY_INIT_SCRIPT_SHA256" \
  "writes=regular image file only; no block device opened" \
  > "$MANIFEST_TMP"

# Publish only fresh regular files. ln -T cannot follow or overwrite a
# pre-existing file, directory, FIFO, device or symlink.
ln -T "$DISK_BUILD_IMG" "$DISK_IMG" || {
  echo "Output path appeared during build; refusing to overwrite it" >&2
  exit 2
}
OUTPUT_PUBLISHED=1
rm -f "$DISK_BUILD_IMG"
[ ! -e "$DISK_BUILD_IMG" ] && [ ! -L "$DISK_BUILD_IMG" ] || {
  echo "Could not remove temporary image link" >&2
  exit 2
}
[ -f "$DISK_IMG" ] && [ ! -L "$DISK_IMG" ] || {
  echo "Published image is not a regular file" >&2
  exit 2
}

ln -T "$PARTITION_TMP" "$OUT_DIR/install-partition-table.txt" || {
  echo "Partition table output appeared during build; refusing overwrite" >&2
  exit 2
}
PARTITION_PUBLISHED=1
rm -f "$PARTITION_TMP"
ln -T "$MANIFEST_TMP" "$OUT_DIR/install-image-manifest.txt" || {
  echo "Install image manifest appeared during build; refusing overwrite" >&2
  exit 2
}
MANIFEST_PUBLISHED=1
rm -f "$MANIFEST_TMP"
SUMS_TMP="$(mktemp "$OUT_DIR/.install-image-SHA256SUMS.XXXXXX")"
(cd "$OUT_DIR" && sha256sum "$(basename "$DISK_IMG")" install-partition-table.txt install-image-manifest.txt) > "$SUMS_TMP"
ln -T "$SUMS_TMP" "$OUT_DIR/install-image-SHA256SUMS" || {
  echo "Install image checksum output appeared during build; refusing overwrite" >&2
  exit 2
}
SUMS_PUBLISHED=1
rm -f "$SUMS_TMP"
(cd "$OUT_DIR" && sha256sum -c install-image-SHA256SUMS)
BUILD_SUCCESS=1

echo "Installable UEFI image created: $DISK_IMG"
cat "$OUT_DIR/install-image-manifest.txt"
