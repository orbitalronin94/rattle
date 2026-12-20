#!/bin/sh
# Build a stock-config Alpine reference rootfs with the same installed package
# versions as the Rattle Ronin rootfs. This is a package-equivalent container
# lifecycle baseline, not a full boot-equivalent OS image.
set -eu

ALPINE_BRANCH="${ALPINE_BRANCH:-v3.25}"
ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out/alpine-reference-rootfs}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
ARCH="${APK_ARCH:-x86_64}"
REPOSITORIES_FILE="${REPOSITORIES_FILE:-$OUT_DIR/repositories}"
RONIN_CORE_APK="${RONIN_CORE_APK:-$OUT_DIR/ronin-core.apk}"
RONIN_CORE_PUBKEY="${RONIN_CORE_PUBKEY:-$(find "$OUT_DIR" -maxdepth 1 -type f -name '*.rsa.pub' -print -quit)}"
EXPECTED_PACKAGES="${EXPECTED_PACKAGES:-$OUT_DIR/packages.txt}"

case "$ROOTFS_DIR" in ""|"/"|"/." ) echo "Refusing unsafe ROOTFS_DIR: $ROOTFS_DIR" >&2; exit 2 ;; esac
case "$OUT_DIR" in ""|"/"|"/." ) echo "Refusing unsafe OUT_DIR: $OUT_DIR" >&2; exit 2 ;; esac
[ "$(id -u)" -eq 0 ] || { echo "Run as root inside Alpine 3.25" >&2; exit 2; }
[ -f /etc/alpine-release ] || { echo "Must run inside Alpine Linux" >&2; exit 2; }
case "$(cat /etc/alpine-release)" in 3.25*) ;; *) echo "Expected Alpine 3.25" >&2; exit 2 ;; esac
for file in "$REPOSITORIES_FILE" "$RONIN_CORE_APK" "$RONIN_CORE_PUBKEY" "$EXPECTED_PACKAGES"; do
  [ -f "$file" ] || { echo "Missing required input: $file" >&2; exit 2; }
done
for tool in apk tar gzip cmp sha256sum; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required tool: $tool" >&2; exit 2; }
done

mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd -P)"
[ "$OUT_DIR" != "/" ] || { echo "Refusing filesystem root as OUT_DIR" >&2; exit 2; }
case "$ROOTFS_DIR" in
  /*) ;;
  *) ROOTFS_DIR="$PWD/$ROOTFS_DIR" ;;
esac
while [ "$ROOTFS_DIR" != "/" ] && [ "${ROOTFS_DIR%/}" != "$ROOTFS_DIR" ]; do
  ROOTFS_DIR="${ROOTFS_DIR%/}"
done
ROOTFS_BASE="$(basename "$ROOTFS_DIR")"
case "$ROOTFS_BASE" in
  ""|"."|"..") echo "Refusing unsafe reference rootfs basename: $ROOTFS_BASE" >&2; exit 2 ;;
esac
ROOTFS_PARENT="$(dirname "$ROOTFS_DIR")"
[ -d "$ROOTFS_PARENT" ] || { echo "Reference rootfs parent must already exist: $ROOTFS_PARENT" >&2; exit 2; }
ROOTFS_PARENT="$(cd "$ROOTFS_PARENT" && pwd -P)"
ROOTFS_DIR="$ROOTFS_PARENT/$ROOTFS_BASE"
case "$ROOTFS_DIR" in
  "$OUT_DIR"/*) ;;
  *) echo "Refusing reference rootfs outside OUT_DIR: $ROOTFS_DIR" >&2; exit 2 ;;
esac
[ "$ROOTFS_DIR" != "$OUT_DIR" ] || { echo "Refusing OUT_DIR as rootfs target" >&2; exit 2; }
[ ! -L "$ROOTFS_DIR" ] || { echo "Refusing symlink rootfs target: $ROOTFS_DIR" >&2; exit 2; }
rm -rf "$ROOTFS_DIR"
mkdir -p "$ROOTFS_DIR"
REPOSITORIES_FILE="$(cd "$(dirname "$REPOSITORIES_FILE")" && pwd)/$(basename "$REPOSITORIES_FILE")"
RONIN_CORE_APK="$(cd "$(dirname "$RONIN_CORE_APK")" && pwd)/$(basename "$RONIN_CORE_APK")"
RONIN_CORE_PUBKEY="$(cd "$(dirname "$RONIN_CORE_PUBKEY")" && pwd)/$(basename "$RONIN_CORE_PUBKEY")"
EXPECTED_PACKAGES="$(cd "$(dirname "$EXPECTED_PACKAGES")" && pwd)/$(basename "$EXPECTED_PACKAGES")"

mkdir -p "$ROOTFS_DIR/etc/apk/keys"

# Install the same base package set first; alpine-keys initializes the target
# trust store. Then add the ephemeral CI key before installing the local APK.
apk --root "$ROOTFS_DIR" --initdb --arch "$ARCH" \
  --keys-dir /etc/apk/keys --repositories-file "$REPOSITORIES_FILE" \
  add alpine-base openrc linux-virt evtest doas
install -m 0644 "$RONIN_CORE_PUBKEY" "$ROOTFS_DIR/etc/apk/keys/$(basename "$RONIN_CORE_PUBKEY")"
apk --root "$ROOTFS_DIR" --repositories-file "$REPOSITORIES_FILE" \
  --keys-dir "$ROOTFS_DIR/etc/apk/keys" add "$RONIN_CORE_APK"

apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/alpine-reference-packages.txt"
if ! cmp -s "$EXPECTED_PACKAGES" "$OUT_DIR/alpine-reference-packages.txt"; then
  echo "NOT_COMPARABLE: Alpine reference package versions differ from Rattle Ronin" >&2
  diff -u "$EXPECTED_PACKAGES" "$OUT_DIR/alpine-reference-packages.txt" >&2 || true
  exit 3
fi

cp "$REPOSITORIES_FILE" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' \
  "schema=alpine-reference-rootfs-manifest-v1" \
  "alpine_branch=$ALPINE_BRANCH" \
  "architecture=$ARCH" \
  "comparison_profile=package-equivalent-stock-alpine" \
  "ronin_core_apk=$(basename "$RONIN_CORE_APK")" \
  "package_count=$(wc -l < "$OUT_DIR/alpine-reference-packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/alpine-reference-manifest.txt"

tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . \
  | gzip -n > "$OUT_DIR/alpine-reference-rootfs.tar.gz"
(
  cd "$OUT_DIR"
  sha256sum alpine-reference-rootfs.tar.gz alpine-reference-packages.txt alpine-reference-manifest.txt \
    > alpine-reference-SHA256SUMS
)
echo "Alpine reference rootfs created: $OUT_DIR/alpine-reference-rootfs.tar.gz"
cat "$OUT_DIR/alpine-reference-manifest.txt"
