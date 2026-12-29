# Rattle Ronin — roadmap empírico de la distribución / Evidence-driven distribution roadmap

**Última actualización / Last updated: 2026-12-26**

Este documento es la fuente de verdad del estado de los checkpoints de la distribución. El README raíz resume este roadmap. Cada avance debe actualizar ambos documentos en el mismo cambio y enlazar pruebas y artefactos reales.

This document is the source of truth for distribution checkpoint status. The root README summarizes this roadmap. Every advancement must update both documents in the same change and link actual tests and artifacts.

## 0. Reglas de evidencia y comparación / Evidence and comparison rules

Rattle Ronin mantiene dos líneas independientes:

Rattle Ronin maintains two independent tracks:

- **A — Rattle upstream vs Rattle Ronin:** compilador, toolchain, builds, pruebas, verificación e integración de ronin-lang. / Compiler, toolchain, builds, tests, verification, and ronin-lang integration.
- **B — Rattle Ronin vs Alpine:** distribución Linux completa, con funciones equivalentes y configuración declarada. / Complete Linux distribution, with equivalent features and declared configuration.

Nunca se mezclarán resultados de A y B. / Results from A and B must never be mixed.

### 0.1 Protocolo reproducible / Reproducible protocol

1. Fijar commits, versiones, imágenes, dependencias, configuración y comandos. / Pin commits, versions, images, dependencies, configuration, and commands.
2. Ejecutar las variantes bajo la misma máquina, arquitectura, límites y workload. / Run variants on the same machine, architecture, limits, and workload.
3. Alternar el orden A/B y usar al menos diez parejas para comparaciones de rendimiento cuando sea viable. / Alternate A/B order and use at least ten pairs for performance comparisons where practical.
4. Publicar muestras individuales, mediana, p95, dispersión, wins/ties/losses y JSON bruto. / Publish individual samples, median, p95, spread, wins/ties/losses, and raw JSON.
5. Conservar logs, artefactos, manifiestos, hashes y limitaciones. / Retain logs, artifacts, manifests, hashes, and limitations.
6. No confundir create/start/stop de contenedor con arranque de firmware, kernel o sistema completo. / Do not confuse container create/start/stop with firmware, kernel, or full-system boot.
7. Si la diferencia cabe en el ruido, es empate. Si una optimización degrada seguridad, compatibilidad o recuperación, se rechaza. / If the difference is within noise, it is a tie. Reject optimizations that degrade security, compatibility, or recovery.

### 0.2 Scorecard permanente / Permanent scorecard

| Dimensión / Dimension | Evidencia requerida / Required evidence |
|---|---|
| Arranque / Boot | Firmware a login, servicios listos y apagado limpio / Firmware-to-login, ready services, and clean shutdown |
| Rendimiento / Performance | Latencia y throughput en workloads representativos / Latency and throughput on representative workloads |
| Memoria / Memory | Reposo y pico bajo carga / Idle and workload peak |
| Tamaño / Size | Imagen, rootfs instalado, paquetes y dependencias / Image, installed rootfs, packages, and dependencies |
| Actualizaciones / Updates | Firma, tiempo, interrupción y rollback / Signing, time, interruption, and rollback |
| Seguridad / Security | CVE, hardening, permisos y cadena de suministro / CVEs, hardening, permissions, and supply chain |
| Fiabilidad / Reliability | Arranques, servicios, persistencia y recuperación / Boots, services, persistence, and recovery |
| Reproducibilidad / Reproducibility | Fuentes, hashes y builds repetibles / Sources, hashes, and repeatable builds |
| Compatibilidad / Compatibility | Hardware y periféricos probados / Tested hardware and peripherals |
| Mantenimiento / Maintenance | Coste de rebuild, actualización e incidencias / Rebuild, update, and incident-handling cost |

### 0.3 Puertas de calidad / Non-negotiable quality gates

- No declarar un checkpoint completo por tener solo documentación. / Documentation alone never completes a checkpoint.
- No fusionar una matriz de fiabilidad si falta una sola condición de aceptación. / Do not merge a reliability matrix while any acceptance condition is missing.
- No afirmar seguridad, compatibilidad o rendimiento global a partir de un smoke test. / Do not claim global security, compatibility, or performance from a smoke test.
- Mantener rollback sencillo y evidencia reproducible para cada cambio experimental. / Keep experimental changes reversible and evidence reproducible.

## 1. Checkpoints / Checkpoints

### C0 — Inventario y baseline de Alpine / Alpine inventory and baseline

**Objetivo / Goal:** fijar una referencia upstream medible antes de atribuir mejoras a Rattle Ronin. / Establish a measurable upstream reference before attributing improvements to Rattle Ronin.

**Trabajo / Work:**
- Inventario de paquetes, servicios, kernel, libc, almacenamiento y configuración. / Inventory packages, services, kernel, libc, storage, and configuration.
- Baseline de contenedor, rootfs, UEFI/OVMF y perfiles de sistema. / Container, rootfs, UEFI/OVMF, and system-profile baselines.
- Registrar host, versiones, límites y artefactos. / Record host, versions, limits, and artifacts.

**Aceptación / Acceptance:** baselines repetibles, protocolos públicos y limitaciones declaradas. / Repeatable baselines, public protocols, and stated limitations.

**Estado / Status: PARCIAL / PARTIAL.** Alpine 3.25.1 container baseline de diez muestras y smoke UEFI/OVMF upstream pasan. Falta baseline equivalente con OpenRC y perfiles adicionales. / The ten-sample Alpine 3.25.1 container baseline and upstream UEFI/OVMF smoke test pass. Equivalent OpenRC and additional system-profile baselines remain.

### C1 — D0: primera imagen que arranca / First bootable image

**Objetivo / Goal:** producir una imagen GPT/UEFI de laboratorio que arranque repetidamente y se apague limpiamente. / Produce a GPT/UEFI laboratory image that boots repeatedly and shuts down cleanly.

