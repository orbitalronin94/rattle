#!/bin/sh
# Build the first Rattle Ronin Alpine/musl rootfs bootstrap, including RONIN Core.
# Run inside Alpine 3.25 as root. This is a rootfs artifact, not a release image.
set -eu
[ "${TRACE:-0}" = "1" ] && set -x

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
  add alpine-base openrc linux-virt evtest doas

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
# Alpine's doas APK ships a disabled example config. Remove it so C2
# creates its exact authenticated wheel policy during first boot.
rm -f "$ROOTFS_DIR/etc/doas.conf"
rm -rf "$ROOTFS_DIR/etc/doas.d"
if ! chroot "$ROOTFS_DIR" /usr/bin/ronin-core --version > "$OUT_DIR/ronin-core-version.txt"; then
  echo "RONIN Core chroot version probe failed; inspecting loader and binary" >&2
  ls -l "$ROOTFS_DIR/usr/bin/ronin-core" "$ROOTFS_DIR/lib/ld-musl-$ARCH.so.1" >&2 || true
  ldd "$ROOTFS_DIR/usr/bin/ronin-core" >&2 || true
  chroot "$ROOTFS_DIR" /bin/sh -c 'ldd /usr/bin/ronin-core; /usr/bin/ronin-core --version' >&2 || true
  exit 1
fi
cat "$OUT_DIR/ronin-core-version.txt"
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
# One root-owned process owns ttyS0 during first boot, then execs getty.
# Do not start a competing local.d wizard beside an already-running getty.
sed -i '/^ttyS0:/d' "$ROOTFS_DIR/etc/inittab"
install -Dm755 "$REPO_ROOT/distro/tools/rattle-firstboot-console.sh" \
  "$ROOTFS_DIR/usr/sbin/rattle-firstboot-console"
sh -n "$ROOTFS_DIR/usr/sbin/rattle-firstboot-console"
printf '%s\n' 'ttyS0::respawn:/usr/sbin/rattle-firstboot-console' >> "$ROOTFS_DIR/etc/inittab"
grep -q 'rattle-firstboot-console' "$ROOTFS_DIR/etc/inittab"
test -x "$ROOTFS_DIR/usr/bin/doas"
if ! grep -q '^wheel:' "$ROOTFS_DIR/etc/group"; then
  chroot "$ROOTFS_DIR" addgroup -S wheel
fi
grep -q '^wheel:' "$ROOTFS_DIR/etc/group"
test ! -e "$ROOTFS_DIR/etc/doas.conf"
test ! -e "$ROOTFS_DIR/etc/doas.d"
# Run the RONIN Core CLI from the booted guest, not only in the build chroot.
mkdir -p "$ROOTFS_DIR/etc/local.d"
cat > "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start" <<'EOF'
#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
echo "RONIN_INPUT_DEVICES_BEGIN"
cat /proc/bus/input/devices 2>&1 || true
echo "RONIN_INPUT_SYSFS_BEGIN"
for event in /sys/class/input/event*; do
  [ -e "$event" ] || continue
  printf 'INPUT_EVENT=%s NAME=' "$event"
  cat "$event/device/name" 2>/dev/null || true
  readlink -f "$event/device" 2>/dev/null || true
