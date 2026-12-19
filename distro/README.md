# Rattle Ronin — arquitectura de la distribución

**Estado:** D0 dispone de una imagen de laboratorio GPT/UEFI que arranca en OVMF/QEMU; no existe todavía una imagen instalable ni un instalador.

Rattle Ronin se plantea como una distribución Linux propia: un sistema arrancable, instalable, actualizable y recuperable. No es simplemente el compilador Rattle ni un fork con otro nombre. El compilador, AnTT y RONIN son componentes que deben aportar valor al sistema operativo completo.

Este documento separa lo que ya existe de lo que hay que construir. No declara funciones implementadas por el mero hecho de estar diseñadas.

## 1. Qué tenemos realmente hoy

### En `orbitalronin94/rattle`

- Rattle es un lenguaje de sistemas Rust-like con contratos y pruebas en AnTT.
- El compilador genera ejecutables x86-64 para procesos Linux; el repositorio documenta que el objetivo actual es Linux x86-64 sin glibc y que enlaza musl.
- Hay un modelo formal de procesador x86 y de procesos Linux. El README documenta que Linux arranca en ese modelo; esto no equivale a disponer de un kernel propio ni de una distribución.
- El bootstrap del compilador tiene cinco etapas y una dependencia inicial de Rust/Cargo y AnTT.
- El propio proyecto se presenta como research preview, no auditado para producción. No debemos anunciar Rattle como una base de seguridad de producción.

### En `orbitalronin94/ronin-lang`

- RONIN Runtime v0.1 tiene runtime Python, núcleo/CLI Rust, parser, validación, solver, simulación, diagnóstico y exportación JSON/CSV.
- `ronin compile` genera actualmente JSON IR validado; el backend nativo/WASM/C descrito en la arquitectura futura no está implementado como compilador completo.
- Sus modelos y límites actuales deben conservarse explícitos. RONIN no es un kernel, un init system, un scheduler ni un gestor de paquetes.

## 2. Definición del producto

Rattle Ronin debe cumplir cinco propiedades para poder llamarse distribución:

1. **Arranque:** imagen reproducible que arranca en hardware x86-64 UEFI y en QEMU.
2. **Sistema utilizable:** root filesystem, PID 1, shell, usuarios, red, almacenamiento, certificados, logs y herramientas básicas.
3. **Paquetes y actualizaciones:** repositorio firmado, resolución de dependencias, actualización transaccional o mecanismo de rollback y recuperación.
4. **Instalación y recuperación:** medio live/installer, instalación en disco, configuración inicial, rescate y documentación.
5. **Mantenimiento:** builds reproducibles, SBOM, procedencia de paquetes, avisos de seguridad y pruebas de arranque/actualización.

Una ISO que simplemente arranque un kernel no basta para considerar terminada la distro.

## 3. Arquitectura propuesta para la primera versión

### Decisión adoptada: Alpine + musl + Linux upstream

La primera versión usará **Alpine Linux como base, musl como libc y un kernel Linux upstream x86-64**. No desarrollaremos un kernel propio en D0: Rattle no tiene todavía target freestanding, modelo de arranque de hardware físico ni stubs de ensamblador para ello. Intentarlo ahora multiplicaría el alcance y bloquearía la primera distribución.

Alpine aporta un userland musl y un gestor de paquetes real (`apk`), lo que permite concentrar el trabajo en construir una distribución arrancable y mantenible. La compatibilidad concreta de las herramientas Rattle se probará; no asumiremos que todo el userland Alpine se compila con Rattle. Buildroot queda como herramienta auxiliar posible para initramfs o imágenes de rescate, no como base paralela del MVP.

**D0 queda fijado así:** x86-64, arranque UEFI en QEMU, kernel Alpine/Linux upstream, root filesystem Alpine/musl, OpenRC para servicios y `apk` para paquetes. La primera entrega será una imagen de laboratorio reproducible, no una ISO de producción. No se creará un gestor de paquetes propio antes de demostrar una necesidad que `apk` no cubra.

### Capas

