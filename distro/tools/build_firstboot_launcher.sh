#!/bin/sh
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 SOURCE OUTPUT" >&2; exit 2; }
SOURCE=$1
OUTPUT=$2
[ -f "$SOURCE" ] || { echo "missing source: $SOURCE" >&2; exit 2; }
mkdir -p "$(dirname "$OUTPUT")"
TMP_PAYLOAD="${OUTPUT}.payload.tmp.$$"
TMP_HEADER="${OUTPUT}.header.tmp.$$"
TMP_FINAL="${OUTPUT}.patched-header.tmp.$$"
TMP_FINAL_OUTPUT="${OUTPUT}.final.tmp.$$"
trap 'rm -f "$TMP_PAYLOAD" "$TMP_HEADER" "$TMP_FINAL" "$TMP_FINAL_OUTPUT"' EXIT HUP INT TERM

gzip -9 -n -c "$SOURCE" > "$TMP_PAYLOAD"
cat > "$TMP_HEADER" <<'LAUNCHER'
#!/bin/sh
# The audited C2 state machine is gzip-compressed after this shell header.
# tail extracts the payload without awk/base64 or a temporary runtime file.
set -eu
umask 077
PAYLOAD_OFFSET=0000000000
if ! SCRIPT_CONTENT="$(tail -c "+$PAYLOAD_OFFSET" "$0" | gzip -dc)"; then
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: cannot decompress C2 payload" >&2
  exit 1
fi
[ -n "$SCRIPT_CONTENT" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: empty C2 payload" >&2
  exit 1
}
exec /bin/sh -c "$SCRIPT_CONTENT"
LAUNCHER
sh -n "$TMP_HEADER"
HEADER_BYTES="$(wc -c < "$TMP_HEADER" | tr -d ' ')"
PAYLOAD_OFFSET=$((HEADER_BYTES + 1))
OFFSET_PADDED="$(printf '%010d' "$PAYLOAD_OFFSET")"
sed "s/^PAYLOAD_OFFSET=0000000000$/PAYLOAD_OFFSET=$OFFSET_PADDED/" \
  "$TMP_HEADER" > "$TMP_FINAL"
[ "$(wc -c < "$TMP_FINAL" | tr -d ' ')" = "$HEADER_BYTES" ] || {
  echo "launcher header size changed while writing payload offset" >&2
  exit 1
}
gzip -t "$TMP_PAYLOAD"
gzip -dc "$TMP_PAYLOAD" | sh -n
cat "$TMP_FINAL" "$TMP_PAYLOAD" > "$TMP_FINAL_OUTPUT"
chmod 0755 "$TMP_FINAL_OUTPUT"
tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | gzip -t
tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | gzip -dc | sh -n
SOURCE_SHA="$(sha256sum "$SOURCE" | cut -d ' ' -f1)"
PAYLOAD_SHA="$(tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | gzip -dc | sha256sum | cut -d ' ' -f1)"
[ "$SOURCE_SHA" = "$PAYLOAD_SHA" ] || {
  echo "C2 launcher payload does not match the source script" >&2
  exit 1
}
mv "$TMP_FINAL_OUTPUT" "$OUTPUT"
trap - EXIT HUP INT TERM
rm -f "$TMP_PAYLOAD" "$TMP_HEADER" "$TMP_FINAL"
