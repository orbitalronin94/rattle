# Rattle Ronin — roadmap empírico de la distribución / Evidence-driven distribution roadmap

**Última actualización / Last updated: 2026-12-20**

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
3. Alternar el orden A/B y usar al menos diez parejas por celda de rendimiento; aceptar una victoria solo con 10/10 victorias pareadas y sin empates. / Alternate A/B order and use at least ten pairs per performance cell; accept a win only with 10/10 paired wins and no ties.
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
- **No habrá v1 hasta ganar en ambas líneas independientes: Rattle upstream y Alpine.** Una sola celda obligatoria fallida bloquea v1; no se permiten promedios que compensen derrotas. / **There will be no v1 until both independent tracks are won: upstream Rattle and Alpine.** Any failed required cell blocks v1; averages may not offset losses.
- La puerta completa, los componentes comparables y los criterios por métrica están en [docs/DUAL-COMPETITIVE-ACCEPTANCE.md](../docs/DUAL-COMPETITIVE-ACCEPTANCE.md). / The complete gate, comparable components, and per-metric criteria are in [docs/DUAL-COMPETITIVE-ACCEPTANCE.md](../docs/DUAL-COMPETITIVE-ACCEPTANCE.md).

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
- Crear usuario local de forma interactiva en primer arranque; contraseña sin eco y sin secretos en logs. / Create a local user interactively on first boot; password input must not echo and secrets must not enter logs.
- Privilegios administrativos explícitos, mínimos y auditables. / Explicit, minimal, auditable administrative privileges.
- Idempotencia, recuperación tras interrupción y persistencia. / Idempotency, interrupted-setup recovery, and persistence.
- Red, shell, almacenamiento y servicios básicos. / Networking, shell, storage, and basic services.

**Aceptación / Acceptance:** login no-root, elevación autenticada, reinicio persistente y pruebas de interrupción/manipulación del marcador. / Non-root login, authenticated elevation, persistence across reboot, and interrupted-setup/marker-tampering tests.

**Estado / Status: IMPLEMENTACIÓN EN PR #30; VALIDACIÓN DEL HEAD ACTUAL PENDIENTE / IMPLEMENTATION IN PR #30; CURRENT HEAD VALIDATION PENDING.** La revisión anterior pasó el run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) con 20/20 ciclos UEFI/QEMU; esa evidencia pertenece a un commit anterior. La revisión posterior endureció /etc/doas.conf para aceptar únicamente la regla exacta "permit :wheel as root". Una auditoría adicional detectó una expresión awk mal escapada en la comprobación de root y regresiones con escapes de newline incorrectos; ambos problemas se corrigieron en eced45e y f96d88e. El HEAD actual es 1b2ce1ba1de20c18c76cf40d284bc18ec38963a7; incorpora rechazo de hashes root desbloqueados, entradas root duplicadas en shadow/passwd, aliases adicionales con UID 0, registros de usuario passwd/shadow ambiguos y grupos wheel duplicados o con GID 0/compartido, incluidos aliases numéricos con ceros iniciales y GID fuera del rango Linux de 32 bits. No hay Actions runs visibles para el HEAD actual, por lo que estos cambios aún no están validados por CI. No integrar ni declarar C2 cerrado hasta ejecutar la suite de firstboot y repetir rootfs y UEFI sobre este SHA exacto. PR #30 sigue abierta y no está integrada en main.

**Status / Estado:** the earlier revision passed run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003) with 20/20 UEFI/QEMU cycles; that evidence belongs to an earlier commit. The subsequent revision hardened /etc/doas.conf to accept only the exact "permit :wheel as root" rule. A further audit found a mis-escaped awk expression in the root-account check and newline-escape errors in regression tests; both were corrected in eced45e and f96d88e. Current HEAD is 1b2ce1ba1de20c18c76cf40d284bc18ec38963a7; it rejects unlocked root hashes, duplicate root passwd/shadow entries, additional UID-0 aliases, ambiguous user passwd/shadow records, and duplicate wheel groups or wheel GID 0/shared-GID aliases, including numeric aliases with leading zeroes and values outside the Linux 32-bit range. El builder de rootfs C2 ahora canonicaliza ROOTFS_DIR y limita su destino a OUT_DIR antes de rm -rf; las pruebas locales rechazan traversal y symlinks. / The C2 rootfs builder now canonicalizes ROOTFS_DIR and constrains it to OUT_DIR before rm -rf; local tests reject traversal and symlinks. No Actions runs are visible for the current HEAD, so these changes are not CI-validated yet. Do not integrate or mark C2 complete until the first-boot suite runs and rootfs plus UEFI are repeated on this exact SHA. PR #30 remains open and is not integrated into main.

