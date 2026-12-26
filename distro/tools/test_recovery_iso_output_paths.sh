#!/bin/sh
# Verify the standalone recovery ISO builder never overwrites existing paths.
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
BUILDER="$ROOT/distro/tools/build_recovery_iso.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
OUT="$TMP/out"
ROOTFS="$TMP/rootfs"
mkdir -p "$OUT" "$ROOTFS"

expect_refused() {
  name="$1"
  target="$2"
  if ROOTFS_TREE="$ROOTFS" OUT_DIR="$OUT" RECOVERY_ISO="$target" sh "$BUILDER" >"$TMP/$name.log" 2>&1; then
    echo "expected recovery ISO output path to be refused: $name" >&2
    exit 1
  fi
  [ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-recovery-iso-work.*' -print -quit)" ] || {
    echo "temporary work directory leaked after rejected path: $name" >&2
    exit 1
  }
  [ -z "$(find "$OUT" -maxdepth 1 -name '.rattle-recovery-iso.*' -print -quit)" ] || {
    echo "temporary ISO leaked after rejected path: $name" >&2
    exit 1
  }
}

printf '%s\n' 'keep-existing-iso' > "$OUT/existing.iso"
expect_refused existing "$OUT/existing.iso"
grep -qx 'keep-existing-iso' "$OUT/existing.iso"

printf '%s\n' 'symlink-target' > "$OUT/sentinel"
ln -s "$OUT/sentinel" "$OUT/symlink.iso"
expect_refused symlink "$OUT/symlink.iso"
[ -L "$OUT/symlink.iso" ]
grep -qx 'symlink-target' "$OUT/sentinel"

expect_refused nested-relative "nested/recovery.iso"
expect_refused outside "$TMP/outside.iso"
[ ! -e "$TMP/outside.iso" ]

# The default output must still resolve correctly when OUT_DIR is relative.
mkdir -p "$TMP/relative-out"
printf '%s\\n' 'keep-default-iso' > "$TMP/relative-out/rattle-ronin-recovery.iso"
if (cd "$TMP" && ROOTFS_TREE="$ROOTFS" OUT_DIR="relative-out" sh "$BUILDER") >"$TMP/default.log" 2>&1; then
  echo "expected default recovery ISO path to refuse existing output" >&2
  exit 1
fi
grep -Fq 'Refusing to overwrite existing recovery ISO' "$TMP/default.log"
grep -qx 'keep-default-iso' "$TMP/relative-out/rattle-ronin-recovery.iso"

echo "RATTLE_RECOVERY_ISO_OUTPUT_PATH_TESTS_OK"
