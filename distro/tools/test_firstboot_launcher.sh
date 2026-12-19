#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
printf '%s\n' "printf '%s\\n' RATTLE_FIRSTBOOT_LAUNCHER_OK" > "$TMP/payload.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/payload.sh" "$TMP/launcher"
[ -x "$TMP/launcher" ]
[ ! -e "$TMP/launcher.gz" ]
offset="$(sed -n 's/^PAYLOAD_OFFSET=//p' "$TMP/launcher" | head -n 1)"
length="$(sed -n 's/^PAYLOAD_LENGTH=//p' "$TMP/launcher" | head -n 1)"
sh -n "$TMP/launcher"
tail -c "+$offset" "$TMP/launcher" | head -c "$length" | gzip -t
mkdir -p "$TMP/runtime"
output="$(RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP/runtime" sh "$TMP/launcher")"
[ "$output" = "RATTLE_FIRSTBOOT_LAUNCHER_OK" ]
runtime_payload="$(find "$TMP/runtime" -maxdepth 1 -type f -name 'rattle-firstboot.*' -print -quit)"
[ -n "$runtime_payload" ]
[ "$(stat -c '%a' "$runtime_payload")" = 600 ]
grep -q 'RATTLE_FIRSTBOOT_LAUNCHER_OK' "$runtime_payload"
rm -f "$runtime_payload"
mkdir -p "$TMP/unsafe-runtime"
chmod 0777 "$TMP/unsafe-runtime"
if RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP/unsafe-runtime" sh "$TMP/launcher" > "$TMP/unsafe-runtime.log" 2>&1; then
  echo "launcher accepted an unsafe runtime directory" >&2
  exit 1
fi
grep -q 'writable by group or others' "$TMP/unsafe-runtime.log"
[ -z "$(find "$TMP/unsafe-runtime" -maxdepth 1 -type f -print -quit)" ]
printf '%s\n' 'IFS= read -r username; printf "TTY_INPUT=%s\\n" "$username"' > "$TMP/interactive.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/interactive.sh" "$TMP/interactive-launcher"
interactive_offset="$(sed -n 's/^PAYLOAD_OFFSET=//p' "$TMP/interactive-launcher" | head -n 1)"
interactive_length="$(sed -n 's/^PAYLOAD_LENGTH=//p' "$TMP/interactive-launcher" | head -n 1)"
sh -n "$TMP/interactive-launcher"
tail -c "+$interactive_offset" "$TMP/interactive-launcher" | head -c "$interactive_length" | gzip -t
interactive_output="$(printf '%s\n' 'ronintest' | RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP/runtime" sh "$TMP/interactive-launcher")"
[ "$interactive_output" = "TTY_INPUT=ronintest" ]
runtime_payload="$(find "$TMP/runtime" -maxdepth 1 -type f -name 'rattle-firstboot.*' -print -quit)"
[ -n "$runtime_payload" ]
rm -f "$runtime_payload"
[ "$interactive_offset" -gt 0 ]
[ "$interactive_length" -gt 0 ]
echo "PASS: appended gzip C2 launcher executes the payload, preserves console stdin, and uses a private tmpfs runtime payload while preserving stdin"
