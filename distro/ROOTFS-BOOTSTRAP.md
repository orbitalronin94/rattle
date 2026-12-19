# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. También construye, firma e instala el APK de RONIN Core desde el crate Rust de este repositorio. Antes de empaquetar, ejecuta el CLI en chroot y habilita un hook OpenRC `local.d` que vuelve a ejecutar `ronin-core --version` dentro del guest y escribe `RONIN_CORE_SMOKE_OK` en la consola serie. Carga `button` y `evdev` antes de iniciar el `acpid` de BusyBox que Alpine habilita mediante OpenRC. La primera matriz reveló que el daemon real era BusyBox, no acpid2: se estaba escribiendo una regla incompatible en `/etc/acpi/events`. El builder usa el mapa/acción nativos de BusyBox en `/etc/acpi/PWRF/00000080`. La matriz de 20 ciclos del run [50478163459](https://github.com/orbitalronin94/rattle/actions/runs/50478163459) confirmó arranque, DHCP, módulos `button`/`evdev`, login y CLI de RONIN Core dentro del guest, pero los 20 apagados expiraron: tras `system_powerdown` no apareció el marcador ACPI en serie. C1 sigue bloqueado. El nuevo diagnóstico vuelca a serie los descriptores abiertos por `acpid` y sigue `/var/log/acpid.log` para separar un evento evdev ausente de un fallo al ejecutar el handler. El archivo rootfs del run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142) midió 63.507.617 bytes (60,56 MiB, aproximadamente 63,5 MB decimales) como tar comprimido con gzip. Es el tamaño del artefacto comprimido, no el tamaño del sistema instalado. Es un artefacto de laboratorio, no una release.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel and initramfs. It also builds, signs, and installs the RONIN Core APK from this repository's Rust crate. Before archiving, it runs the CLI in a chroot and enables an OpenRC `local.d` hook that executes `ronin-core --version` again inside the guest and writes `RONIN_CORE_SMOKE_OK` to the serial console. It loads `button` and `evdev` before starting the BusyBox `acpid` daemon enabled by Alpine's OpenRC profile. The first matrix showed that the active daemon was BusyBox, not acpid2: an incompatible `/etc/acpi/events` rule had been written. The builder uses BusyBox's native event map/action path at `/etc/acpi/PWRF/00000080`. The 20-cycle matrix in run [50478163459](https://github.com/orbitalronin94/rattle/actions/runs/50478163459) confirmed boot, DHCP, `button`/`evdev` modules, login, and the RONIN Core CLI inside the guest, but all 20 shutdown attempts timed out: no ACPI marker reached the serial console after `system_powerdown`. C1 remains blocked. The new diagnostics print `acpid`'s open file descriptors to serial and follow `/var/log/acpid.log`, distinguishing a missing evdev event from a handler-execution failure. The rootfs archive produced by run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142) measured 63,507,617 bytes (60.56 MiB, approximately 63.5 MB decimal) as a gzip-compressed tar archive. This is the compressed transfer artifact, not the installed filesystem size. This is a laboratory artifact, not a release.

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

- The inherited empty-password root hash is replaced with a locked hash. `button` and `evdev` are loaded before BusyBox `acpid`; the BusyBox-compatible `/etc/acpi/PWRF/00000080` action emits an evidence marker and requests normal OpenRC poweroff.
- The private APK signing key is generated in the ephemeral CI environment and is not copied into the rootfs or uploaded; only its public key is installed.
- Alpine package signatures are verified by apk. The local RONIN Core APK is signed and installed against the public key trusted by the target rootfs.
- Package versions are recorded; repository snapshots and package archives are not vendored, so long-term bit-for-bit reproducibility is not claimed.
- The rootfs is not by itself a disk image or installer. First-boot user creation, persistent updates/rollback and recovery remain separate gates.
- Do not use this bootstrap artifact as a production system or expose a root login.

## Next gate / Siguiente etapa

Boot the rootfs as a GPT/UEFI disk under OVMF/QEMU, then add a secure first-boot non-root user, repeated boot/shutdown tests, persistence and recovery. Keep the upstream Alpine baseline separate from the Rattle Ronin image at every stage. The ten-pair Docker benchmark completed: Alpine median lifecycle 114.377 ms, Rattle Ronin 112.578 ms, but the paired samples favored Alpine in 6/10 pairs (Rattle won 4/10); one cold Alpine outlier inflated its p95 to 5,782.768 ms. The images are not feature-equivalent (Alpine 3.25.1 minimal vs Rattle with OpenRC, kernel/initramfs and RONIN Core), so this is inconclusive container-lifecycle evidence, not an OS boot or performance victory. Pairwise metrics are being added to the benchmark output. It is not a substitute for the separate UEFI boot comparison.
