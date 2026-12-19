# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. También construye el paquete APK de RONIN Core desde el crate Rust incluido en este repositorio, lo firma con una clave efímera de CI, instala la clave pública en el rootfs e instala el APK mediante apk. El builder ejecuta `ronin-core --version` dentro de un chroot antes de empaquetar el rootfs. Es un artefacto de laboratorio, no una release.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel and initramfs. It also builds the RONIN Core APK from the Rust crate in this repository, signs it with an ephemeral CI key, installs the public key into the rootfs, and installs the APK through apk. The builder runs `ronin-core --version` inside a chroot before archiving the rootfs. It also enables an OpenRC `local.d` hook that executes the CLI inside the booted guest and writes `RONIN_CORE_SMOKE_OK` to the serial console. It loads the `button` and `evdev` kernel modules through OpenRC before starting BusyBox `acpid`, maps `PWRB` and `PWRF` through `/etc/acpid.conf`, and routes them to an executable `/etc/acpi/power-button` handler. The guest smoke checks that the ACPI Power Button input device exists. The `button` and `evdev` kernel modules are loaded before `acpid`; the guest smoke checks that the ACPI Power Button input device exists. This is a laboratory artifact, not a release.

## Build / Construcción

Run inside an Alpine 3.25 x86-64 environment as root, with the Alpine packaging and Rust toolchain installed:

```sh
apk add --no-cache alpine-sdk cargo rust bash coreutils tar gzip
ROOTFS_DIR="$PWD/out/rootfs" OUT_DIR="$PWD/out" \
  sh distro/tools/build_alpine_rootfs.sh
```

The build requires the in-tree `ronin-core/rust/Cargo.toml` and `distro/packages/ronin-core/APKBUILD`. It uses `abuild-keygen -a -n` to create a temporary signing key; only the public key is copied into the target rootfs. The package is installed from the locally built APK and recorded in `packages.txt`.

## Outputs / Artefactos

- `rattle-ronin-rootfs.tar.gz` — root filesystem archive.
- `packages.txt` — exact installed package versions, including `ronin-core`.
- `rootfs-manifest.txt` — versioned build scope and RONIN Core version.
- `ronin-core-version.txt` — CLI version output from inside chroot.
- `/etc/local.d/ronin-core-smoke.start` — guest-side CLI test executed by OpenRC.
- `repositories` — Alpine repository inputs.
- `SHA256SUMS` — artifact checksums.

## Security and scope / Seguridad y alcance

- The inherited empty-password root hash is replaced with a locked hash. The `button` and `evdev` modules are loaded before upstream `acpid`; its packaged `anything` rule dispatches `PWRB`/`PWRF`/`PBTN` events to the project handler, which requests a normal OpenRC poweroff.
- The private APK signing key is generated in the ephemeral CI environment and is not copied into the rootfs or uploaded; only its public key is installed.
- Alpine package signatures are verified by apk. The local RONIN Core APK is signed and installed against the public key trusted by the target rootfs.
- Package versions are recorded; repository snapshots and package archives are not vendored, so long-term bit-for-bit reproducibility is not claimed.
- The rootfs is not by itself a disk image or installer. First-boot user creation, persistent updates/rollback and recovery remain separate gates.
- Do not use this bootstrap artifact as a production system or expose a root login.

## Next gate / Siguiente etapa

Boot the rootfs as a GPT/UEFI disk under OVMF/QEMU, then add a secure first-boot non-root user, repeated boot/shutdown tests, persistence and recovery. Keep the upstream Alpine baseline separate from the Rattle Ronin image at every stage.
