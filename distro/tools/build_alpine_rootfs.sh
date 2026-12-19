#!/bin/sh
# Build the first Rattle Ronin Alpine/musl rootfs bootstrap, including RONIN Core.
# Run inside Alpine 3.25 as root. This is a rootfs artifact, not a release image.
set -eu

ALPINE_BRANCH="${ALPINE_BRANCH:-v3.25}"
ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out/rootfs}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
ARCH="${APK_ARCH:-x86_64}"
REPOSITORIES_FILE="${REPOSITORIES_FILE:-/etc/apk/repositories}"
REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"

case "$ROOTFS_DIR" in
  ""|"/"|"/." ) echo "Refusing unsafe ROOTFS_DIR: $ROOTFS_DIR" >&2; exit 2 ;;
esac
case "$OUT_DIR" in
  ""|"/"|"/." ) echo "Refusing unsafe OUT_DIR: $OUT_DIR" >&2; exit 2 ;;
esac
[ "$(id -u)" -eq 0 ] || { echo "Run as root inside Alpine 3.25" >&2; exit 2; }
[ -f /etc/alpine-release ] || { echo "This builder must run inside Alpine Linux" >&2; exit 2; }
case "$(cat /etc/alpine-release)" in
  3.25*) ;;
  *) echo "Expected Alpine 3.25, got $(cat /etc/alpine-release)" >&2; exit 2 ;;
esac
[ -f "$REPOSITORIES_FILE" ] || { echo "Missing repositories file: $REPOSITORIES_FILE" >&2; exit 2; }
for tool in abuild abuild-keygen cargo rustc; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing required build tool: $tool" >&2; exit 2; }
done
[ -f "$REPO_ROOT/ronin-core/rust/Cargo.toml" ] || { echo "Missing in-tree RONIN Core Rust crate" >&2; exit 2; }
[ -f "$REPO_ROOT/distro/packages/ronin-core/APKBUILD" ] || { echo "Missing RONIN Core APKBUILD" >&2; exit 2; }

rm -rf "$ROOTFS_DIR"
mkdir -p "$ROOTFS_DIR" "$OUT_DIR"
ROOTFS_DIR="$(cd "$ROOTFS_DIR" && pwd)"
OUT_DIR="$(cd "$OUT_DIR" && pwd)"

# Pin the repository branch; package revisions are captured in the manifest.
printf '%s\n' \
  "https://dl-cdn.alpinelinux.org/alpine/$ALPINE_BRANCH/main" \
  "https://dl-cdn.alpinelinux.org/alpine/$ALPINE_BRANCH/community" \
  > "$OUT_DIR/repositories"

apk --root "$ROOTFS_DIR" --initdb --arch "$ARCH" \
  --keys-dir /etc/apk/keys --repositories-file "$OUT_DIR/repositories" \
  add alpine-base openrc linux-virt acpid

# Build the in-tree RONIN Core APK with an ephemeral CI signing key, trust its
# public half inside the target rootfs, and install the signed local package.
abuild-keygen -a -n
PUBKEY="$(find "$HOME/.config/abuild" -maxdepth 1 -name '*.rsa.pub' -type f -print -quit)"
[ -n "$PUBKEY" ] && [ -f "$PUBKEY" ] || { echo "abuild did not create a public key" >&2; exit 2; }
mkdir -p "$ROOTFS_DIR/etc/apk/keys"
install -Dm644 "$PUBKEY" "/etc/apk/keys/$(basename "$PUBKEY")"
install -m 0644 "$PUBKEY" "$ROOTFS_DIR/etc/apk/keys/$(basename "$PUBKEY")"
(
  cd "$REPO_ROOT/distro/packages/ronin-core"
  abuild -F -r
)
APK_FILE="$(find "$REPO_ROOT" "$HOME" -type f -name 'ronin-core-*.apk' -print -quit 2>/dev/null || true)"
[ -n "$APK_FILE" ] && [ -f "$APK_FILE" ] || { echo "RONIN Core APK was not produced" >&2; exit 2; }
apk --root "$ROOTFS_DIR" --repositories-file "$OUT_DIR/repositories" \
  --keys-dir "$ROOTFS_DIR/etc/apk/keys" add "$APK_FILE"
chroot "$ROOTFS_DIR" /usr/bin/ronin-core --version > "$OUT_DIR/ronin-core-version.txt"
grep -q '^RONIN ' "$OUT_DIR/ronin-core-version.txt"

mkdir -p "$ROOTFS_DIR/etc/runlevels/sysinit" "$ROOTFS_DIR/etc/runlevels/boot" \
  "$ROOTFS_DIR/etc/runlevels/default" "$ROOTFS_DIR/etc/runlevels/shutdown"
mkdir -p "$ROOTFS_DIR/etc/network" "$ROOTFS_DIR/etc/acpi" "$ROOTFS_DIR/root" "$ROOTFS_DIR/var/log"
# linux-virt ships ACPI button and evdev as modules; load both before acpid.
cat > "$ROOTFS_DIR/etc/modules" <<'EOF'
button
evdev
EOF
# Never ship Alpine's bootstrap root account with an empty password.
if grep -q '^root::' "$ROOTFS_DIR/etc/shadow"; then
  sed -i 's/^root::/root:!:/' "$ROOTFS_DIR/etc/shadow"