| Capa | Primera implementación | Evolución |
|---|---|---|
| Firmware/arranque | UEFI + bootloader mantenido | arranque medido y recuperación |
| Kernel | Linux upstream x86-64 | estudiar extensiones/modelado formal |
| Initramfs | herramientas mínimas y montaje raíz | verificación de integridad |
| PID 1 / init | init existente y mantenido | servicios y dependencias declarativas |
| Userland | musl, BusyBox y utilidades seleccionadas | sustituir componentes con programas Rattle cuando sea viable |
| Paquetes | apk de Alpine | repositorio Ronin firmado y políticas de actualización |
| Seguridad | usuarios sin privilegios, permisos mínimos, actualizaciones verificadas | hardening, SBOM, builds reproducibles |
| Herramientas Ronin | Rattle compiler + AnTT + CLI RONIN | herramientas del sistema verificadas por etapas |
| Experiencia | consola, instalador y documentación | escritorio opcional, no requisito del MVP |

## 4. Papel de cada proyecto

### Rattle + AnTT: herramientas de sistemas de alta garantía

Objetivo: que utilidades críticas puedan escribirse en Rattle, especificarse con contratos y probarse. La adopción será progresiva:

1. compilar y ejecutar una utilidad pequeña como proceso Linux normal;
2. definir su contrato y pruebas;
3. verificar el binario bajo el modelo soportado;
4. comparar comportamiento y recursos con la utilidad de referencia;
5. incorporarla al sistema solo tras pruebas de integración y revisión de seguridad.

No afirmar que el kernel Linux, PID 1, el bootloader o toda la distribución están verificados por el hecho de usar el compilador Rattle.

### ronin-lang: modelado y planificación experimental

RONIN puede servir para modelar sistemas finitos de recursos, comparar asignaciones y simular escenarios operativos. Su primer papel en la distro será una herramienta de análisis offline o de diagnóstico no privilegiada. No debe controlar el scheduler, OOM killer, red ni almacenamiento hasta que existan semánticas, garantías y pruebas específicas para esas interfaces.

### RONIN-INFERENCE-LAB

Es un proyecto independiente de inferencia de modelos. No debe confundirse con ronin-lang ni incluirse automáticamente en la imagen base. Una futura edición de IA podrá empaquetarlo como componente opcional, tras medir su consumo.

## 4.1 Procedencia y licencias

- **Rattle y AnTT:** tecnología derivada del upstream de Anthropic Rattle; se conservan atribuciones, avisos y licencia aplicable.
- **RONIN Core Rust:** derivado de `orbitalronin94/ronin-lang`; incluye parser, solver, simulador, diagnósticos, IR y CLI. El código conserva sus avisos MIT.
- **Python oracle:** implementación de referencia de ronin-lang, preservada solo para pruebas de conformidad; no se instala en la imagen.
- **Especificación RONIN 1.1:** documentación fuente con licencia documental independiente CC BY-NC-SA 4.0 + Cláusula Comercial Ronin. No se relicencia como código.
- **Builder Alpine, empaquetado APK, imagen UEFI, integración OpenRC, CI y trabajo de distribución:** desarrollo propio de Rattle Ronin en este repositorio, construido sobre Alpine y Linux upstream.

No existe una licencia única que deba presumirse para todos los directorios. Los archivos `LICENSE`, `NOTICE` y los avisos locales son la autoridad para cada componente.

## 5. Hitos con criterios de salida

### D0 — Prototipo arrancable

- imagen x86-64 UEFI que arranca en QEMU;
- kernel Linux upstream y rootfs musl;
- consola funcional y shell;
- red local básica;
- artefactos y configuración de build reproducibles.

**Estado actual:** existe un disco GPT/UEFI de laboratorio de 1 GiB. OVMF/QEMU ha demostrado montaje del root ext4, OpenRC, hostname, DHCP y prompt serie. RONIN Core se empaqueta como APK firmado y su CLI se ejecuta dentro del guest. La PR #24 está endureciendo C1 con 20 arranques independientes, evento ACPI, apagado iniciado por el guest y logs por ciclo.

**Salida:** 20 arranques consecutivos con prompt de login, hostname, DHCP, CLI RONIN dentro del guest y apagado ACPI que alcance `Power down`; logs/JSON archivados. No cuenta una orden `quit` del monitor QEMU.

### D1 — Sistema mínimo mantenible

