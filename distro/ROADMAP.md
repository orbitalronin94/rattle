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

**Estado / Status: PROTOTIPOS READ-ONLY Y DRY-RUN; HEADS ACTUALES SIN CI / READ-ONLY AND DRY-RUN PROTOTYPES; CURRENT HEADS HAVE NO CI.**

PR #32 define ahora 15 pruebas de inventario y falla cerrado si `/proc/swaps` es ilegible, está vacío o malformado; su HEAD exacto actual aún no tiene Actions/check-runs. El run histórico [50488644728](https://github.com/orbitalronin94/rattle/actions/runs/50488644728) validó revisiones anteriores (7 tests), no el HEAD actual. / PR #32 now defines 15 inventory tests and fails closed if `/proc/swaps` is unreadable, empty, or malformed; its current exact HEAD has no Actions/check-runs yet. Historical run [50488644728](https://github.com/orbitalronin94/rattle/actions/runs/50488644728) validated earlier revisions (7 tests), not the current HEAD. El inventario solo ofrece discos físicos, excluye dm/md/loop/ram/zram, sigue slaves de dispositivos apilados para resolver el backing y registra holders de discos y particiones. Una auditoría de la pila detectó que la rama antigua #33 había perdido el endurecimiento de `/proc/swaps` de #32: el fallo de lectura se convertía en conjunto vacío y podía declarar resuelto el estado de swap. Se conservó #33 como referencia y se reconstruyó la propuesta limpia en PR #55 sobre el HEAD actual de #32; hereda el parser estricto (cabecera exacta, columnas y números válidos), añade tres regresiones para mountinfo ilegible/vacío/malformado y deja 21 pruebas de inventario más 22 de preflight en #55. Root y boot quedan sin resolver si la tabla completa no valida. PR #55 también exige estado de holders conocido y vacío en disco y particiones; rechaza targets con holders, estado desconocido o uso por LVM/RAID/device-mapper. Ambos HEADs actuales no tienen checks Actions. El run histórico [50488644728](https://github.com/orbitalronin94/rattle/actions/runs/50488644728) validó revisiones anteriores (7 tests de inventario y 13 de preflight), no estas ampliaciones. El inventario lee /proc/self/mountinfo y solo cubre el namespace actual; ahora falla cerrado ante tabla ilegible, vacía o con filas malformadas, pero cualquier futura escritura física exige inspeccionar todos los namespaces accesibles o un entorno live controlado y fallar si alguno no puede inspeccionarse. El preflight sigue siendo dry-run: ruta explícita, WWID/serie, backing root/boot/swap resuelto, target sin mounts/swap/holders y mínimo provisional de 4 GiB; no acepta confirmación ni escribe. PR #36 crea una imagen GPT/UEFI respaldada por fichero regular; no es instalador físico ni sistema de rescate/backup. / PR #32 defines 15 inventory tests and fails closed if `/proc/swaps` is unreadable, empty, or malformed; its current exact HEAD has no Actions/check-runs yet. Historical run [50488644728](https://github.com/orbitalronin94/rattle/actions/runs/50488644728) validated earlier revisions (7 tests), not the current HEAD. The inventory exposes physical disks only, excludes dm/md/loop/ram/zram, follows stacked-device slaves to resolve backing and records disk/partition holders. A stack audit found that the old #33 branch had dropped #32's `/proc/swaps` hardening: a read failure became an empty set and could falsely mark swap state as resolved. The old #33 is retained for reference and the proposal was rebuilt as clean PR #55 on the current #32 HEAD; it inherits the strict parser (exact header, valid columns and numeric fields), adds three regressions for unreadable/empty/malformed mountinfo, and now has 18 inventory tests plus 21 preflight tests on #55. Root and boot are unresolved unless the complete table validates. PR #55 also requires known empty holder state on disks and partitions; it rejects targets with holders, unknown state or LVM/RAID/device-mapper use. Neither current head has Actions checks. Historical run [50488644728](https://github.com/orbitalronin94/rattle/actions/runs/50488644728) validated earlier revisions (7 inventory tests and 13 preflight tests), not these additions. Inventory reads /proc/self/mountinfo and covers only the current namespace; it now fails closed on unreadable, empty, or malformed tables, but any future physical write requires inspection of all accessible namespaces or a controlled live environment and must fail if any cannot be inspected. Preflight remains dry-run: explicit path, WWID/serial, resolved root/boot/swap backing, target without mounts/swap/holders and provisional 4 GiB minimum; it accepts no confirmation and writes nothing. PR #36 creates a GPT/UEFI file-backed image; it is not a physical installer or rescue/backup system.
### C4 — Actualizaciones seguras y rollback / Safe updates and rollback

**Objetivo / Goal:** actualizar con integridad y volver a un estado funcional tras un fallo. / Update with integrity and return to a working state after failure.

