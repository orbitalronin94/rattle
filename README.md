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
| PR #26: diseño C2 | Diseño documental de primer arranque seguro y creación de usuario local. No modifica aún el rootfs ni implementa el flujo. |
| PR #53: gate UEFI estricto | La campaña histórica obtuvo 9/10 victorias de ciclo, pero el gate falló por una derrota individual; la siguiente campaña y CI del HEAD exacto siguen pendientes. |
| PR #55: preflight C3-B | Preflight dry-run; `--minimum-size-gib` rechaza NaN/Inf, valores no positivos y conversiones fuera del rango de bytes de 64 bits; 22 tests definidos. HEAD `d3ce4df`; CI exact-head pendiente. |
| PR #58: imagen C3-C | Generador de imagen GPT/UEFI respaldada por fichero y cuatro ciclos QEMU persistentes; sigue 2 commits detrás y divergente respecto al HEAD actual de #55; sin CI exacto. |
| PR #60: hardening C5 | Rechazo de GID Unicode y GID decimal sobredimensionado antes de convertir; cuatro regresiones nuevas sobre la base de #35: dos GID Unicode, GID decimal de 5.000 dígitos y límite de metadatos de 100.000 miembros TAR. 32 tests definidos en total; sin CI exacto; no integrado. |

### Evidencia de arranque

La imagen de laboratorio ha demostrado un arranque UEFI/OVMF con kernel Linux, root ext4 montado por UUID, OpenRC, DHCP y ejecución de RONIN Core. Esto valida el camino de laboratorio cubierto por esos tests, no compatibilidad universal ni una instalación de producción.

### Estado de la matriz de apagado C1

La matriz completa [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) terminó con **20/20 ciclos válidos**: cinco grupos, cuatro arranques independientes por grupo. Los cinco JSON de evidencia confirman UEFI/OVMF, GPT, hostname/login, DHCP, ejecución de RONIN Core, handler ACPI, marcador `RONIN_ACPI_POWER_EVENT`, `Power down` del kernel y apagado limpio. Los 20 logs serie individuales confirman los marcadores de login, ACPI y apagado. La ejecución corresponde al HEAD exacto de PR #24 (`42c35716bad481dda39d5d2bd8a7bb8ec3d1e053`) y los ocho check-runs terminaron SUCCESS.

Mediana observada de arranque hasta la prueba de login: 59,887 s (rango 42,020–71,119 s); mediana de apagado: 5,880 s (rango 5,186–7,613 s). Son tiempos bajo QEMU/TCG en CI, no mediciones de hardware físico. C1 está superado e integrado en main.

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

### Puerta doble obligatoria para v1 / Mandatory dual gate for v1

**No habrá v1 hasta ganar en las dos líneas:** Rattle upstream (toolchain, compilador, AnTT y modelo x86, donde sean modificados o se afirme una mejora) y Alpine (distribución, con perfiles funcionalmente equivalentes). Ambas líneas se aceptan por separado; no se compensan derrotas con promedios globales. Cada celda de rendimiento requiere al menos diez parejas A/B y 10/10 victorias, sin empates ni regresiones funcionales. La regla completa y la matriz por componente están en [docs/DUAL-COMPETITIVE-ACCEPTANCE.md](docs/DUAL-COMPETITIVE-ACCEPTANCE.md).

**There will be no v1 until both tracks are won:** upstream Rattle (toolchain, compiler, AnTT and x86 model, wherever modified or claimed as improved) and Alpine (the distribution, using functionally equivalent profiles). The tracks are accepted independently; losses cannot be offset by global averages. Each performance cell requires at least ten A/B pairs and 10/10 wins, with no ties or functional regressions. The full rule and component matrix are in [docs/DUAL-COMPETITIVE-ACCEPTANCE.md](docs/DUAL-COMPETITIVE-ACCEPTANCE.md).

### Estado de la línea Rattle upstream / Upstream Rattle track status

La auditoría del fork frente a upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56` confirma que todavía no hemos optimizado el compilador, AnTT ni el modelo x86. El único cambio de comportamiento dentro del bootstrap upstream es la caché persistente de AnTT, activable mediante `RATTLE_PERSIST_ANTT_CACHE=1`. No es aún una victoria demostrada.

The fork audit against upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56` confirms that we have not yet optimized the compiler, AnTT, or x86 model. The only behavioral change inside the upstream bootstrap is persistent AnTT caching, enabled with `RATTLE_PERSIST_ANTT_CACHE=1`. This is not yet a demonstrated win.

- El runner pareado ahora registra variables de entorno distintas por variante y el gate verifica que cada muestra respete su configuración.
- Se ha preparado un torneo aislado de stage 0: caché upstream fría por ejecución frente a caché Ronin persistente precalentada; mismo host, dependencias y `JOBS=2`.
- El workflow manual ejecuta primero los tests del harness y exige diez parejas, política de caché correcta, 10/10 victorias estrictas, sin regresión de RSS y SHA-256 idéntico del compilador generado en cada pareja.
- El harness elimina `OUTPUT.work` en cada muestra (stage 0 reanuda trabajo si ese directorio persiste) y registra el número de archivos de caché antes/después.
- El workflow está preparado, pero aún no hay ejecución CI ni torneo medido. No se afirma ninguna mejora frente a Rattle upstream.

- The paired runner now records per-variant environment overrides, and the gate verifies that every sample used its declared configuration.
- An isolated stage-0 tournament is prepared: upstream cache cold on every invocation versus a pre-warmed persistent Ronin cache; same host, dependencies, and `JOBS=2`.
- The manual workflow first runs the harness unit tests, then requires ten pairs, the expected cache policy, 10/10 strict wins, no RSS regression, and identical stage-0 compiler SHA-256 within every pair.
- The harness clears `OUTPUT.work` for every sample (stage 0 resumes prior work if that directory survives) and records cache-file counts before/after.
- The workflow is ready, but CI and the tournament have not run. No upstream performance improvement is claimed.

