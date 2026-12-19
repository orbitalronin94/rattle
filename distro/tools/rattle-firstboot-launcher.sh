#!/bin/sh
# Compact gzip-backed launcher; command substitution leaves stdin on the console.
set -eu
umask 077
ARCHIVE="${RATTLE_FIRSTBOOT_ARCHIVE:-/usr/lib/rattle/firstboot-console.sh.gz}"
if ! SCRIPT_CONTENT="$(gzip -dc "$ARCHIVE")"; then
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: cannot decompress C2 payload" >&2
  exit 1
fi
[ -n "$SCRIPT_CONTENT" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: empty C2 payload" >&2
  exit 1
}
exec /bin/sh -c "$SCRIPT_CONTENT"
