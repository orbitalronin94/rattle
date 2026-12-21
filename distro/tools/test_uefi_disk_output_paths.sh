#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
if grep -Eq '^[[:space:]]*rm -f "\\$DISK_IMG"$' "$REPO_ROOT/distro/tools/build_uefi_disk.sh"; then
  echo "UEFI builder must never unlink the caller-selected image path" >&2
  exit 1
fi
ROOTFS_DIR="${ROOTFS_DIR:?ROOTFS_DIR must point to the built rootfs}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
mkdir -p "$OUT"

expect_refused() {
  name="$1"
  target="$2"
  log="$TMP/$name.log"
  if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$target" \
      sh "$REPO_ROOT/distro/tools/build_uefi_disk.sh" >"$log" 2>&1; then
    echo "expected existing/unsafe UEFI output target to be refused: $name" >&2
    exit 1
  fi
  [ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-ronin-uefi-image.*' -print -quit)" ] || {
    echo "temporary UEFI image leaked after rejected target: $name" >&2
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

printf '%s\n' 'keep-sidecar' > "$OUT/partition-table.txt"
if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$OUT/fresh.img" \
    sh "$REPO_ROOT/distro/tools/build_uefi_disk.sh" >"$TMP/sidecar.log" 2>&1; then
  echo "expected an existing UEFI sidecar to be rejected" >&2
  exit 1
fi
grep -qx 'keep-sidecar' "$OUT/partition-table.txt"
grep -q 'Refusing to overwrite existing UEFI output path' "$TMP/sidecar.log"

echo "RATTLE_UEFI_DISK_OUTPUT_PATH_TESTS_OK"
 "$REPO_ROOT/distro/tools/build_uefi_disk.sh"; then
  echo "builder must never unlink the caller-selected image path" >&2
  exit 1
fi
ROOTFS_DIR="\${ROOTFS_DIR:?ROOTFS_DIR must point to the built rootfs}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
mkdir -p "$OUT"

expect_refused() {
  name="$1"
  target="$2"
  log="$TMP/$name.log"
  if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$target" \
      sh "$REPO_ROOT/distro/tools/build_uefi_disk.sh" >"$log" 2>&1; then
    echo "expected existing/unsafe UEFI output target to be refused: $name" >&2
    exit 1
  fi
  [ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-ronin-uefi-image.*' -print -quit)" ] || {
    echo "temporary UEFI image leaked after rejected target: $name" >&2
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

printf '%s\n' 'keep-sidecar' > "$OUT/partition-table.txt"
if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$OUT/fresh.img" \
    sh "$REPO_ROOT/distro/tools/build_uefi_disk.sh" >"$TMP/sidecar.log" 2>&1; then
  echo "expected an existing UEFI sidecar to be rejected" >&2
  exit 1
fi
grep -qx 'keep-sidecar' "$OUT/partition-table.txt"
grep -q 'Refusing to overwrite existing UEFI output path' "$TMP/sidecar.log"

echo "RATTLE_UEFI_DISK_OUTPUT_PATH_TESTS_OK"