### C3 — Instalador y recuperación / Installer and recovery

**Objetivo / Goal:** instalar en hardware o VM y recuperar un sistema dañado. / Install on hardware or a VM and recover a damaged system.

**Trabajo / Work:** particionado seguro, detección de destino, confirmación destructiva, instalación de bootloader, modo rescate, backup y restauración. / Safe partitioning, target detection, destructive-operation confirmation, bootloader installation, rescue mode, backup, and restore.

**Aceptación / Acceptance:** instalación limpia y recuperación demostradas en VM y hardware de prueba; sin tocar discos no seleccionados. / Clean installation and recovery demonstrated in a VM and test hardware; no unselected disk may be modified.

**Estado / Status: IMPLEMENTACIÓN PARCIAL EN PR #32/#33/#36; VALIDACIÓN DE LOS CAMBIOS RECIENTES PENDIENTE / PARTIAL IMPLEMENTATION IN PR #32/#33/#36; RECENT CHANGES NEED VALIDATION.**

El builder de imagen instalable #36 también crea la imagen en un fichero regular temporal de OUT_DIR y la publica con ln -T; rechaza cualquier destino preexistente, incluidos directorios, FIFO, dispositivos y symlinks. Se añadió una prueba de rutas al workflow; la lógica se comprobó localmente, pero el HEAD actual aún no tiene CI. / The #36 install-image builder also creates the image in a temporary regular file under OUT_DIR and publishes it with ln -T; it rejects every pre-existing target, including directories, FIFOs, devices and symlinks. A path regression was added to the workflow; the logic was checked locally, but the current head still has no CI.

Los builders de rootfs en #30/#40–#46 canonicalizan ROOTFS_DIR y exigen que quede dentro de OUT_DIR antes de ejecutar rm -rf; las regresiones locales rechazan targets externos, dot-dot y symlinks. Esto protege el directorio de artefactos, pero no sustituye la validación CI del HEAD. / Rootfs builders in #30/#40–#46 canonicalize ROOTFS_DIR and require it to remain under OUT_DIR before rm -rf; local regressions reject external, dot-dot and symlink targets. This protects the artifact directory but does not replace CI validation of the current head. PR #32 inventaría discos y particiones en modo read-only, resuelve backing de root/boot/swap y ahora expone WWID además de serie; define 10 tests. Ahora falla de forma cerrada en Btrfs y otros sistemas de archivos cuyo backing multidisco no puede resolverse a partir del único major:minor de mountinfo; incluye regresiones para root, boot y swap file. El run anterior validó 7/7 tests antes de las regresiones WWID/multidisco; el HEAD actual aún no tiene CI. PR #33 genera un plan dry-run para un destino whole-disk explícito y rechaza discos de root/boot, montados, con swap, read-only o sin identidad estable. La revisión actual falla de forma cerrada si faltan flags de seguridad, inventario de particiones o estado removable; define 17 tests. El CI anterior validó 13/13 antes de estas ampliaciones; el HEAD actual aún no tiene CI. PR #36 construye una imagen GPT/UEFI file-backed en un fichero nuevo, sin abrir dispositivos físicos para escritura; sus checks de build/boot anteriores pasaron y demostraron 4/4 arranques QEMU. Esto no es un instalador de disco físico ni un sistema de rescate/backup. No integrar las nuevas revisiones #32/#33 hasta validar sus HEAD exactos.

**Estado / Status: IMPLEMENTACIÓN PARCIAL; CI DE LOS HEAD ACTUALES PENDIENTE / PARTIAL IMPLEMENTATION; CURRENT-HEAD CI PENDING.**