**Trabajo / Work:**
- Rootfs Alpine 3.25/musl con OpenRC, apk, kernel virt e initramfs. / Alpine 3.25/musl rootfs with OpenRC, apk, virt kernel, and initramfs.
- Disco GPT con ESP FAT32, GRUB EFI y partición root ext4. / GPT disk with FAT32 ESP, GRUB EFI, and ext4 root partition.
- Hostname, consola serie, DHCP y ejecución del smoke test RONIN Core dentro del guest. / Hostname, serial console, DHCP, and RONIN Core smoke test inside the guest.
- Matriz de 20 ciclos independientes: cinco grupos por cuatro ciclos. Cada ciclo debe demostrar login, DHCP, CLI RONIN, evento ACPI, marcador del handler, Power down del kernel y salida limpia de QEMU. / Matrix of 20 independent cycles: five groups of four. Each cycle must demonstrate login, DHCP, RONIN CLI, ACPI event, handler marker, kernel Power down, and clean QEMU exit.
- Diagnóstico evtest no invasivo del dispositivo Power Button y trazas HMP de QEMU para distinguir evento ausente, evento no procesado y fallo del handler. / Non-invasive evtest diagnostics for the Power Button device and QEMU HMP traces to distinguish a missing event, an unprocessed event, and a handler failure.

**Aceptación / Acceptance:** 20/20 ciclos completos con evidencia serial/JSON; root sigue bloqueado; sin credenciales por defecto; no contar un quit del monitor como apagado limpio. / 20/20 complete cycles with serial/JSON evidence; root remains locked; no default credentials; a monitor quit does not count as clean shutdown.

**Estado / Status: 20/20 CICLOS COMPLETOS; C1 SUPERADO / 20/20 CYCLES COMPLETE; C1 PASSED.** El run [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297), sobre el HEAD exacto de la PR #24 (`42c35716bad481dda39d5d2bd8a7bb8ec3d1e053`), terminó con éxito: los cinco grupos completaron 4/4 ciclos. Los cinco JSON de evidencia confirman UEFI/OVMF, GPT, login/hostname, DHCP, ejecución de RONIN Core, handler ACPI, marcador `RONIN_ACPI_POWER_EVENT`, `Power down` del kernel y apagado limpio en cada ciclo. Los 20 logs serie individuales confirman los marcadores de login, ACPI y apagado. Mediana observada de arranque hasta la prueba de login: 59,887 s (rango 42,020–71,119 s); mediana de apagado: 5,880 s (rango 5,186–7,613 s), bajo QEMU/TCG en CI; no son tiempos de hardware físico. Todos los ocho check-runs del commit probado terminaron SUCCESS. / Run [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297), on the exact PR #24 HEAD (`42c35716bad481dda39d5d2bd8a7bb8ec3d1d053`), completed successfully: all five groups passed 4/4 cycles. All five evidence JSON files confirm UEFI/OVMF, GPT, login/hostname, DHCP, RONIN Core execution, ACPI handler, `RONIN_ACPI_POWER_EVENT` marker, kernel `Power down`, and clean shutdown on every cycle. The 20 individual serial logs confirm login, ACPI, and shutdown markers. Observed median boot-to-login-test time: 59.887 s (range 42.020–71.119 s); median shutdown: 5.880 s (range 5.186–7.613 s), under QEMU/TCG in CI; these are not physical-hardware timings. All eight check runs for the tested commit concluded SUCCESS.

## C2 — Sistema mínimo utilizable / Usable minimal system

**Objetivo / Goal:** crear un primer arranque seguro y un sistema utilizable sin iniciar sesión como root. / Provide a secure first boot and a usable system without logging in as root.

**Trabajo / Work:**
- Wrapper root-owned en ttyS0; crea usuario local de forma interactiva y después ejecuta getty. / Root-owned ttyS0 wrapper; creates the local user interactively and then execs getty.
- Root permanece bloqueado; OpenDoas usa `permit :wheel as root`, sin `nopass` ni `persist`; configuración root:root 0400. / Root remains locked; OpenDoas uses `permit :wheel as root`, without `nopass` or `persist`; configuration is root:root mode 0400.
- Marcador versionado y atómico en `/var/lib/rattle-ronin`; validación de cuenta, permisos y persistencia; drop-ins doas rechazados. / Versioned atomic marker in `/var/lib/rattle-ronin`; account, permissions, and persistence validation; doas drop-ins rejected.
- Recuperación idempotente tras interrupción y modo de reparación para marcador manipulado. / Idempotent interrupted-setup recovery and repair mode for a tampered marker.
- Sin SSH habilitado ni credenciales predeterminadas. / No enabled SSH or default credentials.

**Aceptación / Acceptance:** login no-root, elevación autenticada, ausencia de contraseña en logs, persistencia en reinicio y pruebas de interrupción/manipulación del marcador. / Non-root login, authenticated elevation, no password in logs, reboot persistence, and interrupted-setup/marker-tampering tests.

**Evidencia / Evidence:** run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003), commit `7d1ed43824804cda9006f2af0cad7ca826d152ec`; cinco grupos × cuatro ciclos = **20/20 PASS**. Cinco primeros arranques provisionaron usuario; 15 reinicios omitieron el asistente. Los 20 ciclos pasaron DHCP, RONIN Core, login no-root, doas autenticado, no-echo y apagado ACPI limpio. El harness unitario pasó validación de nombres, interrupción/reanudación y marcador manipulado. Mediana boot-to-login-test 64,380 s; mediana shutdown 6,000 s (QEMU/TCG, no hardware físico). / Run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003), commit `7d1ed43824804cda9006f2af0cad7ca826d152ec`; five groups × four cycles = **20/20 PASS**. Five first boots provisioned a user; 15 reboots bypassed the wizard. All 20 cycles passed DHCP, RONIN Core, non-root login, authenticated doas, no-echo, and clean ACPI shutdown. The unit harness passed username validation, interrupted-setup/resume, and tampered-marker checks. Median boot-to-login-test 64.380 s; median shutdown 6.000 s (QEMU/TCG, not physical hardware).

