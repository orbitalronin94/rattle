#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
ESCAPE="$TMP/escape"
mkdir -p "$OUT" "$ESCAPE"
printf '%s\n' 'keep-me' > "$ESCAPE/sentinel"

# A target outside OUT_DIR must be rejected before any recursive deletion.
if ROOTFS_DIR="$ESCAPE" OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/outside.log" 2>&1; then
  echo "expected an out-of-tree ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'outside OUT_DIR' "$TMP/outside.log"
grep -qx 'keep-me' "$ESCAPE/sentinel"

# Dot components and the output directory itself must never be deletion targets.
if ROOTFS_DIR="$OUT/.." OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/dotdot.log" 2>&1; then
  echo "expected a dot-dot ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'unsafe ROOTFS_DIR basename' "$TMP/dotdot.log"

# A symlink target must be rejected without following or removing it.
ln -s "$ESCAPE" "$OUT/link"
if ROOTFS_DIR="$OUT/link" OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/symlink.log" 2>&1; then
  echo "expected a symlink ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'symlink ROOTFS_DIR' "$TMP/symlink.log"
[ -L "$OUT/link" ]
grep -qx 'keep-me' "$ESCAPE/sentinel"

echo "RATTLE_ROOTFS_OUTPUT_PATH_TESTS_OK"