**Trabajo / Work:** repositorios firmados, versiones fijadas, transacciones, snapshots o mecanismo equivalente, actualización interrumpida y rollback. / Signed repositories, pinned versions, transactions, snapshots or equivalent mechanism, interrupted-update tests, and rollback.

**Aceptación / Acceptance:** actualización autenticada y rollback probado tras interrupción inducida. / Authenticated update and rollback proven after an induced interruption.

**Estado / Status: PENDIENTE / PENDING.**

### C5 — Seguridad y cadena de suministro / Security and supply chain

**Objetivo / Goal:** poder auditar qué se construyó, con qué fuentes y qué permisos. / Make it possible to audit what was built, from which sources, and with which permissions.

**Trabajo / Work:** SBOM, hashes, procedencia, claves y rotación, permisos, CVE, hardening y política de divulgación. / SBOM, hashes, provenance, keys and rotation, permissions, CVEs, hardening, and disclosure policy.

**Aceptación / Acceptance:** artefactos verificables, secretos fuera del rootfs, política de actualización de seguridad y excepciones documentadas. / Verifiable artifacts, secrets excluded from rootfs, security-update policy, and documented exceptions.

**Estado / Status: IMPLEMENTACIÓN PARCIAL EN PR #34/#35; VALIDACIÓN DEL HEAD ACTUAL PENDIENTE / PARTIAL IMPLEMENTATION IN PR #34/#35; CURRENT HEAD VALIDATION PENDING.** PR #34 genera un SBOM SPDX 2.3 determinista a partir de la base APK instalada; la lectura del tar ahora canonicaliza rutas y rechaza rutas absolutas, traversal y aliases duplicados del fichero de base APK, además de un límite de lectura de 16 MiB y rechazo de miembros truncados (16 tests definidos tras #61). Esto endurece la entrada, pero no equivale a procedencia firmada ni a una garantía completa de supply chain. PR #35 escanea el rootfs para detectar cuentas root desbloqueadas, políticas `doas` prematuras y familias concretas de credenciales. La revisión actual añade detección de claves PKCS#8 cifradas, escaneo incremental por bloques, límite de 1 MiB para `/etc/shadow`, rechazo de aliases symlink/duplicados, rechazo de rutas absolutas y traversal fuera del rootfs, y regresiones para tokens partidos, shadow sobredimensionado y rutas inseguras. La suite define 28 pruebas (recuento de métodos `test_*` en el HEAD actual). El escáner limita `/etc/shadow` a 1 MiB y el contenido regular total a 8 GiB; verifica que cada miembro entregue exactamente los bytes declarados y rechaza streams truncados o sobredimensionados. También rechaza bases passwd/group/shadow truncadas y valida bases únicas, UID 0 exclusivo de root y wheel con GID positivo, dentro del rango de 32 bits y no compartido. El workflow pasó en un HEAD anterior de PR #35 (`49edf491`), pero no hay ejecución para el HEAD actual `c2ab28c`; ese PASS no valida los endurecimientos posteriores ni las 28 pruebas. La cobertura sigue siendo acotada y no es un detector exhaustivo de secretos. No declarar C5 cerrado ni integrar hasta validar el HEAD exacto y ampliar la revisión de procedencia, claves y política CVE. / PR #34 generates a deterministic SPDX 2.3 SBOM from the installed APK database; tar input canonicalizes paths and rejects absolute paths, traversal, duplicate aliases of the APK database file, truncation, and reads above 16 MiB (16 tests defined after #61). This hardens input handling but is not signed provenance or a complete supply-chain guarantee. PR #35 scans the rootfs for unlocked root accounts, premature `doas` policies, and specific credential families. Its current head adds encrypted PKCS#8 key detection, incremental chunk-based scanning, a 1 MiB `/etc/shadow` limit, an aggregate 8 GiB regular-file scan budget, exact member-length checks, and rejection of symlink/duplicate aliases and unsafe paths. The current suite contains 28 `test_*` methods and validates unique passwd/group/shadow databases, UID 0 exclusive to root, and a positive, in-range, unshared wheel GID. The workflow passed on an earlier PR #35 head (`49edf491`), but no run exists for current head `c2ab28c`; that PASS does not validate later hardening or all 28 tests. Coverage remains limited and is not an exhaustive secret detector. Do not close C5 or integrate until the exact head is validated and provenance, key management, and CVE policy are addressed.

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

