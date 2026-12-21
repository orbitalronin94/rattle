#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
if grep -Eq '^[[:space:]]*rm -f "\\$DISK_IMG"$' "$REPO_ROOT/distro/tools/build_installable_image.sh"; then
  echo "builder must never unlink the caller-selected image path" >&2
  exit 1
fi
ROOTFS_DIR="${ROOTFS_DIR:?ROOTFS_DIR must point to a verified rootfs artifact directory}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
mkdir -p "$OUT"

expect_refused() {
  name="$1"
  target="$2"
  log="$TMP/$name.log"
  if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$target" \
      sh "$REPO_ROOT/distro/tools/build_installable_image.sh" >"$log" 2>&1; then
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

# A pre-existing sidecar must not be followed or overwritten, even when
# the requested disk image path itself is new.
printf '%s\n' 'sidecar-sentinel' > "$OUT/sidecar-sentinel"
ln -s "$OUT/sidecar-sentinel" "$OUT/install-partition-table.txt"
if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$OUT/fresh.img" \
    sh "$REPO_ROOT/distro/tools/build_installable_image.sh" >"$TMP/sidecar.log" 2>&1; then
  echo "expected an existing sidecar symlink to be rejected" >&2
  exit 1
fi
grep -qx 'sidecar-sentinel' "$OUT/sidecar-sentinel"
[ -L "$OUT/install-partition-table.txt" ]
[ ! -e "$OUT/fresh.img" ]
[ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-installable-image.*' -print -quit)" ]

echo "RATTLE_INSTALL_IMAGE_OUTPUT_PATH_TESTS_OK"
 "$REPO_ROOT/distro/tools/build_installable_image.sh"; then
  echo "builder must never unlink the caller-selected image path" >&2
  exit 1
fi
ROOTFS_DIR="${ROOTFS_DIR:?ROOTFS_DIR must point to a verified rootfs artifact directory}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
mkdir -p "$OUT"

expect_refused() {
  name="$1"
  target="$2"
  log="$TMP/$name.log"
  if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$target" \
      sh "$REPO_ROOT/distro/tools/build_installable_image.sh" >"$log" 2>&1; then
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

# A pre-existing sidecar must not be followed or overwritten, even when
# the requested disk image path itself is new.
printf '%s\n' 'sidecar-sentinel' > "$OUT/sidecar-sentinel"
ln -s "$OUT/sidecar-sentinel" "$OUT/install-partition-table.txt"
if ROOTFS_DIR="$ROOTFS_DIR" OUT_DIR="$OUT" DISK_IMG="$OUT/fresh.img" \
    sh "$REPO_ROOT/distro/tools/build_installable_image.sh" >"$TMP/sidecar.log" 2>&1; then
  echo "expected an existing sidecar symlink to be rejected" >&2
  exit 1
fi
grep -qx 'sidecar-sentinel' "$OUT/sidecar-sentinel"
[ -L "$OUT/install-partition-table.txt" ]
[ ! -e "$OUT/fresh.img" ]
[ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-installable-image.*' -print -quit)" ]

echo "RATTLE_INSTALL_IMAGE_OUTPUT_PATH_TESTS_OK"
