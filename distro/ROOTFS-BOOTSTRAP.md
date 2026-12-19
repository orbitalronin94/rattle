# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. También construye, firma e instala el APK de RONIN Core desde el crate Rust de este repositorio. Antes de empaquetar, ejecuta el CLI en chroot y habilita un hook OpenRC `local.d` que vuelve a ejecutar `ronin-core --version` dentro del guest y escribe `RONIN_CORE_SMOKE_OK` en la consola serie. Carga `button` y `evdev` antes de iniciar el `acpid` de BusyBox que Alpine habilita mediante OpenRC. La primera matriz reveló que el daemon real era BusyBox, no acpid2: se estaba escribiendo una regla incompatible en `/etc/acpi/events`. El builder usa el mapa/acción nativos de BusyBox en `/etc/acpi/PWRF/00000080`. La matriz del run [50480254652](https://github.com/orbitalronin94/rattle/actions/runs/50480254652) falló en los cinco grupos: los primeros ciclos llegaron al login, obtuvieron DHCP y ejecutaron RONIN Core, pero no apareció el marcador ACPI ni `Power down`. El siguiente run [50480753016](https://github.com/orbitalronin94/rattle/actions/runs/50480753016) añadió un chequeo del monitor que resultó demasiado estricto: QEMU HMP confirma una orden silenciosa como `system_powerdown` devolviendo únicamente el prompt `(qemu)`, no el nombre de la orden. El job abortó antes de observar el apagado del guest, así que no aporta un nuevo resultado ACPI. Su log sí confirma el dispositivo `Power Button` en `event1` y que BusyBox `acpid` tiene abiertos `event0`, `event1` y `event2`. Se ha corregido el chequeo para aceptar el prompt HMP y rechazar errores explícitos; el siguiente run permitirá observar si el evento llega al handler. C1 sigue bloqueado y no se cuentan ciclos completos. El archivo rootfs del run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142) midió 63.507.617 bytes (60,56 MiB, aproximadamente 63,5 MB decimales) como tar comprimido con gzip. Es el tamaño del artefacto comprimido, no el tamaño del sistema instalado. Es un artefacto de laboratorio, no una release.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel and initramfs. It also builds, signs, and installs the RONIN Core APK from this repository's Rust crate. Before archiving, it runs the CLI in a chroot and enables an OpenRC `local.d` hook that executes `ronin-core --version` again inside the guest and writes `RONIN_CORE_SMOKE_OK` to the serial console. It loads `button` and `evdev` before starting the BusyBox `acpid` daemon enabled by Alpine's OpenRC profile. The first matrix showed that the active daemon was BusyBox, not acpid2: an incompatible `/etc/acpi/events` rule had been written. The builder uses BusyBox's native event map/action path at `/etc/acpi/PWRF/00000080`. The matrix in run [50480254652](https://github.com/orbitalronin94/rattle/actions/runs/50480254652) failed in all five groups: the first cycles reached login, obtained DHCP, and executed RONIN Core, but no ACPI marker or `Power down` appeared. The next run [50480753016](https://github.com/orbitalronin94/rattle/actions/runs/50480753016) added a monitor check that was too strict: QEMU HMP acknowledges a silent command such as `system_powerdown` by returning only the `(qemu)` prompt, not the command name. The job aborted before observing guest shutdown, so it provides no new ACPI result. Its log does confirm the `Power Button` device on `event1` and BusyBox `acpid` holding `event0`, `event1`, and `event2` open. The check has been fixed to accept the HMP prompt while rejecting explicit errors; the next run can establish whether the event reaches the handler. C1 remains blocked and no cycles are counted as complete. The rootfs archive produced by run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142) measured 63,507,617 bytes (60.56 MiB, approximately 63.5 MB decimal) as a gzip-compressed tar archive. This is the compressed transfer artifact, not the installed filesystem size. This is a laboratory artifact, not a release.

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

Boot the rootfs as a GPT/UEFI disk under OVMF/QEMU, then add a secure first-boot non-root user, repeated boot/shutdown tests, persistence and recovery. Keep the upstream Alpine baseline separate from the Rattle Ronin image at every stage. The latest ten-pair Docker benchmark (run [50480752978](https://github.com/orbitalronin94/rattle/actions/runs/50480752978)) measured Alpine median lifecycle 141.267 ms and Rattle Ronin 158.107 ms. The paired median speedup was 0.9209 (values below 1 mean Rattle was slower); Rattle won 3/10 pairs and Alpine won 7/10. The p95 values were 6,968.424 ms for Alpine (one cold-start outlier) and 202.594 ms for Rattle. Rattle's median container lifecycle was about 11.9% slower in this run. The images remain non-equivalent: Alpine has 16 packages and an 8.9 MiB rootfs, while Rattle has 42 packages, OpenRC, kernel/initramfs payload, RONIN Core and an 81.8 MiB rootfs. This is a limited Docker create/start/probe/stop result, not an OS boot, kernel performance or overall distribution verdict. The separate UEFI boot/shutdown matrix is still the relevant reliability gate.


### Benchmark Docker más reciente / Latest Docker benchmark

El último benchmark Docker de diez parejas (run [50480752978](https://github.com/orbitalronin94/rattle/actions/runs/50480752978)) midió una mediana de ciclo de 141,267 ms para Alpine y 158,107 ms para Rattle Ronin. La aceleración mediana pareada fue 0,9209 (por debajo de 1 significa que Rattle fue más lento); Rattle ganó 3/10 parejas y Alpine 7/10. Los p95 fueron 6.968,424 ms para Alpine (un valor atípico de arranque en frío) y 202,594 ms para Rattle. La mediana del ciclo de contenedor de Rattle fue aproximadamente un 11,9 % más lenta en esta ejecución. Las imágenes siguen sin ser equivalentes: Alpine tiene 16 paquetes y un rootfs de 8,9 MiB; Rattle tiene 42 paquetes, OpenRC, payload de kernel/initramfs, RONIN Core y un rootfs de 81,8 MiB. Es un resultado limitado de create/start/probe/stop de Docker, no una medición del arranque del sistema operativo, del rendimiento del kernel ni un veredicto global sobre la distribución. La matriz UEFI independiente de arranque/apagado sigue siendo el gate de fiabilidad relevante.

The latest ten-pair Docker benchmark (run [50480752978](https://github.com/orbitalronin94/rattle/actions/runs/50480752978)) measured Alpine median lifecycle at 141.267 ms and Rattle Ronin at 158.107 ms. Paired median speedup was 0.9209 (below 1 means Rattle was slower); Rattle won 3/10 pairs and Alpine 7/10. p95 was 6,968.424 ms for Alpine (one cold-start outlier) and 202.594 ms for Rattle. Rattle's median container lifecycle was about 11.9% slower in this run. The images remain non-equivalent: Alpine has 16 packages and an 8.9 MiB rootfs, while Rattle has 42 packages, OpenRC, kernel/initramfs payload, RONIN Core and an 81.8 MiB rootfs. This is limited Docker create/start/probe/stop evidence, not an OS boot, kernel-performance or overall distribution verdict. The separate UEFI boot/shutdown matrix remains the relevant reliability gate.