PR #32 inventaría discos y particiones en solo lectura, resuelve el backing de root/boot/swap y expone WWID y serial; define 10 pruebas. Falla de forma cerrada en Btrfs y otros sistemas cuyo backing multidisco no puede resolverse desde el único major:minor de mountinfo; hay regresiones para root, boot y swap. La ejecución histórica validó 7/7 antes de las regresiones recientes; el HEAD actual no tiene CI. PR #33 crea un plan dry-run para un disco completo seleccionado explícitamente y rechaza targets root/boot, montados, con swap activo, read-only o no identificados; falla de forma cerrada si faltan flags, inventario de particiones o estado removable; define 17 pruebas. La CI histórica validó 13/13 antes de estas adiciones; el HEAD actual no tiene CI. PR #36 genera una imagen GPT/UEFI respaldada por fichero regular y no abre dispositivos físicos para escritura; su ejecución histórica pasó 4/4 boots QEMU, pero el HEAD actual incorpora cambios de publicación no-clobber pendientes de CI. Los builders canonicalizan rutas y restringen rm -rf a OUT_DIR; #36 y el writer UEFI construyen con mktemp y publican con ln -T, rechazando destinos existentes especiales. El writer UEFI conserva SHA256SUMS del rootfs y genera uefi-SHA256SUMS independiente.

El inventario lee /proc/self/mountinfo y solo acredita el namespace de montaje actual. Antes de habilitar escrituras físicas, el instalador deberá inspeccionar todos los namespaces accesibles o exigir un entorno live controlado; cualquier namespace no inspeccionable deberá bloquear la instalación. No existe aún instalador físico ni sistema de rescate/backup. No integrar #32/#33/#36 hasta validar sus HEAD exactos.

PR #32 inventories disks and partitions read-only, resolves root/boot/swap backing, and exposes WWID and serial; it defines 10 tests. It fails closed on Btrfs and other filesystems whose multi-device backing cannot be resolved from mountinfo's single major:minor source; regressions cover root, boot and swap. The historical run validated 7/7 before recent regressions; current HEAD has no CI. PR #33 creates a dry-run plan for an explicitly selected whole disk and rejects root/boot, mounted, swap-active, read-only, or unidentified targets; it fails closed when safety flags, partition inventory or removable state are missing; it defines 17 tests. Historical CI validated 13/13 before these additions; current HEAD has no CI. PR #36 builds a GPT/UEFI file-backed image in a regular file and never opens physical devices for writing; its historical run passed 4/4 QEMU boots, but the current head adds no-clobber publication changes still awaiting CI. Builders canonicalize paths and constrain rm -rf to OUT_DIR; #36 and the UEFI writer build with mktemp and publish with ln -T, rejecting existing special targets. The UEFI writer preserves rootfs SHA256SUMS and generates a separate uefi-SHA256SUMS.

The inventory reads /proc/self/mountinfo and only certifies the current mount namespace. Before enabling physical writes, the installer must inspect all accessible namespaces or require a controlled live environment; any uninspectable namespace must block installation. There is no physical-disk installer or rescue/backup system yet. Do not integrate #32/#33/#36 until their exact heads are validated.

### C4 — Actualizaciones seguras y rollback / Safe updates and rollback

**Objetivo / Goal:** actualizar con integridad y volver a un estado funcional tras un fallo. / Update with integrity and return to a working state after failure.

**Trabajo / Work:** repositorios firmados, versiones fijadas, transacciones, snapshots o mecanismo equivalente, actualización interrumpida y rollback. / Signed repositories, pinned versions, transactions, snapshots or equivalent mechanism, interrupted-update tests, and rollback.

**Aceptación / Acceptance:** actualización autenticada y rollback probado tras interrupción inducida. / Authenticated update and rollback proven after an induced interruption.

**Estado / Status: PENDIENTE / PENDING.**

### C5 — Seguridad y cadena de suministro / Security and supply chain

**Objetivo / Goal:** poder auditar qué se construyó, con qué fuentes y qué permisos. / Make it possible to audit what was built, from which sources, and with which permissions.

