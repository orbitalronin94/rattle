# Rattle Ronin

> **ES — Una distribución Linux en desarrollo, construida para ser reproducible, verificable y medible.**
>
> **EN — A Linux distribution under development, built to be reproducible, verifiable, and measurable.**

Este README está organizado en dos ediciones completas: primero español y después inglés. Ambas describen el mismo alcance, estado, hitos, limitaciones y hoja de ruta. / This README is organized into two complete editions: Spanish first, then English. Both describe the same scope, status, milestones, limitations, and roadmap.

---

# Edición en español

## 1. Qué es Rattle Ronin

Rattle Ronin es un proyecto para construir una **distribución Linux**, no solamente un compilador, un kernel experimental ni una colección de scripts. La base inicial es Alpine Linux 3.25, musl, el kernel Linux upstream, OpenRC y apk. La plataforma de desarrollo y arranque actual es x86-64 mediante GPT, UEFI/OVMF y QEMU.

El objetivo es evolucionar hacia un sistema pequeño, mantenible, seguro y reproducible que pueda arrancar, ofrecer un entorno utilizable, actualizarse y recuperarse. No se sustituirán componentes upstream por versiones propias salvo que exista una ventaja medible y se mantenga la compatibilidad necesaria.

La ambición es mejorar frente a Alpine en dimensiones concretas —arranque, consumo, tamaño, rendimiento, seguridad operativa y mantenimiento— sin ocultar regresiones. No se declara una victoria global hasta disponer de pruebas equivalentes y reproducibles.

## 2. Origen y procedencia

