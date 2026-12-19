# RATTLE RONIN

### Una distribución Linux ligera, verificable y diseñada para medirse.
### A lightweight Linux distribution engineered for verification and measurement.

**Rattle Ronin es una distribución Linux en desarrollo. / Rattle Ronin is a Linux distribution under active development.**

[Arquitectura / Architecture](#arquitectura--architecture) · [Origen / Origin](#origen-y-procedencia--origin-and-provenance) · [Android v1](#android-como-objetivo-de-despliegue-para-v1--android-as-a-v1-deployment-target) · [Hoja de ruta / Roadmap](#roadmap--hoja-de-ruta) · [Estado / Status](#estado-actual--current-status) · [Contribuir / Contributing](#desarrollo-y-contribución--development-and-contributing)

---

## Qué estamos construyendo / What we are building

**ES.** Rattle Ronin busca convertirse en una distribución Linux pequeña, rápida, segura, reproducible y mantenible. La base inicial es **Alpine Linux + musl + kernel Linux upstream**, con OpenRC y apk. No es solamente un compilador, un kernel experimental ni un conjunto de scripts: el objetivo es un sistema completo que pueda arrancar, actualizarse, recuperarse y mantenerse.

La ambición es superar a Alpine en dimensiones concretas —rendimiento, consumo, tamaño, arranque, seguridad operativa y mantenimiento— sin esconder regresiones. No declararemos una victoria global por intuición: cada mejora debe estar respaldada por pruebas repetibles, datos brutos y condiciones públicas.

**EN.** Rattle Ronin aims to become a small, fast, secure, reproducible, and maintainable Linux distribution. Its initial foundation is **Alpine Linux + musl + the upstream Linux kernel**, with OpenRC and apk. It is not merely a compiler, experimental kernel, or collection of scripts: the goal is a complete system that can boot, update, recover, and be maintained.

The ambition is to outperform Alpine in specific dimensions—performance, resource use, size, boot time, operational security, and maintenance—without hiding regressions. We will not claim an overall win by intuition: every improvement must be backed by repeatable tests, raw data, and public conditions.

## Origen y procedencia / Origin and provenance

**ES.** El proyecto nace al identificar potencial en [Rattle de Anthropic](https://github.com/anthropics/rattle). Al no existir una vía práctica para contribuir upstream y considerar que su ritmo de desarrollo no encajaba con los objetivos del proyecto, estudié su arquitectura y empecé a trabajar desde un fork. La distribución combina esa tecnología con soluciones que ya había desarrollado en **ronin-lang**. Se conservan los avisos, atribuciones y licencias originales; la procedencia se documenta por componente.

**EN.** The project began after identifying potential in [Anthropic's Rattle](https://github.com/anthropics/rattle). With no practical upstream contribution path and a development pace that did not fit the project's goals, I studied its architecture and began working from a fork. The distribution combines that technology with solutions previously developed in **ronin-lang**. Original notices, attributions, and licenses are preserved; provenance is documented component by component.

### Procedencia de componentes / Component provenance

| Componente / Component | Procedencia y alcance / Origin and scope |
|---|---|
| Rattle y AnTT / Rattle and AnTT | Tecnología derivada del upstream; se mantienen sus avisos y licencia aplicable. / Upstream-derived technology; applicable notices and licenses are retained. |
| RONIN Core Rust | Runtime integrado desde ronin-lang: parser, solver, simulador, diagnósticos, IR y CLI. / Runtime integrated from ronin-lang: parser, solver, simulator, diagnostics, IR, and CLI. |
| Oracle Python y especificación RONIN 1.1 / Python oracle and RONIN 1.1 specification | Preservados para pruebas de conformidad y referencia; la especificación conserva su licencia documental independiente. / Preserved for conformance testing and reference; the specification retains its separate documentary license. |
| Rootfs, imagen UEFI, integración OpenRC y CI / Rootfs, UEFI image, OpenRC integration, and CI | Ingeniería de la distribución desarrollada en este repositorio sobre Alpine y Linux upstream. / Distribution engineering developed in this repository on Alpine and upstream Linux. |

**ES.** RONIN Core es una herramienta para modelar y analizar sistemas finitos. No sustituye al kernel, init, gestor de paquetes ni scheduler. La paridad entre el runtime Rust y el oracle Python comprueba los comportamientos cubiertos por las pruebas; no demuestra la corrección matemática de cualquier modelo.

**EN.** RONIN Core is a tool for modelling and analysing finite systems. It does not replace the kernel, init system, package manager, or scheduler. Parity between the Rust runtime and Python oracle checks behaviours covered by the tests; it does not prove the mathematical correctness of every possible model.

## Arquitectura / Architecture

| Capa / Layer | Elección inicial / Initial choice |
|---|---|
| Arquitectura / Architecture | x86-64 (plataforma inicial / initial platform) |
| Base | Alpine Linux 3.25 |
| C library | musl |
| Kernel | Linux upstream |
| Init y servicios / Init and services | OpenRC |
| Paquetes / Packages | apk |
| Arranque de laboratorio / Lab boot | GPT + UEFI/OVMF + QEMU |
| Sistema de archivos raíz / Root filesystem | ext4 |
| Consola y red inicial / Initial console and network | Serie y DHCP virtual / Serial console and virtual DHCP |

**ES.** Elegimos una base upstream para concentrar el esfuerzo en la distribución, no en mantener prematuramente un kernel, libc o gestor de paquetes propios. Las sustituciones solo se considerarán si aportan una ventaja medible y conservan el comportamiento requerido.

**EN.** We use an upstream foundation to focus effort on the distribution rather than prematurely maintaining our own kernel, C library, or package manager. Replacements will be considered only when they provide a measurable benefit while preserving required behaviour.

### Papel de Rattle, AnTT y RONIN / Role of Rattle, AnTT, and RONIN

- **Rattle:** lenguaje y toolchain de compilación. / Language and compiler toolchain.
- **AnTT:** ecosistema de teoría de tipos y asistencia de pruebas asociado a Rattle. / Type-theory and proof-assistance ecosystem associated with Rattle.
- **Modelo x86/Linux:** modelos formales y ejecutables que se integran gradualmente. / Formal and executable models integrated incrementally.
- **RONIN Core:** herramienta opcional de modelado de sistemas finitos; no es un componente crítico del arranque. / Optional finite-system modelling tool; not a critical boot component.

**ES.** La presencia de estas herramientas no convierte automáticamente en verificados el kernel, Alpine, los paquetes, el bootloader o la imagen completa. Cada garantía se limita a la versión, componente, configuración y supuestos cubiertos por sus pruebas.

**EN.** The presence of these tools does not automatically verify the kernel, Alpine, packages, bootloader, or complete image. Every guarantee is limited to the version, component, configuration, and assumptions covered by its tests.

## Filosofía de ingeniería y benchmarks / Engineering and benchmark philosophy

**ES.** Mantenemos dos líneas de comparación independientes: (A) Rattle upstream frente a Rattle Ronin, para medir el compilador/toolchain y la integración; y (B) Rattle Ronin frente a Alpine equivalente, para medir la distribución completa. Nunca mezclaremos sus resultados.

**EN.** We maintain two independent comparison tracks: (A) upstream Rattle versus Rattle Ronin, measuring the compiler/toolchain and integration; and (B) Rattle Ronin versus equivalent Alpine, measuring the complete distribution. Their results will never be mixed.

Reglas / Rules:
1. Misma máquina, arquitectura, configuración y workload. / Same machine, architecture, configuration, and workload.
2. A/B pareado, orden alternado y al menos diez repeticiones cuando sea viable. / Paired A/B, alternating order, and at least ten repetitions where practical.
3. Publicar mediana, p95, dispersión, resultados individuales y JSON bruto. / Publish median, p95, spread, individual samples, and raw JSON.
4. Fijar commits, versiones, artefactos y comandos. / Pin commits, versions, artifacts, and commands.
5. No confundir benchmarks de contenedor con arranque de kernel o del sistema completo. / Never confuse container benchmarks with kernel or full-system boot.
6. Si una diferencia cabe en el ruido, es empate. / If a difference is within measurement noise, it is a tie.
7. Una mejora de rendimiento no compensa una regresión crítica de seguridad, compatibilidad o recuperación. / A performance gain does not justify a critical regression in security, compatibility, or recovery.

### Resultado reciente / Latest result

**ES.** El benchmark Docker pareado más reciente es el run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241): diez parejas alternadas, mismo host x86-64, Docker 29.4.2, 2 vCPU, 1 GiB de RAM y red desactivada. La mediana del ciclo create/start/probe/stop fue **156,347 ms para Alpine** y **157,933 ms para Rattle Ronin**. La mediana pareada de velocidad relativa fue **0,9913**; Rattle ganó 5/10 parejas y Alpine 5/10. No hay una victoria demostrada: la diferencia central es pequeña y el resultado es un empate técnico con ligera desventaja de Rattle. Los p95 fueron 2.832,833 ms para Alpine (un outlier de arranque en frío) y 163,486 ms para Rattle. Las imágenes no son equivalentes: Alpine tiene 16 paquetes y 8.888 KiB de rootfs; Rattle tiene 43 paquetes y 81.864 KiB, además de OpenRC, kernel/initramfs y RONIN Core 0.1.0. El tamaño Docker sin comprimir fue 3.884.668 bytes para Alpine y 63.486.898 para Rattle. Este test mide exclusivamente el ciclo de contenedor; no mide UEFI, kernel boot, memoria pico, throughput, seguridad ni rendimiento global de la distro.

**EN.** The latest paired Docker benchmark is run [50482613241](https://github.com/orbitalronin94/rattle/actions/runs/50482613241): ten alternating pairs, same x86-64 host, Docker 29.4.2, 2 vCPUs, 1 GiB RAM, and networking disabled. Median create/start/probe/stop lifecycle was **156.347 ms for Alpine** and **157.933 ms for Rattle Ronin**. Paired median relative speedup was **0.9913**; Rattle won 5/10 pairs and Alpine won 5/10. No win has been demonstrated: the central difference is small, so this is a technical tie with a slight Rattle disadvantage. p95 was 2,832.833 ms for Alpine (one cold-start outlier) and 163.486 ms for Rattle. The images are not feature-equivalent: Alpine has 16 packages and an 8,888 KiB rootfs; Rattle has 43 packages and 81,864 KiB, plus OpenRC, kernel/initramfs, and RONIN Core 0.1.0. Uncompressed Docker image sizes were 3,884,668 bytes for Alpine and 63,486,898 bytes for Rattle. This test measures only the container lifecycle; it does not measure UEFI, kernel boot, peak memory, throughput, security, or overall distribution performance.

## Android como objetivo de despliegue para v1 / Android as a v1 deployment target

**ES.** La idea para Rattle Ronin 1.0 es ofrecer, si las pruebas lo permiten, un **entorno Linux de usuario utilizable desde Android**, no sustituir Android ni fingir que una imagen x86-64/UEFI puede arrancar como si el teléfono fuera un PC. Android seguiría aportando su kernel y su capa de hardware; Rattle Ronin aportaría un entorno Alpine/musl, herramientas y utilidades propias adaptadas a ARM64.

Hay dos rutas candidatas y la decisión se aplaza hasta probarlas:

1. **Termux + proot, sin root.** Primera candidata por menor riesgo y facilidad de instalación. Ejecutaría el rootfs Alpine en espacio de usuario, sin cambiar el sistema Android ni necesitar root. El acceso a dispositivos, procesos, red y servicios queda limitado por Android, Termux y proot; no equivale a un chroot real ni a arrancar una distro independiente.
2. **chroot con root.** Alternativa para dispositivos desbloqueados y rooteados. Puede ofrecer acceso más directo al kernel y a dispositivos, pero aumenta los requisitos de permisos, compatibilidad, mantenimiento y seguridad. No será el camino predeterminado sin una evaluación específica.

**No se ha elegido todavía ninguna ruta.** Antes de anunciar soporte v1 se probarán dispositivos ARM64 reales y se validarán ABI, almacenamiento, red, terminal, consumo de memoria, ciclo de vida en segundo plano, permisos, aislamiento y acceso a aceleradores. También habrá que adaptar paquetes y binarios a ARM64; el rootfs x86-64 actual no sirve directamente. El primer objetivo será un entorno de usuario reproducible y documentado, no una ROM Android ni un reemplazo del sistema operativo del teléfono.

**EN.** The Rattle Ronin 1.0 idea is to provide, if testing supports it, a **usable Linux user-space environment from Android**—not to replace Android or pretend that an x86-64/UEFI image can boot as though a phone were a PC. Android would continue to provide its kernel and hardware layer; Rattle Ronin would provide an Alpine/musl environment, tools, and its own utilities adapted to ARM64.

Two routes are candidates, and the decision is deferred until both have been tested:

1. **Termux + proot, no root.** The lower-risk and easier-to-install first candidate. It would run the Alpine rootfs in user space without changing Android or requiring root. Access to devices, processes, networking, and services is constrained by Android, Termux, and proot; this is not equivalent to a real chroot or booting an independent distribution.
2. **Rooted chroot.** An alternative for unlocked, rooted devices. It may provide more direct kernel and device access, but increases permission, compatibility, maintenance, and security requirements. It will not become the default without a dedicated assessment.

**No route has been selected yet.** Before announcing v1 support, we will test real ARM64 devices and validate ABI, storage, networking, terminal use, memory footprint, background lifecycle, permissions, isolation, and accelerator access. Packages and binaries must also be adapted for ARM64; the current x86-64 rootfs cannot be used directly. The first target is a reproducible, documented user-space environment—not an Android ROM or replacement phone operating system.

## Hitos completados / Completed milestones

Esta sección registra trabajo ya integrado o validado, no objetivos futuros. Los gates de fiabilidad pendientes se mantienen separados. / This section records work already integrated or validated, not future goals. Outstanding reliability gates are tracked separately.

| Hito / Milestone | Resultado verificable / Verifiable outcome |
|---|---|
| Arquitectura y baseline / Architecture and baseline | **ES:** Arquitectura definida sobre Alpine, musl, Linux upstream, OpenRC y apk; baseline y smoke workflows iniciales. **EN:** Architecture defined on Alpine, musl, upstream Linux, OpenRC, and apk; initial baseline and smoke workflows. |
| Integración RONIN Core Rust (PR #13) | **ES:** Parser, solver, simulador, diagnósticos, IR y CLI integrados desde ronin-lang. **EN:** Parser, solver, simulator, diagnostics, IR, and CLI integrated from ronin-lang. |
| Oracle y paridad (PR #14) | **ES:** Runtime Python conservado como oracle temporal; CI compara solver, aceptación/rechazo del parser, JSON IR y trayectorias simuladas con semilla fija. **EN:** Python runtime retained as a temporary oracle; CI compares solver behaviour, parser acceptance/rejection, JSON IR, and fixed-seed simulation traces. |
| CI Alpine y smoke guest (PR #16–#17) | **ES:** Build/test del crate dentro de Alpine 3.25 y ejecución real de --version, list, check, run y compile dentro del guest. **EN:** Crate build/tests inside Alpine 3.25 and real guest execution of --version, list, check, run, and compile. |
| APK RONIN Core (PR #19 y #23) | **ES:** APK local firmado en CI, instalado en el rootfs y ejecutado desde el guest. **EN:** Locally built APK signed in CI, installed into the rootfs, and executed inside the guest. |
| Runner A/B de Rattle (PR #18) | **ES:** Comparador pareado upstream/candidato con orden alternado, worktrees fijados, wall time, RSS, logs y JSON; falta una campaña concluyente de rendimiento. **EN:** Paired upstream/candidate comparator with alternating order, pinned worktrees, wall time, RSS, logs, and JSON; a conclusive performance campaign is still outstanding. |
| Rootfs Alpine 3.25 (PR #21) | **ES:** Builder y workflow producen rootfs con musl, OpenRC, kernel virt, initramfs, manifiesto, lista de paquetes y checksums; root permanece bloqueado. **EN:** Builder and workflow produce a rootfs with musl, OpenRC, virt kernel, initramfs, manifest, package list, and checksums; root remains locked. |
| Disco GPT/UEFI (PR #22–#23) | **ES:** Imagen GPT con ESP FAT32, GRUB EFI, kernel/initramfs y root ext4; un guest OVMF/QEMU ya demostró arranque, montaje ext4, DHCP, OpenRC y smoke de RONIN Core. **EN:** GPT image with FAT32 ESP, EFI GRUB, kernel/initramfs, and ext4 root; an OVMF/QEMU guest has demonstrated boot, ext4 mount, DHCP, OpenRC, and RONIN Core smoke test. |
| Procedencia y Android / Provenance and Android | **ES:** Origen de Rattle/AnTT y ronin-lang documentado; Termux/proot y chroot con root registrados como rutas futuras, sin decisión prematura. **EN:** Rattle/AnTT and ronin-lang provenance documented; Termux/proot and rooted chroot recorded as future options, with no premature decision. |
| Matriz C1 de fiabilidad (PR #24) | **ES:** Pruebas de apagado ACPI repetido en desarrollo; instrumentación del monitor HMP añadida. Aún no hay 20/20 ciclos válidos. **EN:** Repeated ACPI shutdown testing is in progress; HMP monitor diagnostics have been added. There is still no valid 20/20 result. |

## Roadmap / Hoja de ruta

El estado detallado, los gates y los criterios de aceptación viven en [distro/ROADMAP.md](distro/ROADMAP.md). / Detailed status, gates, and acceptance criteria live in [distro/ROADMAP.md](distro/ROADMAP.md).

| Etapa / Stage | Objetivo / Goal | Estado / Status |
|---|---|---|
| C0 | Baseline reproducible de Alpine / Reproducible Alpine baseline | Parcial / Partial |
| C1 | Imagen D0, arranque y apagado fiables / D0 image, reliable boot and shutdown | En validación; matriz ACPI pendiente / Under validation; ACPI matrix pending |
| C2 | Sistema mínimo utilizable y usuario no-root / Usable minimal system and non-root user | Pendiente / Pending |
| C3 | Instalador y recuperación / Installer and recovery | Pendiente / Pending |
| C4 | Actualizaciones seguras y rollback / Safe updates and rollback | Pendiente / Pending |
| C5 | Seguridad y cadena de suministro / Security and supply chain | Pendiente / Pending |
| C6 | Integración Rattle + AnTT / Rattle + AnTT integration | Pendiente / Pending |
| C7 | RONIN Core como herramienta / RONIN Core as a tool | Runtime, APK y smoke guest; suite funcional pendiente / Runtime, APK, and guest smoke test; functional suite pending |
| C8 | Torneo de rendimiento / Performance tournament | Pendiente / Pending |
| C9 | Hardware real / Real hardware | Pendiente / Pending |
| C10 | Beta pública / Public beta | Pendiente / Pending |
| C11 | Rattle Ronin 1.0 mantenible / Maintainable Rattle Ronin 1.0 | Pendiente / Pending |
| Android v1 | Entorno de usuario ARM64 sobre Android / ARM64 user-space environment on Android | Objetivo opcional; vía sin decidir / Optional target; route undecided |

## Estado actual / Current status

**ES.** La rama [distro/c1-clean-shutdown-boot-matrix](https://github.com/orbitalronin94/rattle/tree/distro/c1-clean-shutdown-boot-matrix) contiene el trabajo de la PR [#24](https://github.com/orbitalronin94/rattle/pull/24). La construcción del rootfs y del disco GPT/UEFI pasó en el run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276). El disco de laboratorio ya ha arrancado bajo OVMF/QEMU: kernel Linux, root ext4 montado por UUID, OpenRC, DHCP y RONIN Core ejecutándose dentro del guest están demostrados.

C1 sigue abierto. En el run [50482017709](https://github.com/orbitalronin94/rattle/actions/runs/50482017709), los cinco grupos no demostraron el apagado: los guests llegaban al login, pero no aparecía la secuencia serie del apagado. Se confirmó un ciclo ACPI completo en una ejecución anterior, pero no una matriz completa. El run actual [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) reconstruyó el disco correctamente y ejecuta cinco grupos de cuatro ciclos. El harness registra el saludo y la respuesta HMP a system_powerdown y consulta info status si hay timeout. En la última consulta, los cinco grupos seguían ejecutando la matriz; no se declara todavía ningún resultado de esta nueva ejecución. No fusionar PR #24 hasta obtener 20/20 ciclos completos.

**EN.** Branch [distro/c1-clean-shutdown-boot-matrix](https://github.com/orbitalronin94/rattle/tree/distro/c1-clean-shutdown-boot-matrix) contains the work tracked by [PR #24](https://github.com/orbitalronin94/rattle/pull/24). Rootfs and GPT/UEFI disk construction passed in run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276). The laboratory disk has booted under OVMF/QEMU: the Linux kernel, ext4 root mounted by UUID, OpenRC, DHCP, and RONIN Core running inside the guest have all been demonstrated.

C1 remains open. In run [50482017709](https://github.com/orbitalronin94/rattle/actions/runs/50482017709), none of the five groups demonstrated clean shutdown: guests reached login, but the serial shutdown sequence did not appear. One complete ACPI cycle was confirmed in an earlier execution, but not a full matrix. Current run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276) rebuilt the disk successfully and is running five groups of four cycles. The harness records the HMP greeting and response to system_powerdown, and queries info status on timeout. At the latest check, all five groups were still running the matrix; no result is claimed for this new execution yet. Do not merge PR #24 until 20/20 complete cycles are proven.

### Qué está implementado y qué falta / Implemented versus outstanding

- **ES — Implementado:** rootfs Alpine 3.25/musl; OpenRC y apk; kernel/initramfs virt; RONIN Core Rust + APK; pruebas de paridad con oracle Python; smoke CLI dentro del guest; imagen GPT/UEFI de laboratorio; DHCP y arranque OVMF/QEMU demostrados; checksums y manifiestos.
- **EN — Implemented:** Alpine 3.25/musl rootfs; OpenRC and apk; virt kernel/initramfs; RONIN Core Rust + APK; Python-oracle parity tests; guest CLI smoke test; laboratory GPT/UEFI image; DHCP and OVMF/QEMU boot demonstrated; checksums and manifests.
- **ES — Pendiente:** 20/20 apagados ACPI limpios; primer usuario no-root; instalador; actualización/rollback y recuperación; hardening completo; benchmarks de boot y workloads equivalentes; hardware real; ARM64/Android.
- **EN — Outstanding:** 20/20 clean ACPI shutdowns; first non-root user; installer; update/rollback and recovery; complete hardening; boot and equivalent-workload benchmarks; real hardware; ARM64/Android.

### Lo que no afirmamos / What we do not claim

- No hay ISO de producción ni instalador. / No production ISO or installer exists.
- No hay todavía flujo de primer usuario ni login de usuario no privilegiado. / There is no first-user flow or non-root login yet.
- No hay sistema de actualización/rollback validado. / No validated update/rollback system exists.
- No hay soporte Android v1 implementado. / Android v1 support is not implemented.
- No se ha demostrado una ventaja global de rendimiento frente a Alpine. / No overall performance advantage over Alpine has been demonstrated.
- No se declara compatibilidad universal con hardware. / Universal hardware compatibility is not claimed.

## Desarrollo y contribución / Development and contributing

**ES.** El trabajo actual se centra en la imagen, automatización, pruebas, seguridad y mediciones reproducibles. Las contribuciones útiles incluyen revisión de arquitectura y threat model, auditorías de dependencias, pruebas de arranque/red/almacenamiento/recuperación, benchmarks pareados y documentación de fallos reproducibles. Cada optimización debe indicar métrica, invariantes y método de verificación; los cambios experimentales deben ser reversibles.

**EN.** Current work focuses on the image, automation, testing, security, and reproducible measurements. Useful contributions include architecture and threat-model reviews, dependency audits, boot/network/storage/recovery tests, paired benchmarks, and documentation of reproducible failures. Every optimization should state its metric, invariants, and verification method; experimental changes must be reversible.

Guías técnicas / Technical guides:
- [Rattle](rattle/README.md) · [AnTT](antt/README.md) · [Modelo x86](x86-model/README.md) · [RONIN Core](ronin-core/README.md)
- [Roadmap de la distro / Distribution roadmap](distro/ROADMAP.md)
- [Bootstrap del rootfs / Rootfs bootstrap](distro/ROOTFS-BOOTSTRAP.md)
- [Imagen UEFI / UEFI disk image](distro/UEFI-DISK-IMAGE.md)

## Seguridad y alcance / Security and scope

**ES.** Rattle Ronin está en desarrollo temprano. No debe utilizarse como sistema de producción ni para ejecutar cargas no confiables. No introduzcas secretos en el repositorio o artefactos; fija y verifica fuentes y dependencias; conserva hashes, manifiestos y SBOM; y prueba actualización interrumpida y recuperación antes de automatizarlas. La imagen actual mantiene root bloqueado y no debe exponerse como servicio.

**EN.** Rattle Ronin is early-stage software. It must not be used as a production system or to run untrusted workloads. Do not place secrets in the repository or artifacts; pin and verify sources and dependencies; retain hashes, manifests, and SBOMs; and test interrupted updates and recovery before automating them. The current image keeps root locked and must not be exposed as a service.

## Licencia y documentación / Licensing and documentation

**ES.** Este repositorio deriva parcialmente de Anthropic Rattle e integra componentes de ronin-lang. No asumas una licencia única para todo el árbol. Consulta [LICENSE](LICENSE), [NOTICE](NOTICE) y los avisos de cada subdirectorio. El código recuperado de ronin-lang conserva los avisos MIT cuando corresponda; la especificación documental RONIN 1.1 mantiene su licencia independiente.

**EN.** This repository is partly derived from Anthropic Rattle and integrates components from ronin-lang. Do not assume one license applies to the entire tree. See [LICENSE](LICENSE), [NOTICE](NOTICE), and each subdirectory's notices. Recovered ronin-lang code retains its MIT notices where applicable; the RONIN 1.1 documentary specification keeps its separate license.

**ES.** Toda documentación activa nueva o modificada debe publicarse en castellano e inglés. Cada avance del roadmap debe actualizar este README y distro/ROADMAP.md en el mismo cambio, incluyendo estado real, pruebas, limitaciones y siguiente gate. No se debe marcar una etapa como terminada solo por haber escrito su diseño.

**EN.** All new or modified active documentation must be published in both Spanish and English. Every roadmap advancement must update this README and distro/ROADMAP.md in the same change, including actual status, tests, limitations, and the next gate. A stage must never be marked complete merely because its design has been documented.

---

**Un sistema no es mejor porque lo digamos. Es mejor cuando cualquiera puede reproducir la prueba.**  
**A system is not better because we say so. It is better when anyone can reproduce the test.**