done
echo "RONIN_ACPI_DEVICES_BEGIN"
for device in /sys/bus/acpi/devices/*; do
  [ -e "$device" ] || continue
  case "$(basename "$device")" in PNP0C0C*|PNP0C0E*) echo "$device"; cat "$device/status" 2>/dev/null || true;; esac
done
echo "RONIN_ACPID_DIAGNOSTICS"
POWER_EVENT="$(for event in /sys/class/input/event*; do [ -e "$event" ] || continue; [ "$(cat "$event/device/name" 2>/dev/null)" = "Power Button" ] && basename "$event"; done)"
if [ -n "$POWER_EVENT" ]; then
  echo "RONIN_EVTEST_DEVICE=/dev/input/$POWER_EVENT"
  evtest "/dev/input/$POWER_EVENT" >/dev/ttyS0 2>&1 &
else
  echo "RONIN_EVTEST_DEVICE_MISSING"
fi
ACPID_PID="$(pidof acpid 2>/dev/null || true)"
echo "ACPID_PID=$ACPID_PID"
if [ -n "$ACPID_PID" ]; then
  for fd in /proc/$ACPID_PID/fd/*; do
    printf 'ACPID_FD '
    readlink "$fd" || true
  done
fi
# BusyBox acpid logs the action it dispatches here. Mirror new log lines to
# serial so the smoke test can distinguish an absent evdev event from a bad handler.
touch /var/log/acpid.log
tail -n 0 -f /var/log/acpid.log >/dev/ttyS0 2>&1 &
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
# Alpine's BusyBox OpenRC profile provides the acpid daemon and its
# compatibility event map. BusyBox dispatches PWRF to this exact action path;
# do not mix it with acpid2's incompatible /etc/acpi/events syntax.
mkdir -p "$ROOTFS_DIR/etc/acpi/PWRF"
cat > "$ROOTFS_DIR/etc/acpi/PWRF/00000080" <<'EOF'
#!/bin/sh
printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
sync
exec /sbin/poweroff
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
sh -n "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q 'RONIN_ACPI_POWER_EVENT' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q '/sbin/poweroff' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"


# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v2" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "ronin_core=installed-from-in-tree-signed-apk" \
  "firstboot_console=local-interactive-user-provisioning" \
  "privilege_tool=doas" "admin_group=wheel" "doas_requires_password=yes" \
  "root_account=locked" \
  "ronin_core_version=$(cat "$OUT_DIR/ronin-core-version.txt")" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt ronin-core-version.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
 "$ROOTFS_DIR/etc/inittab"
test -x "$ROOTFS_DIR/usr/bin/doas"
if ! grep -q '^wheel:' "$ROOTFS_DIR/etc/group"; then
  chroot "$ROOTFS_DIR" addgroup -S wheel
fi
grep -q '^wheel:' "$ROOTFS_DIR/etc/group"
test ! -e "$ROOTFS_DIR/etc/doas.conf"

# Run the RONIN Core CLI from the booted guest, not only in the build chroot.
mkdir -p "$ROOTFS_DIR/etc/local.d"
cat > "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start" <<'EOF'
#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
echo "RONIN_INPUT_DEVICES_BEGIN"
cat /proc/bus/input/devices 2>&1 || true
echo "RONIN_INPUT_SYSFS_BEGIN"
for event in /sys/class/input/event*; do
  [ -e "$event" ] || continue
  printf 'INPUT_EVENT=%s NAME=' "$event"
  cat "$event/device/name" 2>/dev/null || true
  readlink -f "$event/device" 2>/dev/null || true
done
echo "RONIN_ACPI_DEVICES_BEGIN"
for device in /sys/bus/acpi/devices/*; do
  [ -e "$device" ] || continue
  case "$(basename "$device")" in PNP0C0C*|PNP0C0E*) echo "$device"; cat "$device/status" 2>/dev/null || true;; esac
done
echo "RONIN_ACPID_DIAGNOSTICS"
POWER_EVENT="$(for event in /sys/class/input/event*; do [ -e "$event" ] || continue; [ "$(cat "$event/device/name" 2>/dev/null)" = "Power Button" ] && basename "$event"; done)"
if [ -n "$POWER_EVENT" ]; then
  echo "RONIN_EVTEST_DEVICE=/dev/input/$POWER_EVENT"
  evtest "/dev/input/$POWER_EVENT" >/dev/ttyS0 2>&1 &
else
  echo "RONIN_EVTEST_DEVICE_MISSING"
fi
ACPID_PID="$(pidof acpid 2>/dev/null || true)"
echo "ACPID_PID=$ACPID_PID"
if [ -n "$ACPID_PID" ]; then
  for fd in /proc/$ACPID_PID/fd/*; do
    printf 'ACPID_FD '
    readlink "$fd" || true
  done
fi
# BusyBox acpid logs the action it dispatches here. Mirror new log lines to
# serial so the smoke test can distinguish an absent evdev event from a bad handler.
touch /var/log/acpid.log
tail -n 0 -f /var/log/acpid.log >/dev/ttyS0 2>&1 &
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
# Alpine's BusyBox OpenRC profile provides the acpid daemon and its
# compatibility event map. BusyBox dispatches PWRF to this exact action path;
# do not mix it with acpid2's incompatible /etc/acpi/events syntax.
mkdir -p "$ROOTFS_DIR/etc/acpi/PWRF"
cat > "$ROOTFS_DIR/etc/acpi/PWRF/00000080" <<'EOF'
#!/bin/sh
printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
sync
exec /sbin/poweroff
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
sh -n "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q 'RONIN_ACPI_POWER_EVENT' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q '/sbin/poweroff' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"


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
 "$ROOTFS_DIR/etc/inittab"
test -x "$ROOTFS_DIR/usr/bin/doas"
if ! grep -q '^wheel:' "$ROOTFS_DIR/etc/group"; then
  chroot "$ROOTFS_DIR" addgroup -S wheel
fi
grep -q '^wheel:' "$ROOTFS_DIR/etc/group"
test ! -e "$ROOTFS_DIR/etc/doas.conf"

# Run the RONIN Core CLI from the booted guest, not only in the build chroot.
mkdir -p "$ROOTFS_DIR/etc/local.d"
cat > "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start" <<'EOF'
#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
echo "RONIN_INPUT_DEVICES_BEGIN"
cat /proc/bus/input/devices 2>&1 || true
echo "RONIN_INPUT_SYSFS_BEGIN"
for event in /sys/class/input/event*; do
  [ -e "$event" ] || continue
  printf 'INPUT_EVENT=%s NAME=' "$event"
  cat "$event/device/name" 2>/dev/null || true
  readlink -f "$event/device" 2>/dev/null || true
done
echo "RONIN_ACPI_DEVICES_BEGIN"
for device in /sys/bus/acpi/devices/*; do
  [ -e "$device" ] || continue
  case "$(basename "$device")" in PNP0C0C*|PNP0C0E*) echo "$device"; cat "$device/status" 2>/dev/null || true;; esac
done
echo "RONIN_ACPID_DIAGNOSTICS"
POWER_EVENT="$(for event in /sys/class/input/event*; do [ -e "$event" ] || continue; [ "$(cat "$event/device/name" 2>/dev/null)" = "Power Button" ] && basename "$event"; done)"
if [ -n "$POWER_EVENT" ]; then
  echo "RONIN_EVTEST_DEVICE=/dev/input/$POWER_EVENT"
  evtest "/dev/input/$POWER_EVENT" >/dev/ttyS0 2>&1 &
else
  echo "RONIN_EVTEST_DEVICE_MISSING"
fi
ACPID_PID="$(pidof acpid 2>/dev/null || true)"
echo "ACPID_PID=$ACPID_PID"
if [ -n "$ACPID_PID" ]; then
  for fd in /proc/$ACPID_PID/fd/*; do
    printf 'ACPID_FD '
    readlink "$fd" || true
  done
fi
# BusyBox acpid logs the action it dispatches here. Mirror new log lines to
# serial so the smoke test can distinguish an absent evdev event from a bad handler.
touch /var/log/acpid.log
tail -n 0 -f /var/log/acpid.log >/dev/ttyS0 2>&1 &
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
# Alpine's BusyBox OpenRC profile provides the acpid daemon and its
# compatibility event map. BusyBox dispatches PWRF to this exact action path;
# do not mix it with acpid2's incompatible /etc/acpi/events syntax.
mkdir -p "$ROOTFS_DIR/etc/acpi/PWRF"
cat > "$ROOTFS_DIR/etc/acpi/PWRF/00000080" <<'EOF'
#!/bin/sh
printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
sync
exec /sbin/poweroff
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
sh -n "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q 'RONIN_ACPI_POWER_EVENT' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q '/sbin/poweroff' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"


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
 "$ROOTFS_DIR/etc/inittab"
test -x "$ROOTFS_DIR/usr/bin/doas"
if ! grep -q '^wheel:' "$ROOTFS_DIR/etc/group"; then
  chroot "$ROOTFS_DIR" addgroup -S wheel
fi
grep -q '^wheel:' "$ROOTFS_DIR/etc/group"
test ! -e "$ROOTFS_DIR/etc/doas.conf"

# Run the RONIN Core CLI from the booted guest, not only in the build chroot.
mkdir -p "$ROOTFS_DIR/etc/local.d"
cat > "$ROOTFS_DIR/etc/local.d/ronin-core-smoke.start" <<'EOF'
#!/bin/sh
exec >/dev/ttyS0 2>&1
echo "RONIN_ACPI_MODULE_DIAGNOSTICS"
grep -E '^(button|evdev) ' /proc/modules || true
ls -l /dev/input/event* 2>/dev/null || echo "RONIN_ACPI_INPUT_MISSING"
echo "RONIN_INPUT_DEVICES_BEGIN"
cat /proc/bus/input/devices 2>&1 || true
echo "RONIN_INPUT_SYSFS_BEGIN"
for event in /sys/class/input/event*; do
  [ -e "$event" ] || continue
  printf 'INPUT_EVENT=%s NAME=' "$event"
  cat "$event/device/name" 2>/dev/null || true
  readlink -f "$event/device" 2>/dev/null || true
done
echo "RONIN_ACPI_DEVICES_BEGIN"
for device in /sys/bus/acpi/devices/*; do
  [ -e "$device" ] || continue
  case "$(basename "$device")" in PNP0C0C*|PNP0C0E*) echo "$device"; cat "$device/status" 2>/dev/null || true;; esac
done
echo "RONIN_ACPID_DIAGNOSTICS"
POWER_EVENT="$(for event in /sys/class/input/event*; do [ -e "$event" ] || continue; [ "$(cat "$event/device/name" 2>/dev/null)" = "Power Button" ] && basename "$event"; done)"
if [ -n "$POWER_EVENT" ]; then
  echo "RONIN_EVTEST_DEVICE=/dev/input/$POWER_EVENT"
  evtest "/dev/input/$POWER_EVENT" >/dev/ttyS0 2>&1 &
else
  echo "RONIN_EVTEST_DEVICE_MISSING"
fi
ACPID_PID="$(pidof acpid 2>/dev/null || true)"
echo "ACPID_PID=$ACPID_PID"
if [ -n "$ACPID_PID" ]; then
  for fd in /proc/$ACPID_PID/fd/*; do
    printf 'ACPID_FD '
    readlink "$fd" || true
  done
fi
# BusyBox acpid logs the action it dispatches here. Mirror new log lines to
# serial so the smoke test can distinguish an absent evdev event from a bad handler.
touch /var/log/acpid.log
tail -n 0 -f /var/log/acpid.log >/dev/ttyS0 2>&1 &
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
# Alpine's BusyBox OpenRC profile provides the acpid daemon and its
# compatibility event map. BusyBox dispatches PWRF to this exact action path;
# do not mix it with acpid2's incompatible /etc/acpi/events syntax.
mkdir -p "$ROOTFS_DIR/etc/acpi/PWRF"
cat > "$ROOTFS_DIR/etc/acpi/PWRF/00000080" <<'EOF'
#!/bin/sh
printf '%s\n' 'RONIN_ACPI_POWER_EVENT' > /dev/ttyS0
sync
exec /sbin/poweroff
EOF
chmod 0755 "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
sh -n "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q 'RONIN_ACPI_POWER_EVENT' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"
grep -q '/sbin/poweroff' "$ROOTFS_DIR/etc/acpi/PWRF/00000080"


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
