#!/bin/sh
set -eu
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT HUP INT TERM
printf '%s\n' "printf '%s\\n' RATTLE_FIRSTBOOT_LAUNCHER_OK" > "$TMP/payload.sh"
sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/payload.sh" "$TMP/launcher"
output="$(RATTLE_FIRSTBOOT_RUNTIME_DIR="$TMP" sh "$TMP/launcher")"
[ "$output" = "RATTLE_FIRSTBOOT_LAUNCHER_OK" ]
RUNTIME="$(find "$TMP" -maxdepth 1 -type f -name 'rattle-firstboot-console.*' -print -quit)"
[ -n "$RUNTIME" ] && [ -f "$RUNTIME" ]
[ "$(stat -c '%a' "$RUNTIME")" = 700 ]
[ "$(stat -c '%u' "$RUNTIME")" = 0 ]


# A symlink output must be rejected without following or overwriting its target.
printf '%s\n' 'keep-me' > "$TMP/sentinel"
ln -s "$TMP/sentinel" "$TMP/linked-output"
if sh "$REPO_ROOT/distro/tools/build_firstboot_launcher.sh" "$TMP/payload.sh" "$TMP/linked-output" >"$TMP/symlink.log" 2>&1; then
  echo "expected symlink output to be rejected" >&2
  exit 1
fi
grep -qx 'keep-me' "$TMP/sentinel"
[ -L "$TMP/linked-output" ]
echo "PASS: single-file C2 launcher expands privately and executes its payload"
