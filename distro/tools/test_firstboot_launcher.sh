#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
printf '%s\n' "printf '%s\\n' RATTLE_FIRSTBOOT_LAUNCHER_OK" > "$TMP/payload.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/payload.sh" "$TMP/launcher"
output="$(RATTLE_FIRSTBOOT_RUNTIME_SCRIPT="$TMP/runtime.sh" sh "$TMP/launcher")"
[ "$output" = "RATTLE_FIRSTBOOT_LAUNCHER_OK" ]
[ -f "$TMP/runtime.sh" ]
[ "$(stat -c '%a' "$TMP/runtime.sh")" = 700 ]
[ "$(stat -c '%u' "$TMP/runtime.sh")" = 0 ]
echo "PASS: single-file C2 launcher expands privately and executes its payload"