- usuarios y permisos;
- gestión de servicios;
- almacenamiento persistente;
- reloj, certificados, DNS y logs;
- mecanismo de instalación y recuperación;
- actualización segura del sistema.

**Salida:** instalar en disco virtual, reiniciar, actualizar, reiniciar y recuperar una actualización fallida.

### D2 — Integración Ronin

- toolchain Rattle/AnTT empaquetada y versionada;
- CLI RONIN empaquetada de forma opcional;
- primer servicio o utilidad pequeña escrita en Rattle;
- pruebas funcionales, contratos, consumo de RAM y tiempo de arranque medidos.

**Salida:** la utilidad se construye de forma reproducible, supera las pruebas y funciona dentro de la imagen instalada.

### D3 — Distribución alfa

- repositorio firmado;
- política de versiones y actualizaciones;
- SBOM y procedencia de artefactos;
- documentación de instalación, recuperación y seguridad;
- pruebas de arranque y actualización en QEMU y hardware físico de referencia.

**Salida:** una persona externa puede instalar, actualizar, recuperar y verificar la imagen siguiendo la documentación.

## 6. Reglas de ingeniería

- No llamar «verificado» a un componente si no existe un teorema/prueba que cubra el artefacto y sus supuestos.
- No quitar pruebas, contratos o puertas de seguridad para ganar tiempo de compilación.
- Separar builds de desarrollo sin pruebas de los artefactos de release.
- Medir tiempo de build, RAM pico, tamaño de imagen, tiempo de arranque, consumo en reposo y latencia de actualización.
- Cada optimización debe compararse con una línea base bajo las mismas condiciones.
- Mantener la compatibilidad x86-64 como primer objetivo; ARM64 será un objetivo posterior, no una promesa.
- Mantener el sistema base pequeño; entornos gráficos, runtimes ML y herramientas pesadas serán extras.

## 7. Roadmap, benchmarks y checkpoints

El plan completo de ejecución, los gates de salida C0–C11, el scorecard frente a Alpine y el protocolo A/B reproducible están en [ROADMAP.md](ROADMAP.md). El roadmap es la fuente de verdad del estado de cada checkpoint; no se marcará ninguno como completado sin logs y artefactos.

## 8. Próximo trabajo: completar C1 y desbloquear C2

1. Terminar y revisar los cinco grupos de cuatro arranques QEMU/OVMF de la PR #24; no fusionar hasta que todos los ciclos pasen.
2. Auditar los logs y el JSON de cada ciclo: prompt serie, hostname, DHCP, marcador de RONIN Core, evento ACPI y `Power down`.
3. Cerrar los huecos de C1: usuario de primer arranque no privilegiado, apagado limpio adicional y reconstrucción reproducible.
4. Diseñar el primer arranque seguro sin contraseña predeterminada, sin desbloquear root y sin credenciales estáticas en la imagen.
5. Implementar persistencia y pruebas de reinicio antes de avanzar a instalador y recovery.
6. Completar la baseline Alpine equivalente con OpenRC y workloads comparables antes de afirmar mejoras de tamaño, memoria o arranque.

Cada paso tendrá un artefacto y una prueba. El disco actual es una imagen de laboratorio arrancable, no una ISO lista para instalar ni una release.

## 9. Android como posible objetivo de 1.0

Android se evaluará cuando la base Linux y RONIN Core estén estables. No se elige ahora una ruta ni se promete soporte:

- **Termux + proot, sin root:** rootfs Alpine como entorno de usuario, con límites de acceso a dispositivos impuestos por Android/proot.
- **chroot con root:** el mismo rootfs junto a Android con mayor acceso al kernel y a dispositivos, sujeto a compatibilidad y revisión de seguridad.

La decisión exigirá pruebas ARM64/ABI, almacenamiento, red, terminal, memoria, ciclo de vida en segundo plano y aceleradores en dispositivos reales. Una imagen x86-64 UEFI no arranca directamente en Android.

---

# English version

## Rattle Ronin — distribution architecture

**Status:** D0 has a laboratory GPT/UEFI disk that boots under OVMF/QEMU. There is no installable image or installer yet.

