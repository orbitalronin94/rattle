# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. Construye, firma e instala el APK de RONIN Core desde el crate Rust local. El CLI se prueba en chroot y vuelve a ejecutarse dentro del guest mediante un hook OpenRC, que emite RONIN_CORE_SMOKE_OK por consola serie. El root queda bloqueado y solo se instala en el rootfs la clave pública efímera del APK.

La ruta de apagado ACPI usa el daemon BusyBox acpid que Alpine habilita mediante OpenRC, no acpid2. Los módulos button y evdev se cargan antes del daemon. La acción compatible está en /etc/acpi/PWRF/00000080. Una ejecución anterior confirmó la cadena completa del botón de encendido hasta el marcador RONIN_ACPI_POWER_EVENT y el mensaje del kernel Power down; eso demuestra que la ruta puede funcionar, pero no la fiabilidad repetida.

El run [50482017709](https://github.com/orbitalronin94/rattle/actions/runs/50482017709) no consiguió completar los cinco grupos: los guests alcanzaban login, pero no se observó la secuencia serie de apagado. El run actual [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) reconstruyó rootfs y disco GPT/UEFI correctamente y seguía ejecutando cinco grupos de cuatro ciclos en la última consulta. El harness registra ahora saludo/respuesta HMP y consulta info status en caso de timeout. C1 continúa pendiente; no se cuentan 20 ciclos limpios.

El artefacto rootfs de [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) mide 63.505.025 bytes como tar gzip. Es tamaño comprimido de transferencia, no el tamaño del sistema instalado. Es un artefacto de laboratorio, no una release.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel, and initramfs. It builds, signs, and installs the RONIN Core APK from the local Rust crate. The CLI is tested in a chroot and executed again inside the guest through an OpenRC hook, which emits RONIN_CORE_SMOKE_OK on the serial console. Root remains locked, and only the ephemeral APK public key is installed in the rootfs.

The ACPI shutdown path uses the BusyBox acpid daemon enabled by Alpine's OpenRC profile, not acpid2. The button and evdev modules are loaded before the daemon. The BusyBox-compatible action is /etc/acpi/PWRF/00000080. An earlier execution confirmed the full power-button path through the RONIN_ACPI_POWER_EVENT marker and the kernel Power down message; this proves the path can work, not that it is reliable across repeated cycles.

Run [50482017709](https://github.com/orbitalronin94/rattle/actions/runs/50482017709) did not complete the five groups: guests reached login, but the serial shutdown sequence was not observed. Current run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) rebuilt rootfs and GPT/UEFI disk successfully and was still running five groups of four cycles at the latest check. The harness now records the HMP greeting/reply and queries info status on timeout. C1 remains open; 20 clean cycles have not been established.

The rootfs artifact from [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) is 63,505,025 bytes as a gzip-compressed tar. This is compressed transfer size, not installed-system size. It is a laboratory artifact, not a release.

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

**ES:** Completar la matriz UEFI/ACPI de 20 ciclos con pruebas de login, DHCP, ejecución de RONIN Core, evento del botón, marcador del handler, Power down del kernel y salida QEMU con código cero. No fusionar la PR #24 antes de 20/20. Después se podrá implementar el primer usuario no-root, persistencia y recuperación. Mantener separado el baseline upstream de Alpine.

El benchmark Docker pareado más reciente es el run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241): diez parejas alternadas, 2 vCPU, 1 GiB RAM y red desactivada. Medianas create/start/probe/stop: Alpine 156,347 ms; Rattle Ronin 157,933 ms. Mediana pareada relativa 0,9913; cinco victorias por lado. Es un empate práctico con ligera desventaja de Rattle, no una victoria. p95: Alpine 2.832,833 ms (outlier frío), Rattle 163,486 ms. Las imágenes no son equivalentes: 16 frente a 43 paquetes y rootfs 8.888 frente a 81.864 KiB; Rattle añade OpenRC, kernel/initramfs y RONIN Core 0.1.0. No mide arranque UEFI ni rendimiento global.

**EN:** Complete the 20-cycle UEFI/ACPI matrix with checks for login, DHCP, RONIN Core execution, power-button event, handler marker, kernel Power down, and QEMU exit code zero. Do not merge PR #24 before 20/20. The first non-root user, persistence, and recovery can follow. Keep the upstream Alpine baseline separate.

The latest paired Docker benchmark is run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241): ten alternating pairs, 2 vCPUs, 1 GiB RAM, networking disabled. Median create/start/probe/stop: Alpine 156.347 ms; Rattle Ronin 157.933 ms. Paired median relative speedup 0.9913; five wins each. This is a practical tie with a slight Rattle disadvantage, not a win. p95: Alpine 2,832.833 ms (cold-start outlier), Rattle 163.486 ms. Images are not equivalent: 16 versus 43 packages and rootfs 8,888 versus 81,864 KiB; Rattle adds OpenRC, kernel/initramfs, and RONIN Core 0.1.0. This does not measure UEFI boot or overall performance.

### Benchmark Docker más reciente / Latest Docker benchmark

El último benchmark Docker de diez parejas (run [50480752978](https://github.com/orbitalronin94/rattle/actions/runs/50480752978)) midió una mediana de ciclo de 141,267 ms para Alpine y 158,107 ms para Rattle Ronin. La aceleración mediana pareada fue 0,9209 (por debajo de 1 significa que Rattle fue más lento); Rattle ganó 3/10 parejas y Alpine 7/10. Los p95 fueron 6.968,424 ms para Alpine (un valor atípico de arranque en frío) y 202,594 ms para Rattle. La mediana del ciclo de contenedor de Rattle fue aproximadamente un 11,9 % más lenta en esta ejecución. Las imágenes siguen sin ser equivalentes: Alpine tiene 16 paquetes y un rootfs de 8,9 MiB; Rattle tiene 42 paquetes, OpenRC, payload de kernel/initramfs, RONIN Core y un rootfs de 81,8 MiB. Es un resultado limitado de create/start/probe/stop de Docker, no una medición del arranque del sistema operativo, del rendimiento del kernel ni un veredicto global sobre la distribución. La matriz UEFI independiente de arranque/apagado sigue siendo el gate de fiabilidad relevante.

The latest ten-pair Docker benchmark (run [50480752978](https://github.com/orbitalronin94/rattle/actions/runs/50480752978)) measured Alpine median lifecycle at 141.267 ms and Rattle Ronin at 158.107 ms. Paired median speedup was 0.9209 (below 1 means Rattle was slower); Rattle won 3/10 pairs and Alpine 7/10. p95 was 6,968.424 ms for Alpine (one cold-start outlier) and 202.594 ms for Rattle. Rattle's median container lifecycle was about 11.9% slower in this run. The images remain non-equivalent: Alpine has 16 packages and an 8.9 MiB rootfs, while Rattle has 42 packages, OpenRC, kernel/initramfs payload, RONIN Core and an 81.8 MiB rootfs. This is limited Docker create/start/probe/stop evidence, not an OS boot, kernel-performance or overall distribution verdict. The separate UEFI boot/shutdown matrix remains the relevant reliability gate.
