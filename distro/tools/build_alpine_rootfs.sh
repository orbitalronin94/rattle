#!/bin/sh
# Build the first Rattle Ronin Alpine/musl rootfs bootstrap.
# Run inside Alpine 3.25 as root. This is a rootfs artifact, not a bootable disk.
set -eu

ALPINE_BRANCH="${ALPINE_BRANCH:-v3.25}"
ROOTFS_DIR="${ROOTFS_DIR:-$PWD/out/rootfs}"
OUT_DIR="${OUT_DIR:-$PWD/out}"
ARCH="${APK_ARCH:-x86_64}"
REPOSITORIES_FILE="${REPOSITORIES_FILE:-/etc/apk/repositories}"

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
  add alpine-base openrc linux-virt

mkdir -p "$ROOTFS_DIR/etc/runlevels/sysinit" "$ROOTFS_DIR/etc/runlevels/boot" \
  "$ROOTFS_DIR/etc/runlevels/default" "$ROOTFS_DIR/etc/runlevels/shutdown"
mkdir -p "$ROOTFS_DIR"/etc/network "$ROOTFS_DIR"/root "$ROOTFS_DIR"/var/log
# Never ship Alpine's bootstrap root account with an empty password.
if grep -q '^root::' "$ROOTFS_DIR/etc/shadow"; then
  sed -i 's/^root::/root:!:/' "$ROOTFS_DIR/etc/shadow"
fi
grep -q '^root:!:' "$ROOTFS_DIR/etc/shadow"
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
for service in hwdrivers hostname networking; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/boot/$service"
done
for service in bootmisc syslog crond; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/default/$service"
done

# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v1" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
 "$ROOTFS_DIR/etc/shadow"; then
  sed -i 's/^root::/root:!:/' "$ROOTFS_DIR/etc/shadow"
fi
grep -q '^root:!:' "$ROOTFS_DIR/etc/shadow"

printf '%s\n' "rattle-ronin" > "$ROOTFS_DIR/etc/hostname"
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
for service in hwdrivers hostname networking; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/boot/$service"
done
for service in bootmisc syslog crond; do
  [ -x "$ROOTFS_DIR/etc/init.d/$service" ] && ln -sf "/etc/init.d/$service" "$ROOTFS_DIR/etc/runlevels/default/$service"
done

# Capture package versions and the exact base repository configuration.
apk --root "$ROOTFS_DIR" info -v | LC_ALL=C sort > "$OUT_DIR/packages.txt"
cp "$OUT_DIR/repositories" "$ROOTFS_DIR/etc/apk/repositories"
printf '%s\n' "schema=rattle-ronin-rootfs-manifest-v1" \
  "alpine_branch=$ALPINE_BRANCH" "architecture=$ARCH" \
  "kernel_package=linux-virt" "init=OpenRC" "libc=musl" \
  "package_count=$(wc -l < "$OUT_DIR/packages.txt" | tr -d ' ')" \
  > "$OUT_DIR/rootfs-manifest.txt"

# Stable archive metadata. Package payload bytes remain those signed by Alpine.
tar --sort=name --format=posix --numeric-owner --owner=0 --group=0 \
  --mtime='UTC 2026-01-01' -C "$ROOTFS_DIR" -cf - . | gzip -n > "$OUT_DIR/rattle-ronin-rootfs.tar.gz"
( cd "$OUT_DIR" && sha256sum rattle-ronin-rootfs.tar.gz packages.txt rootfs-manifest.txt > SHA256SUMS )

echo "Rootfs created: $OUT_DIR/rattle-ronin-rootfs.tar.gz"
cat "$OUT_DIR/rootfs-manifest.txt"
