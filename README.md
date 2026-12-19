# Rattle Ronin

> **ES — Una distribución Linux en desarrollo, construida para ser reproducible, verificable y medible.**
>
> **EN — A Linux distribution under development, built to be reproducible, verifiable, and measurable.**

Este README está organizado en dos ediciones completas: primero español y después inglés. Ambas describen el mismo alcance, estado, hitos, limitaciones y hoja de ruta. / This README is organized into two complete editions: Spanish first, then English. Both describe the same scope, status, milestones, limitations, and roadmap.

**Registro completo de la jornada / Full workday record:** [docs/WORKLOG-2026-12-19.md](docs/WORKLOG-2026-12-19.md). Incluye la cronología desde el fork, PRs, pruebas, comparaciones y gates de v1. / Covers the fork timeline, PRs, tests, comparisons, and v1 gates.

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



### Comparación UEFI C2 pareada contra Alpine funcionalmente equivalente

Run [50517438052](https://github.com/orbitalronin94/rattle/actions/runs/50517438052), commit `78afa558b0a423e314f64ec69664e1bc8584cca2`: diez parejas alternadas en cinco grupos QEMU/TCG, imágenes GPT/UEFI con el mismo layout y hashes fijados, mismo perfil C2, RONIN Core guest smoke y 14 comprobaciones funcionales completas en ambos lados. Los cinco grupos y sus diez ciclos finalizaron; el fallo fue exclusivamente el gate estricto de rendimiento.

- Rattle ganó **6/10** ciclos completos; perdió 4/10; empates 0. Por tanto, el gate que exige ganar las diez parejas falla.
- Mediana de ciclo: Alpine **41,072 s**; Rattle **40,963 s** (ventaja aproximada del 0,27 % para Rattle).
- Mediana de apagado: Alpine **4,463 s**; Rattle **4,059 s** (Rattle más rápido).
- Mediana de arranque absoluta: Alpine **36,640 s**; Rattle **36,912 s** (Rattle 0,272 s más lento). La mediana de ratios pareados de arranque fue 1,0007, pero no elimina esta diferencia de medianas absolutas ni las cuatro derrotas de ciclo.
- Gate: **FAIL**. No declarar victoria de arranque ni de v1. Evidencia limitada a QEMU TCG en GitHub Actions, no hardware físico.

La PR #44 probó un launcher gzip autoextraíble que ejecuta el payload desde un fichero privado en tmpfs. La primera matriz [50522803288](https://github.com/orbitalronin94/rattle/actions/runs/50522803288) ganó 10/10 ciclos (ratios medianos pareados: boot 1,0078; apagado 1,1057; ciclo 1,0182), pero la repetición reforzada [50534566997](https://github.com/orbitalronin94/rattle/actions/runs/50534566997) solo ganó 8/10 ciclos, perdió 2, ganó 7/10 arranques y 10/10 apagados; ratios medianos: boot 1,0039; apagado 1,1000; ciclo 1,0153. Gate estricto FAIL; PR #44 se cerró sin fusionar. PR #45 instaló el script C2 directamente, igual que Alpine. Su matriz [50535611336](https://github.com/orbitalronin94/rattle/actions/runs/50535611336) ganó 7/10 ciclos, perdió 3; boot 6/10 y apagado 10/10. Ratios medianos pareados: boot 1,0053, apagado 1,0958 y ciclo 1,0181; medianas absolutas boot Alpine 37,980 s vs Rattle 38,093 s. Gate UEFI FAIL; PR #45 se cerró sin fusionar. La fiabilidad sí pasó 20/20 ciclos en [50535611375](https://github.com/orbitalronin94/rattle/actions/runs/50535611375). PR #46 añade tiempos por fase para localizar el cuello de botella antes de cambiar servicios OpenRC o kernel. Corrección retrospectiva: Rattle no tenía habilitados `killprocs`, `savecache` y `mount-ro` en el nivel OpenRC `shutdown`, aunque Alpine sí. Por ello, las victorias de apagado/ciclo de las matrices anteriores no son comparaciones funcionalmente equivalentes y quedan invalidadas como evidencia de rendimiento. PR #46 añade esos servicios y verifica los cuatro niveles OpenRC antes de medir. Ninguna prueba QEMU/TCG demuestra rendimiento en hardware físico.

### Comparación de ciclo de vida de contenedores

Run [50535611339](https://github.com/orbitalronin94/rattle/actions/runs/50535611339): 5/10 victorias, imagen +355 B; ratio mediano 1,0023. Repetición [50536582535](https://github.com/orbitalronin94/rattle/actions/runs/50536582535): 6/10 victorias, 4 derrotas; ratio mediano 1,0068; medianas absolutas Alpine 381,384 ms vs Rattle 378,476 ms, pero un outlier Rattle llegó a 697,302 ms. La imagen fue 941 B menor en esta repetición, pero el rootfs siguió idéntico (81.904 KiB); el tamaño de imagen varió entre ejecuciones. Gate estricto de contenedor: **FAIL** por pérdidas pareadas y rootfs no menor. Mide create/start/probe/stop de contenedor, no arranque UEFI ni kernel.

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
| C2 | Sistema mínimo utilizable y usuario no-root | Implementado en PR #30; validación C2 20/20; integración en main pendiente |
| C3 | Instalador y recuperación | Parcial: inventario 7/7, preflight 13/13, imagen file-backed 4/4 boots; sin escritura física ni rescate |
| C4 | Actualizaciones seguras y rollback | Pendiente |
| C5 | Seguridad y cadena de suministro | Parcial: SBOM 10/10 y escaneo 11/11; firma de releases y política CVE pendientes |
| C6 | Integración Rattle + AnTT | Pendiente |
| C7 | RONIN Core como herramienta de la distro | Runtime, APK y smoke guest; suite funcional ampliada pendiente |
| C8 | Torneo de rendimiento | PR #44/#45 no comparables: faltaban servicios OpenRC de apagado; PR #46 corrige equivalencia y mide fases |
| C9 | Pruebas en hardware real | Pendiente |
| C10 | Beta pública | Pendiente |
| C11 | Rattle Ronin 1.0 mantenible | Pendiente |
| Android v1 | Entorno de usuario ARM64 sobre Android | Objetivo opcional; vía sin decidir |

El plan detallado, los gates y los criterios de aceptación están en [distro/ROADMAP.md](distro/ROADMAP.md).

## Plan de ejecución posterior a C1

El trabajo ha avanzado más allá de C1: C2 ya está implementado y validado 20/20 en la PR #30, aunque aún no está integrado en main. C3 dispone de inventario read-only, preflight dry-run e imagen file-backed probada; falta completar el instalador seguro, recuperación y pruebas antes de habilitar cualquier escritura física. C5 avanza en paralelo con SBOM y escaneo del rootfs. Después: C4 actualizaciones firmadas/rollback; C6 integración Rattle/AnTT; C7 ampliación funcional de RONIN Core; C8 torneo A/B con perfiles equivalentes; C9 hardware real; C10 beta; C11 mantenimiento 1.0. Android ARM64 sigue separado y sin decidir entre Termux/proot y chroot con root. Los gates y entregables detallados están en [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. Lo que todavía no existe

- No hay ISO de producción ni instalador.
- El flujo C2 está implementado y validado 20/20 en PR #30, pero aún no está integrado en main.
- No hay actualización/rollback validado ni modo de escritura en discos físicos o rescate completo.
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
| PR #26: C2 design | Documented secure first-boot and local-user creation design. It does not yet modify the rootfs or implement that flow. |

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



### Paired C2 UEFI comparison against functionally equivalent Alpine

Run [50517438052](https://github.com/orbitalronin94/rattle/actions/runs/50517438052), commit `78afa558b0a423e314f64ec69664e1bc8584cca2`: ten alternating pairs across five QEMU/TCG groups, GPT/UEFI images with identical layout and pinned hashes, the same C2 profile, guest-side RONIN Core smoke, and all 14 functional checks passing on both sides. All five groups and ten cycles completed; only the strict performance gate failed.

- Rattle won **6/10** full cycles; lost 4/10; ties 0. The gate requiring ten wins therefore fails.
- Median full cycle: Alpine **41.072 s**; Rattle **40.963 s** (about a 0.27% Rattle advantage).
- Median shutdown: Alpine **4.463 s**; Rattle **4.059 s** (Rattle faster).
- Absolute median boot: Alpine **36.640 s**; Rattle **36.912 s** (Rattle 0.272 s slower). The median paired boot ratio was 1.0007, but that does not erase the slower absolute median or four full-cycle losses.
- Gate: **FAIL**. Do not claim a boot or v1 win. Evidence is limited to QEMU TCG on GitHub Actions, not physical hardware.

PR #44 tested a gzip self-extracting launcher that executes its payload from a private tmpfs file. The first matrix [50522803288](https://github.com/orbitalronin94/rattle/actions/runs/50522803288) won 10/10 cycles (median paired ratios: boot 1.0078; shutdown 1.1057; cycle 1.0182), but the hardened repeat [50534566997](https://github.com/orbitalronin94/rattle/actions/runs/50534566997) won only 8/10 cycles, lost 2, won 7/10 boots and 10/10 shutdowns; median ratios: boot 1.0039; shutdown 1.1000; cycle 1.0153. Strict gate FAIL; PR #44 was closed without merging. PR #45 installed the C2 script directly, matching Alpine. Its matrix [50535611336](https://github.com/orbitalronin94/rattle/actions/runs/50535611336) won 7/10 cycles and lost 3; boot won 6/10 and shutdown 10/10. Median paired ratios: boot 1.0053, shutdown 1.0958, cycle 1.0181; absolute median boot Alpine 37.980 s vs Rattle 38.093 s. UEFI gate FAIL; PR #45 was closed without merging. Reliability did pass 20/20 cycles in [50535611375](https://github.com/orbitalronin94/rattle/actions/runs/50535611375). PR #46 adds per-stage timings to locate the bottleneck before changing OpenRC services or kernel settings. Retrospective correction: Rattle had not enabled `killprocs`, `savecache`, and `mount-ro` in the OpenRC `shutdown` runlevel, while Alpine had. Therefore earlier shutdown/full-cycle wins were not functionally equivalent comparisons and are invalid as performance evidence. PR #46 adds those services and verifies all four OpenRC runlevels before measuring. None of these QEMU/TCG tests proves physical-hardware performance.

### Container lifecycle comparison

Run [50535611339](https://github.com/orbitalronin94/rattle/actions/runs/50535611339): 5/10 wins, image +355 B; median ratio 1.0023. Repeat [50536582535](https://github.com/orbitalronin94/rattle/actions/runs/50536582535): 6/10 wins, 4 losses; median ratio 1.0068; absolute medians Alpine 381.384 ms vs Rattle 378.476 ms, but one Rattle outlier reached 697.302 ms. The image was 941 B smaller in this repeat, but rootfs remained identical (81,904 KiB); image size varied between runs. Strict container gate: **FAIL** due paired losses and no smaller rootfs. This measures container create/start/probe/stop, not UEFI or kernel boot.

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
| C2 | Usable minimal system and non-root user | Implemented in PR #30; C2 validation 20/20; main integration pending |
| C3 | Installer and recovery | Partial: inventory 7/7, preflight 13/13, file-backed image 4/4 boots; no physical writes or rescue yet |
| C4 | Safe updates and rollback | Pending |
| C5 | Security and supply chain | Partial: SBOM 10/10 and secret scan 11/11; release signing and CVE policy pending |
| C6 | Rattle + AnTT integration | Pending |
| C7 | RONIN Core as a distribution tool | Runtime, APK, and guest smoke test; expanded functional suite pending |
| C8 | Performance tournament | PR #44/#45 not comparable: Alpine shutdown services were missing in Rattle; PR #46 fixes equivalence and measures boot stages |
| C9 | Real hardware testing | Pending |
| C10 | Public beta | Pending |
| C11 | Maintainable Rattle Ronin 1.0 | Pending |
| Android v1 | ARM64 user-space environment on Android | Optional target; route undecided |

The detailed plan, gates, and acceptance criteria are in [distro/ROADMAP.md](distro/ROADMAP.md).

## Plan de ejecución posterior a C1 / Post-C1 execution plan

**ES —** El trabajo ha avanzado más allá de C1: C2 ya está implementado y validado 20/20 en la PR #30, aunque aún no está integrado en main. C3 dispone de inventario read-only, preflight dry-run e imagen file-backed probada; falta completar el instalador seguro, recuperación y pruebas antes de habilitar cualquier escritura física. C5 avanza en paralelo con SBOM y escaneo del rootfs. Después: C4 actualizaciones firmadas/rollback; C6 integración Rattle/AnTT; C7 ampliación funcional de RONIN Core; C8 torneo A/B con perfiles equivalentes; C9 hardware real; C10 beta; C11 mantenimiento 1.0. Android ARM64 sigue separado y sin decidir entre Termux/proot y chroot con root. Los gates y entregables detallados están en [distro/ROADMAP.md](distro/ROADMAP.md).

**EN —** Work has advanced beyond C1: C2 is implemented and validated 20/20 in PR #30, although it is not yet integrated into main. C3 has read-only inventory, a dry-run preflight, and a tested file-backed image; the safe installer, recovery, and validation must be completed before enabling any physical-disk writes. C5 proceeds in parallel with the SBOM and rootfs secret scan. Next: C4 signed updates/rollback; C6 Rattle/AnTT integration; C7 expanded RONIN Core functionality; C8 paired A/B tournament on equivalent profiles; C9 real hardware; C10 beta; C11 1.0 maintenance. Android ARM64 remains separate, with Termux/proot versus rooted chroot undecided. Detailed gates and deliverables are in [distro/ROADMAP.md](distro/ROADMAP.md).

## Post-C1 execution plan

Work has advanced beyond C1: C2 is implemented and validated 20/20 in PR #30, although it is not yet integrated into main. C3 has read-only inventory, a dry-run preflight, and a tested file-backed image; the safe installer, recovery, and validation must be completed before enabling any physical-disk writes. C5 proceeds in parallel with the SBOM and rootfs secret scan. Next: C4 signed updates/rollback; C6 Rattle/AnTT integration; C7 expanded RONIN Core functionality; C8 paired A/B tournament on equivalent profiles; C9 real hardware; C10 beta; C11 1.0 maintenance. Android ARM64 remains separate, with Termux/proot versus rooted chroot undecided. Detailed gates and deliverables are in [distro/ROADMAP.md](distro/ROADMAP.md).

## 8. What does not exist yet

- No production ISO or installer.
- C2 first-user and non-root login flow is implemented and validated 20/20 in PR #30, but is not yet merged into main.
- No validated update/rollback, physical-disk write mode, or complete rescue system.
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