El proyecto nace al identificar potencial en [Rattle de Anthropic](https://github.com/anthropics/rattle). Al no existir una vía práctica para contribuir externamente y considerar que el ritmo de desarrollo no encajaba con los objetivos del proyecto, se estudió su arquitectura y se comenzó a trabajar desde un fork.

Rattle Ronin combina esa tecnología con soluciones desarrolladas previamente en [ronin-lang](https://github.com/orbitalronin94/ronin-lang). Se conservan avisos, atribuciones y licencias originales. La procedencia se debe evaluar por componente, no asumir una licencia única para todo el árbol.

| Componente | Procedencia y alcance |
|---|---|
| Rattle y AnTT | Tecnología derivada del upstream de Anthropic; se conservan sus avisos y la licencia aplicable. |
| RONIN Core Rust | Runtime integrado desde ronin-lang: parser, solver, simulador, diagnósticos, representación intermedia (IR) y CLI. |
| Oracle Python | Runtime Python original conservado como referencia temporal para pruebas de paridad. |
| Especificación RONIN 1.1 | Documentación de ronin-lang preservada con su licencia documental independiente. |
| Rootfs, imagen UEFI, integración OpenRC y CI | Ingeniería de la distribución desarrollada en este repositorio sobre Alpine y Linux upstream. |

RONIN Core está especializado en modelar y analizar sistemas finitos y reparto de recursos. No es un lenguaje de propósito general ni sustituye al kernel, init, gestor de paquetes o scheduler. Las pruebas de paridad solo respaldan los comportamientos cubiertos; no demuestran la corrección matemática de cualquier modelo.

## 3. Arquitectura actual

| Capa | Implementación actual |
|---|---|
| Arquitectura inicial | x86-64 |
| Distribución base | Alpine Linux 3.25 |
| C library | musl |
| Kernel | Linux upstream, paquete linux-virt |
| Init y servicios | OpenRC |
| Gestor de paquetes | apk |
| Arranque de laboratorio | GPT + UEFI/OVMF + GRUB EFI + QEMU |
| Root filesystem | ext4 |
| Consola | ttyS0 y consola virtual |
| Red de laboratorio | DHCP en interfaz virtual |
| Herramienta integrada | RONIN Core Rust, empaquetado como APK |

Se usa Alpine para concentrar el esfuerzo en integrar y validar la distribución. No se mantiene prematuramente un kernel, libc o gestor de paquetes propio. La imagen UEFI actual es una imagen de laboratorio y no un instalador de producción.

### Papel de Rattle, AnTT y RONIN Core

- **Rattle:** lenguaje y toolchain de compilación estudiado e integrado progresivamente.
- **AnTT:** ecosistema de teoría de tipos y asistencia de pruebas asociado a Rattle.
- **Modelo x86/Linux:** modelos formales y ejecutables que se incorporan gradualmente.
- **RONIN Core:** herramienta de modelado de sistemas finitos; es una utilidad del entorno, no un componente crítico del arranque.

La integración de estas herramientas no significa que el kernel, Alpine, los paquetes, el bootloader o la imagen completa estén formalmente verificados.

## 4. Trabajo completado y evidencia

Los siguientes hitos corresponden a código integrado o pruebas ejecutadas. Un hito de ingeniería no implica que la distribución completa esté terminada.

| Hito | Trabajo realizado y evidencia |
|---|---|
| Baseline y arquitectura | Arquitectura Alpine/musl/Linux/OpenRC/apk documentada; workflows iniciales de validación y baseline. |
| PR #6–#9: arranque de referencia | Smoke de Alpine en contenedor y UEFI/QEMU; correcciones del probe serie. El run 50461400398 validó Alpine upstream, interfaz eth0 y apagado limpio. Esto no era todavía una imagen propia de Rattle Ronin. |
| PR #10: procedencia | Documentados el origen del fork, las dos líneas de comparación y la política documental bilingüe. |
| PR #13: runtime Rust | Integrados parser, modelo, solver, simulador, diagnósticos, IR, CLI y fixtures desde ronin-lang. |
| PR #14: oracle y paridad | Conservado el runtime Python como oracle temporal. CI compara solver numérico, aceptación/rechazo del parser, JSON IR y trayectorias simuladas con semilla fija. |
| PR #16: build en Alpine | Cargo.lock y workflow que compila y prueba el crate dentro de Alpine 3.25. |
| PR #17: CLI en guest | Smoke real dentro del guest Alpine: --version, list, check, run, compile y marcador JSON IR. |
| PR #18: comparador A/B Rattle | Runner que prepara worktrees fijados, alterna el orden de cada pareja y registra tiempos, RSS, logs y JSON bruto. Todavía falta una campaña concluyente de rendimiento. |
| PR #19 y #23: APK | APK de RONIN Core construido en CI, instalado en el rootfs y ejecutado dentro del guest. El paquete smoke se verificó con metadatos y binario. |
| PR #21: rootfs | Builder Alpine 3.25 con musl, OpenRC, linux-virt, mkinitfs, red, root bloqueado, manifiesto, lista de paquetes y checksums. |
| PR #22: disco GPT/UEFI | Imagen con ESP FAT32, GRUB EFI, kernel/initramfs y root ext4. Se demostró arranque OVMF/QEMU, montaje de root por UUID, OpenRC, DHCP y consola de login. |
| PR #23: RONIN Core en la imagen | Integración del APK en el rootfs y ejecución de la CLI desde el guest arrancado. |
| PR #24: matriz C1 | Harness de arranque y apagado ACPI repetido, con logs por ciclo y validación de marcador del handler, Power down del kernel y salida de QEMU. La aceptación 20/20 está superada en el run 50483272297: cinco grupos, cuatro ciclos por grupo, todos los checks completos. |
| PR #26 → PR #30: C2 | El diseño inicial de #26 se implementa en #30: wrapper ttyS0, usuario interactivo, root bloqueado, OpenDoas/wheel, marcador atómico y matriz QEMU 20/20. La PR #30 sigue abierta para revisión. |

### Evidencia de arranque

La imagen de laboratorio ha demostrado un arranque UEFI/OVMF con kernel Linux, root ext4 montado por UUID, OpenRC, DHCP y ejecución de RONIN Core. Esto valida el camino de laboratorio cubierto por esos tests, no compatibilidad universal ni una instalación de producción.

### Estado de la matriz de apagado C1

La matriz completa [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) terminó con **20/20 ciclos válidos**: cinco grupos, cuatro arranques independientes por grupo. Los cinco JSON de evidencia confirman UEFI/OVMF, GPT, hostname/login, DHCP, ejecución de RONIN Core, handler ACPI, marcador `RONIN_ACPI_POWER_EVENT`, `Power down` del kernel y apagado limpio. Los 20 logs serie individuales confirman los marcadores de login, ACPI y apagado. La ejecución corresponde al HEAD exacto de PR #24 (`42c35716bad481dda39d5d2bd8a7bb8ec3d1e053`) y los ocho check-runs terminaron SUCCESS.

Mediana observada de arranque hasta la prueba de login: 59,887 s (rango 42,020–71,119 s); mediana de apagado: 5,880 s (rango 5,186–7,613 s). Son tiempos bajo QEMU/TCG en CI, no mediciones de hardware físico. C1 está superado e integrado en main.

### C2 — primer usuario y privilegios

La implementación de C2 está en la [PR #30](https://github.com/orbitalronin94/rattle/pull/30), todavía abierta para revisión. El run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) probó el HEAD `7d1ed43824804cda9006f2af0cad7ca826d152ec`: cinco grupos × cuatro ciclos = **20/20**. En cada grupo el primer arranque creó el usuario; los tres siguientes omitieron el asistente mediante el marcador persistente. Los 20 ciclos validaron login no-root, elevación autenticada con doas, ausencia de contraseña en logs, DHCP, RONIN Core y apagado ACPI limpio. El harness unitario también pasó las pruebas de nombres inválidos, interrupción/reanudación y marcador manipulado.

La política usa `permit :wheel as root`, sin `nopass` ni `persist`; root permanece bloqueado. El wrapper controla ttyS0, crea el usuario local y ejecuta getty después de validar la cuenta y escribir el marcador atómico. La mediana de arranque hasta la prueba de login fue 64,380 s (54,201–87,419 s); apagado mediano 6,000 s (5,466–7,421 s), bajo QEMU/TCG, no hardware físico. C2 está técnicamente probado en la rama de PR #30, pendiente de revisión/merge.

## 5. Benchmark y reglas de medición

Se mantienen dos comparaciones independientes:

1. **Rattle upstream frente a Rattle Ronin:** mide el toolchain y las modificaciones de Rattle.
2. **Alpine frente a Rattle Ronin:** mide la distribución y sus componentes integrados.

Reglas obligatorias:

- Misma máquina, arquitectura, configuración y workload.
- Comparaciones A/B pareadas, orden alternado y al menos diez repeticiones cuando sea viable.
- Publicación de mediana, p95, dispersión, muestras individuales y JSON bruto.
- Commits, versiones, artefactos y comandos fijados.
- No confundir ciclo de contenedor con arranque del kernel o del sistema completo.
- Una diferencia dentro del ruido se considera empate.
- Ninguna mejora de rendimiento justifica una regresión crítica de seguridad o recuperación.

### Último benchmark Docker documentado

El run más reciente es [50486091982](https://github.com/orbitalronin94/rattle/actions/runs/50486091982): diez parejas alternadas, mismo host x86-64, Docker 29.4.2, 2 vCPU, 1 GiB y red desactivada.

- Mediana independiente create/start/probe/stop: Alpine **423,379 ms**; Rattle Ronin **541,905 ms**.
- Mediana pareada de speedup Rattle/Alpine: **0,9075**; menor que 1 significa que Rattle tardó más.
- Parejas ganadas: Rattle **4/10**; Alpine **6/10**; empates **0**.
- Diferencia pareada mediana Alpine menos Rattle: **−21,794 ms**.
- p95: Alpine **9.649,135 ms** (outlier de arranque en frío); Rattle **915,719 ms**.
- Imágenes: Alpine **3,88 MB**; Rattle **63,50 MB**. Rootfs: Alpine **8.888 KiB y 16 paquetes**; Rattle **81.912 KiB y 44 paquetes**.
- Rattle incluye OpenRC, kernel/initramfs y RONIN Core 0.1.0; las imágenes no son equivalentes.

La lectura pareada favorece ligeramente a Alpine en este ensayo (6/10), pero la gran dispersión y el outlier frío impiden una conclusión global. Es solo el ciclo de vida de contenedores Docker; no mide boot UEFI, arranque del kernel, memoria pico, throughput, seguridad ni rendimiento global.

## 6. Android como objetivo de despliegue v1

La idea para v1 es ofrecer, si las pruebas lo permiten, un **entorno Linux de usuario ARM64 utilizable desde Android**. No se pretende sustituir Android, instalar una ROM ni arrancar directamente en el teléfono la imagen x86-64/UEFI de escritorio.

Android seguiría proporcionando su kernel y su capa de hardware. Rattle Ronin aportaría un entorno Alpine/musl adaptado a ARM64, herramientas y utilidades propias. Hay dos rutas candidatas:

1. **Termux + proot, sin root:** menor riesgo y fricción de instalación. Ejecuta el rootfs en espacio de usuario, pero no ofrece un init independiente ni acceso irrestricto a dispositivos, procesos o servicios.
2. **chroot con root:** puede proporcionar acceso más directo al sistema de archivos y dispositivos, pero requiere root, más hardening y una evaluación de seguridad y compatibilidad.

La decisión está aplazada. Antes de anunciar soporte se probarán dispositivos ARM64 reales y se validarán ABI, almacenamiento, permisos, red, terminal, memoria, temperatura, ciclo de vida en segundo plano, aislamiento, servicios y actualizaciones. Los aceleradores GPU/NPU solo se considerarán si existe una API compatible y se valida en hardware real. El rootfs x86-64 actual no sirve directamente en Android ARM64.

## 7. Hoja de ruta

| Etapa | Objetivo | Estado |
|---|---|---|
| C0 | Baseline reproducible de Alpine | Parcial |
| C1 | Imagen D0, arranque y apagado fiables | Superado e integrado: 20/20 en run 50483272297 |
| C2 | Sistema mínimo utilizable y usuario no-root | 20/20 ciclos QEMU superados en PR #30; merge y revisión pendientes |
| C3 | Instalador y recuperación | Diseño en PR #31; inventario read-only en PR #32 (15 pruebas definidas; CI del HEAD actual pendiente; `/proc/swaps` ilegible o malformado bloquea el preflight); instalador pendiente |
| C4 | Actualizaciones seguras y rollback | Pendiente |
| C5 | Seguridad y cadena de suministro | Threat model inicial en PR #31; controles pendientes |
| C6 | Integración Rattle + AnTT | Pendiente |
| C7 | RONIN Core como herramienta de la distro | Runtime, APK y smoke guest; suite funcional ampliada pendiente |
| C8 | Torneo de rendimiento | Pendiente |
| C9 | Pruebas en hardware real | Pendiente |
| C10 | Beta pública | Pendiente |
| C11 | Rattle Ronin 1.0 mantenible | Pendiente |
| Android v1 | Entorno de usuario ARM64 sobre Android | Objetivo opcional; vía sin decidir |

Los diseños C3 y C5 están en PR #31: [instalador/recuperación](distro/C3-INSTALLER-RECOVERY.md) y [modelo de amenazas](distro/C5-SECURITY-THREAT-MODEL.md). Son documentos de diseño; no hay instalador ni controles C5 completos implementados. El plan detallado está en [distro/ROADMAP.md](distro/ROADMAP.md).

## Plan de ejecución posterior a C2

C1 y C2 han superado sus gates de laboratorio. El siguiente paso principal es C3: especificar e implementar instalador y recuperación sobre el usuario no-root ya probado. C5 (threat model, SBOM, claves, permisos y política CVE) continúa como línea transversal; C4 depende de C3 y de la cadena de firma. C6/C7 pueden avanzar aislados del camino crítico, C8 exige perfiles equivalentes, y C9–C11 siguen siendo gates posteriores. Android ARM64 permanece como objetivo opcional separado. Los criterios detallados están en [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. Lo que todavía no existe

- No hay ISO de producción ni instalador.
- No hay instalador, actualizaciones persistentes, rollback ni imagen de rescate; C3/C4 siguen pendientes.
- No hay soporte Android v1 implementado.
- No hay compatibilidad universal con hardware.
- No se ha demostrado una ventaja global de rendimiento frente a Alpine.
- C1 está integrado y superado: 20/20 ciclos en una ejecución completa.

## 9. Seguridad, contribución y licencias

Rattle Ronin está en desarrollo temprano y no debe utilizarse como sistema de producción ni para cargas no confiables. No se deben introducir secretos en el repositorio o artefactos. Las fuentes y dependencias deben fijarse y verificarse; los manifiestos, hashes y evidencias deben conservarse. Las actualizaciones interrumpidas y la recuperación deben probarse antes de automatizarlas.

Las contribuciones útiles incluyen revisiones de arquitectura y threat model, auditorías de dependencias, pruebas de arranque/red/almacenamiento/recuperación, benchmarks pareados y documentación de fallos reproducibles. Cada optimización debe declarar métrica, invariantes y método de verificación.

Este repositorio deriva parcialmente de Anthropic Rattle e integra componentes de ronin-lang. Consulta [LICENSE](LICENSE), [NOTICE](NOTICE) y los avisos de cada subdirectorio. No debe suponerse una licencia única para todo el árbol.

Toda documentación activa nueva o modificada debe mantenerse íntegramente en castellano e inglés. Cada avance del roadmap debe actualizar este README y `distro/ROADMAP.md` en el mismo cambio, indicando estado, pruebas, limitaciones y siguiente gate. Diseñar una etapa no equivale a completarla.

### Documentación técnica

- [Rattle](rattle/README.md)
- [AnTT](antt/README.md)
- [Modelo x86](x86-model/README.md)
- [RONIN Core](ronin-core/README.md)
- [Roadmap de la distribución](distro/ROADMAP.md)
- [Bootstrap del rootfs](distro/ROOTFS-BOOTSTRAP.md)
- [Imagen de disco UEFI](distro/UEFI-DISK-IMAGE.md)

---

# English edition

## 1. What Rattle Ronin is

Rattle Ronin is a project to build a **Linux distribution**, not merely a compiler, experimental kernel, or collection of scripts. Its initial foundation is Alpine Linux 3.25, musl, the upstream Linux kernel, OpenRC, and apk. The current development and boot platform is x86-64 using GPT, UEFI/OVMF, and QEMU.

The goal is to evolve into a small, maintainable, secure, and reproducible system that can boot, provide a usable environment, update, and recover. Upstream components will not be replaced with custom implementations unless there is a measurable benefit and required compatibility is preserved.

The ambition is to improve on Alpine in specific dimensions—boot, resource use, size, performance, operational security, and maintenance—without hiding regressions. No overall win will be claimed until equivalent and reproducible tests are available.

## 2. Origin and provenance

The project began after identifying potential in [Anthropic's Rattle](https://github.com/anthropics/rattle). With no practical external contribution path and a development pace that did not fit the project's goals, its architecture was studied and work began from a fork.

Rattle Ronin combines that technology with solutions previously developed in [ronin-lang](https://github.com/orbitalronin94/ronin-lang). Original notices, attributions, and licenses are preserved. Provenance must be assessed component by component; one license must not be assumed to cover the entire tree.

| Component | Origin and scope |
|---|---|
| Rattle and AnTT | Technology derived from Anthropic upstream; applicable notices and licenses are retained. |
| RONIN Core Rust | Runtime integrated from ronin-lang: parser, solver, simulator, diagnostics, intermediate representation (IR), and CLI. |
| Python oracle | Original Python runtime retained as a temporary reference for parity tests. |
| RONIN 1.1 specification | ronin-lang documentation preserved under its separate documentary license. |
| Rootfs, UEFI image, OpenRC integration, and CI | Distribution engineering developed in this repository on Alpine and upstream Linux. |

RONIN Core specializes in modelling and analysing finite systems and resource allocation. It is not a general-purpose language and does not replace the kernel, init system, package manager, or scheduler. Parity tests support only the behaviours they cover; they do not prove the mathematical correctness of every possible model.

## 3. Current architecture

| Layer | Current implementation |
|---|---|
| Initial architecture | x86-64 |
| Base distribution | Alpine Linux 3.25 |
| C library | musl |
| Kernel | Upstream Linux, linux-virt package |
| Init and services | OpenRC |
| Package manager | apk |
| Laboratory boot | GPT + UEFI/OVMF + EFI GRUB + QEMU |
| Root filesystem | ext4 |
| Console | ttyS0 and virtual console |
| Laboratory networking | DHCP on a virtual interface |
| Integrated tool | RONIN Core Rust, packaged as an APK |

Alpine is used to focus effort on integrating and validating the distribution. A custom kernel, C library, or package manager is not being maintained prematurely. The current UEFI image is a laboratory image, not a production installer.

### Roles of Rattle, AnTT, and RONIN Core

- **Rattle:** language and compiler toolchain being studied and progressively integrated.
- **AnTT:** type-theory and proof-assistance ecosystem associated with Rattle.
- **x86/Linux model:** formal and executable models being integrated incrementally.
- **RONIN Core:** finite-system modelling tool; an environment utility, not a critical boot component.

Integrating these tools does not mean that the kernel, Alpine, packages, bootloader, or complete image are formally verified.

## 4. Completed work and evidence

The milestones below refer to integrated code or executed tests. An engineering milestone does not mean that the complete distribution is finished.

| Milestone | Work completed and evidence |
|---|---|
| Baseline and architecture | Alpine/musl/Linux/OpenRC/apk architecture documented; initial validation and baseline workflows. |
| PR #6–#9: reference boot | Alpine container and UEFI/QEMU smoke tests; serial probe fixes. Run 50461400398 validated upstream Alpine, eth0, and clean poweroff. This was not yet a Rattle Ronin image. |
| PR #10: provenance | Documented fork origin, the two comparison tracks, and the bilingual documentation policy. |
| PR #13: Rust runtime | Integrated parser, model, solver, simulator, diagnostics, IR, CLI, and fixtures from ronin-lang. |
| PR #14: oracle and parity | Retained the Python runtime as a temporary oracle. CI compares numerical solver behaviour, parser acceptance/rejection, JSON IR, and fixed-seed simulation traces. |
| PR #16: Alpine build | Cargo.lock and workflow that builds and tests the crate inside Alpine 3.25. |
| PR #17: guest CLI | Real smoke test inside the Alpine guest: --version, list, check, run, compile, and JSON IR marker. |
| PR #18: Rattle A/B comparator | Runner prepares pinned worktrees, alternates each pair's order, and records timings, RSS, logs, and raw JSON. A conclusive performance campaign is still outstanding. |
| PR #19 and #23: APK | RONIN Core APK built in CI, installed into the rootfs, and executed inside the guest. The smoke package was checked for metadata and binary contents. |
| PR #21: rootfs | Alpine 3.25 builder with musl, OpenRC, linux-virt, mkinitfs, networking, locked root, manifest, package list, and checksums. |
| PR #22: GPT/UEFI disk | Image with FAT32 ESP, EFI GRUB, kernel/initramfs, and ext4 root. OVMF/QEMU boot, UUID-based root mount, OpenRC, DHCP, and login console were demonstrated. |
| PR #23: RONIN Core in the image | Integrated the APK into the rootfs and ran the CLI from the booted guest. |
| PR #24: C1 matrix | Repeated ACPI boot/shutdown harness, with per-cycle logs and validation of the handler marker, kernel Power down, and QEMU exit. The 20/20 acceptance gate remains open. |
| PR #26 → PR #30: C2 | The initial #26 design is implemented in #30: ttyS0 wrapper, interactive user, locked root, OpenDoas/wheel, atomic marker, and a 20/20 QEMU matrix. PR #30 remains open for review. |

### Boot evidence

The laboratory image has demonstrated UEFI/OVMF boot with the Linux kernel, ext4 root mounted by UUID, OpenRC, DHCP, and RONIN Core execution. This validates the laboratory path covered by those tests, not universal hardware compatibility or a production installation.

### C1 clean-shutdown matrix status

The complete matrix [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) finished with **20/20 valid cycles**: five groups, four independent boots per group. All five evidence JSON files confirm UEFI/OVMF, GPT, hostname/login, DHCP, RONIN Core execution, ACPI handler, `RONIN_ACPI_POWER_EVENT` marker, kernel `Power down`, and clean shutdown. The 20 individual serial logs confirm login, ACPI, and shutdown markers. This run tested the exact PR #24 HEAD (`42c35716bad481dda39d5d2bd8a7bb8ec3d1e053`), and all eight check runs concluded SUCCESS.

Observed median boot-to-login-test time: 59.887 s (range 42.020–71.119 s); median shutdown: 5.880 s (range 5.186–7.613 s). These are QEMU/TCG CI timings, not physical-hardware measurements. C1 has passed and is integrated into main.

### C2 — first user and privileges

The C2 implementation is in [PR #30](https://github.com/orbitalronin94/rattle/pull/30), still open for review. Run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) tested HEAD `7d1ed43824804cda9006f2af0cad7ca826d152ec`: five groups × four cycles = **20/20**. In each group the first boot provisioned the user; the next three bypassed the wizard using the persistent marker. All 20 cycles verified non-root login, authenticated doas elevation, no password in serial logs, DHCP, RONIN Core, and clean ACPI shutdown. The unit harness also passed invalid-name, interrupted-setup/resume, and tampered-marker tests.

The policy is `permit :wheel as root`, without `nopass` or `persist`; root remains locked. The wrapper owns ttyS0, creates the local user, validates the account, writes the atomic marker, and then execs getty. Median boot-to-login-test was 64.380 s (54.201–87.419 s); median shutdown was 6.000 s (5.466–7.421 s), measured under QEMU/TCG rather than physical hardware. C2 is technically validated on PR #30's branch, pending review and merge.

## 5. Benchmarking and measurement rules

Two independent comparisons are maintained:

1. **Upstream Rattle versus Rattle Ronin:** measures the Rattle toolchain and its modifications.
2. **Alpine versus Rattle Ronin:** measures the distribution and its integrated components.

Mandatory rules:

- Same machine, architecture, configuration, and workload.
- Paired A/B comparisons, alternating order, and at least ten repetitions where practical.
- Publish median, p95, spread, individual samples, and raw JSON.
- Pin commits, versions, artifacts, and commands.
- Do not confuse container lifecycle with kernel or full-system boot.
- Treat differences within measurement noise as ties.
- No performance gain justifies a critical security or recovery regression.

### Latest documented Docker benchmark

The latest run is [50486091982](https://github.com/orbitalronin94/rattle/actions/runs/50486091982): ten alternating pairs, same x86-64 host, Docker 29.4.2, 2 vCPUs, 1 GiB RAM, networking disabled.

- Independent median create/start/probe/stop lifecycle: Alpine **423.379 ms**; Rattle Ronin **541.905 ms**.
- Median paired Rattle/Alpine speedup: **0.9075**; below 1 means Rattle took longer.
- Pair wins: Rattle **4/10**; Alpine **6/10**; ties **0**.
- Median paired Alpine-minus-Rattle difference: **−21.794 ms**.
- p95: Alpine **9,649.135 ms** (cold-start outlier); Rattle **915.719 ms**.
- Images: Alpine **3.88 MB**; Rattle **63.50 MB**. Rootfs: Alpine **8,888 KiB and 16 packages**; Rattle **81,912 KiB and 44 packages**.
- Rattle includes OpenRC, kernel/initramfs, and RONIN Core 0.1.0; the images are not feature-equivalent.

The paired reading slightly favours Alpine in this run (6/10), but the large spread and cold-start outlier prevent a global conclusion. This measures Docker container lifecycle only; it does not measure UEFI boot, kernel boot time, peak memory, throughput, security, or overall performance.

## 6. Android as a v1 deployment target

The v1 idea is to provide, if testing supports it, a **usable ARM64 Linux user-space environment from Android**. The project does not aim to replace Android, install an Android ROM, or directly boot the desktop x86-64/UEFI image on a phone.

Android would continue to provide its kernel and hardware layer. Rattle Ronin would provide an ARM64-adapted Alpine/musl environment, tools, and its own utilities. Two routes are candidates:

1. **Termux + proot, no root:** lower risk and installation friction. It runs the rootfs in user space, but does not provide an independent init system or unrestricted access to devices, processes, or services.
2. **Rooted chroot:** may provide more direct filesystem and device access, but requires root, additional hardening, and a dedicated security and compatibility assessment.

The decision is deferred. Before announcing support, real ARM64 devices will be tested for ABI, storage, permissions, networking, terminal use, memory, thermals, background lifecycle, isolation, services, and updates. GPU/NPU acceleration will only be considered where a compatible API exists and is validated on real hardware. The current x86-64 rootfs cannot be used directly on Android ARM64.

## 7. Roadmap

| Stage | Goal | Status |
|---|---|---|
| C0 | Reproducible Alpine baseline | Partial |
| C1 | D0 image, reliable boot and shutdown | Passed and merged: 20/20 in run 50483272297 |
| C2 | Usable minimal system and non-root user | 20/20 QEMU cycles passed in PR #30; merge and review pending |
| C3 | Installer and recovery | Design in PR #31; read-only inventory in PR #32 (15 tests defined; current-HEAD CI pending; unreadable or malformed `/proc/swaps` blocks preflight); installer pending |
| C4 | Safe updates and rollback | Pending |
| C5 | Security and supply chain | Initial threat model in PR #31; controls pending |
| C6 | Rattle + AnTT integration | Pending |
| C7 | RONIN Core as a distribution tool | Runtime, APK, and guest smoke test; expanded functional suite pending |
| C8 | Performance tournament | Pending |
| C9 | Real hardware testing | Pending |
| C10 | Public beta | Pending |
| C11 | Maintainable Rattle Ronin 1.0 | Pending |
| Android v1 | ARM64 user-space environment on Android | Optional target; route undecided |

The C3 and C5 designs are in PR #31: [installer/recovery](distro/C3-INSTALLER-RECOVERY.md) and [threat model](distro/C5-SECURITY-THREAT-MODEL.md). These are design documents; no installer or complete C5 control set is implemented. The detailed plan is in [distro/ROADMAP.md](distro/ROADMAP.md).

## Post-C2 execution plan

C1 and C2 have passed their laboratory gates. The next main step is C3: specify and implement an installer and recovery path on top of the tested non-root account. C5 (threat model, SBOM, keys, permissions, and CVE policy) continues as a cross-cutting workstream; C4 depends on C3 and the signing chain. C6/C7 may progress away from the boot-critical path, C8 requires equivalent profiles, and C9–C11 remain later gates. Android ARM64 remains a separate optional target. Detailed criteria are in [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. What does not exist yet

- No production ISO or installer.
- No installer, persistent updates, rollback, or rescue image.
- No validated update, rollback, or recovery system.
- No implemented Android v1 support.
- No universal hardware compatibility.
- No demonstrated overall performance advantage over Alpine.
- C1 is merged and passed: 20/20 cycles in one complete run.

## 9. Security, contribution, and licensing

Rattle Ronin is early-stage software and must not be used as a production system or for untrusted workloads. Do not put secrets in the repository or artifacts. Sources and dependencies must be pinned and verified; manifests, hashes, and evidence must be retained. Interrupted updates and recovery must be tested before automation.

Useful contributions include architecture and threat-model reviews, dependency audits, boot/network/storage/recovery tests, paired benchmarks, and documentation of reproducible failures. Every optimization must state its metric, invariants, and verification method.

This repository is partly derived from Anthropic Rattle and integrates components from ronin-lang. See [LICENSE](LICENSE), [NOTICE](NOTICE), and each subdirectory's notices. Do not assume one license applies to the entire tree.

All new or modified active documentation must be maintained fully in Spanish and English. Every roadmap advancement must update this README and `distro/ROADMAP.md` in the same change, including status, tests, limitations, and the next gate. Designing a stage does not mean it is complete.

### Technical documentation

- [Rattle](rattle/README.md)
- [AnTT](antt/README.md)
- [x86 model](x86-model/README.md)
- [RONIN Core](ronin-core/README.md)
- [Distribution roadmap](distro/ROADMAP.md)
- [Rootfs bootstrap](distro/ROOTFS-BOOTSTRAP.md)
- [UEFI disk image](distro/UEFI-DISK-IMAGE.md)

---

**Un sistema no es mejor porque lo digamos. Es mejor cuando cualquiera puede reproducir la prueba.**

**A system is not better because we say so. It is better when anyone can reproduce the test.**


## Estado de integración C3 — 2026-12-24 / C3 integration status — 2026-12-24

### Español

La PR #62 integra en una rama apilada sobre el HEAD C3-B actualizado un pipeline de imagen instalable **basada en archivo**, no un instalador de discos físicos. Incluye construcción del rootfs Alpine 3.25, imagen GPT/UEFI con ESP FAT32 y root ext4, manifiesto y checksums, aprovisionamiento interactivo del primer usuario, root bloqueado, validación de doas y smoke QEMU/OVMF con DHCP, persistencia y apagado limpio.

El preflight C3-B rechaza estados de disco desconocidos y el caso de `/proc/swaps` ilegible conserva el rechazo seguro sin provocar una excepción. La PR #62 añade compilación y ejecución de las suites de inventario y preflight al workflow de imagen.

**Estado:** integración en revisión como draft; el HEAD exacto todavía no tiene ejecuciones de Actions ni checks. No se afirma que la imagen se haya construido ni arrancado en este HEAD. No hay escritura a discos físicos, instalador destructivo, recovery media, actualizaciones ni rollback implementados. No declarar C3 completo.

### English

PR #62 integrates a **file-backed** install-image pipeline on a stacked branch based on the updated C3-B head; it is not a physical-disk installer. It includes an Alpine 3.25 rootfs build, a GPT/UEFI image with a FAT32 ESP and ext4 root, manifest and checksums, interactive first-user provisioning, locked root, authenticated doas validation, and QEMU/OVMF smoke coverage for DHCP, persistence, and clean shutdown.

C3-B preflight rejects unknown disk states, and an unreadable `/proc/swaps` source remains fail-closed without raising an exception. PR #62 adds the inventory and preflight suites to the image workflow.

**Status:** integration under review as a draft; the exact head has no Actions runs or checks yet. The image has not been claimed as built or booted on this head. Physical-disk writes, a destructive installer, recovery media, updates, and rollback are not implemented. C3 is not complete.

## C3 safety update — mount namespaces / Actualización de seguridad C3 — namespaces (2026-12-24)

**ES:** El inventario de discos ahora agrega los montajes de todos los namespaces de los procesos visibles en /proc, deduplicados por inode de namespace. Si no puede leer un namespace visible o su tabla está malformada, el inventario queda incompleto y el preflight rechaza el destino. Se incorporan regresiones para montajes desde otro namespace y fallos de enumeración. Esta instantánea no ve procesos ocultos por hidepid, PID namespaces externos ni cambios posteriores; todavía no autoriza escrituras físicas.

**EN:** Disk inventory now aggregates mounts from all process namespaces visible in /proc, deduplicated by namespace inode. If a visible namespace cannot be read or its table is malformed, inventory is incomplete and preflight refuses the target. Regressions cover mounts from another namespace and enumeration failures. This snapshot cannot see processes hidden by hidepid, external PID namespaces, or later changes; it does not authorize physical writes.

**ES:** El preflight también exige un contador positivo de namespaces inspeccionados; el modo de prueba con un único mountinfo nunca se considera cobertura completa. **EN:** Preflight also requires a positive inspected-namespace count; the single-mountinfo test mode is never considered complete coverage.


**ES:** El preflight incorpora revalidación read-only del plan contra un inventario fresco. La huella de confirmación ahora liga ruta, major:minor, WWID/serie, modelo, tamaño, transporte, condición extraíble y geometría de particiones; cambios de identidad/layout o uso montado/swap invalidan la revalidación. No autoriza escrituras. **EN:** Preflight now supports read-only revalidation against a fresh inventory. The confirmation fingerprint binds path, major:minor, WWID/serial, model, size, transport, removable state, and partition geometry; identity/layout changes or mounted/swap use invalidate revalidation. It does not authorize writes.


### C3 — dedicated recovery initramfs / initramfs de rescate dedicado (2026-12-26)

**ES:** El builder genera un segundo initramfs con Alpine `mkinitfs -i` y el script propio `distro/tools/rattle-recovery-init.sh`. La entrada GRUB usa `rdinit=/init`, carga `/initramfs-recovery-virt` y no incluye ningún parámetro `root=`. El init de rescate monta únicamente `proc`, `sysfs` y `devtmpfs`, carga módulos de almacenamiento habituales, no ejecuta `mdev -s` ni reglas de hotplug, enumera dispositivos de `/sys/block` y abre una shell local. No busca ni monta el root instalado, no activa swap, no configura red, no ejecuta fsck ni escribe discos. El builder comprueba que la stanza no contiene ningún `root=` y que apunta al initramfs dedicado.

**Límites:** el initramfs de rescate es independiente del rootfs instalado, pero comparte el disco/ESP y el kernel; daños en esos elementos aún impiden arrancar. El ISO externo se genera mediante el builder dedicado descrito más abajo, pero aún no se ha validado con QEMU; no hay escritor USB ni reparación; el backup/verify/restore file-backed de imágenes regulares sí está implementado, pero no restaura directamente dispositivos físicos. La shell es privilegiada. El test QEMU debe validar el montaje exclusivo de pseudo-filesystems, ausencia de ext4 y swap; la prueba exact-head sigue pendiente.

**EN:** The image builder creates a second initramfs with Alpine `mkinitfs -i` and the in-tree `distro/tools/rattle-recovery-init.sh`. The GRUB entry uses `rdinit=/init`, loads `/initramfs-recovery-virt`, and contains no `root=` argument. The recovery init mounts only `proc`, `sysfs`, and `devtmpfs`, loads storage modules with restricted features (virtio block and SCSI `sd_mod` only; no `virtio_net` or network iSCSI), does not run `mdev -s` or hotplug rules, lists devices from `/sys/block`, and opens a local shell. It does not search for or mount the installed root, activate swap, configure networking, run fsck, or write disks. The builder asserts that the stanza has no `root=` and references the dedicated initramfs.

**Limits:** the recovery initramfs is independent of the installed rootfs but shares the disk/ESP and kernel; damage to those components still prevents boot. A separate external ISO builder is described below but has not yet been validated in QEMU; there is no USB writer or repair path; file-backed backup/verify/restore for regular image files is implemented, but it does not restore directly to physical devices. The shell is privileged. The QEMU test must validate pseudo-filesystems only, no ext4 mounts, and no active swap; exact-head execution is pending.

## Dedicated recovery initramfs QEMU harness / Arnés QEMU del initramfs de rescate (2026-12-26)

**ES:** `distro/tools/test_emergency_boot.py` cubre dos medios en QEMU snapshot y sin red: imagen instalable bajo OVMF, donde exige que el disco virtio aparezca como `/dev/vda`, e ISO autónomo bajo OVMF y SeaBIOS, donde exige que no exista ningún `/dev/vda`. En ambos casos espera `RONIN_RECOVERY_INIT_READY`, alcanza la shell y comprueba proc/sysfs/devtmpfs, ausencia de ext4 y swap. Con disco, exige además major:minor del disco y geometría de al menos una partición; con ISO, exige inventario sin `/dev/vda`. JSON y logs se conservan ante fallos. La ejecución exact-head sigue pendiente.

**EN:** `distro/tools/test_emergency_boot.py` covers two QEMU snapshot, network-disabled media paths: the install image under OVMF, where the virtio disk must appear as `/dev/vda`, and the standalone ISO under OVMF and SeaBIOS, where `/dev/vda` must not exist. Both modes wait for `RONIN_RECOVERY_INIT_READY`, reach the shell, verify proc/sysfs/devtmpfs, reject ext4 mounts, and require no active swap. Disk mode additionally requires whole-disk major:minor and at least one partition's start/size/major:minor/read-only geometry; ISO mode requires a diskless inventory with no `/dev/vda`. JSON evidence and logs are retained on failures. Exact-HEAD execution is still pending.


### Recovery initramfs build contract hardening / Endurecimiento del contrato de construcción del initramfs (2026-12-26)

**ES:** El rootfs builder declara ahora `mkinitfs` como dependencia explícita en lugar de depender de que llegue transitivamente con el paquete del kernel. El init de rescate crea `/dev/console` y `/dev/null` antes de montar devtmpfs y los restaura después, para que los fallos tempranos sigan siendo visibles por consola serie. Se añade `distro/tools/test_recovery_init_safety.sh`: comprueba sintaxis POSIX, limita los montajes a proc/sysfs/devtmpfs y rechaza comandos de descubrimiento de root, swap, red, reparación o particionado. También verifica la feature virtio de almacenamiento y que no se incorpore `virtio_net`. El job de construcción ejecuta esta prueba estática. La prueba dinámica QEMU sigue pendiente.

**EN:** The rootfs builder now declares `mkinitfs` as an explicit dependency instead of relying on it being pulled in transitively by the kernel package. The recovery init creates `/dev/console` and `/dev/null` before mounting devtmpfs and restores them afterwards so early failures remain visible on the serial console. A new `distro/tools/test_recovery_init_safety.sh` checks POSIX shell syntax, limits mounts to proc/sysfs/devtmpfs, and rejects root-discovery, swap, networking, repair, and partitioning commands. It also verifies the storage-only virtio feature and ensures `virtio_net` is not included. The image-build job runs this static test. Dynamic QEMU execution is still pending.

**ES:** El workflow `.github/workflows/ronin-uefi-image.yml` incorpora también `workflow_dispatch` para poder lanzar manualmente toda la matriz de construcción, arranque y rescate sobre el HEAD elegido desde GitHub Actions. Esto no sustituye los eventos automáticos ni equivale a una ejecución: el resultado debe comprobarse en el SHA exacto.

**EN:** The `.github/workflows/ronin-uefi-image.yml` workflow also exposes `workflow_dispatch`, allowing a maintainer to manually run the complete build, boot, and recovery matrix against a selected HEAD from GitHub Actions. This does not replace automatic triggers or count as a run; results must be checked against the exact SHA.


### Standalone recovery ISO / ISO de rescate autónoma (2026-12-26)

**ES:** Se ha extraído la generación del initramfs a `distro/tools/build_recovery_initramfs.sh`, compartida por la imagen instalable y el nuevo `distro/tools/build_recovery_iso.sh`. Este último empaqueta el kernel `linux-virt` y el initramfs de rescate en un ISO GRUB híbrido BIOS/UEFI, sin rootfs instalado ni disco interno conectado. El ISO incluye `RATTLE-RECOVERY-MANIFEST.txt` con hashes de kernel, initramfs y script de init. El workflow construye el ISO, verifica su estructura con xorriso y añade un job QEMU/OVMF que lo arranca sin adjuntar ningún disco; el test comprueba pseudo-filesystems, ausencia de ext4 y swap, y ausencia de `/dev/vda`. El ISO es un artefacto externo de arranque, no una recuperación validada todavía: construcción y arranque exact-head siguen pendientes de ejecución real.

**EN:** Recovery initramfs generation is now shared by `distro/tools/build_recovery_initramfs.sh`, used by both the installable disk image and the new `distro/tools/build_recovery_iso.sh`. The latter packages the `linux-virt` kernel and recovery initramfs into a hybrid BIOS/UEFI GRUB ISO, requiring neither the installed rootfs nor an attached internal disk. The ISO includes `RATTLE-RECOVERY-MANIFEST.txt` with kernel, initramfs, and init-script hashes. The workflow builds the ISO, inspects it with xorriso, and adds QEMU/OVMF and SeaBIOS jobs that boot it without attaching any disk; the test checks pseudo-filesystems, absence of ext4 and swap, and absence of `/dev/vda`. This is an external boot artifact, not yet a validated recovery medium: exact-HEAD build and boot execution remain pending.

**ES:** Como el init personalizado sustituye a `initramfs-init` de Alpine, ejecuta primero `/bin/busybox --install -s` para reconstruir los enlaces de applets que el init estándar crea antes de usar comandos como `mkdir` y `mount`. La prueba estática exige este paso.

**EN:** Because the custom init replaces Alpine's `initramfs-init`, it first runs `/bin/busybox --install -s` to recreate the applet symlinks that Alpine's standard init normally installs before invoking commands such as `mkdir` and `mount`. The static safety test requires this step.

**ES:** La shell de rescate añade inventario estrictamente de solo lectura de discos y particiones mediante sysfs y `/proc/partitions`: identifica major:minor de cada disco, y número, sector inicial, tamaño, major:minor y flag read-only de cada partición. También informa de disponibilidad de módulos de almacenamiento y de los atributos sysfs expuestos WWID, serie, fabricante, modelo y transporte. Se ha eliminado `mdev -s`: devtmpfs publica los nodos al registrar los controladores y no necesitamos ejecutar reglas ni helpers de hotplug para enumerar dispositivos.

**EN:** The rescue shell now reports a strictly read-only disk and partition inventory through sysfs and `/proc/partitions`: each disk's major:minor, and each partition's number, starting sector, size, major:minor, and read-only flag. It also reports storage-module availability and exposed sysfs WWID, serial, vendor, model, and transport attributes. `mdev -s` was removed: devtmpfs publishes device nodes as drivers register, and the recovery path does not need to execute hotplug rules or helpers to enumerate storage.

**ES:** Se ha retirado también la feature `ext4` del initramfs de rescate: la shell no monta ningún sistema de archivos instalado y no necesita cargar controladores de filesystem para enumerar discos/particiones. El conjunto de módulos queda limitado a ATA/base/NVMe/USB, virtio de bloque y SCSI `sd_mod`; el manifiesto de la imagen refleja exactamente ese conjunto.

**EN:** The recovery initramfs no longer includes the `ext4` feature: the shell never mounts an installed filesystem and does not need filesystem drivers to enumerate disks and partitions. Its module set is limited to ATA/base/NVMe/USB, virtio block, and SCSI `sd_mod`; the install-image manifest records that exact set.

**ES:** Afinamos todavía más el initramfs: ya no activa la feature general `base`, que añade módulos loop, simpledrm y overlayfs. Se sustituye por `ronin-recovery-base.files`, que incorpora solo BusyBox, `/bin/sh`, `modprobe` y configuración de módulos. La feature `ext4` también queda fuera. El objetivo es que el rescate serial no cargue drivers de filesystem, loop ni gráficos que no necesita.

**EN:** The initramfs is now narrower: it no longer enables Alpine's general `base` feature, which adds loop, simpledrm, and overlayfs modules. It uses `ronin-recovery-base.files` instead, containing only BusyBox, `/bin/sh`, `modprobe`, and module configuration. The `ext4` feature is also excluded. The serial recovery environment therefore avoids unnecessary filesystem, loop, and graphics drivers.

**ES:** El job de construcción ya no se limita a listar el TOC del ISO: extrae kernel, initramfs, manifiesto y GRUB config desde el ISO recién generado, verifica los SHA-256 del kernel/initramfs contra el manifiesto y compara el hash del script de init con el checkout. También comprueba que GRUB contiene `rdinit=/init` y no contiene `root=`. La prueba estática exige que este gate de contenido/hash esté conectado al workflow.

**EN:** The build job no longer stops at listing the ISO table of contents: it extracts the kernel, initramfs, manifest, and GRUB config from the generated ISO, verifies kernel/initramfs SHA-256 values against the embedded manifest, and checks the init-script hash against the checkout. It also asserts that GRUB contains `rdinit=/init` and no `root=`. The static test requires this content/hash gate to be wired into the workflow.

**ES:** El artefacto de CI publica también el manifiesto extraído del ISO y su `grub.cfg`, además de la imagen y su checksum, para que la evidencia de construcción pueda auditarse sin volver a generar el medio.

**EN:** CI now also publishes the manifest extracted from the ISO and its `grub.cfg`, alongside the image and checksum, so build evidence can be audited without rebuilding the medium.


### File-backed image backup and restore / Backup y restauración de imágenes (2026-12-26)

**ES:** `distro/tools/backup_restore_image.py` ofrece `backup`, `verify` y `restore` exclusivamente para imágenes que sean archivos regulares. El backup usa un directorio nuevo privado (0700), payload y manifiesto con tamaño/SHA-256; la copia se hace por bloques de 8 MiB, detecta cambios del origen y verifica el resultado. La restauración valida el backup antes de copiar a un temporal privado (0600), escribe mediante descriptor ya abierto sin ventana de unlink/recreación, vuelve a comprobar tamaño/hash y publica con enlace duro atómico que falla si el destino ya existe. Se rechazan symlinks, directorios, dispositivos y rutas `/dev`; nunca se escribe en discos físicos. Hay 18 métodos de prueba definidos para integridad, manipulación, symlinks en archivos y directorios ancestros, no-sobrescritura, origen no regular, imagen vacía y cruce del límite de bloque. El workflow contiene `py_compile` y `unittest`, pero esos métodos aún necesitan ejecutarse en Actions sobre el HEAD exacto.

**EN:** `distro/tools/backup_restore_image.py` provides `backup`, `verify`, and `restore` exclusively for regular-file images. Backups use a new private directory (0700), payload, and size/SHA-256 manifest; copying uses 8 MiB chunks, detects source changes, and verifies the result. Restore verifies the backup before copying into a private temporary file (0600), writes through the already-open descriptor to avoid an unlink/recreate race, rechecks size/hash, and atomically publishes with a hard link that fails if the destination exists. Symlinks, directories, devices, and `/dev` paths are rejected; physical disks are never written. Eighteen test methods are defined for integrity, tampering, symlinks in files and ancestor directories, no-overwrite, non-regular sources, empty images, and chunk-boundary copying. The workflow includes `py_compile` and `unittest`, but these tests still require execution in Actions on the exact HEAD.
