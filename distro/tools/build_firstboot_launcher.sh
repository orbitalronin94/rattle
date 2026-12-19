#!/bin/sh
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 SOURCE OUTPUT" >&2; exit 2; }
SOURCE=$1
OUTPUT=$2
[ -f "$SOURCE" ] || { echo "missing source: $SOURCE" >&2; exit 2; }
mkdir -p "$(dirname "$OUTPUT")"
TMP="${OUTPUT}.tmp.$$"
trap 'rm -f "$TMP"' EXIT HUP INT TERM
{
cat <<'LAUNCHER_HEADER'
#!/bin/sh
set -eu
umask 077
RUNTIME="${RATTLE_FIRSTBOOT_RUNTIME_SCRIPT:-/run/rattle-firstboot-console.sh}"
awk '
  /^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=1; next }
  /^# END_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=0; next }
  payload { print }
' "$0" | base64 -d | gzip -dc > "$RUNTIME"
chmod 0700 "$RUNTIME"
exec /bin/sh "$RUNTIME"
# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD
LAUNCHER_HEADER
gzip -9 -n -c "$SOURCE" | base64 | fold -w 76
printf '%s\n' '# END_RATTLE_FIRSTBOOT_PAYLOAD'
} > "$TMP"
chmod 0755 "$TMP"
sh -n "$TMP"
awk '/^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=1; next } /^# END_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=0; next } payload { print }' "$TMP" | base64 -d | gzip -t
awk '/^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=1; next } /^# END_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=0; next } payload { print }' "$TMP" | base64 -d | gzip -dc | sh -n
mv "$TMP" "$OUTPUT"
trap - EXIT HUP INT TERM
