#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
OUT="$TMP/out"
ESCAPE="$TMP/escape"
mkdir -p "$OUT" "$ESCAPE"
printf '%s\n' 'keep-me' > "$ESCAPE/sentinel"

if ROOTFS_DIR="$ESCAPE" OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/outside.log" 2>&1; then
  echo "expected an out-of-tree ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'outside OUT_DIR' "$TMP/outside.log"
grep -qx 'keep-me' "$ESCAPE/sentinel"

if ROOTFS_DIR="$OUT/.." OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/dotdot.log" 2>&1; then
  echo "expected a dot-dot ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'unsafe ROOTFS_DIR basename' "$TMP/dotdot.log"

ln -s "$ESCAPE" "$OUT/link"
if ROOTFS_DIR="$OUT/link" OUT_DIR="$OUT" sh "$REPO_ROOT/distro/tools/build_alpine_rootfs.sh" >"$TMP/symlink.log" 2>&1; then
  echo "expected a symlink ROOTFS_DIR to be rejected" >&2
  exit 1
fi
grep -q 'symlink ROOTFS_DIR' "$TMP/symlink.log"
[ -L "$OUT/link" ]
grep -qx 'keep-me' "$ESCAPE/sentinel"

# The stock-Alpine reference builder must apply the same path boundary.
REF_OUT="$TMP/reference-out"
REF_ESCAPE="$TMP/reference-escape"
mkdir -p "$REF_OUT" "$REF_ESCAPE"
printf '%s\n' 'keep-reference' > "$REF_ESCAPE/sentinel"
: > "$REF_OUT/repositories"
: > "$REF_OUT/ronin-core.apk"
: > "$REF_OUT/ronin-core.rsa.pub"
: > "$REF_OUT/packages.txt"

expect_reference_refused() {
  name="$1"
  target="$2"
  log="$TMP/reference-$name.log"
  if ROOTFS_DIR="$target" OUT_DIR="$REF_OUT" \
      REPOSITORIES_FILE="$REF_OUT/repositories" \
      RONIN_CORE_APK="$REF_OUT/ronin-core.apk" \
      RONIN_CORE_PUBKEY="$REF_OUT/ronin-core.rsa.pub" \
      EXPECTED_PACKAGES="$REF_OUT/packages.txt" \
      sh "$REPO_ROOT/distro/tools/build_alpine_reference_rootfs.sh" >"$log" 2>&1; then
    echo "expected reference rootfs path to be rejected: $name" >&2
    exit 1
  fi
}

expect_reference_refused outside "$REF_ESCAPE"
grep -qx 'keep-reference' "$REF_ESCAPE/sentinel"
expect_reference_refused dotdot "$REF_OUT/.."
ln -s "$REF_ESCAPE" "$REF_OUT/link"
expect_reference_refused symlink "$REF_OUT/link"
[ -L "$REF_OUT/link" ]
grep -qx 'keep-reference' "$REF_ESCAPE/sentinel"

echo "RATTLE_ROOTFS_OUTPUT_PATH_TESTS_OK"