fi
grep -q '^root:!:' "$ROOTFS_DIR/etc/shadow"
if ! grep -q '^ttyS0:' "$ROOTFS_DIR/etc/inittab"; then
  printf '%s\n' 'ttyS0::respawn:/sbin/getty -L 115200 ttyS0 vt100' >> "$ROOTFS_DIR/etc/inittab"
fi
grep -q '^ttyS0::respawn:' "$ROOTFS_DIR/etc/inittab"

# Run the RONIN Core CLI from the booted guest, not only in the build chroot.
mkdir -p "$ROOTFS_DIR/etc/local.d"
cat > "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start" <<'EOF'
#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
if ! grep -q 'Power Button' /proc/bus/input/devices; then
  echo "RONIN_ACPI_BUTTON_MISSING"
  exit 1
fi
if ! VERSION="$(/usr/bin/ronin-core --version 2>&1)"; then
  echo "RONIN_CORE_SMOKE_FAIL"
  exit 1
fi
case "$VERSION" in
  "RONIN "*) ;;
  *) echo "RONIN_CORE_SMOKE_FAIL: unexpected version output"; exit 1 ;;
esac
printf '%s\n' "$VERSION" "RONIN_CORE_SMOKE_OK"
EOF
chmod 0755 "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start"
[ -x "$ROOTFS_DIR/etc/init.d/local" ] || {
  echo "OpenRC local service is missing; cannot run guest-side smoke" >&2
  exit 2
}
ln -sf /etc/init.d/local "$ROOTFS_DIR/etc/runlevels/default/local"
printf '%s\n' 'rattle-ronin' > "$ROOTFS_DIR/etc/hostname"
cat > "$ROOTFS_DIR/etc/os-release" <<'EOF'
NAME="Rattle Ronin"
ID=rattle-ronin
ID_LIKE=alpine
PRETTY_NAME="Rattle Ronin — Alpine bootstrap"
VERSION_ID="0.1.0-bootstrap"
HOME_URL="https://github.com/orbitalronin94/rattle"
EOF
cat > "$ROOTFS_DIR/etc/fstab" <<'EOF'
# Rattle Ronin bootstrap: mount policy is supplied by the boot environment.
proc  /proc  proc  defaults  0 0
sysfs /sys   sysfs defaults  0 0
devpts /dev/pts devpts gid=5,mode=620 0 0
tmpfs /run   tmpfs mode=0755,nosuid,nodev 0 0
EOF
cat > "$ROOTFS_DIR/etc/network/interfaces" <<'EOF'
auto lo
iface lo inet loopback

auto eth0
iface eth0 inet dhcp
EOF
cat > "$ROOTFS_DIR/etc/motd" <<'EOF'
Rattle Ronin bootstrap
Laboratory image — not a production distribution.
EOF
# Alpine's upstream acpid daemon dispatches matching rules from
# /etc/acpi/events; the default "anything" rule calls handler.sh.
# Handle QEMU's PWRB as well as common PWRF/PBTN firmware events.
cat > "$ROOTFS_DIR/etc/acpi/handler.sh" <<'EOF'
#!/bin/sh
case "$1:$2:$3:$4" in
  button/power:PWRF:* | button/power:PWRB:* | button/power:PBTN:*)
    printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
    sync
    exec /sbin/poweroff
    ;;
esac
exit 0
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/handler.sh"
test -f "$ROOTFS_DIR/etc/acpi/events/anything"

# Enable only standard OpenRC services that are part of the installed package set.
for service in devfs dmesg mdev; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/sysinit/$service"
done
for service in modules hwdrivers hostname networking; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/boot/$service"
done
for service in bootmisc syslog crond acpid; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/default/$service"
done
test -x "$ROOTFS_DIR/etc/init.d/modules"
test -x "$ROOTFS_DIR/etc/init.d/acpid"
grep -qx 'button' "$ROOTFS_DIR/etc/modules"
grep -qx 'evdev' "$ROOTFS_DIR/etc/modules"
# Alpine 3.25 ships acpid2: event regex rules live in /etc/acpi/events,
# and the stock "anything" rule dispatches the event to handler.sh.
grep -q '^event=\.\*

# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v2" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "ronin_core=installed-from-in-tree-signed-apk" \
  "ronin_core_version=$(cat "$OUT_DIR/ronin-core-version.txt")" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt ronin-core-version.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
 "$ROOTFS_DIR/etc/acpi/events/anything"
grep -q '^action=/etc/acpi/handler.sh %e

# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v2" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "ronin_core=installed-from-in-tree-signed-apk" \
  "ronin_core_version=$(cat "$OUT_DIR/ronin-core-version.txt")" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt ronin-core-version.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
 "$ROOTFS_DIR/etc/acpi/events/anything"
grep -q 'button/power:PWRB:' "$ROOTFS_DIR/etc/acpi/handler.sh"

# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v2" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "ronin_core=installed-from-in-tree-signed-apk" \
  "ronin_core_version=$(cat "$OUT_DIR/ronin-core-version.txt")" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt ronin-core-version.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