**Estado / Status: VALIDADO EN PR #30; REVISIÓN Y MERGE PENDIENTES / VALIDATED IN PR #30; REVIEW AND MERGE PENDING.**

### C3 — Instalador y recuperación / Installer and recovery

**Objetivo / Goal:** instalar en hardware o VM y recuperar un sistema dañado. / Install on hardware or a VM and recover a damaged system.

**Trabajo / Work:** particionado seguro, detección de destino, confirmación destructiva, instalación de bootloader, modo rescate, backup y restauración. / Safe partitioning, target detection, destructive-operation confirmation, bootloader installation, rescue mode, backup, and restore.

**Aceptación / Acceptance:** instalación limpia y recuperación demostradas en VM y hardware de prueba; sin tocar discos no seleccionados. / Clean installation and recovery demonstrated in a VM and test hardware; no unselected disk may be modified.

**Estado / Status: DISEÑO EN PR #31; INVENTARIO READ-ONLY EN PR #32; INSTALADOR PENDIENTE / DESIGN IN PR #31; READ-ONLY INVENTORY IN PR #32; INSTALLER PENDING.** El prototipo enumera discos, particiones, montajes, swap y backing de root/boot; el run histórico [50488003053](https://github.com/orbitalronin94/rattle/actions/runs/50488003053) validó una revisión anterior con siete tests; el HEAD actual define 15 tests y aún no tiene CI exact-head. El inventario falla de forma cerrada si `/proc/swaps` no se puede leer o su cabecera/filas son inválidas. No selecciona destino ni escribe discos. / The prototype inventories disks, partitions, mounts, swap, and root/boot backing; historical run [50488003053](https://github.com/orbitalronin94/rattle/actions/runs/50488003053) validated an earlier revision with seven tests; the current HEAD defines 15 tests and has no exact-head CI yet. The inventory fails closed if `/proc/swaps` is unreadable or its header/rows are invalid. It selects no target and writes no disks. Ver [C3-INSTALLER-RECOVERY.md](C3-INSTALLER-RECOVERY.md). / See [C3-INSTALLER-RECOVERY.md](C3-INSTALLER-RECOVERY.md).

### C4 — Actualizaciones seguras y rollback / Safe updates and rollback

**Objetivo / Goal:** actualizar con integridad y volver a un estado funcional tras un fallo. / Update with integrity and return to a working state after failure.

**Trabajo / Work:** repositorios firmados, versiones fijadas, transacciones, snapshots o mecanismo equivalente, actualización interrumpida y rollback. / Signed repositories, pinned versions, transactions, snapshots or equivalent mechanism, interrupted-update tests, and rollback.

**Aceptación / Acceptance:** actualización autenticada y rollback probado tras interrupción inducida. / Authenticated update and rollback proven after an induced interruption.

**Estado / Status: DISEÑO EN PR #31; INVENTARIO READ-ONLY EN PR #32; INSTALADOR PENDIENTE / DESIGN IN PR #31; READ-ONLY INVENTORY IN PR #32; INSTALLER PENDING.** El prototipo enumera discos, particiones, montajes, swap de bloque y backing de swapfiles, y resuelve dispositivos mapper; el run histórico [50488003053](https://github.com/orbitalronin94/rattle/actions/runs/50488003053) validó una revisión anterior con siete tests; el HEAD actual define 15 tests y aún no tiene CI exact-head. No selecciona destino ni escribe discos. / The prototype inventories disks, partitions, mounts, block swap and swap-file backing, and resolves mapper devices; historical run [50488003053](https://github.com/orbitalronin94/rattle/actions/runs/50488003053) validated an earlier revision with seven tests; the current HEAD defines 15 tests and has no exact-head CI yet. It selects no target and writes no disks. Ver [C3-INSTALLER-RECOVERY.md](C3-INSTALLER-RECOVERY.md). / See [C3-INSTALLER-RECOVERY.md](C3-INSTALLER-RECOVERY.md).

### C5 — Seguridad y cadena de suministro / Security and supply chain

**Objetivo / Goal:** poder auditar qué se construyó, con qué fuentes y qué permisos. / Make it possible to audit what was built, from which sources, and with which permissions.

**Trabajo / Work:** SBOM, hashes, procedencia, claves y rotación, permisos, CVE, hardening y política de divulgación. / SBOM, hashes, provenance, keys and rotation, permissions, CVEs, hardening, and disclosure policy.

**Aceptación / Acceptance:** artefactos verificables, secretos fuera del rootfs, política de actualización de seguridad y excepciones documentadas. / Verifiable artifacts, secrets excluded from rootfs, security-update policy, and documented exceptions.

**Estado / Status: THREAT MODEL INICIAL EN PR #31; CONTROLES PENDIENTES / INITIAL THREAT MODEL IN PR #31; CONTROLS PENDING.** Existen checksums y firma efímera del APK en CI; todavía no equivalen a una cadena de suministro de release. Ver [C5-SECURITY-THREAT-MODEL.md](C5-SECURITY-THREAT-MODEL.md). / CI produces checksums and an ephemeral APK signature; this is not yet a release-grade supply chain. See [C5-SECURITY-THREAT-MODEL.md](C5-SECURITY-THREAT-MODEL.md).

### C6 — Integración Rattle + AnTT / Rattle + AnTT integration

**Objetivo / Goal:** integrar herramientas formales de forma acotada y con garantías explícitas. / Integrate formal tools within bounded scopes and explicit guarantees.

**Trabajo / Work:** fijar versiones, probar toolchain, documentar trusted base, ejecutar ejemplos y delimitar qué se verifica y qué no. / Pin versions, test the toolchain, document the trusted base, run examples, and define exactly what is and is not verified.

**Aceptación / Acceptance:** builds reproducibles, pruebas de regresión y claims limitados a las obligaciones realmente comprobadas. / Reproducible builds, regression tests, and claims limited to obligations actually checked.

**Estado / Status: PENDIENTE / PENDING.** El fork y la documentación existen; falta una integración de distro con garantías de extremo a extremo. / The fork and documentation exist; end-to-end distribution integration guarantees remain.