**Estado / Status: STACK LIMPIO PREPARADO; CI Y NUEVA CAMPAÑA PENDIENTES / CLEAN STACK PREPARED; CI AND FRESH CAMPAIGN PENDING.** La campaña histórica de diez parejas [50515389749](https://github.com/orbitalronin94/rattle/actions/runs/50515389749) obtuvo 9/10 victorias de ciclo y el gate estricto falló correctamente por una derrota individual. Las medianas positivas no son una victoria aceptada. El run posterior [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173) no midió tiempos por un fixture incompleto. La línea divergente antigua #39–#46 se ha reconstruido en una cadena limpia y mergeable: #49 baseline package-equivalent (solo diagnóstico de contenedor); #50 perfil de red ligera; #51 comparador Alpine con equivalencia funcional C2; #52 campaña UEFI pareada; #53 timings por fase e integridad de evidencias. La puerta #53 exige 10/10 en boot, apagado, ciclo y las 11 fases temporales obligatorias, un único informe por grupo, IDs de pareja correctos y ratios recalculados desde duraciones brutas; rechaza datos ausentes, no finitos o inconsistentes. La revisión más reciente añade validación fail-closed de identidad del runner (vacío/unknown/none/null rechazados sin distinguir mayúsculas ni espacios) y versión QEMU no vacía por muestra; commits bb1ec5d y 70c0944. El HEAD exacto 70c0944ac58fa6a035539d8d48f18025da48c728 aún no tiene Actions runs ni check-runs visibles; las nuevas regresiones están pendientes de CI. Los cinco HEADs limpios aún no tienen checks Actions ni mediciones nuevas. Ningún resultado demuestra todavía una victoria frente a Alpine ni frente a Rattle upstream. / **Status: CLEAN STACK PREPARED; CI AND FRESH CAMPAIGN PENDING.** The historical ten-pair campaign [50515389749](https://github.com/orbitalronin94/rattle/actions/runs/50515389749) achieved 9/10 cycle wins and the strict gate correctly failed on one individual loss. Positive medians are not an accepted win. The later run [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173) produced no timings because a fixture was incomplete. The old divergent #39–#46 line has been rebuilt as a clean, mergeable stack: #49 package-equivalent baseline (container diagnostic only); #50 lean-network profile; #51 C2-feature-equivalent Alpine comparator; #52 paired UEFI campaign; #53 phase timings and evidence integrity. Gate #53 requires 10/10 wins for boot, shutdown, cycle and all 11 mandatory timing phases, exactly one report per group, correct pair IDs and ratios recomputed from raw durations; it rejects missing, non-finite or inconsistent data. The latest review adds fail-closed runner identity validation (blank/unknown/none/null rejected regardless of case or whitespace) and a non-empty QEMU version per sample; commits bb1ec5d and 70c0944. Exact HEAD 70c0944ac58fa6a035539d8d48f18025da48c728 has no visible Actions runs or check-runs yet; the new regressions await CI. The five clean heads still have no Actions checks or new measurements. No result yet demonstrates a win against Alpine or upstream Rattle.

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
| C2 primer usuario / First user | PR #30: unicidad root/passwd/shadow y política doas exacta en HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`; no hay Actions/check-runs visibles para ese HEAD / PR #30: unique root/passwd/shadow records and exact doas policy on HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`; no visible Actions/check-runs for that HEAD |
| Android v1 | Objetivo opcional; Termux/proot vs rooted chroot sin decidir / Optional target; Termux/proot vs rooted chroot undecided |
| C0/C8 benchmarks | Container baseline only; feature-equivalent and UEFI pair tests still needed / Solo baseline de contenedor; faltan comparación equivalente y boot UEFI pareado |

**Siguiente acción ejecutable / Next executable action:** Repetir rootfs y UEFI sobre PR #30 HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`; no hay Actions/check-runs visibles para ese commit. PR #36 está en HEAD `717c345a6f98ee02fa15c0e08e6c00eefdf23705` y sigue en conflicto por divergencia de su base apilada; sus fixes de rutas no tienen CI exact-head. Primero consolidar #31–#33 y después reconstruir #36 sobre el HEAD actual de #33, sin copiar ciegamente archivos antiguos. / Rerun rootfs and UEFI on PR #30 HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`; no Actions/check-runs are visible for that commit. PR #36 is at HEAD `717c345a6f98ee02fa15c0e08e6c00eefdf23705` and remains conflicted because its stacked base diverged; its path-safety fixes have no exact-head CI. First consolidate #31–#33, then reconstruct #36 on the current #33 HEAD without blindly copying older files.


## 5. Evidencia reciente C2/UEFI y estado de validación / Recent C2/UEFI evidence and validation status (2026-12-21)

**Español**
- La campaña UEFI pareada anterior (run 50515389749) completó diez parejas funcionales en cinco grupos. Rattle Ronin ganó 9/10 ciclos; medianas observadas: arranque 1,0141×, apagado 1,1071× y ciclo 1,0261× frente a Alpine.
- El gate estricto terminó en **FAIL**: la pareja 8 perdió el ciclo (47,359 s Rattle frente a 47,240 s Alpine). La pareja 10 ganó el ciclo por poco, pero perdió el arranque. No se convierte una mediana favorable en victoria: cada pareja y cada fase obligatoria debe ganar.
- La PR #53 endurece el agregador: exige cinco grupos exactos y diez IDs de pareja correctamente asignados, orden A/B alterno, identidad de runner y metadatos de plataforma, fases completas, duraciones positivas/finite, ratios recalculados desde datos brutos, hashes estables y ciclo = arranque + apagado. El resumen conserva la plataforma por grupo porque los runners efímeros pueden diferir.
- HEAD revisado de #53: `ee219e94ca98f37c1acd5855305747742ed88fb3`; base #52: `cba96fec6e13a947442418a17bf14e308310da93`. El agregador valida orden A/B alterno, identidad de runner y plataforma, cinco grupos/diez IDs, hashes/QEMU estables, las 11 fases y coherencia de tiempos/ratios con datos brutos anidados. Ahora exige 16 comprobaciones funcionales, incluida la identidad exacta `id -un` del primer usuario (`ronintest`). Una auditoría encontró que el segundo arranque infería el bypass por ausencia del prompt, sin leer directamente el marcador persistente. El smoke test ahora inspecciona mediante `doas` autenticado `/var/lib/rattle-ronin/firstboot-v1` en ambos arranques (el marcador tiene intencionadamente modo 0600): exactamente dos líneas (`schema=1` y `username=ronintest`), directorio de estado no enlazado, propiedad de root y modo 0755, y marcador regular no enlazado, propiedad de root y modo 0600. La comprobación agregada del marcador es obligatoria en ambos arranques de Alpine y Rattle; se añadió una regresión específica. La auditoría posterior exige el GUID oficial de la ESP GPT (rechaza el tipo genérico `U`) y una única línea completa de éxito para el marcador, rechazando salida parcial, duplicados y señales contradictorias. La comprobación DHCP exige ahora una concesión IPv4 válida (`lease of … obtained`) y valida sus octetos; un simple intento de descubrimiento ya no cuenta como éxito y la dirección se valida con `ipaddress` para rechazar octetos fuera de rango. También exige exactamente un registro de concesión y rechaza múltiples concesiones ambiguas. Se mantienen la copia de disco aislada por pareja, dos boots persistentes sin snapshot, hostname obtenido ejecutando `hostname` como usuario y validación GPT + ESP con `sfdisk`.
- `test_aggregate_uefi_pair.py` define 23 pruebas y `test_smoke_uefi_pair.py` define ahora 6, incluidas regresiones para marcador ausente/malformado. El HEAD exacto `e7668ed436b58ce8330578ae78046747ae8d809b` no tiene Actions runs ni check-runs visibles; las pruebas **no se consideran ejecutadas ni aprobadas**. La nueva campaña de diez parejas tampoco existe todavía.
- Las comparaciones package-equivalent, C2 feature-equivalent y UEFI siguen siendo tracks separados. Ninguna prueba aislada ni el resultado anterior autoriza declarar victoria global frente a Alpine. La comparación independiente frente a Rattle upstream también sigue siendo obligatoria.
- **Siguiente gate:** conseguir CI sobre el HEAD exacto de cada PR clean (#49–#53), revisar la cadena de artefactos y repetir la campaña UEFI completa. Mantener el FAIL anterior hasta que una campaña reproducible nueva supere todas las celdas estrictas.

**English**
- The previous paired UEFI campaign (run 50515389749) completed ten functional pairs across five groups. Rattle Ronin won 9/10 cycles; observed medians were 1.0141× boot, 1.1071× shutdown, and 1.0261× full cycle versus Alpine.
- The strict gate ended in **FAIL**: pair 8 lost the cycle (Rattle 47.359 s versus Alpine 47.240 s). Pair 10 narrowly won the cycle but lost boot. A favorable median is not a win: every pair and every required phase must win.
- PR #53 hardens aggregation: it requires exactly five groups and correctly assigned pair IDs 1–10, alternating A/B order, runner identity and platform metadata, complete phases, finite positive durations, ratios recomputed from raw evidence, stable disk hashes, and cycle = boot + shutdown. The summary retains platform metadata per group because ephemeral runners may differ.
- Current reviewed #53 HEAD: `ee219e94ca98f37c1acd5855305747742ed88fb3`; #52 base: `cba96fec6e13a947442418a17bf14e308310da93`. The aggregator validates alternating A/B order, runner identity and platform, five groups/ten IDs, stable hashes/QEMU, all 11 phases, and timing/ratio consistency against nested raw evidence. It now requires 16 functional checks, including exact `id -un` identity for the first user (`ronintest`). An audit found that second-boot bypass was inferred from the missing prompt without directly reading the persistent marker. The smoke test now inspects `/var/lib/rattle-ronin/firstboot-v1` through authenticated `doas` on both boots (the marker is intentionally mode 0600): exactly two lines (`schema=1` and `username=ronintest`), a non-symlink root-owned state directory (mode 0755), and a regular non-symlink marker owned by root (mode 0600). Marker proof is a mandatory aggregate check across both boots on both Alpine and Rattle, with a dedicated regression test. A follow-up audit now requires the official GPT ESP GUID (rejecting generic type `U`) and exactly one complete success line for the marker, rejecting partial output, duplicates, and contradictory records. The DHCP check now requires a valid IPv4 lease (`lease of … obtained`) and validates its octets; a discovery attempt alone no longer counts as success, and the address is validated with `ipaddress` to reject out-of-range octets. It also requires exactly one lease record and rejects ambiguous multiple leases. The isolated per-pair disk copy, two persistent boots without snapshots, runtime hostname command, and GPT + ESP validation with `sfdisk` remain in place.
- `test_aggregate_uefi_pair.py` defines 23 tests and `test_smoke_uefi_pair.py` now defines 6, including regressions for missing/malformed marker evidence. Exact HEAD `e7668ed436b58ce8330578ae78046747ae8d809b` has no visible Actions runs or check-runs; tests are **not considered executed or passed**. The new ten-pair campaign has not yet run.
- Package-equivalent, C2 feature-equivalent, and UEFI comparisons remain separate tracks. No isolated test or previous result authorizes a global win over Alpine. The independent Rattle-upstream comparison remains mandatory.
- **Next gate:** obtain CI on the exact HEAD of every clean PR (#49–#53), audit the artifact chain, and repeat the complete UEFI campaign. Keep the previous FAIL until a new reproducible campaign passes every strict cell.


## C3-C — file-backed install image / imagen instalable respaldada por archivo

**ES.** La PR #57 reconstruye el generador de imagen GPT/UEFI sobre la base limpia C3-B (#55), sin heredar el test malformado de la antigua #36. El alcance se limita a crear una imagen regular nueva en OUT_DIR: no hay escritura sobre discos físicos ni modo apply. Se rechazan destinos/sidecars preexistentes, enlaces simbólicos, rutas de salida externas y tamaños no comprendidos entre 4 y 64 GiB. La construcción usa temporales y publicación no-clobber; el manifiesto declara explícitamente el alcance file-backed. Se endureció además la canonicalización de ROOTFS_DIR antes de rm -rf. El workflow incluye validación estática, construcción rootfs e imagen, comprobación GPT/hash/manifiesto y cuatro ciclos QEMU de arranque/C2.

**EN.** PR #57 rebuilds the GPT/UEFI image generator on the clean C3-B (#55) base, without inheriting the malformed test from old #36. Scope is limited to creating a new regular image file in OUT_DIR: there is no physical-disk write or apply mode. Existing targets/sidecars, symlinks, external output paths, and sizes outside 4–64 GiB are rejected. The build uses temporary files and no-clobber publication; the manifest explicitly records the file-backed scope. ROOTFS_DIR canonicalization before rm -rf was also hardened. The workflow includes static validation, rootfs and image construction, GPT/hash/manifest checks, and four QEMU boot/C2 cycles.

- **Estado / Status:** PR #57 abierta; HEAD 643d6e8dded17e17f9a54ed3b54cabdd91a9d324, base C3-B cc5b2243bcd68baabeb4580e8b1fd754a9235fff. mergeable=clean; 0 check-runs y 0 workflow runs en el HEAD exacto. Los tests y el workflow están definidos, pero no se consideran ejecutados ni aprobados. / PR #57 open; mergeable=clean; zero check-runs and zero workflow runs on the exact HEAD. Tests and workflow are defined, but are not considered executed or passed.
- **Siguiente gate / Next gate:** obtener CI exact-head, revisar fallos reales de shell/Alpine/QEMU y comprobar que el artefacto arranca y supera C2 en cuatro ciclos independientes. Mantener el gate de instalación física cerrado hasta diseñar y auditar un flujo separado de apply, confirmación destructiva, verificación de destino y recuperación. / Obtain exact-head CI, review real shell/Alpine/QEMU failures, and verify that the artifact boots and passes C2 across four independent cycles. Keep physical installation gated until a separate apply flow, destructive confirmation, target verification, and recovery design are implemented and audited.


**Auditoría C3-C adicional / Additional C3-C audit.** Se detectó y eliminó un `rm -rf ROOTFS_DIR` heredado que seguía ejecutándose antes de validar la ruta. Ahora la única eliminación recursiva ocurre después de canonicalizar OUT_DIR y validar contención, basename y symlink. / An inherited `rm -rf ROOTFS_DIR` was found and removed from before path validation. The only recursive deletion now occurs after canonicalizing OUT_DIR and validating containment, basename, and symlink status. PR #57 exact HEAD: `643d6e8dded17e17f9a54ed3b54cabdd91a9d324`; CI still absent.


### C3-B follow-up — unreadable swap table / tabla de swap ilegible

**ES.** La auditoría encontró que `parse_swaps()` devuelve `None` si `/proc/swaps` no se puede leer o validar, mientras que el consumidor intentaba iterarlo y terminaba con una excepción. Ahora el inventario mantiene el modo de solo lectura y marca `swap_backing_resolved=false`; se añadió una regresión para el archivo ilegible. Commits de #55: `51fc584985cd7bdc421d72d00b1391cb98eb9578` y `cf603238ca97e7adb66c8041285b379409328c79`.

**EN.** The audit found that `parse_swaps()` returns `None` when `/proc/swaps` cannot be read or validated, while its consumer attempted to iterate it and crashed. The inventory now remains read-only and marks `swap_backing_resolved=false`; a regression covers an unreadable file. PR #55 commits: `51fc584985cd7bdc421d72d00b1391cb98eb9578` and `cf603238ca97e7adb66c8041285b379409328c79`.

- **Estado / Status:** PR #55 advanced to exact HEAD `a35db1a9d5dfee1d60d1f7aba2d07e25811c62af`. Its `--minimum-size-gib` parser rejects NaN, infinities, zero, negatives, and finite values whose GiB-to-byte conversion exceeds signed 64-bit range; regression inputs include `1e308` and `8589934592`. The preflight suite defines 22 tests. No exact-head Actions run/check-run or test execution is claimed. PR #58 is still based on `cf603238ca97e7adb66c8041285b379409328c79` and is 18 commits ahead / 4 behind #55; it requires a real rebase before integration.
- **Siguiente gate / Next gate:** refresh the #57 stack onto the current #55 head, then run exact-head CI and audit the image builder and rootfs archive handling before considering integration. / Actualizar la pila #57 sobre el HEAD actual de #55, ejecutar CI exact-head y auditar el generador de imagen y el tratamiento del archivo rootfs antes de considerar la integración.


### C3-C current-stack rebuild — PR #58 / reconstrucción sobre la pila actual

**ES.** La #58 reconstruye el generador de imagen instalable respaldada por archivo sobre el HEAD actual de C3-B (#55), `cf603238ca97e7adb66c8041285b379409328c79`; la antigua #57 estaba basada dos commits atrás. Se trasladó el smoke UEFI endurecido de #53: DHCP requiere una concesión IPv4 válida y única; se comprueban hostname e identidad exacta `ronintest`; el marcador persistente de primer arranque se inspecciona mediante `doas` y se valida contenido, propietario y permisos; GPT debe contener el GUID oficial de EFI System Partition. La campaña de la imagen ejecuta cuatro boots/shutdowns persistentes sobre el mismo disco. El smoke ahora falla si cualquier check requerido no es exactamente `true`, y se añadieron pruebas unitarias al workflow.

**EN.** PR #58 rebuilds the file-backed install-image generator on the current C3-B (#55) head, `cf603238ca97e7adb66c8041285b379409328c79`; the older #57 was based two commits behind. It carries the hardened #53 UEFI smoke: DHCP requires one valid IPv4 lease; exact hostname and `ronintest` identity are checked; the persistent first-boot marker is inspected through `doas` with content, owner, and permissions validated; GPT must contain the official EFI System Partition GUID. The image campaign runs four persistent boots/shutdowns against the same disk. The smoke now fails unless every required check is exactly `true`, and unit tests are wired into the workflow.

- **Estado / Status:** PR #58 abierta, base snapshot #55 `cf603238ca97e7adb66c8041285b379409328c79`, HEAD `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`. Tras los nuevos commits de #55, la comparación confirma divergencia: #58 está 18 commits por delante y 4 por detrás, con merge-base `cf603238ca97e7adb66c8041285b379409328c79`; no se ha intentado un rebase artificial mediante la API de contenidos. La auditoría encontró que el workflow nuevo solo en la rama de PR no podía dispararse en `pull_request`; los jobs de imagen instalable y cuatro ciclos QEMU se trasladaron al workflow existente `ronin-uefi-image.yml`, presente también en la base. Una revisión posterior detectó `push.paths:` vacío; se añadieron listas explícitas equivalentes para `pull_request` y `push`, y se mantiene eliminado el workflow duplicado. El HEAD exacto sigue sin Actions runs ni check-runs visibles; no se afirma ejecución ni aprobación. El builder del rootfs comprueba `tar`, `gzip`, `apk info` y `sort` de forma independiente, limpia temporales, sustituye el archivo comprimido atómicamente y comprueba al inicio las dependencias de empaquetado. El generador de imagen también evita `tar | grep -q` al comprobar `/etc/shadow`: extrae el miembro completo a un temporal y deja que `tar` falle bajo `set -e`; la revisión no ha demostrado un path traversal concreto. PR #57 es histórica y no debe integrarse. / PR #58 remains open on the #55 base snapshot `cf603238ca97e7adb66c8041285b379409328c79`, HEAD `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`. After the latest #55 commits, a branch comparison confirms divergence: #58 is 18 commits ahead and 4 behind #55, with merge-base `cf603238ca97e7adb66c8041285b379409328c79`; no pseudo-rebase through the contents API has been attempted. The newly added workflow could not trigger on `pull_request` because it did not exist on the PR base; install-image and four-cycle QEMU jobs were moved into the existing `ronin-uefi-image.yml`, which is present on the base. A follow-up review found an empty `push.paths:` block; explicit matching path lists are now present for both `pull_request` and `push`, and the duplicate workflow remains removed. No Actions runs or check-runs are visible for the exact HEAD; no test execution or pass is claimed. The rootfs builder now checks `tar`, `gzip`, `apk info`, and `sort` independently, cleans temporary files, atomically replaces the compressed archive, and preflights its packaging dependencies. The image builder also removes the `tar | grep -q` check around `/etc/shadow`: it writes the complete member to a temporary file and lets `tar` fail under `set -e`. The archive review has not demonstrated a concrete path-traversal exploit. PR #57 is historical and must not be merged.
- **Siguiente gate / Next gate:** ejecutar el workflow completo en el HEAD exacto de #58; revisar el build rootfs/imagen, hashes, GPT/ESP, y los cuatro ciclos QEMU. Mantener el modo apply físico, rollback y recuperación fuera de alcance hasta una implementación separada y auditada.

- **DHCP evidence gate:** #58 now rejects unusable IPv4 lease classes (unspecified, loopback, link-local, multicast and reserved) while preserving private QEMU leases; regression cases were added. Exact HEAD `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` has zero recorded Actions runs/check-runs at the latest check; tests are not claimed executed or passed. / **Gate de evidencia DHCP:** #58 rechaza clases IPv4 no utilizables (no especificada, loopback, link-local, multicast y reservadas) y conserva las direcciones privadas de QEMU; se añadieron regresiones. El HEAD exacto `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` no tiene ejecuciones Actions/check-runs registradas en la última comprobación; no se afirma que los tests se hayan ejecutado ni aprobado.


**C3-C DHCP lease usability / Usabilidad de concesión DHCP.** #58 now rejects IPv4 lease records for unspecified, loopback, link-local, multicast, and reserved addresses; private QEMU user-network leases remain valid. Regression cases cover all rejected classes and duplicate leases. This is a source-level hardening only. Exact #58 HEAD `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` still has no Actions run/check-run; no tests are claimed executed or passed. / #58 rechaza ahora concesiones IPv4 no especificadas, loopback, link-local, multicast y reservadas; las direcciones privadas de la red QEMU siguen siendo válidas. Las regresiones cubren todas las clases rechazadas y las concesiones duplicadas. Es solo un endurecimiento del código: el HEAD exacto `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` sigue sin Actions run/check-run; no se afirma que los tests se hayan ejecutado ni aprobado.


**C3-B CLI input validation / Validación de entrada CLI.** The current #55 preflight rejects non-finite and non-positive `--minimum-size-gib` values at argparse time, before inventory access; regression inputs cover `nan`, `inf`, `-inf`, `0`, `-1`, and a valid value. No test execution or exact-head Actions pass is claimed. / El preflight actual de #55 rechaza valores no finitos y no positivos de `--minimum-size-gib` durante el análisis argparse, antes de acceder al inventario; la regresión cubre `nan`, `inf`, `-inf`, `0`, `-1` y un valor válido. No se afirma ejecución de tests ni aprobación de Actions para el HEAD exacto.


- **C5 SBOM timestamp hardening / Endurecimiento temporal del SBOM:** commit `a654707d7dbb837a9ec2357712d803eb1a98d183` maps platform timestamp conversion failures to a controlled `SbomError`; regression for epoch `10**30` is in `485626487f9ca60db81fd99b1f4ad1220ffd8e0f`. Added, not executed; no pass claimed. PR #34 now reports mergeable=true, but exact HEAD 485626487f9ca60db81fd99b1f4ad1220ffd8e0f has no Actions/check-runs; #35's stacked base remains stale. PR #61 is a two-file follow-up on #34 HEAD 485626487f9ca60db81fd99b1f4ad1220ffd8e0f: it replaces unbounded getmembers() with incremental reading, caps TAR metadata at 100,000 members, and adds a regression. #61 HEAD ed92b416374b67678aa0f67a1f03e064aa633ac2 has 17 defined test methods and zero Actions/check-runs; no pass is claimed. PR #60 is a two-file follow-up based on #35 head c2ab28c; head fe0eec5715caf18cd6c8e6ca9e678cf7eee54770 adds four regressions for Unicode GIDs (wheel and another group), a 5,000-digit decimal GID, and the 100,000-member archive metadata cap. The scanner validates canonical ASCII decimal GIDs and bounds them to ten digits before int(), preventing Unicode digit conversion errors and Python's integer-string conversion limit. #60 also has no Actions/check-runs; 32 tests are defined across #35 and the follow-up, with no pass claimed. / El commit `a654707d7dbb837a9ec2357712d803eb1a98d183` transforma los fallos de conversión temporal de la plataforma en un `SbomError` controlado; la regresión para la época `10**30` está en `485626487f9ca60db81fd99b1f4ad1220ffd8e0f`. Añadida, no ejecutada; no se afirma aprobación. PR #34 ahora indica mergeable=true, pero su HEAD exacto 485626487f9ca60db81fd99b1f4ad1220ffd8e0f no tiene Actions/check-runs; la base apilada de #35 sigue desactualizada. PR #60 es un follow-up de dos archivos sobre el HEAD #35 c2ab28c; su HEAD fe0eec5715caf18cd6c8e6ca9e678cf7eee54770 añade cuatro regresiones: GID Unicode (wheel y otro grupo), GID decimal de 5.000 dígitos y límite de 100.000 miembros en el archivo TAR. El escáner valida GID ASCII decimal canónico y limita a diez dígitos antes de llamar a int(), evitando tanto Unicode digit conversion errors como el límite de conversión de enteros de Python. El HEAD #60 tampoco tiene Actions/check-runs; 32 pruebas definidas entre la base #35 y el follow-up, ninguna aprobación afirmada.


### C3-B — preflight size conversion overflow / overflow en conversión del tamaño

**ES.** Una revisión adicional detectó que el parser de `--minimum-size-gib` aceptaba valores positivos finitos tan grandes que la multiplicación por GiB podía convertirse en infinito y hacer que `int()` lanzara `OverflowError` fuera del manejo de errores CLI. #55 ahora comprueba también que el tamaño escalado sea finito y no supere el máximo de bytes con signo de 64 bits, antes de devolver el valor. La regresión añade `1e308` y `8589934592`; la suite de preflight define ahora 22 métodos `test_*`. HEAD exacto: `a35db1a9d5dfee1d60d1f7aba2d07e25811c62af`. No hay ejecución de Actions ni tests acreditada en este HEAD. La #58 sigue divergente respecto a #55: 18 commits por delante y 4 por detrás, con merge-base `cf603238ca97e7adb66c8041285b379409328c79`; necesita rebase real antes de integración.

**EN.** A further review found that `--minimum-size-gib` accepted positive finite values so large that multiplying by GiB could become infinity and make `int()` raise an `OverflowError` outside the CLI error handling. #55 now also verifies that the scaled byte count is finite and does not exceed the signed 64-bit byte maximum before returning the value. Regression inputs now include `1e308` and `8589934592`; the preflight suite defines 22 `test_*` methods. Exact HEAD: `a35db1a9d5dfee1d60d1f7aba2d07e25811c62af`. No Actions run or test execution is evidenced for this HEAD. #58 remains diverged from #55: 18 commits ahead and 4 behind, with merge-base `cf603238ca97e7adb66c8041285b379409328c79`; it needs a real rebase before integration.


### C3-B — unknown sysfs safety flags / flags de seguridad sysfs desconocidos

**ES.** Una auditoría detectó que `read_int()` convertía la ausencia o corrupción de `/sys/block/<device>/ro` y `removable` en cero. Eso podía presentar como escribible o no extraíble un dispositivo cuyo estado real era desconocido. #55 ahora usa `read_bool_flag()`, que solo acepta exactamente `0` o `1` y devuelve `None` ante ausencia o valor malformado; el preflight ya rechaza ambos estados desconocidos y el inventario de texto los etiqueta explícitamente como `UNKNOWN`. Añadidas regresiones para valores ausentes, inválidos y para el rechazo de flags desconocidos. La suite define 21 métodos de inventario y 22 de preflight. HEAD exacto: `a35db1a9d5dfee1d60d1f7aba2d07e25811c62af`; no hay CI exact-head ni ejecución de tests acreditada.

**EN.** An audit found that `read_int()` converted missing or malformed `/sys/block/<device>/ro` and `removable` values to zero. That could represent an unknown device state as writable or non-removable. #55 now uses `read_bool_flag()`, which accepts only exact `0` or `1` and returns `None` for missing or malformed values; preflight already rejects both unknown states and text inventory output explicitly labels them `UNKNOWN`. Regressions cover missing, invalid and rejected unknown flags. The suites define 21 inventory test methods and 22 preflight test methods. Exact HEAD: `a35db1a9d5dfee1d60d1f7aba2d07e25811c62af`; no exact-head CI or test execution is evidenced.
