# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. Construye, firma e instala el APK de RONIN Core desde el crate Rust local. El CLI se prueba en chroot y vuelve a ejecutarse dentro del guest mediante un hook OpenRC, que emite RONIN_CORE_SMOKE_OK por consola serie. El root queda bloqueado y solo se instala en el rootfs la clave pública efímera del APK.

La ruta ACPI usa BusyBox acpid, no acpid2. Los módulos button y evdev se cargan antes del daemon. La acción compatible está en /etc/acpi/PWRF/00000080. La matriz parcial del run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) ha confirmado 17 apagados limpios: grupos 4 y 5 completaron cuatro ciclos cada uno; grupos 1, 2 y 3 completaron los tres primeros ciclos, pero sus cuartos ciclos quedaron incompletos. Los logs de los 17 ciclos válidos contienen marcador RONIN_ACPI_POWER_EVENT y Power down; los JSON de grupos 4 y 5 tienen todos los checks a true. Los otros tres jobs se cancelaron durante las actualizaciones de la rama. C1 aún requiere una ejecución ininterrumpida 20/20.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel, and initramfs. It builds, signs, and installs the RONIN Core APK from the local Rust crate. The CLI is tested in a chroot and executed again inside the guest through an OpenRC hook, which emits RONIN_CORE_SMOKE_OK on the serial console. Root remains locked, and only the ephemeral APK public key is installed in the rootfs.

The ACPI path uses BusyBox acpid, not acpid2. The button and evdev modules are loaded before the daemon. The BusyBox-compatible action is at /etc/acpi/PWRF/00000080. The partial matrix in run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) confirmed 17 clean shutdowns: groups 4 and 5 completed four cycles each; groups 1, 2, and 3 completed their first three cycles, but their fourth cycles remained incomplete. The 17 valid cycle logs contain RONIN_ACPI_POWER_EVENT and Power down; the JSON reports for groups 4 and 5 show every check true. The other three jobs were cancelled during branch updates. C1 still requires an uninterrupted 20/20 run.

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

**ES:** Repetir la matriz de cinco grupos sin nuevas actualizaciones de la rama mientras corre, para demostrar 20/20 ciclos continuos. Los 17 ciclos ya confirmados en el run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) son una señal fuerte de que la ruta ACPI funciona; los tres ciclos incompletos no se cuentan. Después de 20/20, desbloquear primer usuario no-root, persistencia y recuperación. Mantener el baseline upstream de Alpine separado.

**EN:** Rerun the five-group matrix without further branch updates while it is running, to demonstrate 20/20 uninterrupted cycles. The 17 cycles already confirmed in run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) are strong evidence that the ACPI path works; the three incomplete cycles do not count. After 20/20, unblock first non-root user, persistence, and recovery. Keep the upstream Alpine baseline separate.

### Benchmark Docker más reciente / Latest Docker benchmark

El run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) ejecutó diez parejas alternadas con 2 vCPU, 1 GiB RAM y red desactivada. Medianas create/start/probe/stop: Alpine 156,347 ms; Rattle Ronin 157,933 ms. Mediana pareada relativa 0,9913; cinco victorias por lado. Es un empate práctico con ligera desventaja de Rattle, no una victoria. p95: Alpine 2.832,833 ms (outlier frío), Rattle 163,486 ms. Las imágenes no son equivalentes: 16 frente a 43 paquetes y rootfs 8.888 frente a 81.864 KiB; Rattle añade OpenRC, kernel/initramfs y RONIN Core 0.1.0. No mide arranque UEFI ni rendimiento global.

Run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) ran ten alternating pairs with 2 vCPUs, 1 GiB RAM, and networking disabled. Median create/start/probe/stop: Alpine 156.347 ms; Rattle Ronin 157.933 ms. Paired median relative speedup 0.9913; five wins each. This is a practical tie with a slight Rattle disadvantage, not a win. p95: Alpine 2,832.833 ms (cold-start outlier), Rattle 163.486 ms. Images are not equivalent: 16 versus 43 packages and rootfs 8,888 versus 81,864 KiB; Rattle adds OpenRC, kernel/initramfs, and RONIN Core 0.1.0. This does not measure UEFI boot or overall performance.