Rattle Ronin is intended to become a Linux distribution: a bootable, installable, updatable, and recoverable system. It is not merely the Rattle compiler or a renamed fork. Rattle, AnTT, and RONIN are components that must provide measurable value to the complete operating system. This document distinguishes implemented behavior from planned design.

### 1. What exists today

**In `orbitalronin94/rattle`:** Rattle is a Rust-like systems language with contracts and AnTT proofs; its compiler targets x86-64 Linux processes and links musl. The repository also contains formal models of x86 processors and Linux processes. These models do not constitute a custom kernel or a completed distribution. Rattle remains a research preview and is not audited as a production security foundation.

**In `orbitalronin94/ronin-lang`:** RONIN Runtime v0.1 includes a Python runtime, Rust core/CLI, parser, validation, solver, simulation, diagnostics, and JSON/CSV export. `ronin compile` currently emits validated JSON IR; the future native/WASM/C backends are not complete compilers. RONIN is not a kernel, init system, scheduler, or package manager.

### 2. Product definition

To qualify as a distribution, Rattle Ronin must provide:
1. Reproducible UEFI boot on x86-64 hardware and QEMU.
2. A usable system: root filesystem, PID 1, shell, users, networking, storage, certificates, logs, and basic tools.
3. Packages and authenticated updates, dependency resolution, rollback, and recovery.
4. Installation media, disk installation, first-run configuration, rescue, and documentation.
5. Maintainable builds, SBOM, package provenance, security notices, and boot/update tests.

A kernel that merely boots from an ISO is not a finished distribution.

### 3. First-version architecture

The adopted base is **Alpine Linux + musl + the upstream x86-64 Linux kernel**. D0 does not attempt to build a custom kernel: Rattle does not yet have a freestanding target, physical-hardware boot model, or the required assembly stubs. Alpine supplies a musl userland and the real `apk` package manager, allowing the project to focus on a maintainable bootable distribution. Rattle compatibility will be tested utility by utility; we will not assume that all Alpine userland can be compiled with Rattle.

**D0 target:** x86-64, UEFI/QEMU, upstream Linux kernel, Alpine/musl root filesystem, OpenRC services, and `apk`. The first deliverable is a reproducible lab image, not a production ISO. A custom package manager will not be built without evidence that apk cannot meet a real requirement.

| Layer | Initial implementation | Possible evolution |
|---|---|---|
| Firmware/boot | UEFI + maintained bootloader | measured boot and recovery |
| Kernel | upstream Linux x86-64 | formal extensions/models |
| Initramfs | minimal tools and root mount | integrity verification |
| PID 1/init | maintained existing init | declarative services/dependencies |
| Userland | musl, BusyBox, selected utilities | replace bounded tools with Rattle programs when viable |
| Packages | Alpine apk | signed Ronin repository and update policy |
| Security | unprivileged users, least privilege, verified updates | hardening, SBOM, reproducible builds |
| Ronin tools | Rattle compiler, AnTT, RONIN CLI | incrementally verified system tools |
| Experience | console, installer, documentation | optional desktop; not an MVP requirement |

### 4. Role of each project

**Rattle + AnTT — high-assurance systems tools.** The intended path is to compile a small utility as a normal Linux process, specify contracts and tests, verify the binary under the supported model, compare behavior/resources with the reference utility, and integrate it only after integration tests and security review. Using Rattle does not verify the Linux kernel, PID 1, bootloader, or entire distribution.

**ronin-lang — experimental modelling and planning.** RONIN can model finite resource systems, compare allocations, and simulate operational scenarios. Its initial distribution role is an optional unprivileged offline-analysis/diagnostic tool. It must not control the scheduler, OOM killer, networking, or storage without interface-specific semantics, guarantees, and tests.

**RONIN-INFERENCE-LAB** is a separate model-inference project. It must not be confused with ronin-lang or included in the base image by default. A future AI edition may package it optionally after resource measurements.

### 4.1 Component provenance and licensing

