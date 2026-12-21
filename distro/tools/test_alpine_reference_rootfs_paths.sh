#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
mkdir -p "$TMP/out" "$TMP/input"
printf 'sentinel\n' > "$TMP/sentinel"
for name in repositories ronin-core.apk ronin-core.rsa.pub packages.txt; do
  : > "$TMP/input/$name"
done

for bad_target in "$TMP/out/.." "$TMP/out/."; do
  if OUT_DIR="$TMP/out" \
     ROOTFS_DIR="$bad_target" \
     REPOSITORIES_FILE="$TMP/input/repositories" \
     RONIN_CORE_APK="$TMP/input/ronin-core.apk" \
     RONIN_CORE_PUBKEY="$TMP/input/ronin-core.rsa.pub" \
     EXPECTED_PACKAGES="$TMP/input/packages.txt" \
     sh "$REPO_ROOT/distro/tools/build_alpine_reference_rootfs.sh" >"$TMP/reject.log" 2>&1; then
    echo "expected unsafe rootfs basename to be rejected: $bad_target" >&2
    exit 1
  fi
  grep -q 'Refusing unsafe reference rootfs basename' "$TMP/reject.log"
  test -f "$TMP/sentinel"
  test -d "$TMP/out"
done

echo "PASS: dot and dot-dot reference rootfs targets are rejected before cleanup"