### C7 — RONIN Core como herramienta / RONIN Core as a system tool

**Objetivo / Goal:** distribuir una herramienta útil de modelado de sistemas finitos, sin convertirla en dependencia crítica del arranque. / Ship a useful finite-system modelling tool without making it a boot-critical dependency.

**Trabajo / Work:** runtime Rust, parser/solver/simulator/IR/CLI, paquete APK, fixtures, paridad con oracle Python y casos de uso reales. / Rust runtime, parser/solver/simulator/IR/CLI, APK package, fixtures, Python-oracle parity, and real use cases.

**Aceptación / Acceptance:** suite funcional, paquete verificable, documentación y límites matemáticos explícitos. / Functional suite, verifiable package, documentation, and explicit mathematical limits.

**Estado / Status: PARCIAL / PARTIAL.** Runtime Rust integrado; pruebas de paridad de solver, parser, IR y simulación pasan; APK firmado instalado en rootfs y CLI ejecutado en guest. Falta suite funcional más amplia dentro de la imagen. / Rust runtime integrated; solver, parser, IR, and simulation parity tests pass; signed APK installed in rootfs and CLI executed in guest. A broader functional suite inside the image remains.

### C8 — Rendimiento y huella / Performance and footprint tournament

**Objetivo / Goal:** mejorar el sistema completo sin ocultar costes ni comparar imágenes no equivalentes como si lo fueran. / Improve the complete system without hiding costs or treating non-equivalent images as equivalent.

**Trabajo / Work:** A/B pareado con Alpine equivalente; medir boot, memoria, latencia, throughput, tamaño y coste de mantenimiento; torneo de hipótesis individuales y combinaciones. / Paired A/B against equivalent Alpine; measure boot, memory, latency, throughput, size, and maintenance cost; tournament individual hypotheses and combinations.

**Aceptación / Acceptance:** mejoras repetibles en al menos tres workloads de alto valor, sin regresiones en puertas de calidad; publicar también pérdidas. / Repeatable improvements on at least three high-value workloads, with no quality-gate regressions; publish losses too.