**Trabajo / Work:** SBOM, hashes, procedencia, claves y rotación, permisos, CVE, hardening y política de divulgación. / SBOM, hashes, provenance, keys and rotation, permissions, CVEs, hardening, and disclosure policy.

**Aceptación / Acceptance:** artefactos verificables, secretos fuera del rootfs, política de actualización de seguridad y excepciones documentadas. / Verifiable artifacts, secrets excluded from rootfs, security-update policy, and documented exceptions.

**Estado / Status: IMPLEMENTACIÓN PARCIAL EN PR #34/#35; VALIDACIÓN DEL HEAD ACTUAL PENDIENTE / PARTIAL IMPLEMENTATION IN PR #34/#35; CURRENT HEAD VALIDATION PENDING.** PR #34 genera un SBOM SPDX 2.3 determinista a partir de la base APK instalada; la lectura del tar ahora canonicaliza rutas y rechaza rutas absolutas, traversal y aliases duplicados del fichero de base APK, además de un límite de lectura de 16 MiB (14 tests definidos). Esto endurece la entrada, pero no equivale a procedencia firmada ni a una garantía completa de supply chain. PR #35 escanea el rootfs para detectar cuentas root desbloqueadas, políticas `doas` prematuras y familias concretas de credenciales. La revisión actual añade detección de claves PKCS#8 cifradas, escaneo incremental por bloques, límite de 1 MiB para `/etc/shadow`, rechazo de aliases symlink/duplicados, rechazo de rutas absolutas y traversal fuera del rootfs, y regresiones para tokens partidos, shadow sobredimensionado y rutas inseguras. La suite define 25 pruebas; ahora valida también passwd/group/shadow únicos, UID 0 exclusivo de root y wheel con GID positivo y no compartido. El workflow ejecuta `py_compile`, `unittest` y el escaneo del rootfs generado. La cobertura sigue siendo acotada y no es un detector exhaustivo de secretos. No hay Actions checks visibles para el HEAD actual de PR #35; no declarar C5 cerrado ni integrar hasta validar los cambios y ampliar la revisión de procedencia, claves y política CVE. / PR #34 generates a deterministic SPDX 2.3 SBOM from the installed APK database; tar input now canonicalizes paths and rejects absolute paths, traversal, duplicate aliases of the APK database file, and a 16 MiB read cap (14 tests defined). This hardens input handling but is not signed provenance or a complete supply-chain guarantee. PR #35 scans the rootfs for unlocked root accounts, premature `doas` policies, and specific credential families. Its current revision adds encrypted PKCS#8 key detection, incremental chunk-based scanning, a 1 MiB `/etc/shadow` limit, rejection of symlink/duplicate aliases, rejection of absolute and rootfs-escaping traversal paths, and regressions for chunk-boundary tokens, oversized shadow files, and unsafe paths. The suite defines 25 tests; it also validates unique passwd/group/shadow databases, UID 0 exclusive to root, and a positive wheel GID not shared by another group. The workflow runs `py_compile`, `unittest`, and the scan against the generated rootfs. Coverage remains limited and is not an exhaustive secret detector. No Actions checks are visible for PR #35's current HEAD; do not close C5 or integrate until the changes are validated and provenance, key management, and CVE policy are addressed.

### C6 — Integración Rattle + AnTT / Rattle + AnTT integration

**Objetivo / Goal:** integrar herramientas formales de forma acotada y con garantías explícitas. / Integrate formal tools within bounded scopes and explicit guarantees.

