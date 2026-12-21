#!/bin/sh
# Build a stock-config Alpine reference rootfs with the same installed package
# versions as the Rattle Ronin rootfs. This is a package-equivalent container
# lifecycle baseline, not a full boot-equivalent OS image.
set -eu

ALPINE_BRANCH="${ALPINE_BRANCH:-v3.25}"
ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out/alpine-reference-rootfs}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
ARCH="${APK_ARCH:-x86_64}"
RONIN_CORE_SMOKE="${RONIN_CORE_SMOKE:-0}"
REPOSITORIES_FILE="${REPOSITORIES_FILE:-$OUT_DIR/repositories}"
RONIN_CORE_APK="${RONIN_CORE_APK:-$OUT_DIR/ronin-core.apk}"
RONIN_CORE_PUBKEY="${RONIN_CORE_PUBKEY:-$(find "$OUT_DIR" -maxdepth 1 -type f -name '*.rsa.pub' -print -quit)}"
EXPECTED_PACKAGES="${EXPECTED_PACKAGES:-$OUT_DIR/packages.txt}"
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"

case "$ROOTFS_DIR" in ""|"/"|"/." ) echo "Refusing unsafe ROOTFS_DIR: $ROOTFS_DIR" >&2; exit 2 ;; esac
case "$OUT_DIR" in ""|"/"|"/." ) echo "Refusing unsafe OUT_DIR: $OUT_DIR" >&2; exit 2 ;; esac
[ "$(id -u)" -eq 0 ] || { echo "Run as root inside Alpine 3.25" >&2; exit 2; }
[ -f /etc/alpine-release ] || { echo "Must run inside Alpine Linux" >&2; exit 2; }
case "$(cat /etc/alpine-release)" in 3.25*) ;; *) echo "Expected Alpine 3.25" >&2; exit 2 ;; esac
case "$RONIN_CORE_SMOKE" in 0|1) ;; *) echo "RONIN_CORE_SMOKE must be 0 or 1" >&2; exit 2 ;; esac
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
[ ! -L "$ROOTFS_DIR" ] || { echo "Refusing symlink reference rootfs: $ROOTFS_DIR" >&2; exit 2; }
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

# Match Rattle's C2, network, ACPI and OpenRC features. Both rootfs images
# install the same audited C2 script and identical OpenRC runlevel services.
mkdir -p "$ROOTFS_DIR/etc/runlevels/sysinit" "$ROOTFS_DIR/etc/runlevels/boot" \
  "$ROOTFS_DIR/etc/runlevels/default" "$ROOTFS_DIR/etc/runlevels/shutdown"
mkdir -p "$ROOTFS_DIR/etc/network" "$ROOTFS_DIR/etc/acpi/PWRF" "$ROOTFS_DIR/root" "$ROOTFS_DIR/var/log"
cat > "$ROOTFS_DIR/etc/modules" <<'EOF'
button
evdev
EOF
if grep -q '^root::' "$ROOTFS_DIR/etc/shadow"; then
  sed -i 's/^root::/root:!:/' "$ROOTFS_DIR/etc/shadow"
fi
grep -q '^root:!:' "$ROOTFS_DIR/etc/shadow"
sed -i '/^ttyS0:/d' "$ROOTFS_DIR/etc/inittab"
install -Dm755 "$REPO_ROOT/distro/tools/rattle-firstboot-console.sh" \
  "$ROOTFS_DIR/usr/sbin/rattle-firstboot-console"
printf '%s\n' 'ttyS0::respawn:/usr/sbin/rattle-firstboot-console' >> "$ROOTFS_DIR/etc/inittab"
test -x "$ROOTFS_DIR/usr/bin/doas"
if ! grep -q '^wheel:' "$ROOTFS_DIR/etc/group"; then
  chroot "$ROOTFS_DIR" addgroup -S wheel
fi
grep -q '^wheel:' "$ROOTFS_DIR/etc/group"
rm -rf "$ROOTFS_DIR/etc/doas.conf" "$ROOTFS_DIR/etc/doas.d"
cat > "$ROOTFS_DIR/etc/network/interfaces" <<'EOF'
auto lo
iface lo inet loopback

auto eth0
iface eth0 inet dhcp
EOF
cat > "$ROOTFS_DIR/etc/acpi/PWRF/00000080" <<'EOF'
#!/bin/sh
printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
sync
exec /sbin/poweroff
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
for service in devfs dmesg mdev; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/sysinit/$service"
done
for service in modules hwdrivers hostname networking; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/boot/$service"
done
for service in bootmisc syslog crond acpid; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/default/$service"
done
for service in killprocs savecache mount-ro; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] || {
    echo "Missing required OpenRC shutdown service: $service" >&2
    exit 2
  }
  ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/shutdown/$service"
done
for service in killprocs savecache mount-ro; do
  test -L "$ROOTFS_DIR/etc/runlevels/shutdown/$service"
done
if [ "$RONIN_CORE_SMOKE" = "1" ]; then
  mkdir -p "$ROOTFS_DIR/etc/local.d"
  install -Dm755 "$REPO_ROOT/distro/tools/ronin-core-guest-smoke.sh" \
    "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start"
  sh -n "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start"
  [ -x "$ROOTFS_DIR/etc/init.d/local" ] || {
    echo "OpenRC local service is missing; cannot run guest-side smoke" >&2
    exit 2
  }
  ln -sf /etc/init.d/local "$ROOTFS_DIR/etc/runlevels/default/local"
fi
printf '%s\n' 'rattle-ronin' > "$ROOTFS_DIR/etc/hostname"
cat > "$ROOTFS_DIR/etc/fstab" <<'EOF'
proc  /proc  proc  defaults  0 0
sysfs /sys   sysfs defaults  0 0
devpts /dev/pts devpts gid=5,mode=620 0 0
tmpfs /run   tmpfs mode=0755,nosuid,nodev 0 0
EOF
cat > "$ROOTFS_DIR/etc/issue" <<'EOF'
Rattle Ronin — Alpine Linux 3.25
Kernel \r on \m (\l)
EOF
rm -f "$ROOTFS_DIR/etc/motd"
cat > "$ROOTFS_DIR/etc/os-release" <<'EOF'
NAME="Rattle Ronin"
ID=rattle-ronin
ID_LIKE=alpine
PRETTY_NAME="Rattle Ronin — Alpine bootstrap"
VERSION_ID="0.1.0-bootstrap"
HOME_URL="https://github.com/orbitalronin94/rattle"
EOF

cp "$REPOSITORIES_FILE" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' \
  "schema=alpine-reference-rootfs-manifest-v1" \
  "alpine_branch=$ALPINE_BRANCH" \
  "architecture=$ARCH" \
  "comparison_profile=feature-equivalent-alpine-c2" \
  "ronin_core_apk=$(basename "$RONIN_CORE_APK")" \
  "firstboot_console=local-interactive-user-provisioning" \
  "privilege_tool=doas" "admin_group=wheel" "doas_requires_password=yes" \
  "root_account=locked" \
  "network_config=openrc-ifupdown-eth0-dhcp" \
  "acpi_poweroff=busybox-acpid-handler" \
  "shutdown_services=killprocs,mount-ro,savecache" \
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
