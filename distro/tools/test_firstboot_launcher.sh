#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
printf '%s\n' "printf '%s\\n' RATTLE_FIRSTBOOT_LAUNCHER_OK" > "$TMP/payload.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/payload.sh" "$TMP/launcher"
[ -x "$TMP/launcher" ]
[ -s "$TMP/launcher.gz" ]
gzip -t "$TMP/launcher.gz"
output="$(RATTLE_FIRSTBOOT_ARCHIVE="$TMP/launcher.gz" sh "$TMP/launcher")"
[ "$output" = "RATTLE_FIRSTBOOT_LAUNCHER_OK" ]
[ ! -e "$TMP/runtime.sh" ]
printf '%s\n' 'IFS= read -r username; printf "TTY_INPUT=%s\\n" "$username"' > "$TMP/interactive.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/interactive.sh" "$TMP/interactive-launcher"
interactive_output="$(printf '%s\n' 'ronintest' | RATTLE_FIRSTBOOT_ARCHIVE="$TMP/interactive-launcher.gz" sh "$TMP/interactive-launcher")"
[ "$interactive_output" = "TTY_INPUT=ronintest" ]
echo "PASS: gzip-backed C2 launcher executes the audited payload, preserves console stdin, and avoids a temporary script"
