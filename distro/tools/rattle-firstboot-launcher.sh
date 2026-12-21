#!/bin/sh
# Extract the audited first-boot state machine into a private tmpfs file.
set -eu
umask 077
ARCHIVE="\${RATTLE_FIRSTBOOT_ARCHIVE:-/usr/lib/rattle/firstboot-console.sh.gz}"
RUNTIME_DIR="\${RATTLE_FIRSTBOOT_RUNTIME_DIR:-/run}"
[ -f "$ARCHIVE" ] && [ ! -L "$ARCHIVE" ] || {
  echo "Invalid first-boot archive" >&2
  exit 2
}
[ -d "$RUNTIME_DIR" ] && [ ! -L "$RUNTIME_DIR" ] || {
  echo "Invalid first-boot runtime directory" >&2
  exit 2
}
RUNTIME="$(mktemp "$RUNTIME_DIR/rattle-firstboot-console.XXXXXX")"
trap 'rm -f "$RUNTIME"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
gzip -dc "$ARCHIVE" > "$RUNTIME"
chmod 0700 "$RUNTIME"
exec /bin/sh "$RUNTIME"
