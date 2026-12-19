# Rattle Ronin — primer rootfs Alpine / First Alpine rootfs

## Estado / Status

**ES:** El builder crea un rootfs Alpine 3.25/musl con OpenRC, BusyBox, apk, kernel virt e initramfs. Construye, firma e instala el APK de RONIN Core desde el crate Rust local. El CLI se prueba en chroot y vuelve a ejecutarse dentro del guest mediante un hook OpenRC, que emite RONIN_CORE_SMOKE_OK por consola serie. El root queda bloqueado y solo se instala en el rootfs la clave pública efímera del APK.

La ruta ACPI usa BusyBox acpid, no acpid2. Los módulos button y evdev se cargan antes del daemon. La acción compatible está en /etc/acpi/PWRF/00000080. La matriz completa [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) confirmó **20/20 apagados limpios** en cinco grupos de cuatro ciclos. Los cinco JSON y los 20 logs serie verifican hostname/login, DHCP, ejecución de RONIN Core, marcador RONIN_ACPI_POWER_EVENT, Power down del kernel y apagado limpio de QEMU. Los ocho check-runs del HEAD probado terminaron SUCCESS. C1 ha superado su gate técnico; el artefacto sigue siendo una imagen de laboratorio, no un instalador.

**EN:** The builder creates an Alpine 3.25/musl rootfs with OpenRC, BusyBox, apk, the virt kernel, and initramfs. It builds, signs, and installs the RONIN Core APK from the local Rust crate. The CLI is tested in a chroot and executed again inside the guest through an OpenRC hook, which emits RONIN_CORE_SMOKE_OK on the serial console. Root remains locked, and only the ephemeral APK public key is installed in the rootfs.

The ACPI path uses BusyBox acpid, not acpid2. The button and evdev modules are loaded before the daemon. The BusyBox-compatible action is at /etc/acpi/PWRF/00000080. The complete matrix [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) confirmed **20/20 clean shutdowns** across five groups of four cycles. All five JSON reports and all 20 serial logs verify hostname/login, DHCP, RONIN Core execution, RONIN_ACPI_POWER_EVENT marker, kernel Power down, and clean QEMU shutdown. All eight check runs for the tested HEAD concluded SUCCESS. C1 has passed its technical gate; the artifact remains a laboratory image, not an installer.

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

## C2 — primer usuario / First user

**ES:** El rootfs instala `doas` y el wrapper root-owned `/usr/sbin/rattle-firstboot-console`. La entrada ttyS0 de inittab ejecuta el wrapper antes de getty. Root permanece bloqueado; no se incluye un usuario ni una contraseña predeterminados. El asistente crea un usuario local, configura la contraseña con BusyBox `passwd` (sin eco), lo añade a `wheel` y crea `/etc/doas.conf` con la única regla `permit :wheel as root`, root:root 0400. No se permite `nopass`, `persist` ni drop-ins `/etc/doas.d`. El marcador versionado se escribe atómicamente en `/var/lib/rattle-ronin`. Los reinicios posteriores validan cuenta y política, omiten el asistente y ejecutan getty.

**EN:** The rootfs installs `doas` and the root-owned `/usr/sbin/rattle-firstboot-console` wrapper. The ttyS0 inittab entry runs the wrapper before getty. Root remains locked; no default user or password is shipped. The wizard creates a local user, sets the password through BusyBox `passwd` (no echo), adds the user to `wheel`, and creates `/etc/doas.conf` with the single rule `permit :wheel as root`, root:root mode 0400. `nopass`, `persist`, and `/etc/doas.d` drop-ins are not allowed. A versioned marker is written atomically under `/var/lib/rattle-ronin`. Subsequent boots validate the account and policy, bypass the wizard, and exec getty.

**ES:** Run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) completó cinco grupos × cuatro ciclos = **20/20**. Los cinco primeros arranques provisionaron usuario; los 15 reinicios siguientes omitieron el asistente. Los 20 ciclos validaron login no-root, doas autenticado, contraseña ausente de logs, DHCP, RONIN Core y apagado ACPI limpio. El harness unitario pasó validación de nombres, interrupción/reanudación y marcador manipulado. Medianas QEMU/TCG: 64,380 s hasta prueba de login y 6,000 s de apagado. C2 está validado en PR #30; merge pendiente.

**EN:** Run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) completed five groups × four cycles = **20/20**. The five first boots provisioned a user; the next 15 reboots bypassed the wizard. All 20 cycles validated non-root login, authenticated doas, no password in logs, DHCP, RONIN Core, and clean ACPI shutdown. The unit harness passed username validation, interrupted-setup/resume, and tampered-marker checks. QEMU/TCG medians: 64.380 s to login test and 6.000 s shutdown. C2 is validated in PR #30; merge pending.

## Next gate / Siguiente etapa

**ES:** C1 está superado. El siguiente gate es implementar C2: primer usuario no-root, privilegios mínimos, configuración idempotente y recuperación tras interrupción. La implementación debe conservar root bloqueado y no registrar contraseñas ni secretos. Mantener el baseline upstream de Alpine separado.

**EN:** C1 has passed. The next gate is C2 implementation: first non-root user, least-privilege administration, idempotent provisioning, and recovery after interruption. The implementation must keep root locked and never log passwords or secrets. Keep the upstream Alpine baseline separate.

### Benchmark Docker más reciente / Latest Docker benchmark

El run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) ejecutó diez parejas alternadas con 2 vCPU, 1 GiB RAM y red desactivada. Medianas create/start/probe/stop: Alpine 156,347 ms; Rattle Ronin 157,933 ms. Mediana pareada relativa 0,9913; cinco victorias por lado. Es un empate práctico con ligera desventaja de Rattle, no una victoria. p95: Alpine 2.832,833 ms (outlier frío), Rattle 163,486 ms. Las imágenes no son equivalentes: 16 frente a 43 paquetes y rootfs 8.888 frente a 81.864 KiB; Rattle añade OpenRC, kernel/initramfs y RONIN Core 0.1.0. No mide arranque UEFI ni rendimiento global.

Run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241) ran ten alternating pairs with 2 vCPUs, 1 GiB RAM, and networking disabled. Median create/start/probe/stop: Alpine 156.347 ms; Rattle Ronin 157.933 ms. Paired median relative speedup 0.9913; five wins each. This is a practical tie with a slight Rattle disadvantage, not a win. p95: Alpine 2,832.833 ms (cold-start outlier), Rattle 163.486 ms. Images are not equivalent: 16 versus 43 packages and rootfs 8,888 versus 81,864 KiB; Rattle adds OpenRC, kernel/initramfs, and RONIN Core 0.1.0. This does not measure UEFI boot or overall performance.
