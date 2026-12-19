#!/bin/sh
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 SOURCE OUTPUT" >&2; exit 2; }
SOURCE=$1
OUTPUT=$2
[ -f "$SOURCE" ] || { echo "missing source: $SOURCE" >&2; exit 2; }
mkdir -p "$(dirname "$OUTPUT")"
TMP_PAYLOAD="${OUTPUT}.payload.tmp.$$"
TMP_HEADER="${OUTPUT}.header.tmp.$$"
TMP_HEADER_FINAL="${OUTPUT}.header-final.tmp.$$"
TMP_FOOTER="${OUTPUT}.footer.tmp.$$"
TMP_FINAL_OUTPUT="${OUTPUT}.final.tmp.$$"
trap 'rm -f "$TMP_PAYLOAD" "$TMP_HEADER" "$TMP_HEADER_FINAL" "$TMP_FOOTER" "$TMP_FINAL_OUTPUT"' EXIT HUP INT TERM

gzip -9 -n -c "$SOURCE" > "$TMP_PAYLOAD"
SOURCE_SHA="$(sha256sum "$SOURCE" | cut -d ' ' -f1)"
DELIMITER="__RATTLE_C2_PAYLOAD_END_${SOURCE_SHA}__"
DELIMITER_SUFFIX=0
while grep -Fq "$DELIMITER" "$TMP_PAYLOAD"; do
  DELIMITER_SUFFIX=$((DELIMITER_SUFFIX + 1))
  DELIMITER="__RATTLE_C2_PAYLOAD_END_${SOURCE_SHA}_${DELIMITER_SUFFIX}__"
done

cat > "$TMP_HEADER" <<'LAUNCHER'
#!/bin/sh
# The audited C2 state machine is a gzip payload inside a literal here-document.
# The shell parser treats the binary body as data; tail/head extract it at runtime.
set -eu
umask 077
PAYLOAD_OFFSET=0000000000
PAYLOAD_LENGTH=0000000000
: <<'__RATTLE_C2_PAYLOAD_END_TOKEN__'
LAUNCHER
sed "s/__RATTLE_C2_PAYLOAD_END_TOKEN__/$DELIMITER/g" "$TMP_HEADER" > "$TMP_HEADER_FINAL"

cat > "$TMP_FOOTER" <<'FOOTER'
RUNTIME_DIR="${RATTLE_FIRSTBOOT_RUNTIME_DIR:-/run}"
[ -d "$RUNTIME_DIR" ] && [ ! -L "$RUNTIME_DIR" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: runtime directory is missing or unsafe" >&2
  exit 1
}
[ "$(stat -c '%u' "$RUNTIME_DIR")" = "0" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: runtime directory is not root-owned" >&2
  exit 1
}
RUNTIME_MODE="$(stat -c '%a' "$RUNTIME_DIR")"
case "$RUNTIME_MODE" in
  ''|*[!0-7]*)
    echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: runtime directory mode is unreadable" >&2
    exit 1
    ;;
esac
[ "$((0$RUNTIME_MODE & 0022))" -eq 0 ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: runtime directory is writable by group or others" >&2
  exit 1
}
SCRIPT_PATH="$(mktemp "$RUNTIME_DIR/rattle-firstboot.XXXXXX")"
cleanup() {
  [ -n "${SCRIPT_PATH:-}" ] && rm -f -- "$SCRIPT_PATH"
}
trap cleanup EXIT HUP INT TERM
if ! tail -c "+$PAYLOAD_OFFSET" "$0" | head -c "$PAYLOAD_LENGTH" | gzip -dc > "$SCRIPT_PATH"; then
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: cannot decompress C2 payload" >&2
  exit 1
fi
[ -s "$SCRIPT_PATH" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: empty C2 payload" >&2
  exit 1
}
chmod 0600 "$SCRIPT_PATH"
[ "$(stat -c '%u' "$SCRIPT_PATH")" = "0" ] && [ "$(stat -c '%a' "$SCRIPT_PATH")" = "600" ] || {
  echo "RATTLE_FIRSTBOOT_LAUNCHER_ERROR: unsafe runtime payload permissions" >&2
  exit 1
}
export RATTLE_FIRSTBOOT_TEMP_SCRIPT="$SCRIPT_PATH"
exec /bin/sh "$SCRIPT_PATH"
FOOTER

HEADER_BYTES="$(wc -c < "$TMP_HEADER_FINAL" | tr -d ' ')"
PAYLOAD_LENGTH="$(wc -c < "$TMP_PAYLOAD" | tr -d ' ')"
PAYLOAD_OFFSET=$((HEADER_BYTES + 1))
OFFSET_PADDED="$(printf '%010d' "$PAYLOAD_OFFSET")"
LENGTH_PADDED="$(printf '%010d' "$PAYLOAD_LENGTH")"
sed \
  -e "s/^PAYLOAD_OFFSET=0000000000$/PAYLOAD_OFFSET=$OFFSET_PADDED/" \
  -e "s/^PAYLOAD_LENGTH=0000000000$/PAYLOAD_LENGTH=$LENGTH_PADDED/" \
  "$TMP_HEADER_FINAL" > "$TMP_HEADER"

cat "$TMP_HEADER" "$TMP_PAYLOAD" > "$TMP_FINAL_OUTPUT"
printf '\n%s\n' "$DELIMITER" >> "$TMP_FINAL_OUTPUT"
cat "$TMP_FOOTER" >> "$TMP_FINAL_OUTPUT"
chmod 0755 "$TMP_FINAL_OUTPUT"

sh -n "$TMP_FINAL_OUTPUT"
tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | head -c "$PAYLOAD_LENGTH" | gzip -t
tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | head -c "$PAYLOAD_LENGTH" | gzip -dc | sh -n
PAYLOAD_SHA="$(tail -c "+$PAYLOAD_OFFSET" "$TMP_FINAL_OUTPUT" | head -c "$PAYLOAD_LENGTH" | gzip -dc | sha256sum | cut -d ' ' -f1)"
[ "$SOURCE_SHA" = "$PAYLOAD_SHA" ] || {
  echo "C2 launcher payload does not match the source script" >&2
  exit 1
}
mv "$TMP_FINAL_OUTPUT" "$OUTPUT"
trap - EXIT HUP INT TERM
rm -f "$TMP_PAYLOAD" "$TMP_HEADER" "$TMP_HEADER_FINAL" "$TMP_FOOTER"
