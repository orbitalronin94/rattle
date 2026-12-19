# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** Este checkpoint crea un root filesystem Alpine/musl con OpenRC, BusyBox, apk y el kernel virt de Alpine. Es un artefacto de bootstrap para laboratorio. No es una ISO, no contiene un instalador y todavía no demuestra un arranque UEFI de Rattle Ronin.

**EN:** This checkpoint creates an Alpine/musl root filesystem with OpenRC, BusyBox, apk, and Alpine's virt kernel. It is a laboratory bootstrap artifact. It is not an ISO, has no installer, and does not yet demonstrate a Rattle Ronin UEFI boot.

## Build

Run inside an Alpine 3.25 x86-64 environment as root:

```sh
apk add --no-cache bash coreutils tar gzip
ROOTFS_DIR="$PWD/out/rootfs" OUT_DIR="$PWD/out" \
  sh distro/tools/build_alpine_rootfs.sh
```

The script pins the v3.25 main/community repositories, installs `alpine-base`, `openrc`, and `linux-virt`, locks the inherited empty-password root account, enables a serial `ttyS0` getty for boot diagnostics, writes a minimal hostname/network/fstab configuration, enables standard OpenRC services when present, and emits:

- `rattle-ronin-rootfs.tar.gz`
- `packages.txt` — exact installed package versions
- `rootfs-manifest.txt` — versioned scope metadata
- `repositories` — repository inputs
- `SHA256SUMS` — artifact checksums

## Safety and scope / Seguridad y alcance

- The builder refuses to run outside Alpine 3.25 or as a non-root user.
- The inherited empty-password root hash is replaced with a locked hash; the bootstrap image has no enabled root password.
- Alpine package signatures are verified by apk against the keys shipped in the build environment.
- Artifact checksums are relative to the output directory and are verified by CI after the artifact is assembled.
- Package versions are recorded; repository snapshots and package archives are not yet vendored, so long-term bit-for-bit reproducibility is not claimed.
- The rootfs is not a disk image. UEFI bootloader installation, disk layout, first-boot credentials, QEMU login/network/poweroff tests, and recovery remain separate gates.
- Do not use this bootstrap artifact as a production system or expose a root login.

## Siguiente etapa / Next stage

Wrap the rootfs in a GPT disk image, add a maintained UEFI bootloader and kernel command line, then boot it under OVMF/QEMU. The next acceptance gate is an automated serial-console boot, non-root first-boot setup, network check, and clean poweroff. Keep the upstream Alpine baseline separate from the Rattle Ronin image at every stage.