**Trabajo / Work:** fijar el commit upstream de Rattle/AnTT/modelo x86; comparar bootstrap, builds fríos y calientes, compilación incremental, RSS, suite de tests/pruebas y workloads del modelo con las mismas opciones y obligaciones de prueba. Registrar por separado compiler, AnTT y x86-model; no comparar builds probados con builds sin pruebas. El runner pareado admite variables por variante y registra su configuración; el primer experimento H1 aísla la caché AnTT en stage 0. El harness borra el directorio reanudable OUTPUT.work en cada muestra, verifica que upstream parte de caché vacía y Ronin de caché persistente poblada, y exige el mismo SHA-256 del artefacto stage 0 en cada pareja. / Pin the upstream Rattle/AnTT/x86-model commit; compare bootstrap, cold and warm builds, incremental compilation, RSS, test/proof suites, and model workloads with identical options and proof obligations. Report compiler, AnTT, and x86-model separately; never compare proved builds with unproved builds. The paired runner supports per-variant environment overrides and records them; the first H1 experiment isolates the AnTT cache in stage 0. The harness clears the resumable OUTPUT.work directory for every sample, verifies upstream starts with an empty cache and Ronin with a populated persistent cache, and requires the same stage-0 artifact SHA-256 in every pair.

**Aceptación / Acceptance:** paridad completa de corrección, tests y pruebas formales; builds reproducibles; ninguna obligación omitida; y 10/10 victorias pareadas en cada workload de rendimiento que se afirme mejorar frente al commit upstream fijado. Para H1, RSS sin regresión y SHA-256 idéntico del artefacto stage 0 en cada pareja. / Full correctness, test, and proof parity; reproducible builds; no omitted obligations; and 10/10 paired wins in every performance workload claimed as improved over the pinned upstream commit. For H1, no RSS regression and byte-identical stage-0 artifact SHA-256 in every pair.

**Estado / Status: PENDIENTE / PENDING.** Auditoría de código: el compilador, AnTT y modelo x86 upstream siguen sin modificaciones de rendimiento; solo existe el experimento opt-in de caché persistente en bootstrap. El harness ya evita reanudaciones entre muestras y comprueba el estado real de la caché y la identidad del artefacto; una reproducción local del reset de OUTPUT.work pasó dos ejecuciones consecutivas. El gate pareado se endureció en HEAD db56f95: rechaza números no finitos/overflow, commits que no sean SHA completos, ratios y deltas por pareja que no coincidan con tiempos/RSS brutos, y resúmenes de victorias/medianas manipulados. La suite define ahora 19 tests, pero el HEAD actual no tiene CI. El workflow manual de diez parejas stage 0 sigue sin ejecución ni torneo medido; no hay victoria. / The paired gate was hardened in HEAD db56f95: it rejects non-finite/overflowing numbers, commits that are not full SHAs, pair ratios/deltas that disagree with raw time/RSS, and tampered win/median summaries. The suite now defines 19 tests, but current HEAD has no CI. The manual ten-pair stage-0 workflow still has no run or measured tournament; there is no win. / Source audit: the upstream compiler, AnTT, and x86 model have no performance modifications yet; only the opt-in persistent bootstrap cache experiment exists. The harness now prevents resume-state carry-over between samples and verifies actual cache state and artifact identity; a local reproduction of the OUTPUT.work reset passed two consecutive runs. The manual ten-pair stage-0 workflow still has no CI run or measured tournament; there is no win.

**Estado / Status: PENDIENTE / PENDING.** El fork y la documentación existen; falta una integración de distro con garantías de extremo a extremo. / The fork and documentation exist; end-to-end distribution integration guarantees remain.

### C7 — RONIN Core como herramienta / RONIN Core as a system tool

**Objetivo / Goal:** distribuir una herramienta útil de modelado de sistemas finitos, sin convertirla en dependencia crítica del arranque. / Ship a useful finite-system modelling tool without making it a boot-critical dependency.

**Trabajo / Work:** runtime Rust, parser/solver/simulator/IR/CLI, paquete APK, fixtures, paridad con oracle Python y casos de uso reales. / Rust runtime, parser/solver/simulator/IR/CLI, APK package, fixtures, Python-oracle parity, and real use cases.

**Aceptación / Acceptance:** suite funcional, paquete verificable, documentación y límites matemáticos explícitos. / Functional suite, verifiable package, documentation, and explicit mathematical limits.

**Estado / Status: PARCIAL / PARTIAL.** Runtime Rust integrado; pruebas de paridad de solver, parser, IR y simulación pasan; APK firmado instalado en rootfs y CLI ejecutado en guest. Falta suite funcional más amplia dentro de la imagen. / Rust runtime integrated; solver, parser, IR, and simulation parity tests pass; signed APK installed in rootfs and CLI executed in guest. A broader functional suite inside the image remains.

