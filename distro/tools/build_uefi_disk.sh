#!/bin/sh
# Assemble a GPT/UEFI bootable laboratory disk from the Alpine rootfs.
set -eu

ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out/rootfs}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
DISK_IMG="${DISK_IMG:-$OUT_DIR/rattle-ronin-uefi.img}"
ROOT_UUID="8d2f0f9a-3b4c-4a5d-9e6f-7a8b9c0d1e2f"
ESP_START=2048
ROOT_START=133120
ESP_SIZE=64M
ROOT_SIZE=800M
DISK_SIZE=1G

[ "$(id -u)" -eq 0 ] || { echo "Run as root in Alpine 3.25" >&2; exit 2; }
[ -x "$ROOTFS_DIR/sbin/init" ] || { echo "Missing rootfs: $ROOTFS_DIR" >&2; exit 2; }
[ -f "$ROOTFS_DIR/boot/vmlinuz-virt" ] || { echo "Missing kernel" >&2; exit 2; }
[ -f "$ROOTFS_DIR/boot/initramfs-virt" ] || { echo "Missing initramfs" >&2; exit 2; }
grep -q '^root:!:' "$ROOTFS_DIR/etc/shadow" || { echo "Root account is not locked" >&2; exit 2; }
for tool in grub-mkstandalone mkfs.fat mmd mcopy mkfs.ext4 sfdisk dd truncate sha256sum; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required tool: $tool" >&2; exit 2; }
done

mkdir -p "$OUT_DIR"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT HUP INT TERM
ESP_IMG="$WORK_DIR/esp.img"
ROOT_IMG="$WORK_DIR/rootfs.ext4"
EFI_BIN="$WORK_DIR/BOOTX64.EFI"
GRUB_CFG="$WORK_DIR/grub.cfg"

cat > "$GRUB_CFG" <<EOF
set timeout=3
set default=0
menuentry "Rattle Ronin Alpine bootstrap" {
    set root=(hd0,gpt1)
    linux /vmlinuz-virt root=UUID=$ROOT_UUID rootfstype=ext4 rw rootwait ip=dhcp console=tty0 console=ttyS0,115200n8
    initrd /initramfs-virt
}
EOF

# Build a standalone removable-media UEFI loader with its config embedded.
grub-mkstandalone --format=x86_64-efi --output="$EFI_BIN" \
  --modules="part_gpt fat normal linux search search_fs_uuid" \
  "boot/grub/grub.cfg=$GRUB_CFG"

# Populate a FAT32 EFI System Partition without requiring loop devices.
truncate -s "$ESP_SIZE" "$ESP_IMG"
mkfs.fat -F 32 -n RONIN_EFI "$ESP_IMG"
mmd -i "$ESP_IMG" ::/EFI
mmd -i "$ESP_IMG" ::/EFI/BOOT
mcopy -i "$ESP_IMG" "$EFI_BIN" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "$ESP_IMG" "$ROOTFS_DIR/boot/vmlinuz-virt" ::/vmlinuz-virt
mcopy -i "$ESP_IMG" "$ROOTFS_DIR/boot/initramfs-virt" ::/initramfs-virt

# Create an ext4 filesystem populated from the verified rootfs tree.
truncate -s "$ROOT_SIZE" "$ROOT_IMG"
mkfs.ext4 -F -q -U "$ROOT_UUID" -L RONIN_ROOT -d "$ROOTFS_DIR" "$ROOT_IMG"

# Compose a sparse GPT disk. ESP: sectors 2048..133119; root: 133120 onward.
rm -f "$DISK_IMG"
truncate -s "$DISK_SIZE" "$DISK_IMG"
cat > "$WORK_DIR/partition-table.sfdisk" <<EOF
label: gpt
label-id: 01234567-89ab-cdef-0123-456789abcdef
unit: sectors
start=$ESP_START, size=131072, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, name="RONIN_EFI"
start=$ROOT_START, size=1638400, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, name="RONIN_ROOT"
EOF
sfdisk "$DISK_IMG" < "$WORK_DIR/partition-table.sfdisk"
dd if="$ESP_IMG" of="$DISK_IMG" bs=512 seek="$ESP_START" conv=notrunc status=none
dd if="$ROOT_IMG" of="$DISK_IMG" bs=512 seek="$ROOT_START" conv=notrunc status=none
sfdisk --verify "$DISK_IMG"
sfdisk --dump "$DISK_IMG" > "$OUT_DIR/partition-table.txt"

printf '%s\n' \
  "schema=rattle-ronin-uefi-disk-v1" \
  "architecture=x86_64" \
  "firmware=UEFI/OVMF" \
  "partition_table=GPT" \
  "esp=fat32,64MiB,EFI/BOOT/BOOTX64.EFI" \
  "root=ext4,800MiB,UUID=$ROOT_UUID" \
  "kernel=linux-virt" \
  "initramfs=Alpine mkinitfs" \
  "rootfs=Alpine 3.25 + OpenRC + musl" \
  "scope=lab-image-not-installer" > "$OUT_DIR/image-manifest.txt"
( cd "$OUT_DIR" && sha256sum rattle-ronin-uefi.img partition-table.txt image-manifest.txt > SHA256SUMS )
echo "UEFI disk image created: $DISK_IMG"
