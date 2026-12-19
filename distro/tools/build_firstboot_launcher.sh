#!/bin/sh
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 SOURCE OUTPUT" >&2; exit 2; }
SOURCE=$1
OUTPUT=$2
ARCHIVE="${OUTPUT}.gz"
[ -f "$SOURCE" ] || { echo "missing source: $SOURCE" >&2; exit 2; }
mkdir -p "$(dirname "$OUTPUT")"
TMP_WRAPPER="${OUTPUT}.tmp.$$"
TMP_ARCHIVE="${ARCHIVE}.tmp.$$"
trap 'rm -f "$TMP_WRAPPER" "$TMP_ARCHIVE"' EXIT HUP INT TERM

gzip -9 -n -c "$SOURCE" > "$TMP_ARCHIVE"
chmod 0644 "$TMP_ARCHIVE"
cat > "$TMP_WRAPPER" <<'LAUNCHER'
#!/bin/sh
# Execute the audited C2 state machine from its compact gzip payload.
# Command substitution keeps stdin attached to ttyS0 for interactive prompts.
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
LAUNCHER
chmod 0755 "$TMP_WRAPPER"
sh -n "$TMP_WRAPPER"
gzip -t "$TMP_ARCHIVE"
gzip -dc "$TMP_ARCHIVE" | sh -n
mv "$TMP_ARCHIVE" "$ARCHIVE"
mv "$TMP_WRAPPER" "$OUTPUT"
trap - EXIT HUP INT TERM