### C8 — Rendimiento y huella / Performance and footprint tournament

**Objetivo / Goal:** mejorar el sistema completo sin ocultar costes ni comparar imágenes no equivalentes como si lo fueran. / Improve the complete system without hiding costs or treating non-equivalent images as equivalent.

**Trabajo / Work:** A/B pareado con Alpine funcionalmente equivalente y referencia Alpine estándar separada; medir firmware-a-login, servicios, apagado, memoria, CPU, latencia, throughput, rootfs, imagen, instalación, actualización, rollback y recuperación. Ejecutar torneos de hipótesis individuales y combinaciones. / Paired A/B against functionally equivalent Alpine plus a separate stock-Alpine reference; measure firmware-to-login, services, shutdown, memory, CPU, latency, throughput, rootfs, image, installation, update, rollback, and recovery. Run tournaments of individual and combined hypotheses.

**Aceptación / Acceptance:** cada celda obligatoria debe obtener 10/10 victorias pareadas (o todas las victorias en campañas mayores), sin empates ni regresiones funcionales; las métricas de huella/recursos también deben ganar según la dirección de cada métrica. No se acepta una media global que oculte una derrota. / Every required cell must achieve 10/10 paired wins (or all wins in larger campaigns), with no ties or functional regressions; footprint/resource metrics must also win according to each metric's direction. No global average may hide a loss.