- **Rattle and AnTT:** technology derived from the upstream Anthropic Rattle project; applicable attribution, notices, and licenses are retained.
- **RONIN Core Rust:** derived from `orbitalronin94/ronin-lang`; includes parser, solver, simulator, diagnostics, IR, and CLI. Its code retains the applicable MIT notices.
- **Python oracle:** the ronin-lang reference implementation, preserved for conformance tests only; it is not installed in the image.
- **RONIN 1.1 specification:** source documentation under its separate CC BY-NC-SA 4.0 + Ronin Commercial Clause license. It is not relicensed as code.
- **Alpine builder, APK packaging, UEFI image, OpenRC integration, CI, and distribution engineering:** Rattle Ronin work developed in this repository on top of Alpine and upstream Linux.

Do not assume one license applies to every directory. Each component's `LICENSE`, `NOTICE`, and local notices are authoritative.

### 5. Milestones and exit criteria

**D0 — Bootable prototype:** reproducible x86-64 UEFI image, upstream Linux, musl rootfs, console/shell, basic networking, and archived build artifacts. The current 1 GiB GPT/UEFI lab disk has booted under OVMF/QEMU, mounted ext4 by UUID, started OpenRC, obtained DHCP, and reached the serial login prompt. RONIN Core is packaged as a signed APK and its CLI executes inside the guest. PR #24 is hardening C1 with 20 independent boots, ACPI events, guest-initiated shutdown, and per-cycle evidence.

**D0 acceptance:** 20 consecutive boots with serial login prompt, hostname, DHCP, guest-side RONIN CLI execution, and ACPI-initiated shutdown reaching `Power down`; archive logs and JSON for every cycle. A QEMU monitor `quit` does not count.

**D1 — Maintainable minimum system:** users and permissions, service management, persistent storage, clock/certificates/DNS/logs, installation/recovery, and safe updates. Acceptance requires install/reboot/update/reboot and recovery from a failed update.

**D2 — Ronin integration:** packaged/versioned Rattle/AnTT toolchain, optional RONIN CLI, one small Rattle utility/service, and measured functional tests/contracts/RAM/boot impact. Acceptance requires reproducible builds, passing tests, and operation inside an installed image.

**D3 — Alpha distribution:** signed repository, version/update policy, SBOM and artifact provenance, install/recovery/security documentation, and QEMU plus reference-hardware boot/update tests. An external user must be able to install, update, recover, and verify the image using the documentation.

### 6. Engineering rules

- Never call a component “verified” unless a proof/test covers the artifact and its assumptions.
- Do not remove tests, contracts, or security gates to speed up compilation.
- Keep untested development builds separate from release artifacts.
- Measure build time, peak RAM, image size, boot time, idle use, and update latency.
- Compare every optimization against a baseline under identical conditions.
- x86-64 is the first target; ARM64 is future work, not a current promise.
- Keep the base system small; graphical environments, ML runtimes, and heavy tools remain optional.

### 7. Roadmap and benchmarks

The complete C0–C11 plan, exit gates, Alpine scorecard, and reproducible A/B protocol are in [ROADMAP.md](ROADMAP.md). That file is the source of truth for checkpoint status; no checkpoint is complete without logs and artifacts.

### 8. Next work: finish C1 and unblock C2

1. Complete and review all five groups of four QEMU/OVMF boots in PR #24; do not merge until every cycle passes.
2. Audit each cycle's logs and JSON: serial prompt, hostname, DHCP, RONIN marker, ACPI event, and `Power down`.
3. Close the remaining C1 gaps: a non-root first-boot user, clean shutdown validation, and reproducible rebuild.
4. Design secure first boot without a default password, without unlocking root, and without static credentials in the image.
5. Implement persistence and reboot tests before moving to installer/recovery.
6. Complete an equivalent Alpine/OpenRC baseline before claiming improvements in image size, memory, or boot time.

The current disk is a bootable lab image, not install media or a release. Every step requires a test and an artifact.

### 9. Android as a possible 1.0 target

Android will be evaluated only after the Linux base and RONIN Core are stable. No deployment route is selected and no support is promised yet:

- **Termux + proot, no root:** run the Alpine rootfs as a user-space environment, with device access limited by Android/proot.
- **Rooted chroot:** run the same rootfs alongside Android with broader kernel/device access, subject to compatibility and a security review.

The decision requires real-device tests for ARM64/ABI, storage, networking, terminal use, memory, background lifecycle, and accelerators. An x86-64 UEFI image does not boot directly on Android.

