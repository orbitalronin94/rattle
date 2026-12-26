#!/bin/sh
# Exercise the install-image writer's refusal paths without building an image.
set -eu

REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
BUILDER="$REPO_ROOT/distro/tools/build_installable_image.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
ROOTFS="$TMP/rootfs"
FAKE="$TMP/fake-bin"
mkdir -p "$OUT" "$ROOTFS" "$FAKE"

# Supply the minimum verified-artifact shape. Every rejection below happens
# before the builder creates a temporary image or invokes a build utility.
mkdir -p "$TMP/archive-root"
printf '%s\n' 'root:!:locked' > "$TMP/archive-root/shadow"
tar -czf "$ROOTFS/rattle-ronin-rootfs.tar.gz" -C "$TMP/archive-root" shadow
printf '%s\n' 'schema=test-rootfs' > "$ROOTFS/rootfs-manifest.txt"
(cd "$ROOTFS" && sha256sum rattle-ronin-rootfs.tar.gz > SHA256SUMS)

expect_size_refused() {
  value="$1"
  if DISK_SIZE_GIB="$value" ROOTFS_DIR="$ROOTFS" OUT_DIR="$OUT" \
      sh "$BUILDER" >"$TMP/size.log" 2>&1; then
    echo "expected invalid image size to be refused: $value" >&2
    exit 1
  fi
}
expect_size_refused 3
expect_size_refused 65
expect_size_refused 999999999999999999999999999999999999999999
expect_size_refused -4

# The builder checks tool presence before checking output paths. Stub only
# tools that must not be reached in these negative-path tests.
for tool in grub-mkstandalone mkfs.fat mmd mcopy mkfs.ext4 sfdisk dd truncate blkid uuidgen; do
  printf '%s\n' '#!/bin/sh' 'exit 0' > "$FAKE/$tool"
  chmod 0755 "$FAKE/$tool"
done

expect_refused() {
  name="$1"
  target="$2"
  log="$TMP/$name.log"
  if PATH="$FAKE:$PATH" ROOTFS_DIR="$ROOTFS" OUT_DIR="$OUT" DISK_IMG="$target" \
      sh "$BUILDER" >"$log" 2>&1; then
    echo "expected existing/unsafe output target to be refused: $name" >&2
    exit 1
  fi
  [ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-installable-image.*' -print -quit)" ] || {
    echo "temporary image leaked after rejected target: $name" >&2
    exit 1
  }
}

printf '%s\n' 'keep-me' > "$OUT/existing.img"
expect_refused existing "$OUT/existing.img"
grep -qx 'keep-me' "$OUT/existing.img"

mkdir "$OUT/existing-directory"
expect_refused directory "$OUT/existing-directory"
mkfifo "$OUT/existing-fifo"
expect_refused fifo "$OUT/existing-fifo"
[ -p "$OUT/existing-fifo" ]

printf '%s\n' 'symlink-target' > "$OUT/sentinel"
ln -s "$OUT/sentinel" "$OUT/symlink.img"
expect_refused symlink "$OUT/symlink.img"
[ -L "$OUT/symlink.img" ]
grep -qx 'symlink-target' "$OUT/sentinel"

expect_refused outside "$OUT/../outside.img"
[ ! -e "$TMP/outside.img" ]

# Sidecars are part of the output transaction and must not be overwritten.
printf '%s\n' 'sidecar-sentinel' > "$OUT/sidecar-sentinel"
ln -s "$OUT/sidecar-sentinel" "$OUT/install-partition-table.txt"
expect_refused sidecar "$OUT/fresh.img"
grep -qx 'sidecar-sentinel' "$OUT/sidecar-sentinel"
[ -L "$OUT/install-partition-table.txt" ]
[ ! -e "$OUT/fresh.img" ]

echo "RATTLE_INSTALL_IMAGE_OUTPUT_PATH_TESTS_OK"