**Estado / Status: PENDIENTE / PENDING.** El benchmark Docker más reciente es diagnóstico limitado, no una victoria de rendimiento. Run [50486091982](https://github.com/orbitalronin94/rattle/actions/runs/50486091982): diez parejas; mediana independiente Alpine 423,379 ms y Rattle 541,905 ms; speedup pareado Rattle/Alpine 0,9075; Rattle ganó 4 parejas y Alpine 6. p95 Alpine 9.649,135 ms (outlier frío) y Rattle 915,719 ms. Imágenes no equivalentes: 3,88 MB vs 63,50 MB; 16 vs 44 paquetes; 8.888 vs 81.912 KiB de rootfs. Solo mide ciclo Docker, no boot UEFI ni rendimiento global. / The latest Docker benchmark is limited diagnostic evidence, not a performance win. Run [50486091982](https://github.com/orbitalronin94/rattle/actions/runs/50486091982): ten pairs; independent Alpine median 423.379 ms and Rattle 541.905 ms; paired Rattle/Alpine speedup 0.9075; Rattle won 4 pairs and Alpine 6. p95 Alpine 9,649.135 ms (cold-start outlier) and Rattle 915.719 ms. Images are not equivalent: 3.88 MB vs 63.50 MB; 16 vs 44 packages; 8,888 vs 81,912 KiB rootfs. This measures Docker lifecycle only, not UEFI boot or overall performance.

### C9 — Compatibilidad y hardware real / Real hardware and compatibility

**Objetivo / Goal:** salir de QEMU y definir una matriz real de hardware soportado. / Move beyond QEMU and define a real supported-hardware matrix.

**Trabajo / Work:** dos o más perfiles x86-64; UEFI/BIOS cuando proceda, NVMe/SATA, USB, Ethernet/Wi-Fi, GPU básica, suspensión y reanudación si se soportan. / Two or more x86-64 profiles; UEFI/BIOS where applicable, NVMe/SATA, USB, Ethernet/Wi-Fi, basic GPU, and suspend/resume if supported.

**Aceptación / Acceptance:** matriz pública PASS/FAIL/NOT TESTED; no extrapolar desde un único equipo. / Public PASS/FAIL/NOT TESTED matrix; no extrapolation from a single machine.

**Estado / Status: PENDIENTE / PENDING.**

### C10 — Beta pública / Public beta

**Objetivo / Goal:** permitir pruebas externas con canales, soporte y comunicación claros. / Enable external testing with clear channels, support, and communication.

**Trabajo / Work:** stable/testing, notas de versión, migración, diagnóstico voluntario, bug tracker, documentación y releases firmadas. / Stable/testing channels, release notes, migration, opt-in diagnostics, bug tracking, documentation, and signed releases.

**Aceptación / Acceptance:** ciclo beta sin bugs bloqueantes abiertos, actualización y rollback validados, releases firmadas. / Beta cycle with no open blocking bugs, validated update and rollback, and signed releases.

**Estado / Status: PENDIENTE / PENDING.**

### C11 — 1.0: distribución mantenible / Maintainable distribution

**Objetivo / Goal:** declarar Rattle Ronin una distro mantenible, no un experimento. / Declare Rattle Ronin a maintainable distribution, not an experiment.

**Gate de salida / Release gate:**
- Instalación limpia y recuperación documentadas. / Documented clean installation and recovery.
- Actualización firmada y rollback demostrado. / Signed update and demonstrated rollback.
- Hardware soportado definido y probado. / Supported hardware defined and tested.
- SBOM, procedencia y política de seguridad. / SBOM, provenance, and security policy.
- Builds y pruebas automatizadas. / Automated builds and tests.
- Herramientas Rattle integradas con alcance de verificación explícito. / Rattle tools integrated with explicit verification scope.
- Comparación pública con Alpine y publicación de resultados negativos. / Public comparison with Alpine and publication of negative results.
- Ningún fallo crítico conocido sin mitigación. / No known critical issue without mitigation.
- Proceso real de mantenimiento y publicación. / Real maintenance and release process.

**Estado / Status: PENDIENTE / PENDING.**

## 1.1 Android como objetivo opcional de v1 / Android as an optional v1 target

**Visión / Vision.** La meta es ofrecer en v1 un entorno Linux de usuario ARM64 utilizable desde Android, manteniendo Android como sistema anfitrión. No es una ROM, no reemplaza el kernel Android y no arranca directamente la imagen x86-64/UEFI de escritorio. / The v1 goal is to provide an ARM64 Linux user-space environment usable from Android while keeping Android as the host system. It is not a ROM, does not replace the Android kernel, and does not directly boot the desktop x86-64/UEFI image.

**Ruta candidata A — Termux + proot, sin root / Candidate route A — Termux + proot, no root.** Menor fricción y riesgo; ejecutar Alpine/musl y herramientas RONIN en espacio de usuario. Limitaciones: aislamiento y acceso a dispositivos mediados por Android/proot; no hay init/boot independiente ni equivalencia con una distro instalada. / Lower friction and risk; run Alpine/musl and RONIN tools in user space. Limitations: isolation and device access are mediated by Android/proot; there is no independent init/boot or equivalence to an installed distribution.

**Ruta candidata B — chroot con root / Candidate route B — rooted chroot.** Más control sobre filesystem, procesos y dispositivos en equipos rooteados; exige permisos, compatibilidad, hardening y mantenimiento específicos. Aumenta el riesgo y no será predeterminada sin pruebas. / More control over filesystem, processes, and devices on rooted devices; requires dedicated permissions, compatibility, hardening, and maintenance work. It increases risk and will not be the default without testing.

**Decisión / Decision.** Aplazada. No se elige entre A y B hasta probar ambas en hardware real. / Deferred. No choice between A and B until both have been tested on real hardware.

**Gates Android / Android gates:**
- ABI y arquitectura ARM64; toolchain y paquetes nativos. / ARM64 architecture and ABI; native toolchain and packages.
- Almacenamiento, permisos, red y terminal. / Storage, permissions, networking, and terminal.
- Memoria, límites térmicos y ciclo de vida en segundo plano. / Memory, thermal limits, and background lifecycle.
- Compatibilidad de servicios y procesos con el host Android. / Service and process compatibility with the Android host.
- Aislamiento, seguridad y modelo de actualización. / Isolation, security, and update model.
- Acceso a aceleradores solo si existe API y hardware compatible; no prometer GPU/NPU antes de medir. / Accelerator access only where compatible hardware and APIs exist; do not promise GPU/NPU support before measurement.

**Estado / Status: OBJETIVO FUTURO, NO IMPLEMENTADO / FUTURE TARGET, NOT IMPLEMENTED.** Android no bloquea el trabajo x86-64 actual; se abordará tras estabilizar la base Linux y el runtime. / Android does not block current x86-64 work; it will be addressed after the Linux base and runtime are stable.

## 1.2 Plan de ejecución C2–C11 / C2–C11 execution plan

Este plan prepara el trabajo posterior a C1 sin adelantar implementaciones que dependan de un arranque estable. Los diseños y auditorías pueden prepararse en paralelo; los cambios sobre rootfs, imagen o servicios quedan sujetos a sus gates. / This plan prepares work after C1 without starting implementations that depend on a stable boot path. Designs and audits may be prepared in parallel; changes to the rootfs, image, or services remain gated.

### Orden y dependencias / Order and dependencies

| Orden | Checkpoint | Dependencia principal | Estrategia |
|---|---|---|---|
| 1 | C2 — usuario y sistema mínimo / user and minimal system | C1 cerrado | **PASS 20/20 en PR #30**; revisión/merge pendientes. |
| 2 | C5 — seguridad base / baseline security | Trabajo transversal en curso; acompaña C3/C4 | Threat model, SBOM, claves, permisos y política de vulnerabilidades desde el principio. |
| 3 | C3 — instalación y recuperación / installer and recovery | **C2 validado** | Siguiente gate: diseñar instalación sobre particiones explícitas y recuperación verificable. |
| 4 | C4 — actualización y rollback / updates and rollback | C3 particionado/estado estable; C5 firmas | Añadir transacciones y rollback antes de beta. |
| 5 | C6 — Rattle + AnTT | toolchain fijado | Integración incremental, aislada del camino crítico de arranque. |
| 6 | C7 — RONIN Core | C2 usable; packaging C5 | Ampliar casos funcionales y documentación de límites. |
| 7 | C8 — rendimiento | perfiles equivalentes de C2/C3 | Benchmark pareado del sistema con perfiles funcionalmente equivalentes. |
| 8 | C9 — hardware real | C2/C3/C4 suficientemente estables | Matriz de dispositivos y compatibilidad real. |
| 9 | C10 — beta pública | C3/C4/C5/C7/C9 gates | Canal testing, releases firmadas y soporte de incidencias. |
| 10 | C11 — 1.0 | Todos los gates anteriores | Declaración de mantenimiento y política de releases. |

C5 continúa como trabajo transversal: no se pospone hasta el final. C6 y C7 pueden avanzar en ramas separadas siempre que no introduzcan dependencias críticas ni retrasen C3. Android v1 permanece como línea opcional posterior a la estabilización ARM64; no forma parte del gate x86-64 de 1.0 salvo que se decida expresamente. / C5 continues as cross-cutting work; it is not deferred until the end. C6 and C7 may progress on separate branches as long as they introduce no critical dependencies and do not delay C3. Android v1 remains an optional track after ARM64 stabilisation; it is not part of the x86-64 1.0 gate unless explicitly decided.

### C2 — implementación por incrementos / implementation increments

1. **C2-A: identidad y primer arranque / identity and first boot.** Crear usuario interactivo; contraseña sin eco; no registrar secretos; bloquear login root; marker de estado atómico y root-owned. / Create an interactive user; disable password echo; never log secrets; keep root login locked; use an atomic, root-owned state marker.
2. **C2-B: privilegios / privileges.** Implementado: OpenDoas con `permit :wheel as root`, sin `nopass` ni `persist`, configuración root:root 0400 y sin drop-ins. / Implemented: OpenDoas with `permit :wheel as root`, without `nopass` or `persist`, root:root mode 0400, and no drop-ins.
3. **C2-C: recuperación / recovery.** Reanudar o reiniciar de forma segura tras corte de energía, marker ausente/corrupto o contraseña no establecida. / Safely resume or restart after power loss, missing/corrupt marker, or incomplete password setup.
4. **C2-D: integración / integration.** Primer login no-root, shell, red, almacenamiento persistente, reinicio y permisos. / Non-root first login, shell, networking, persistent storage, reboot, and permissions.

**Gate C2: PASS en run 50486092003 (20/20).** Los tests unitarios y QEMU cubren usuario no-root, autenticación administrativa, secretos ausentes de logs, repetición idempotente, interrupción/recuperación y root bloqueado. / **C2 gate: PASS in run 50486092003 (20/20).** Unit and QEMU tests cover non-root user, authenticated administration, no secrets in logs, idempotent reruns, interruption/recovery, and locked root.

### C3–C5 — base instalable, recuperable y actualizable / installable, recoverable, updatable foundation

- **C3-A:** especificación de disco y particiones; detectar destino y exigir confirmación inequívoca antes de cualquier escritura destructiva. / Specify disk layout and partitions; detect the target and require explicit confirmation before destructive writes.
- **C3-B:** instalación reproducible en disco virtual vacío, validación de bootloader/UUID/fstab y primer arranque. / Reproducible installation to a blank virtual disk; validate bootloader, UUIDs, fstab, and first boot.
- **C3-C:** modo rescue independiente del sistema instalado; backup/restore con checksums y ensayo de disco dañado. / Rescue mode independent of the installed system; checksum-verified backup/restore and damaged-disk drill.
- **C4-A:** repositorio firmado, claves de confianza y rotación documentada; versiones y dependencias fijadas. / Signed repository, trust keys and documented rotation; pinned versions and dependencies.
- **C4-B:** transacción de actualización con estado previo recuperable; simular corte durante descarga, instalación y reinicio. / Transactional update with recoverable previous state; simulate power loss during download, installation, and reboot.
- **C4-C:** rollback probado desde fallo de arranque y desde sistema arrancado; no declarar atomicidad sin evidencia. / Prove rollback from both boot failure and a running system; do not claim atomicity without evidence.
- **C5-A:** SBOM por artefacto, hashes, procedencia de fuentes, licencias y versiones. / Per-artifact SBOM, hashes, source provenance, licenses, and versions.
- **C5-B:** separar claves de CI, firma de release y claves del sistema; definir rotación y revocación. / Separate CI keys, release-signing keys, and system keys; define rotation and revocation.
- **C5-C:** threat model, permisos por servicio, superficie de red, política CVE y proceso de divulgación. / Threat model, per-service permissions, network attack surface, CVE policy, and disclosure process.

**Gates C3–C5:** instalación nunca escribe fuera del destino confirmado; rescate restaura datos verificables; actualizaciones autenticadas sobreviven a interrupciones o revierten; artefactos tienen SBOM/procedencia y no contienen secretos. / **C3–C5 gates:** installer never writes outside the confirmed target; rescue restores verifiable data; authenticated updates survive interruption or roll back; artifacts have SBOM/provenance and contain no secrets.

### C6–C8 — integración y calidad medible / integration and measurable quality

- **C6:** fijar upstream Rattle/AnTT por commit; build reproducible; documentar trusted computing base y límites exactos de las garantías. Integrar primero como herramienta de desarrollo, no como dependencia de boot. / Pin upstream Rattle/AnTT by commit; reproducible build; document the trusted computing base and exact guarantee boundaries. Integrate first as a development tool, not a boot dependency.
- **C7:** ampliar RONIN Core con casos de uso representativos, pruebas de errores y límites numéricos; comparar Rust y oracle Python; verificar instalación, actualización y ejecución como usuario normal. / Expand RONIN Core with representative use cases, error tests, and numerical limits; compare Rust with the Python oracle; verify installation, update, and execution as an ordinary user.
- **C8:** definir perfiles Alpine/Rattle equivalentes (paquetes, servicios, kernel, workload); medir boot-to-login, idle/peak memory, disk footprint, build y workloads; ejecutar diez o más parejas alternadas; publicar muestras y pérdidas. / Define equivalent Alpine/Rattle profiles (packages, services, kernel, workload); measure boot-to-login, idle/peak memory, disk footprint, build, and workloads; run ten or more alternating pairs; publish samples and losses.

**Gates C6–C8:** no claims de verificación más amplios que las obligaciones probadas; suite funcional reproducible; benchmark equivalente con dispersión y resultados negativos publicados. / **C6–C8 gates:** no verification claims beyond tested obligations; reproducible functional suite; equivalent benchmark with spread and negative results published.

### C9–C11 — hardware, beta y mantenimiento / hardware, beta, and maintenance

- **C9:** empezar con dos perfiles x86-64 distintos; registrar firmware, CPU, RAM, GPU, almacenamiento y NIC; etiquetar cada función PASS/FAIL/NOT TESTED. / Start with two different x86-64 profiles; record firmware, CPU, RAM, GPU, storage, and NIC; label each feature PASS/FAIL/NOT TESTED.
- **C10:** abrir canal testing separado de stable; publicar notas, hashes, SBOM, firmas, requisitos, problemas conocidos y procedimiento de recuperación; recoger fallos reproducibles. / Open a testing channel separate from stable; publish release notes, hashes, SBOM, signatures, requirements, known issues, and recovery procedure; collect reproducible failures.
- **C11:** establecer responsables, calendario de seguridad, política de soporte, compatibilidad, proceso de release y criterios de retirada de versiones. / Establish maintainers, security cadence, support policy, compatibility, release process, and version deprecation criteria.

**Gate 1.0:** instalación, primer usuario, actualización firmada, rollback, rescate, hardware soportado, SBOM/procedencia, documentación dual y proceso de mantenimiento probados. Cualquier elemento sin prueba queda marcado como no soportado, no se presume correcto. / **1.0 gate:** installation, first user, signed update, rollback, rescue, supported hardware, SBOM/provenance, bilingual documentation, and maintenance process tested. Anything untested is marked unsupported, never assumed to work.

### Gestión de trabajo paralelo / Parallel-work management

- Mantener C1 en su rama y no hacer pushes mientras corre la matriz. / Keep C1 on its own branch and do not push while the matrix is running.
- Preparar diseños, threat model, test plans y prototipos aislados en ramas separadas. / Prepare designs, threat models, test plans, and isolated prototypes on separate branches.
- Cada PR debe tener alcance pequeño, criterio de aceptación, pruebas y rollback claro. / Each PR must have a small scope, acceptance criteria, tests, and a clear rollback.
- No ejecutar dos cambios que modifiquen el mismo rootfs/workflow a la vez. / Do not run two changes that modify the same rootfs/workflow concurrently.
- C2 ya ha superado C1 y su matriz 20/20; C3 avanza sobre esa base; C4 espera al estado instalable de C3 y a las claves de C5. / C2 has passed C1 and its 20/20 matrix; C3 builds on that base; C4 waits for C3's installable state and C5 keys.

## 2. Matriz de pruebas obligatoria / Mandatory test matrix

| Dominio / Domain | Prueba / Test | Evidencia / Evidence |
|---|---|---|
| Build | Rebuild limpio y hashes / Clean rebuild and hashes | Logs, manifest, SBOM |
| Boot | UEFI/OVMF, login, shutdown | Serial logs and timings |
| Sistema / System | Usuarios, permisos, servicios, persistencia / Users, permissions, services, persistence | Integration results |
| Red / Network | DHCP, DNS, rutas y transferencia / DHCP, DNS, routes, transfer | Logs and throughput |
| Storage | Lectura, escritura, fsck, disco lleno, reboot / Read, write, fsck, full disk, reboot | Results and integrity checks |
| Updates | Firma, upgrade, interrupción y rollback / Signing, upgrade, interruption, rollback | Before/after state |
| Seguridad / Security | CVE, hardening, secretos / CVEs, hardening, secrets | Reports and exceptions |
| Rendimiento / Performance | Boot, idle, workload, build | Raw JSON and summary |
| Compatibilidad / Compatibility | Hardware y periféricos / Hardware and peripherals | PASS/FAIL/NOT TESTED |
| Recovery | Rescue and restore | Logs and data checksums |

## 3. Política de decisiones / Decision policy

- Medir baseline antes de modificar. / Measure the baseline before changing anything.
- Una hipótesis por cambio cuando sea posible. / Prefer one hypothesis per change.
- A/B con workload y condiciones idénticas. / Use identical workloads and conditions for A/B.
- Mantener una versión estable y una rama experimental. / Keep a stable version and an experimental branch.
- Adoptar solo cambios que mejoren el objetivo y pasen todos los gates. / Adopt only changes that improve the target and pass every gate.
- En empate, elegir la opción más simple y mantenible. / In a tie, choose the simpler, more maintainable option.
- Si gana en rendimiento pero pierde seguridad o fiabilidad, rechazar. / Reject performance gains that reduce security or reliability.
- Cada cifra publicada debe incluir hardware, versión, comandos, repeticiones y dispersión. / Every published figure must include hardware, version, commands, repetitions, and spread.
- No declarar porcentajes sin datos reales. / Do not publish improvement percentages without real data.
- No prometer trabajo asíncrono: cada avance se ejecuta y se informa con evidencia. / Do not promise background work: every advancement is executed and reported with evidence.

## 4. Estado consolidado / Consolidated status (2026-12-19)

| Área / Area | Estado / Status |
|---|---|
| Arquitectura Alpine + musl + Linux upstream / Architecture | Decidida / Decided |
| Integración inicial de RONIN Core / Initial RONIN Core integration | Rust runtime, parity CI, APK, guest smoke test |
| Rootfs Alpine 3.25 / Alpine rootfs | Build CI pasa / CI build passes |
| Disco GPT/UEFI / GPT/UEFI disk | Build CI pasa; guest boot previously demonstrated / CI build passes; guest boot previously demonstrated |
| C1 20 ciclos ACPI / C1 20 ACPI cycles | 20/20 completos; CI SUCCESS / 20/20 complete; CI SUCCESS |
| C2 primer usuario / First user | 20/20 PASS en PR #30; revisión/merge pendientes / 20/20 PASS in PR #30; review/merge pending |
| Android v1 | Objetivo opcional; Termux/proot vs rooted chroot sin decidir / Optional target; Termux/proot vs rooted chroot undecided |
| C0/C8 benchmarks | Run 50486091982: Alpine 423.379 ms, Rattle 541.905 ms; paired speedup 0.9075, wins 4–6. Docker lifecycle only; images not equivalent, no winner / Run 50486091982: Alpine 423.379 ms, Rattle 541.905 ms; paired speedup 0.9075, wins 4–6. Solo ciclo Docker; imágenes no equivalentes, sin ganador |

**Siguiente acción ejecutable / Next executable action:** revisar y fusionar PR #30; revisar los diseños C3/C5 de PR #31; después implementar C3 en incrementos con pruebas de disco destino y recuperación, y convertir el threat model C5 en controles verificables. / Review and merge PR #30; review the C3/C5 designs in PR #31; then implement C3 in increments with target-disk and recovery tests, and turn the C5 threat model into verifiable controls.


## 5. Integración C3-B + C3-C / C3-B + C3-C integration (2026-12-24)

### Español

La PR draft #62 (`integration/c3-b-c3-c-installable-image`) está apilada sobre el HEAD C3-B `79f59d0c899b233fd644e61aff7394b2913ebb30`. Recupera la implementación limpia de imagen C3-C y añade al workflow de imagen las pruebas unitarias de inventario y preflight.

Alcance incorporado: rootfs Alpine 3.25 reproducible, imagen GPT/UEFI file-backed, ESP FAT32, root ext4, manifiesto/checksums, validación de rutas de salida, primer usuario interactivo, root bloqueado, doas autenticado y pruebas QEMU/OVMF de DHCP, marcador persistente y apagado limpio.

**No equivale a un instalador de disco físico.** No escribe dispositivos de bloque y no implementa todavía selección destructiva de destino, revalidación anti-hotplug justo antes de escribir, recuperación independiente, backup/restore, actualización transaccional ni rollback.

Validación exact-head `40d8a2a44256f7936a17cca3ce5ef63105f2fa34`: cero workflow runs de tipo `pull_request` y `push`; estado combinado sin checks. El workflow contiene los pasos de compilación y pruebas, pero aún no se han ejecutado. La PR #62 permanece draft y no se ha fusionado.

C3-B conserva además la corrección del caso `/proc/swaps` ilegible: el inventario marca el backing como no resuelto y utiliza un conjunto vacío solo para evitar una excepción al etiquetar dispositivos; el preflight continúa rechazando el plan. Este comportamiento está cubierto por una regresión existente, pendiente de ejecución CI en el HEAD correspondiente.

**Siguiente trabajo:** obtener CI exact-head; corregir cualquier fallo; probar la imagen construida en cuatro ciclos independientes; reconciliar la rama con futuros cambios de C3-B; después implementar el instalador físico y recovery como etapas separadas, con barreras de escritura y pruebas destructivas aisladas sobre dispositivos loop desechables.

### English

Draft PR #62 (`integration/c3-b-c3-c-installable-image`) is stacked on C3-B head `79f59d0c899b233fd644e61aff7394b2913ebb30`. It brings the clean C3-C image implementation forward and adds inventory and preflight unit tests to the image workflow.

Included scope: reproducible Alpine 3.25 rootfs, file-backed GPT/UEFI image, FAT32 ESP, ext4 root, manifest/checksums, output-path validation, interactive first user, locked root, authenticated doas, and QEMU/OVMF checks for DHCP, persistent marker, and clean shutdown.

**This is not a physical-disk installer.** It does not write block devices and does not yet implement destructive target selection, pre-write anti-hotplug revalidation, independent recovery, backup/restore, transactional updates, or rollback.

Exact-head validation for `40d8a2a44256f7936a17cca3ce5ef63105f2fa34`: zero `pull_request` and `push` workflow runs; combined status has no checks. The workflow contains build and test steps, but they have not run yet. PR #62 remains draft and has not been merged.

C3-B also retains the fix for unreadable `/proc/swaps`: inventory marks backing resolution as unknown and uses an empty lookup set only to avoid a device-labeling exception; preflight continues to reject the plan. An existing regression covers this behavior, pending CI execution on the relevant head.

**Next work:** obtain exact-head CI; fix any failures; boot the built image for four independent cycles; reconcile this branch with future C3-B changes; then implement physical installation and recovery as separate stages, with write barriers and destructive tests isolated to disposable loop devices.

## C3 safety increment — cross-namespace mount detection / Incremento C3 — detección entre namespaces (2026-12-24)

### Español

El inventario ya no depende únicamente de /proc/self/mountinfo en la ejecución normal: recorre namespaces mnt de los procesos visibles en /proc, deduplica por inode y agrega montajes. Si un namespace visible no se puede leer o su tabla no valida, mount_namespace_inventory_complete=false; el preflight falla cerrado. Se añaden tests para un disco montado desde un segundo namespace y para una tabla malformada. El workflow de imagen ejecuta estas suites y también se dispara en push a main cuando cambian los ficheros de inventario/preflight.

Límite: la enumeración es una instantánea del procfs visible; no descubre procesos ocultos por hidepid, PID namespaces fuera del entorno ni cambios concurrentes posteriores. Aún no se permite apply ni escritura física. La CI exact-head debe demostrar el comportamiento antes de avanzar.

### English

Normal inventory execution no longer relies solely on /proc/self/mountinfo: it scans mnt namespaces for processes visible in /proc, deduplicates by inode, and aggregates mounts. If a visible namespace cannot be read or its table fails validation, mount_namespace_inventory_complete=false; preflight fails closed. Tests cover a disk mounted from a second namespace and a malformed table. The image workflow runs these suites and also triggers on pushes to main when inventory/preflight files change.

Limit: enumeration is a snapshot of visible procfs; it cannot discover processes hidden by hidepid, PID namespaces outside the environment, or concurrent later changes. Apply and physical writes remain disabled. Exact-head CI must demonstrate this behavior before proceeding.

**ES:** El preflight valida tanto el booleano de cobertura como el contador positivo de namespaces; los valores ausentes, cero, negativos o mal tipados se rechazan. El modo de prueba de mountinfo único marca cobertura incompleta. **EN:** Preflight validates both the completeness boolean and a positive namespace count; missing, zero, negative, or wrong-typed values are rejected. Single-mountinfo test mode marks coverage incomplete.


### Revalidación previa / Pre-write revalidation prototype

**ES:** Se añade una función y CLI read-only para reconstruir el plan con inventario fresco y comparar identidad, token y layout. La huella incluye major:minor, WWID/serie, modelo, tamaño, transporte, removibilidad y geometría de todas las particiones existentes. Cambios, particiones nuevas, flags de uso, identidad alterada o inventario de namespaces incompleto implican rechazo. La salida sigue con writes_authorized=false; no existe apply. **EN:** A read-only function and CLI now rebuild the plan from fresh inventory and compare identity, token, and layout. The fingerprint includes major:minor, WWID/serial, model, size, transport, removable state, and all existing partition geometry. Changes, new partitions, use flags, altered identity, or incomplete namespace inventory are refused. Output remains writes_authorized=false; no apply exists.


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