Documentación y código: [auditoría Rattle upstream](docs/UPSTREAM-RATTLE-COMPARISON.md), [workflow manual](.github/workflows/ronin-upstream-rattle-cache-tournament.yml), [gate pareado](rattle/tools/PAIRED-BENCHMARK-GATE.md).

Documentation and code: [upstream Rattle audit](docs/UPSTREAM-RATTLE-COMPARISON.md), [manual workflow](.github/workflows/ronin-upstream-rattle-cache-tournament.yml), [paired gate](rattle/tools/PAIRED-BENCHMARK-GATE.md).

### Último benchmark Docker documentado

El benchmark más reciente es el run [50483272269](https://github.com/orbitalronin94/rattle/actions/runs/50483272269): diez parejas alternadas en el mismo host x86-64, Docker 29.4.2, 2 vCPU, 1 GiB de RAM y red desactivada.

- Mediana independiente del ciclo create/start/probe/stop: Alpine **164,615 ms**; Rattle Ronin **162,715 ms** (esta comparación simple favorece a Rattle aproximadamente un 1,2 %).
- Mediana de la razón pareada Rattle/Alpine: **0,9558**; la lectura pareada favorece ligeramente a Alpine.
- Parejas ganadas: Rattle **4/10**; Alpine **6/10**; empates **0**.
- Diferencia pareada mediana Alpine menos Rattle: **−6,961 ms**.
- p95: Alpine **7.386,947 ms** (outlier de arranque en frío); Rattle **272,611 ms**.
- Rootfs: Alpine **8.888 KiB y 16 paquetes**; Rattle **81.864 KiB y 43 paquetes**.
- Rattle incluye OpenRC, kernel/initramfs y RONIN Core 0.1.0; las imágenes no son equivalentes.

Las dos vistas de la misma muestra no dan una señal concluyente: la mediana no pareada favorece levemente a Rattle, mientras que la mediana pareada y el recuento de victorias favorecen a Alpine. Debe tratarse como resultado mixto, no como victoria de ninguno. Este test solo mide el ciclo de vida de un contenedor Docker. No mide boot UEFI, tiempo de arranque del kernel, memoria pico, throughput, seguridad ni rendimiento global.

### Auditoría posterior / Subsequent audit

La campaña UEFI pareada antigua (run [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173)) no produjo mediciones: falló una prueba estática por un fixture incompleto. El trabajo se reconstruyó sobre una cadena limpia: #49–#50 baseline y perfil de red; #51 comparador C2; #52 campaña UEFI; #53 integridad de evidencias. La nueva puerta exige las 11 fases temporales, un informe por grupo, IDs de pareja correctos y ratios recalculados desde tiempos brutos; rechaza valores no finitos o inconsistentes. Los HEADs #49–#53 aún no tienen checks Actions, así que no hay mediciones nuevas ni victoria demostrada. Los resultados anteriores afectados por servicios omitidos no cuentan como victorias equivalentes.

The earlier paired UEFI campaign (run [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173)) produced no measurements because a static test fixture was incomplete. The work has been reconstructed as a clean stack: #49–#50 baseline/network profile; #51 C2 comparator; #52 paired UEFI campaign; #53 evidence integrity. The new gate requires all 11 timing phases, one report per group, correct pair IDs and ratios recomputed from raw timings; it rejects non-finite or inconsistent values. PR heads #49–#53 still have no Actions checks, so there are no new measurements and no demonstrated win. Earlier results affected by omitted services do not count as equivalent wins.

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
| C2 | Sistema mínimo utilizable y usuario no-root | PR #30: doas exacto, root passwd/shadow únicos, UID 0 exclusivo y wheel con GID canónico de 32 bits; el stack limpio #49–#53 hereda la misma política y sus tests; CI exact-HEAD pendiente; abierto y no integrado |
| C3 | Instalador y recuperación | #32 inventario read-only (15 pruebas definidas); #55 reconstruye el preflight sobre el HEAD actual de #32, conserva el parser estricto de `/proc/swaps` y falla cerrado ante mountinfo ilegible/vacío/malformado (18 pruebas de inventario + 22 de preflight en #55); CI exact-head pendiente; #36 construye imagen UEFI file-backed de 4 GiB; publicación atómica y regresiones de rutas. PR #36 sigue en conflicto; CI exact-head, hardware, todos los namespaces, rescate y escritor físico pendientes |
| C4 | Actualizaciones seguras y rollback | Pendiente |
| C5 | Seguridad y cadena de suministro | SBOM PR #34 endurecido contra rutas absolutas/traversal, aliases duplicados, límite de 16 MiB y rechazo de lecturas truncadas (16 tests definidos; PR #61 añade límite de 100.000 miembros TAR y regresión, sin CI exacto); escáner PR #35 con PKCS#8 cifrado, lectura por bloques, límite de 1 MiB para shadow, presupuesto agregado de 8 GiB, verificación de longitud exacta, rechazo de rutas/aliases inseguros y validación de root UID 0/wheel GID (28 tests en #35; #60 añade cuatro regresiones: dos GID Unicode, GID de 5.000 dígitos y límite TAR de 100.000 miembros). El workflow pasó en un HEAD anterior (#35, SHA 49edf491), pero no hay run para el HEAD actual c2ab28c ni para #60 HEAD fe0eec57; no extrapolar ese PASS. CI exact-HEAD pendiente; nada integrado |
| C6 | Integración Rattle + AnTT | Gate pareado endurecido contra NaN/Inf, ratios/resúmenes manipulados y SHA no fijados; 19 tests definidos; workflow stage 0 aún sin ejecutar y sin victoria upstream |
| C7 | RONIN Core como herramienta de la distro | Runtime, APK y smoke guest; suite funcional ampliada pendiente |
| C8 | Torneo de rendimiento | Run histórico 50515389749: los diez pares y cinco grupos completaron las comprobaciones funcionales; Rattle ganó 9/10 ciclos. Medianas: boot 1,0141×, apagado 1,1071× y ciclo 1,0261×; aun así, el gate estricto dio FAIL por una derrota individual. Stack limpio: #49 baseline package-equivalent; #50 red ligera; #51 equivalencia C2; #52 UEFI pareado; #53 integridad de fases (11 obligatorias), grupos/IDs exactos y ratios desde datos brutos. Los cinco HEADs no tienen CI; sin victoria aceptada frente a Alpine ni upstream |
| C9 | Pruebas en hardware real | Pendiente |
| C10 | Beta pública | Pendiente |
| C11 | Rattle Ronin 1.0 mantenible | BLOQUEADO hasta superar las líneas Rattle upstream y Alpine y cerrar todos los gates |
| Android v1 | Entorno de usuario ARM64 sobre Android | Objetivo opcional; vía sin decidir |

El plan detallado, los gates y los criterios de aceptación están en [distro/ROADMAP.md](distro/ROADMAP.md).

## Plan de ejecución posterior a C1

Después de cerrar C1, el orden propuesto es: C2 primer usuario y sistema mínimo; C5 seguridad y cadena de suministro como trabajo transversal; C3 instalación y recuperación; C4 actualizaciones firmadas y rollback; C6 integración Rattle/AnTT; C7 ampliación funcional de RONIN Core; C8 benchmarks de perfiles equivalentes; C9 hardware real; C10 beta pública; C11 mantenimiento 1.0. Los diseños y auditorías pueden prepararse en paralelo, pero la implementación del rootfs C2 espera a C1, el instalador espera a C2 y las actualizaciones esperan a que instalación/estado y firma estén definidos. Android ARM64 sigue siendo una línea opcional separada. Los gates y entregables detallados están en [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. Lo que todavía no existe

- No hay ISO de producción ni instalador.
- El flujo de primer usuario y login no-root está implementado en PR #30. El HEAD actual (`beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`) no tiene ejecuciones Actions/check-runs visibles; el resultado histórico 20/20 no valida este HEAD. Sigue sin integrarse en `main`.
- No hay sistema de actualización, rollback o recuperación validado.
- No hay soporte Android v1 implementado.
- No hay compatibilidad universal con hardware.
- No se ha demostrado una ventaja global de rendimiento frente a Alpine ni una mejora aceptada frente a Rattle upstream.
- v1 está bloqueada hasta superar ambas líneas competitivas, componente por componente, según [la puerta doble](docs/DUAL-COMPETITIVE-ACCEPTANCE.md).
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
- [Puerta competitiva doble Rattle + Alpine](docs/DUAL-COMPETITIVE-ACCEPTANCE.md)
- [Comparación Rattle upstream](docs/UPSTREAM-RATTLE-COMPARISON.md)
- [Gate pareado de benchmarks](rattle/tools/PAIRED-BENCHMARK-GATE.md)
- [Torneo de caché stage 0](.github/workflows/ronin-upstream-rattle-cache-tournament.yml)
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
| PR #24: C1 matrix | Repeated ACPI boot/shutdown harness, with per-cycle logs and validation of the handler marker, kernel Power down, and QEMU exit. The 20/20 acceptance gate passed in run 50483272297 and is integrated into main. |
| PR #26: C2 design | Documented secure first-boot and local-user creation design. It does not yet modify the rootfs or implement that flow. |
| PR #53: strict UEFI gate | The historical campaign achieved 9/10 cycle wins, but the strict gate correctly failed on one individual loss; a fresh campaign and exact-head CI remain pending. |
| PR #55: C3-B preflight | Dry-run installer preflight with finite-positive `--minimum-size-gib` validation plus a 64-bit byte-conversion ceiling; 22 tests defined. HEAD `d3ce4df`; exact-head CI pending. |
| PR #58: C3-C image | File-backed GPT/UEFI image generator and four persistent QEMU cycles; still two commits behind and diverged from current #55 head; no exact-head CI. |
| PR #60: C5 hardening | Rejects Unicode and oversized decimal GIDs before conversion; adds four regressions on the #35 base: two Unicode GIDs, a 5,000-digit decimal GID, and a 100,000-member TAR metadata cap. 32 tests defined in total; no exact-head CI; not merged. |

### Boot evidence

The laboratory image has demonstrated UEFI/OVMF boot with the Linux kernel, ext4 root mounted by UUID, OpenRC, DHCP, and RONIN Core execution. This validates the laboratory path covered by those tests, not universal hardware compatibility or a production installation.

### C1 clean-shutdown matrix status

The complete matrix [50483272297](https://github.com/orbitalronin94/rattle/actions/runs/50483272297) finished with **20/20 valid cycles**: five groups, four independent boots per group. All five evidence JSON files confirm UEFI/OVMF, GPT, hostname/login, DHCP, RONIN Core execution, ACPI handler, `RONIN_ACPI_POWER_EVENT` marker, kernel `Power down`, and clean shutdown. The 20 individual serial logs confirm login, ACPI, and shutdown markers. This run tested the exact PR #24 HEAD (`42c35716bad481dda39d5d2bd8a7bb8ec3d1d053`), and all eight check runs concluded SUCCESS.

Observed median boot-to-login-test time: 59.887 s (range 42.020–71.119 s); median shutdown: 5.880 s (range 5.186–7.613 s). These are QEMU/TCG CI timings, not physical-hardware measurements. C1 has passed and is integrated into main.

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

### Mandatory dual v1 gate

**There will be no v1 until both tracks are won:** upstream Rattle (toolchain, compiler, AnTT and x86 model, wherever modified or claimed as improved) and Alpine (the distribution, using functionally equivalent profiles). The tracks are accepted independently; losses cannot be offset by global averages. Each performance cell requires at least ten A/B pairs and 10/10 wins, with no ties or functional regressions. See the [full component matrix and release rule](docs/DUAL-COMPETITIVE-ACCEPTANCE.md).

### Upstream Rattle track status

The fork audit against upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56` confirms that we have not yet optimized the compiler, AnTT, or x86 model. The only behavioral change inside the upstream bootstrap is persistent AnTT caching, enabled with `RATTLE_PERSIST_ANTT_CACHE=1`. This is not yet a demonstrated win.

- The paired runner now records per-variant environment overrides, and the gate verifies that every sample used its declared configuration.
- An isolated stage-0 tournament is prepared: upstream cache cold on every invocation versus a pre-warmed persistent Ronin cache; same host, dependencies, and `JOBS=2`.
- The manual workflow first runs the harness unit tests, then requires ten pairs, the expected cache policy, 10/10 strict wins, no RSS regression, and identical stage-0 compiler SHA-256 within every pair.
- The workflow is ready but has not run. No upstream performance improvement is claimed.

Documentation and code: [upstream Rattle audit](docs/UPSTREAM-RATTLE-COMPARISON.md), [manual workflow](.github/workflows/ronin-upstream-rattle-cache-tournament.yml), [paired gate](rattle/tools/PAIRED-BENCHMARK-GATE.md).

### Latest documented Docker benchmark

The latest benchmark is run [50483272269](https://github.com/orbitalronin94/rattle/actions/runs/50483272269): ten alternating pairs on the same x86-64 host, Docker 29.4.2, 2 vCPUs, 1 GiB RAM, and networking disabled.

- Independent median create/start/probe/stop lifecycle: Alpine **164.615 ms**; Rattle Ronin **162.715 ms** (this simple comparison favours Rattle by about 1.2%).
- Median paired Rattle/Alpine ratio: **0.9558**; the paired comparison slightly favours Alpine.
- Pair wins: Rattle **4/10**; Alpine **6/10**; ties **0**.
- Median paired Alpine-minus-Rattle difference: **−6.961 ms**.
- p95: Alpine **7,386.947 ms** (cold-start outlier); Rattle **272.611 ms**.
- Rootfs: Alpine **8,888 KiB and 16 packages**; Rattle **81,864 KiB and 43 packages**.
- Rattle includes OpenRC, kernel/initramfs, and RONIN Core 0.1.0; the images are not feature-equivalent.

The two views of the same sample are not conclusive: the unpaired median slightly favours Rattle, while the paired median and win count favour Alpine. Treat this as a mixed result, not a win for either system. This test measures only Docker container lifecycle. It does not measure UEFI boot, kernel boot time, peak memory, throughput, security, or overall performance.

### Subsequent audit

The earlier ten-pair C2 UEFI campaign [50515389749](https://github.com/orbitalronin94/rattle/actions/runs/50515389749) did produce measurements: Rattle won 9/10 complete cycles. Median speedups were 1.0141× boot (+1.41%), 1.1071× shutdown (+10.71%), and 1.0261× cycle (+2.61%). The strict gate correctly failed because pair 8 lost by 0.119 s (47.359 s Rattle vs 47.240 s Alpine), despite the positive medians. This is a promising diagnostic result, not an accepted win. A later campaign [50538181173](https://github.com/orbitalronin94/rattle/actions/runs/50538181173) produced no timings because a static fixture was incomplete. The old PR39–#46 train was reconstructed into clean stacked PRs #49–#53: package-equivalent baseline, lean network profile, C2 feature equivalence, paired UEFI, and stage/evidence integrity. PR #53 now requires all 11 timing phases, exact group/pair mapping, finite ratios and raw-duration recomputation. A further evidence audit found that the second boot checked for the absence of the first-boot prompt but did not directly inspect the persistent marker. The smoke test now inspects `/var/lib/rattle-ronin/firstboot-v1` through authenticated `doas` after login on each boot (the marker is intentionally mode 0600) and requires exactly `schema=1`, `username=ronintest`, two lines, a non-symlink root-owned state directory (mode 0755), and a regular non-symlink marker owned by root (mode 0600); the marker proof is now a mandatory top-level check for both boots on both Alpine and Rattle samples. Regression coverage was added. A follow-up audit now requires the official GPT ESP GUID (rejecting generic type `U`) and exactly one complete success line for the marker, rejecting partial output, duplicates, and contradictory records. The DHCP audit no longer accepts `Obtaining IP via DHCP` as success: it requires a `lease of IPv4 obtained` record and validates the IPv4 address with Python's `ipaddress` parser; malformed addresses and captures containing multiple ambiguous lease records are rejected. Commits `83219f0`, `d4ca98a`, `a7d0616` and `4383221` implement this on PR #53. Exact HEAD `ee219e94ca98f37c1acd5855305747742ed88fb3` has no visible Actions runs or check-runs yet; no tests are claimed as passing and no win is accepted. PR #53 also retains the 11-phase, runner-identity, QEMU-version, exact group/pair, and raw-duration integrity gates. The next valid step is to pass CI on the clean stack and run a fresh ten-pair campaign to diagnose the pair-8 regression. PR #53 ahora exige las 11 fases temporales, el mapeo exacto de grupos/parejas, ratios finitos y recálculo desde duraciones brutas. Una auditoría adicional detectó que el segundo arranque comprobaba la ausencia del prompt de primer inicio, pero no inspeccionaba directamente el marcador persistente. El smoke test ahora inspecciona `/var/lib/rattle-ronin/firstboot-v1` mediante `doas` autenticado después del login en cada arranque (el marcador tiene intencionadamente modo 0600) y exige exactamente `schema=1`, `username=ronintest`, dos líneas, directorio de estado no enlazado, propiedad de root y modo 0755, y marcador regular no enlazado, propiedad de root y modo 0600; la prueba del marcador es una comprobación agregada obligatoria para ambos arranques, tanto en Alpine como en Rattle. Se añadió cobertura de regresión. La auditoría posterior exige el GUID oficial de la ESP GPT (rechaza el tipo genérico `U`) y una única línea completa de éxito para el marcador, rechazando salida parcial, duplicados y señales contradictorias. La auditoría DHCP ya no acepta el mensaje «Obtaining IP via DHCP» como éxito: exige una línea de concesión `lease of IPv4 obtained` y valida la dirección IPv4 con el parser `ipaddress` de Python; se rechazan direcciones malformadas y capturas con múltiples concesiones ambiguas. Los commits `83219f0`, `d4ca98a`, `a7d0616` y `4383221` implementan el cambio en la PR #53. El HEAD exacto `ee219e94ca98f37c1acd5855305747742ed88fb3` aún no tiene Actions runs ni check-runs visibles; no se afirma que los tests pasen ni se acepta una victoria. La PR #53 conserva además las puertas de integridad de 11 fases, identidad del runner, versión QEMU, grupos/parejas y recálculo desde duraciones brutas. El siguiente paso válido es pasar CI en la pila limpia y ejecutar una nueva campaña de diez parejas para diagnosticar la regresión del par 8. PR #49 sigue siendo solo un diagnóstico de contenedor package-equivalent; #51/#52 llevan la ruta Alpine funcionalmente equivalente a C2. Aún no se ha demostrado una comparación contra Rattle upstream.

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
| C2 | Usable minimal system and non-root user | PR #30: exact doas policy, unique root passwd/shadow records, UID 0 exclusive to root and canonical 32-bit wheel GID; current HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a` has no visible Actions checks; open and not merged |
| C3 | Installer and recovery | #32 read-only inventory (15 tests defined); #55 rebuilds preflight on the current #32 HEAD, preserves strict `/proc/swaps` parsing, and fails closed on unreadable/empty/malformed mountinfo (18 inventory tests + 22 preflight tests in #55); exact-head CI pending; #36 builds a 4 GiB file-backed UEFI image; atomic publication and path regressions. PR #36 remains conflicted; exact-head CI, hardware, all namespaces, rescue and physical writer pending |
| C4 | Safe updates and rollback | Pending |
| C5 | Security and supply chain | PR #34 SBOM input rejects absolute/traversal paths, duplicate canonical aliases and a 16 MiB APK DB limit and truncated-read rejection (16 tests defined; PR #61 adds a 100,000-member TAR cap and regression, with no exact-head CI); PR #35 scanner detects encrypted PKCS#8, scans incrementally, bounds account databases, and validates unique root UID 0/wheel GID and rejects truncated account DBs (28 tests on #35; #60 adds four regressions: two Unicode GIDs, a 5,000-digit GID, and a 100,000-member TAR cap). The historical workflow pass on #35 SHA 49edf491 does not validate current #35 or #60 HEAD fe0eec57; exact-head CI pending; nothing merged |
| C6 | Rattle + AnTT integration | Paired gate hardened against NaN/Inf, tampered ratios/summaries and unpinned SHAs; 19 tests defined; stage-0 workflow not run and no upstream win claimed |
| C7 | RONIN Core as a distribution tool | Runtime, APK, and guest smoke test; expanded functional suite pending |
| C8 | Performance tournament | Historical run 50515389749: 9/10 cycles, gate FAIL. Clean stack: #49 package-equivalent baseline; #50 lean network; #51 C2 equivalence; #52 paired UEFI; #53 phase integrity (11 mandatory phases), exact groups/pair IDs and raw-ratio recomputation. None of the five heads has CI; no Alpine or upstream win |
| C9 | Real hardware testing | Pending |
| C10 | Public beta | Pending |
| C11 | Maintainable Rattle Ronin 1.0 | BLOCKED until both upstream Rattle and Alpine tracks pass and all gates close |
| Android v1 | ARM64 user-space environment on Android | Optional target; route undecided |

The detailed plan, gates, and acceptance criteria are in [distro/ROADMAP.md](distro/ROADMAP.md).

## Plan de ejecución posterior a C1 / Post-C1 execution plan

**ES —** Después de cerrar C1, el orden propuesto es: C2 primer usuario y sistema mínimo; C5 seguridad y cadena de suministro como trabajo transversal; C3 instalación y recuperación; C4 actualizaciones firmadas y rollback; C6 integración Rattle/AnTT; C7 ampliación funcional de RONIN Core; C8 benchmarks de perfiles equivalentes; C9 hardware real; C10 beta pública; C11 mantenimiento 1.0. Los diseños y auditorías pueden prepararse en paralelo, pero la implementación del rootfs C2 espera a C1, el instalador espera a C2 y las actualizaciones esperan a que instalación/estado y firma estén definidos. Android ARM64 sigue siendo una línea opcional separada. Los gates y entregables detallados están en [distro/ROADMAP.md](distro/ROADMAP.md).

**EN —** After C1 closes, the proposed order is: C2 first user and minimal system; C5 security and supply chain as cross-cutting work; C3 installation and recovery; C4 signed updates and rollback; C6 Rattle/AnTT integration; C7 expanded RONIN Core functionality; C8 benchmarks on equivalent profiles; C9 real hardware; C10 public beta; C11 1.0 maintenance. Designs and audits can be prepared in parallel, but C2 rootfs implementation waits for C1, the installer waits for C2, and updates wait until installation/state and signing are defined. Android ARM64 remains a separate optional track. Detailed gates and deliverables are in [distro/ROADMAP.md](distro/ROADMAP.md).

## Post-C1 execution plan

After C1 closes, the proposed order is: C2 first user and minimal system; C5 security and supply chain as cross-cutting work; C3 installation and recovery; C4 signed updates and rollback; C6 Rattle/AnTT integration; C7 expanded RONIN Core functionality; C8 benchmarks on equivalent profiles; C9 real hardware; C10 public beta; C11 1.0 maintenance. Designs and audits can be prepared in parallel, but C2 rootfs implementation waits for C1, the installer waits for C2, and updates wait until installation/state and signing are defined. Android ARM64 remains a separate optional track. Detailed gates and deliverables are in [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. C2 paired UEFI evidence / Evidencia UEFI pareada C2

**Español.** La campaña anterior completó diez parejas funcionales y Rattle Ronin ganó 9/10 ciclos, pero el gate estricto terminó en **FAIL**: una pareja perdió el ciclo y otra perdió el arranque. Las medianas (1,0141× boot, 1,1071× shutdown, 1,0261× ciclo) no anulan derrotas individuales. La PR #53 endurece el agregador con validación de orden A/B, IDs/grupos, runner y plataforma, fases, duraciones, ratios y hashes. Su HEAD actual revisado es `e7668ed436b58ce8330578ae78046747ae8d809b`. Además de las validaciones anteriores, la auditoría detectó y corrigió tres defectos de evidencia: el bypass de firstboot ya no puede aprobarse vacíamente sin un segundo arranque; cada pareja usa una copia nueva del disco y dos arranques persistentes sin rollback de snapshot; y hostname real del guest se comprueba por separado del prompt de login. El smoke verifica también GPT + EFI System Partition mediante `sfdisk`, y comprueba mediante `doas` autenticado el marcador persistente de firstboot en ambos arranques (schema, usuario, número de líneas, propietario, permisos y ausencia de symlinks); esta evidencia es obligatoria para ambos sistemas. La matriz incluye regresiones para estas condiciones. El test de smoke define ahora 6 casos, incluida la verificación exacta del usuario de primer inicio. El cambio está publicado, pero no hay todavía Actions runs/check-runs visibles para este HEAD exacto; las pruebas no se consideran ejecutadas ni aprobadas y no hay campaña nueva. Por tanto, no existe todavía una victoria UEFI estricta frente a Alpine.

**English.** The previous campaign completed ten functional pairs and Rattle Ronin won 9/10 cycles, but the strict gate ended in **FAIL**: one pair lost the full cycle and another lost boot. The medians (1.0141× boot, 1.1071× shutdown, 1.0261× cycle) do not erase individual losses. PR #53 hardens aggregation across A/B order, pair/group IDs, runner and platform identity, phases, durations, ratios, and hashes. Its current reviewed HEAD is `e7668ed436b58ce8330578ae78046747ae8d809b`. In addition to the prior validation, the audit found and fixed three evidence defects: first-boot bypass can no longer pass vacuously without a second boot; each pair now uses a fresh disk copy and two persistent boots without snapshot rollback; and the guest's actual hostname is checked separately from the login prompt. The smoke also verifies GPT plus an EFI System Partition through `sfdisk`, and checks the persistent first-boot marker through authenticated `doas` on both boots (schema, username, line count, ownership, permissions, and absence of symlinks); this evidence is mandatory for both systems. Regression tests cover these conditions. The smoke test file now defines 6 cases, including exact first-boot username verification. The changes are published, but no Actions runs/check-runs are yet visible for this exact HEAD; tests are not considered executed or passed, and no new campaign exists. Therefore, there is no strict UEFI win over Alpine yet.

## 8. What does not exist yet

- No production ISO or installer.
- The first-user and non-root login flow is implemented in PR #30 (current HEAD `beffc78dc09fc51cd61b4054b0c4b0faa45ad65a`). The earlier revision passed 20/20 QEMU cycles, but no Actions runs/check-runs are visible for this current HEAD; the earlier result does not validate the current `doas` hardening. It is not integrated into `main`.
- No validated update, rollback, or recovery system.
- No implemented Android v1 support.
- No universal hardware compatibility.
- No demonstrated overall performance advantage over Alpine or accepted improvement over upstream Rattle.
- v1 is blocked until both competitive tracks are won component by component under the [dual gate](docs/DUAL-COMPETITIVE-ACCEPTANCE.md).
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
- [Dual Rattle + Alpine competitive acceptance gate](docs/DUAL-COMPETITIVE-ACCEPTANCE.md)
- [Upstream Rattle comparison](docs/UPSTREAM-RATTLE-COMPARISON.md)
- [Paired benchmark gate](rattle/tools/PAIRED-BENCHMARK-GATE.md)
- [Stage-0 cache tournament](.github/workflows/ronin-upstream-rattle-cache-tournament.yml)
- [RONIN Core](ronin-core/README.md)
- [Distribution roadmap](distro/ROADMAP.md)
- [Rootfs bootstrap](distro/ROOTFS-BOOTSTRAP.md)
- [UEFI disk image](distro/UEFI-DISK-IMAGE.md)

---

**Un sistema no es mejor porque lo digamos. Es mejor cuando cualquiera puede reproducir la prueba.**

**A system is not better because we say so. It is better when anyone can reproduce the test.**


## C3-C: file-backed UEFI install image / imagen de instalación UEFI respaldada por archivo

**ES.** Se ha reconstruido la implementación de imagen instalable en la PR #57, apilada sobre el preflight C3 de la PR #55. El generador crea exclusivamente un archivo regular nuevo dentro de OUT_DIR; no abre dispositivos de bloques ni instala sobre discos físicos. Rechaza destinos y sidecars existentes, enlaces simbólicos, destinos fuera del directorio de salida y tamaños fuera del intervalo provisional de 4–64 GiB. La publicación usa enlaces sin sobrescritura y limpia artefactos temporales. La prueba de rutas se ha rehecho porque el test heredado de la antigua PR #36 estaba malformado. También se recuperó la canonicalización de ROOTFS_DIR antes de cualquier borrado recursivo: debe ser un hijo no simbólico del OUT_DIR canónico. La PR añade workflow de construcción, validación de artefactos y cuatro ciclos QEMU/C2. **Estado:** PR #57 abierta, HEAD 643d6e8dded17e17f9a54ed3b54cabdd91a9d324; cero check-runs y cero Actions runs para ese HEAD. Los tests están definidos, no declarados como ejecutados ni aprobados. No se ha implementado instalación física, rollback ni recuperación.

**EN.** The file-backed install-image implementation has been rebuilt in PR #57, stacked on the C3 preflight in PR #55. The builder creates only a new regular file inside OUT_DIR; it never opens block devices or installs to physical disks. It refuses existing image/sidecar paths, symlinks, destinations outside the output directory, and sizes outside the provisional 4–64 GiB range. Publication uses no-clobber links and cleans temporary artifacts. The path test was rewritten because the inherited test in old PR #36 was malformed. Canonicalization of ROOTFS_DIR before recursive deletion was also restored: it must be a non-symlink child of canonical OUT_DIR. The PR adds a workflow for image construction, artifact validation, and four QEMU/C2 cycles. **Status:** PR #57 open, HEAD 643d6e8dded17e17f9a54ed3b54cabdd91a9d324; zero check-runs and zero Actions runs for that exact HEAD. Tests are defined, not claimed executed or passed. Physical installation, rollback, and recovery are not implemented.


**C3-C safety follow-up / Seguimiento de seguridad C3-C.** A second audit caught that the legacy rootfs script still had an earlier `rm -rf ROOTFS_DIR` before the newly added canonical-path checks. That pre-validation deletion was removed; the only remaining recursive deletion now occurs after OUT_DIR canonicalization and checks for containment, dot/dot-dot, and symlink targets. PR #57 now points to exact HEAD `643d6e8dded17e17f9a54ed3b54cabdd91a9d324`. CI remains absent.


**C3-B swap-inventory follow-up / Seguimiento del inventario de swap C3-B.** An exact-head audit found that an unreadable or malformed `/proc/swaps` returns unknown state, but the inventory builder attempted to iterate `None` and crashed instead of emitting an unresolved, fail-closed inventory. Fixed on PR #55 in commits `51fc584985cd7bdc421d72d00b1391cb98eb9578` and `cf603238ca97e7adb66c8041285b379409328c79`, with a regression for an unreadable swap table. PR #55 exact HEAD is now `cf603238ca97e7adb66c8041285b379409328c79`; zero Actions runs are visible for that exact HEAD. PR #57 currently bases on `cc5b2243bcd68baabeb4580e8b1fd754a9235fff`, which is two commits behind #55; its stack must be refreshed before integration. No tests are claimed executed or passed.

**ES.** Una auditoría exact-head detectó que `/proc/swaps` ilegible o malformado devolvía estado desconocido, pero el inventario iteraba `None` y fallaba con una excepción. Corregido en #55 con los commits indicados y una regresión para tabla ilegible. El HEAD exacto de #55 es `cf603238ca97e7adb66c8041285b379409328c79`, sin ejecuciones de Actions. La base actual de #57 está dos commits por detrás de #55 y debe actualizarse antes de integrar. No se afirma que los tests se hayan ejecutado ni aprobado.


## C3-C current-stack rebuild / reconstrucción C3-C sobre la pila actual

**ES.** La PR #58 reconstruye el generador de imagen GPT/UEFI respaldada por archivo sobre la instantánea base de C3-B (#55), `cf603238ca97e7adb66c8041285b379409328c79`. #55 ha avanzado desde entonces a `d3ce4df9f2bb28cede700bc044daec3ac2de8a22`; #58 debe rebasarse sobre ese HEAD antes de integrar. Sustituye la antigua pila de #57, cuya base estaba dos commits por detrás. La reconstrucción incorpora el smoke UEFI endurecido de #53: concesión DHCP IPv4 válida, hostname e identidad exactos (`ronintest`), verificación autenticada del marcador persistente de primer arranque, GPT con GUID oficial de EFI System Partition y cuatro ciclos persistentes. Ahora el smoke devuelve error si falla cualquier check obligatorio, y el workflow ejecuta pruebas de regresión. La auditoría del disparo CI detectó que un workflow nuevo presente solo en la rama de la PR no se ejecuta en `pull_request` si no existe también en la rama base. Se trasladaron los jobs de construcción de imagen instalable y cuatro ciclos QEMU al workflow ya existente `.github/workflows/ronin-uefi-image.yml`, presente tanto en la base como en la rama; se configuraron listas explícitas equivalentes en los filtros `pull_request.paths` y `push.paths` para scripts y regresiones. Una auditoría posterior detectó `push.paths:` vacío; se corrigió en el último commit y se mantiene eliminado el workflow duplicado no-disparable. HEAD exacto de #58: `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`. Se eliminó otra tubería `tar | grep -q` en la comprobación previa de `/etc/shadow`: ahora TAR escribe el miembro completo en un temporal y su fallo no puede quedar oculto por la salida temprana de grep. La revisión de extracción no ha demostrado un path traversal concreto. No hay tests locales ni Actions/check-runs para este HEAD; no se afirma ejecución ni aprobación. La #58 sigue siendo generación de archivo regular: no instala sobre discos físicos, no tiene apply, rollback ni recuperación.

**EN.** PR #58 rebuilds the file-backed GPT/UEFI image generator on the C3-B (#55) base snapshot, `cf603238ca97e7adb66c8041285b379409328c79`. #55 has since advanced to `d3ce4df9f2bb28cede700bc044daec3ac2de8a22`; #58 must be rebased onto that HEAD before integration, replacing the older #57 stack whose base was two commits behind. It carries the hardened #53 UEFI smoke: a valid IPv4 DHCP lease, exact hostname and `ronintest` identity, authenticated verification of the persistent first-boot marker, GPT with the official EFI System Partition GUID, and four persistent cycles. The smoke now exits unsuccessfully if any required check fails, and the workflow runs regression tests. The CI trigger audit found that a workflow introduced only on a PR branch is not run for `pull_request` unless that workflow also exists on the base branch. The install-image build and four-cycle QEMU jobs were moved into the existing `.github/workflows/ronin-uefi-image.yml`, verified present on both base and PR branches; its pull-request and push path filters now both contain explicit matching lists for the new scripts and regressions. A follow-up audit found an empty `push.paths:` block; it was populated in the latest commit, and the duplicate untriggerable workflow remains removed. Exact #58 HEAD: `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`; Actions still shows zero runs and zero check-runs for this SHA. Tests are not claimed executed or passed. El builder del rootfs ahora ejecuta `tar` y `gzip` por separado y ordena la lista de paquetes en pasos comprobados; elimina el riesgo de que `gzip`/`sort` oculten errores de `tar`/`apk info`, limpia temporales, sustituye el archivo comprimido atómicamente y comprueba al inicio las dependencias de empaquetado. / The rootfs builder now runs `tar` and `gzip` as separately checked steps and sorts the package list in checked stages; this prevents `gzip`/`sort` from masking `tar`/`apk info` failures, cleans temporary files, atomically replaces the compressed archive, and preflights its packaging dependencies. #58 still creates a regular image file only; it does not install to physical disks and has no apply, rollback, or recovery implementation.


DHCP evidence was tightened again: the smoke verifier now rejects syntactically valid but unusable IPv4 leases (unspecified, loopback, link-local, multicast and reserved), while retaining private QEMU leases; regression cases were added. Exact #58 HEAD: `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`. No local test or Actions/check-run exists for this HEAD; no pass is claimed. / La evidencia DHCP se ha endurecido: el smoke rechaza direcciones IPv4 sintácticamente válidas pero no utilizables (no especificada, loopback, link-local, multicast y reservadas), manteniendo las direcciones privadas de QEMU; se añadieron regresiones. HEAD exacto de #58: `111ad92ee6b2f4941def8d67ad12864e5d21b4f3`. No hay tests locales ni Actions/check-runs para este HEAD; no se afirma ningún aprobado.


**DHCP lease usability regression / Regresión de usabilidad de concesión DHCP.** The #58 smoke now rejects IPv4 values that are syntactically valid but cannot represent a usable guest lease: unspecified, loopback, link-local, multicast, and reserved addresses. Private addresses used by QEMU user-mode networking remain accepted. Regression inputs cover each rejected class and duplicate lease records. This is static source review only; the current #58 HEAD `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` still has no Actions run/check-run, and no test pass is claimed. / El smoke de #58 rechaza ahora direcciones IPv4 sintácticamente válidas pero no utilizables como concesión del invitado: no especificada, loopback, link-local, multicast y reservadas. Se mantienen permitidas las direcciones privadas de la red user-mode de QEMU. Las regresiones cubren cada clase rechazada y las concesiones duplicadas. Solo se ha hecho revisión estática del código: el HEAD actual de #58 `111ad92ee6b2f4941def8d67ad12864e5d21b4f3` sigue sin Actions run/check-run; no se afirma ningún test aprobado.


**C3-B finite-size input hardening / Endurecimiento de tamaño finito.** PR #55 now parses `--minimum-size-gib` with a finite-positive argparse type, rejecting NaN, either infinity, zero and negative values before reading inventory data. Regression cases were added. Exact #55 HEAD: `d3ce4df9f2bb28cede700bc044daec3ac2de8a22`; it also rejects finite GiB inputs whose byte conversion exceeds signed 64-bit range, with regressions for `1e308` and `8589934592`. The preflight suite defines 22 tests; no exact-head Actions run/check-run or test execution is claimed. / La PR #55 analiza `--minimum-size-gib` mediante un tipo argparse que exige un número positivo y finito; rechaza NaN, ambos infinitos, cero y negativos antes de leer el inventario. Se añadieron regresiones. HEAD exacto de #55: `d3ce4df9f2bb28cede700bc044daec3ac2de8a22`; también rechaza conversiones a bytes que superen el rango con signo de 64 bits, con regresiones para `1e308` y `8589934592`. La suite define 22 tests; no se afirma ejecución de tests ni Actions/check-runs para ese HEAD.


**C5 SBOM timestamp validation / Validación temporal del SBOM.** The SPDX generator now converts out-of-range UTC timestamps into a controlled `SbomError`; a regression covers an extreme epoch (`10**30`). Implementation commit: `a654707d7dbb837a9ec2357712d803eb1a98d183`; regression commit/current C5 SBOM branch HEAD: `485626487f9ca60db81fd99b1f4ad1220ffd8e0f`. The test has been added but not executed; no CI pass is claimed. PR #34 currently reports mergeable=true but has no exact-head CI; PR #35's stacked base remains stale. PR #60 is a clean two-file follow-up based on #35 head c2ab28c, now at fe0eec5715caf18cd6c8e6ca9e678cf7eee54770 with four regressions and no exact-head CI. PR #61 is a two-file follow-up based on #34 head 485626487f9ca60db81fd99b1f4ad1220ffd8e0f; it bounds SBOM TAR metadata to 100,000 members and adds a regression (17 SBOM test methods total). Its exact HEAD ed92b416374b67678aa0f67a1f03e064aa633ac2 has no Actions/check-runs. Do not integrate without validation. / El generador SPDX convierte ahora las marcas temporales UTC fuera de rango en un `SbomError` controlado; una regresión cubre una época extrema (`10**30`). Commit de implementación: `a654707d7dbb837a9ec2357712d803eb1a98d183`; commit de regresión/HEAD actual de la rama C5 SBOM: `485626487f9ca60db81fd99b1f4ad1220ffd8e0f`. El test está añadido pero no ejecutado; no se afirma aprobación de CI. La PR #34 indica mergeable=true pero carece de CI sobre su HEAD exacto; la base apilada de #35 sigue desactualizada. La PR #60 está en HEAD fe0eec5715caf18cd6c8e6ca9e678cf7eee54770, con cuatro regresiones y sin CI exacto. La PR #61 es un follow-up de dos archivos sobre #34; limita los metadatos TAR SBOM a 100.000 miembros y añade una regresión (17 métodos de test SBOM). Su HEAD ed92b416374b67678aa0f67a1f03e064aa633ac2 tampoco tiene Actions/check-runs.