**Estado / Status: PRUEBA PAREADA CON RESULTADO MIXTO; NUEVA EJECUCIÓN PENDIENTE / PAIRED TEST WITH MIXED RESULT; FRESH RUN PENDING.** La campaña C2 UEFI de diez pares [50515389749](https://github.com/orbitalronin94/rattle/actions/runs/50515389749) obtuvo 9/10 victorias de ciclo. Medianas: boot 1,0141× (+1,41 %), apagado 1,1071× (+10,71 %), ciclo 1,0261× (+2,61 %). El gate estricto falló correctamente porque el par 8 perdió por 0,119 s (47,359 s Rattle frente a 47,240 s Alpine). Resultado prometedor, pero no victoria aceptada: el gate exige ganar todos los pares. Un run posterior [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173) no midió tiempos porque falló una prueba estática por un fixture incompleto; se corrigió en `7a47e78`. Los comparadores de rootfs en #41/#42 exigen igualdad y validez de hashes del código C2, configuración de red y handler ACPI, además de root bloqueado, UID 0 único, wheel presente, doas solo firstboot, módulos ACPI y banner equivalentes. El comparador UEFI #42 exige conjuntos OpenRC equivalentes en sysinit/boot/default/shutdown; el orden no importa y un extra asimétrico invalida la pareja. La revisión `c13618a` añade timings por fase y endurece la integridad de informes: recalcula ratios desde duraciones brutas, verifica ciclo = boot + shutdown, cruza las duraciones y fases duplicadas del nivel superior con la evidencia anidada y rechaza valores no finitos o inconsistentes. Se añadieron regresiones para campos duplicados manipulados; el fixture ahora modela los datos brutos completos. La revisión actual de PR #46 (`d0d8b25`) endurece además el criterio: exige 10/10 victorias independientes en boot, shutdown, ciclo y cada subfase medida; un empate o pérdida en cualquier celda bloquea el gate. Se añadieron pruebas para pérdidas de fase/subfase, empates y datos ausentes. No hay Actions sobre el HEAD actual (`d0d8b250de0af5648dd72340f33a689744b72121`), por lo que este criterio aún no está validado. Siguiente paso: ejecutar los tests y una nueva campaña completa sobre ese SHA. PR #39 sigue siendo solo un diagnóstico de contenedor package-equivalent, no equivalencia completa de distro; todavía no se ha demostrado una comparación contra Rattle upstream. / **Status: MIXED PAIRED RESULT; FRESH RUN PENDING.** The ten-pair C2 UEFI campaign [50515389749](https://github.com/orbitalronin94/rattle/actions/runs/50515389749) achieved 9/10 cycle wins. Medians: boot 1.0141× (+1.41%), shutdown 1.1071× (+10.71%), cycle 1.0261× (+2.61%). The strict gate correctly failed because pair 8 lost by 0.119 s (47.359 s Rattle vs 47.240 s Alpine). Promising result, but not an accepted win: the gate requires every pair to win. A later run [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173) produced no timings because a static test failed due to an incomplete fixture; it was corrected in `7a47e78`. The #41/#42 rootfs comparators require matching, valid C2 source, network-config and ACPI-handler hashes, plus locked root, a single UID 0, wheel presence, firstboot-only doas, ACPI modules and equivalent login banner. The #42 UEFI comparator requires equivalent OpenRC service sets in sysinit/boot/default/shutdown; ordering is irrelevant and a one-sided extra invalidates the pair. Revision `96b0f99` adds per-phase timings and hardens report integrity: it recomputes ratios from raw durations, verifies cycle = boot + shutdown, and rejects non-finite or inconsistent values. The current PR #46 revision (`d0d8b25`) also hardens acceptance: it requires independent 10/10 wins for boot, shutdown, cycle, and every measured sub-stage; any tie or loss in any cell blocks the gate. Regression tests cover phase/sub-stage losses, ties, and missing data. No Actions run exists for current HEAD (`d0d8b250de0af5648dd72340f33a689744b72121`), so this rule is not validated yet. Next step: run the tests and a fresh full campaign on that exact SHA. PR #39 remains only a package-equivalent container diagnostic, not full distro equivalence; no comparison against upstream Rattle has yet been demonstrated.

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
- Herramientas Rattle integradas con alcance de verificación explícito y paridad demostrada frente al upstream fijado. / Rattle tools integrated with explicit verification scope and parity demonstrated against pinned upstream.
- Victoria demostrada frente a Rattle upstream en cada componente modificado o afirmado como mejorado, mediante la matriz A. / Demonstrated win over upstream Rattle in every modified or claimed-improved component, using Track A.
- Victoria demostrada frente a Alpine en todos los perfiles y workloads obligatorios funcionalmente equivalentes, mediante la matriz B. / Demonstrated win over Alpine in all required functionally equivalent profiles and workloads, using Track B.
- Todas las celdas de rendimiento aceptadas con 10/10 victorias pareadas o más, sin empates ni regresiones. / All performance cells accepted with 10/10 paired wins or more, with no ties or regressions.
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
| 1 | C2 — usuario y sistema mínimo / user and minimal system | C1 cerrado | Implementar primero el flujo seguro de primer arranque. |
| 2 | C5 — seguridad base / baseline security | C2 diseño; continúa en paralelo | Threat model, SBOM, claves, permisos y política de vulnerabilidades desde el principio. |
| 3 | C3 — instalación y recuperación / installer and recovery | C2 estable | Diseñar instalación sobre particiones explícitas y recuperación verificable. |
| 4 | C4 — actualización y rollback / updates and rollback | C3 particionado/estado estable; C5 firmas | Añadir transacciones y rollback antes de beta. |
| 5 | C6 — Rattle + AnTT | toolchain fijado | Integración incremental, aislada del camino crítico de arranque. |
| 6 | C7 — RONIN Core | C2 usable; packaging C5 | Ampliar casos funcionales y documentación de límites. |
| 7 | C8 — rendimiento | perfiles equivalentes de C2/C3 | Benchmark pareado del sistema con perfiles funcionalmente equivalentes. |
| 8 | C9 — hardware real | C2/C3/C4 suficientemente estables | Matriz de dispositivos y compatibilidad real. |
| 9 | C10 — beta pública | C3/C4/C5/C7/C9 gates | Canal testing, releases firmadas y soporte de incidencias. |
| 10 | C11 — 1.0 | Todos los gates anteriores | Declaración de mantenimiento y política de releases. |

C5 comienza como trabajo transversal desde ahora: no se pospone hasta el final. C6 y C7 pueden avanzar en ramas separadas siempre que no introduzcan dependencias críticas ni retrasen C2. Android v1 permanece como línea opcional posterior a la estabilización ARM64; no forma parte del gate x86-64 de 1.0 salvo que se decida expresamente. / C5 starts as cross-cutting work now; it is not deferred until the end. C6 and C7 may progress on separate branches as long as they introduce no critical dependencies and do not delay C2. Android v1 remains an optional track after ARM64 stabilisation; it is not part of the x86-64 1.0 gate unless explicitly decided.

### C2 — implementación por incrementos / implementation increments

1. **C2-A: identidad y primer arranque / identity and first boot.** Crear usuario interactivo; contraseña sin eco; no registrar secretos; bloquear login root; marker de estado atómico y root-owned. / Create an interactive user; disable password echo; never log secrets; keep root login locked; use an atomic, root-owned state marker.
2. **C2-B: privilegios / privileges.** Elegir explícitamente wheel/doas o alternativa mínima tras revisar paquetes y configuración Alpine. No otorgar sudo genérico ni permisos amplios por comodidad. / Explicitly choose wheel/doas or a minimal alternative after reviewing Alpine packages and configuration. Do not grant broad sudo-like privileges for convenience.
3. **C2-C: recuperación / recovery.** Reanudar o reiniciar de forma segura tras corte de energía, marker ausente/corrupto o contraseña no establecida. / Safely resume or restart after power loss, missing/corrupt marker, or incomplete password setup.
4. **C2-D: integración / integration.** Primer login no-root, shell, red, almacenamiento persistente, reinicio y permisos. / Non-root first login, shell, networking, persistent storage, reboot, and permissions.

**Gate C2:** tests automatizados de usuario no-root, autenticación administrativa, secretos ausentes de logs/artefactos, repetición idempotente, interrupción y recuperación; root permanece bloqueado. / **C2 gate:** automated tests for non-root user, authenticated administration, no secrets in logs/artifacts, idempotent reruns, interruption, and recovery; root remains locked.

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
- Integrar C2 solo tras C1; C3 tras estabilizar C2; C4 tras definir el estado instalable y las claves de C5. / Integrate C2 only after C1; C3 after C2 stabilises; C4 after installable state and C5 keys are defined.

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

## 4. Estado consolidado / Consolidated status (2026-12-20)

| Área / Area | Estado / Status |
|---|---|
| Arquitectura Alpine + musl + Linux upstream / Architecture | Decidida / Decided |
| Integración inicial de RONIN Core / Initial RONIN Core integration | Rust runtime, parity CI, APK, guest smoke test |
| Rootfs Alpine 3.25 / Alpine rootfs | Build CI pasa / CI build passes |
| Disco GPT/UEFI / GPT/UEFI disk | Build CI pasa; guest boot previously demonstrated / CI build passes; guest boot previously demonstrated |
| C1 20 ciclos ACPI / C1 20 ACPI cycles | 20/20 completos; CI SUCCESS / 20/20 complete; CI SUCCESS |
| C2 primer usuario / First user | PR #30: unicidad root/passwd/shadow y política doas exacta en HEAD 1b2ce1b; CI pendiente / PR #30: unique root/passwd/shadow records and exact doas policy on HEAD 1b2ce1b; CI pending |
| Android v1 | Objetivo opcional; Termux/proot vs rooted chroot sin decidir / Optional target; Termux/proot vs rooted chroot undecided |
| C0/C8 benchmarks | Container baseline only; feature-equivalent and UEFI pair tests still needed / Solo baseline de contenedor; faltan comparación equivalente y boot UEFI pareado |

**Siguiente acción ejecutable / Next executable action:** Repetir los workflows de rootfs y UEFI sobre el HEAD actual de PR #30 (`1b2ce1ba1de20c18c76cf40d284bc18ec38963a7`); revisar el resultado y solo entonces integrar C2. Después, continuar la secuencia C3/C5 ya abierta en PR #31–#36 sin declarar completados los hitos que aún no estén integrados y probados. / Rerun the rootfs and UEFI workflows on PR #30's current HEAD (`1b2ce1ba1de20c18c76cf40d284bc18ec38963a7`); review the result and only then integrate C2. Then continue the C3/C5 sequence already open in PRs #31–#36 without marking milestones complete until they are integrated and tested.
