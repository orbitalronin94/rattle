#!/bin/sh
# Decompress the audited first-boot state machine into root-owned tmpfs, then run it.
set -eu
umask 077
ARCHIVE="${RATTLE_FIRSTBOOT_ARCHIVE:-/usr/lib/rattle/firstboot-console.sh.gz}"
RUNTIME="${RATTLE_FIRSTBOOT_RUNTIME_SCRIPT:-/run/rattle-firstboot-console.sh}"
gzip -dc "$ARCHIVE" > "$RUNTIME"
chmod 0700 "$RUNTIME"
exec /bin/sh "$RUNTIME"
