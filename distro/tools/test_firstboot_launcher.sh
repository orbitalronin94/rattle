#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
SCRIPT="$REPO_ROOT/distro/tools/rattle-firstboot-launcher.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
printf '%s\n' 'echo RATTLE_FIRSTBOOT_LAUNCHER_OK' > "$TMP/payload.sh"
gzip -9 -n -c "$TMP/payload.sh" > "$TMP/archive.gz"
output="$(RATTLE_FIRSTBOOT_ARCHIVE="$TMP/archive.gz" RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP" sh "$SCRIPT")"
[ "$output" = "RATTLE_FIRSTBOOT_LAUNCHER_OK" ]
RUNTIME="$(find "$TMP" -maxdepth 1 -type f -name 'rattle-firstboot-console.*' -print -quit)"
[ -n "$RUNTIME" ] && [ -f "$RUNTIME" ]
[ "$(stat -c '%a' "$RUNTIME")" = 700 ]
[ "$(stat -c '%u' "$RUNTIME")" = "$(id -u)" ]

ln -s "$TMP" "$TMP/runtime-link"
if RATTLE_FIRSTBOOT_ARCHIVE="$TMP/archive.gz" RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP/runtime-link" sh "$SCRIPT" >"$TMP/runtime-link.log" 2>&1; then
  echo "expected symlink runtime directory to be rejected" >&2
  exit 1
fi
grep -q 'Invalid first-boot runtime directory' "$TMP/runtime-link.log"

ln -s "$TMP/archive.gz" "$TMP/archive-link"
if RATTLE_FIRSTBOOT_ARCHIVE="$TMP/archive-link" RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP" sh "$SCRIPT" >"$TMP/archive-link.log" 2>&1; then
  echo "expected symlink archive to be rejected" >&2
  exit 1
fi
grep -q 'Invalid first-boot archive' "$TMP/archive-link.log"

echo "RATTLE_FIRSTBOOT_LAUNCHER_TESTS_OK"
