<div align="center">

# RATTLE RONIN

### Una distribución Linux ligera, verificable y diseñada para medirse.

**Build on Alpine. Engineer with evidence. Improve without breaking trust.**

<p>
  <a href="https://github.com/orbitalronin94/rattle/actions"><img src="https://img.shields.io/badge/CI-GitHub_Actions-2088FF?logo=githubactions&logoColor=white" alt="CI"></a>
  <img src="https://img.shields.io/badge/architecture-x86__64-informational" alt="Architecture">
  <img src="https://img.shields.io/badge/base-Alpine%20Linux-0D597F?logo=alpinelinux&logoColor=white" alt="Alpine Linux">
  <img src="https://img.shields.io/badge/libc-musl-6A9A3A" alt="musl">
  <img src="https://img.shields.io/badge/init-OpenRC-555555" alt="OpenRC">
  <img src="https://img.shields.io/badge/package%20manager-apk-555555" alt="apk">
  <img src="https://img.shields.io/badge/status-early%20development-orange" alt="Early development">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="Apache 2.0"></a>
</p>

**Rattle Ronin es el proyecto de una distribución Linux.**  
No es solamente un compilador, un kernel experimental ni un conjunto de scripts.

**EN.** Rattle Ronin is a Linux distribution project—not merely a compiler, experimental kernel, or set of scripts.

[Arquitectura / Architecture](#-arquitectura--architecture) · [Roadmap](#-roadmap--roadmap) · [Medición / Benchmarks](#-filosofía-de-ingeniería-medir-contra-alpine--engineering-philosophy-measure-against-alpine) · [Estado / Status](#-estado-del-proyecto--project-status) · [Contribuir / Contributing](#-desarrollo-colaboración--contributing)

</div>

---

## ¿Qué estamos construyendo? / What are we building?

**EN.** Rattle Ronin is a Linux distribution project. It is not merely a compiler, experimental kernel, or collection of scripts. The goal is a lightweight, secure, reproducible operating system assembled from a known upstream base and improved through measured, reversible changes.

Rattle Ronin busca ser una distribución Linux pequeña, rápida, segura, reproducible y agradable de mantener. Partimos de una base conocida —**Alpine Linux + musl + kernel Linux upstream**— y mejoramos el sistema por capas, conservando compatibilidad y midiendo cada decisión frente a una instalación Alpine equivalente.

La ambición es alta: construir una distro que pueda superar a Alpine en rendimiento, consumo de recursos, tamaño, tiempos de arranque, seguridad operativa, reproducibilidad y mantenimiento. Pero no publicaremos una victoria global por intuición: cada ventaja tendrá que estar respaldada por pruebas repetibles, datos brutos y condiciones públicas.

**EN.** The ambition is to outperform Alpine in performance, resource use, size, boot time, operational security, reproducibility, and maintenance. We will not claim an overall win by intuition: every advantage must be backed by repeatable tests, raw data, and public conditions.

> **Principio rector:** no optimizamos una gráfica; optimizamos un sistema completo que tiene que arrancar, actualizarse, recuperarse y seguir siendo fiable.
>
> **Guiding principle:** we do not optimize a chart; we optimize a complete system that must boot, update, recover, and remain reliable.


## ✦ Origen / Origin

**ES.** Rattle Ronin nace al detectar el potencial de Rattle, publicado por Anthropic. Su README lo presenta como una *research preview*, indica que no está mantenido y que no acepta contribuciones. Al no existir una vía práctica para contribuir upstream y necesitar un ritmo de evolución distinto, estudié su arquitectura y empecé a desarrollar desde un fork una distribución Linux que integrase esas ideas con soluciones que ya había construido en **ronin-lang**. Conservamos la atribución, licencias y avisos del proyecto original; distinguimos el trabajo heredado de nuestras modificaciones y desarrollos propios.

**EN.** Rattle Ronin began after identifying the potential of Anthropic's Rattle. Its README describes it as a *research preview*, says it is not maintained, and states that it is not accepting contributions. With no practical upstream contribution path and a need for a different development pace, I studied its architecture and started building from a fork toward a Linux distribution that combines those ideas with solutions I had already developed in **ronin-lang**. We preserve the original project's attribution, licenses, and notices, and distinguish inherited work from our own changes and development.

## ✦ Objetivos de diseño / Design goals

**EN.** Rattle Ronin aims to be a small, fast, secure, reproducible, and maintainable Linux distribution. It starts from **Alpine Linux + musl + the upstream Linux kernel** and evolves in layers while preserving compatibility and measuring every decision against an equivalent Alpine installation. The ambition is to outperform Alpine where evidence supports it—performance, resource use, image size, boot time, operational security, reproducibility, and maintenance. No overall win is claimed without repeatable tests, raw data, and public conditions.

| Goal | Practical meaning |
|---|---|
| **Small footprint** | Reduce memory, storage, and process overhead without removing equivalent functionality. |
| **Performance** | Improve latency and throughput on real workloads, not only microbenchmarks. |
| **Security** | Minimize attack surface; make packages traceable; authenticate updates; test recovery. |
| **Reproducibility** | Identify builds and publish manifests, hashes, SBOMs, and repeatable results. |
| **Reliability** | Consistent boot, predictable services, safe updates, and rollback. |
| **Maintainability** | Keep a sensible upstream base, automation, and auditable small changes. |
| **Verification** | Use Rattle and AnTT only where their guarantees are implemented and tested.

| Objetivo | Qué significa en la práctica |
|---|---|
| **Ligereza** | Menor huella de memoria, almacenamiento y procesos sin eliminar funciones equivalentes. |
| **Rendimiento** | Menor latencia y mayor throughput en cargas de trabajo reales, no solo microbenchmarks. |
| **Seguridad** | Superficie reducida, paquetes trazables, actualizaciones autenticadas y recuperación probada. |
| **Reproducibilidad** | Builds identificables, manifiestos, hashes, SBOM y resultados que otros puedan repetir. |
| **Fiabilidad** | Arranque consistente, servicios previsibles, actualizaciones seguras y rollback. |
| **Mantenibilidad** | Una base upstream sensata, automatización y cambios pequeños que se puedan auditar. |
| **Verificación** | Integrar Rattle y AnTT donde sus garantías estén implementadas y probadas de verdad. |

## ◈ Arquitectura / Architecture

**EN.** The initial platform is x86-64, based on Alpine Linux and musl, with the upstream Linux kernel, OpenRC, apk, and UEFI/OVMF under QEMU as the first lab boot target. We deliberately avoid maintaining a custom kernel, C library, or package manager before evidence justifies such a change.

| Layer | Initial choice |
|---|---|
| Architecture | x86-64 |
| Base distribution | Alpine Linux |
| C library | musl |
| Kernel | Upstream Linux |
| Lab boot | UEFI + OVMF on QEMU |
| Init and services | OpenRC |
| Packages | apk |
| First environment | Minimal bootable lab image, serial console, virtual networking |


La primera plataforma objetivo está decidida:

| Capa | Base / elección inicial |
|---|---|
| Arquitectura | x86-64 |
| Distribución base | Alpine Linux |
| C library | musl |
| Kernel | Linux upstream |
| Arranque de laboratorio | UEFI + OVMF en QEMU |
| Init y servicios | OpenRC |
| Paquetes | apk |
| Primer entorno | Imagen mínima arrancable, consola y red virtual |

### Vista del sistema / System overview

**EN.** The diagram shows the intended separation: userland and services sit on the upstream Linux kernel; apk manages packages; reproducible builds produce the image; Rattle and AnTT are integrated only as bounded, verified tools.

```mermaid
flowchart TB
    U["Usuario / Administrador"] --> UX["Shell · herramientas · servicios"]
    UX --> OS["Rattle Ronin userland"]
    OS --> INIT["OpenRC"]
    OS --> APK["apk + repositorios autenticados"]
    INIT --> K["Kernel Linux upstream"]
    K --> HW["x86-64 · almacenamiento · red"]
    BUILD["Build reproducible + manifiestos + SBOM"] --> IMG["Imagen Rattle Ronin"]
    IMG --> OS
    R["Rattle + AnTT"] -. "herramientas verificadas, integración gradual" .-> OS
    style OS fill:#183b4e,color:#fff,stroke:#4aa3b5
    style K fill:#263746,color:#fff,stroke:#78909c
    style R fill:#49365c,color:#fff,stroke:#a78bca
```

**¿Por qué esta base?** Porque queremos dedicar el esfuerzo a construir una distribución mejor, no mantener prematuramente un kernel, libc o gestor de paquetes propios. Alpine ofrece una base pequeña y musl mantiene una huella contenida. Si una sustitución propia aporta una ventaja medible y conserva el comportamiento requerido, la estudiaremos por separado.

**EN.** This base lets us focus on improving the distribution instead of prematurely maintaining our own kernel, C library, or package manager. Alpine provides a small foundation and musl keeps the footprint contained. We will consider replacing an upstream component only when a measurable benefit and behavioral equivalence are demonstrated.

### Procedencia de componentes / Component provenance

| Component or work | Origin and status |
|---|---|
| Rattle compiler/toolchain and AnTT | Forked/upstream-derived technology. Original notices and applicable licenses are retained; Ronin changes are tracked separately. |
| RONIN Core Rust runtime | Derived from the user's **ronin-lang** project: parser, solver, simulator, diagnostics, IR, and CLI recovered/integrated into this repository. |
| Python oracle and RONIN 1.1 specification | Preserved from ronin-lang for conformance and reference purposes. The Python oracle is test-only; the specification has its own documentary license and NOTICE. |
| Alpine rootfs, UEFI disk builder, OpenRC integration, CI and distro roadmap | Rattle Ronin distribution engineering developed in this repository, built on Alpine and upstream Linux. |
| Experimental formal models and adapters | Mixed provenance; each directory's README, NOTICE, and license are authoritative. |

**ES.** «Derivado de ronin-lang» no significa que todo el repositorio sea ronin-lang ni que todas sus licencias sean iguales. La procedencia se documenta por componente. No se debe copiar o relicenciar la especificación documental RONIN 1.1 como si fuese código MIT o Apache-2.0.

**EN.** “Derived from ronin-lang” does not mean the whole repository is ronin-lang or that every component shares one license. Provenance is documented per component. The RONIN 1.1 documentary specification must not be copied or relicensed as if it were MIT or Apache-2.0 code.

### El papel de Rattle, AnTT y RONIN / The role of Rattle, AnTT, and RONIN

**EN.** This repository contains research technologies that may contribute to the distribution, but they have distinct roles. Rattle is the compiler/toolchain, AnTT is its proof assistant/type-theory ecosystem, and RONIN Core is an optional finite-system modelling and analysis tool. None of them replaces the Linux kernel, init system, package manager, or scheduler. Integration is incremental and depends on component-level evidence.

Este repositorio también contiene tecnologías de investigación que pueden aportar valor al sistema:

- **Rattle:** lenguaje y toolchain orientados a programas con contratos y garantías formales.
- **AnTT:** teoría de tipos dependiente y asistente de pruebas utilizado por el ecosistema Rattle.
- **Modelo x86/Linux:** modelo formal ejecutable de procesadores x86 y procesos Linux.
- **RONIN Core:** runtime Rust recuperado e integrado bajo `ronin-core/rust`, con parser, solver, simulador, diagnóstico, IR y CLI. Compila en Linux nativo y para `x86_64-unknown-linux-musl`.
- **ronin-lang / Python oracle:** implementación Python original preservada en `ronin-core/oracle` exclusivamente para pruebas de conformidad; no se instala en la imagen de la distro.
- **Especificación RONIN 1.1:** documento fuente y NOTICE preservados en `ronin-core/specification`, con su licencia documental independiente.

RONIN Core es una herramienta de modelado matemático y análisis de sistemas finitos. **No es el kernel, init, gestor de paquetes ni scheduler de la distro.** El paquete APK ya se construye, firma e instala en el rootfs de laboratorio; el CLI se ha ejecutado en el guest en la validación de PR #23. La fiabilidad repetida sigue en CI. La paridad entre runtimes no equivale a una garantía de corrección matemática de todos los modelos.

**EN.** RONIN Core is a mathematical modelling and finite-system analysis tool. **It is not the distribution's kernel, init, package manager, or scheduler.** Its APK is now built, signed, and installed in the lab rootfs; the CLI was executed inside the guest in PR #23 validation. Repeated reliability remains under CI validation. Runtime parity does not prove mathematical correctness for every model.

Estas piezas no deben confundirse con una distribución ya terminada. La integración será progresiva: primero herramientas y utilidades acotadas, después componentes más importantes si las pruebas demuestran equivalencia, seguridad y utilidad.

Más información técnica: [Rattle](rattle/README.md) · [AnTT](antt/README.md) · [Modelo x86](x86-model/README.md) · [RONIN Core](ronin-core/README.md).

## ◎ Filosofía de ingeniería: medir contra Alpine / Engineering philosophy: measure against Alpine

**EN.** Alpine is the primary reference. Each relevant change is evaluated through an A/B test under equivalent conditions. We report the metric that improved, the conditions, and any regressions; no single composite score hides trade-offs.

Alpine es nuestra referencia principal. Cada cambio relevante se evaluará con un A/B bajo condiciones equivalentes.

### Scorecard público / Public scorecard

| Dimension | What we measure |
|---|---|
| Boot | Firmware-to-login and ready services |
| Performance | Latency and throughput on representative workloads |
| Memory | Idle RSS and workload peak |
| Size | Image, installed system, dependencies, and temporary space |
| Updates | Time, bytes, success rate, and rollback |
| Security | CVEs, hardening, attack surface, and supply chain |
| Reliability | Boots, services, recovery, and data integrity |
| Reproducibility | Source identity, hashes, and repeatable builds |
| Compatibility | Hardware, peripherals, and application matrix |
| Maintenance | Rebuild, update, and incident-resolution time |

| Dimensión | Qué mediremos |
|---|---|
| Arranque | Tiempo desde firmware hasta login y servicios listos |
| Rendimiento | Latencia y throughput en workloads representativos |
| Memoria | RSS en reposo y pico durante cada carga |
| Tamaño | Imagen, sistema instalado, dependencias y espacio temporal |
| Actualizaciones | Tiempo, bytes, tasa de éxito y rollback |
| Seguridad | CVE, hardening, superficie y cadena de suministro |
| Fiabilidad | Arranques, servicios, recuperación e integridad de datos |
| Reproducibilidad | Identidad de fuentes, hashes y builds repetibles |
| Compatibilidad | Matriz de hardware, periféricos y aplicaciones |
| Mantenimiento | Tiempo de rebuild, actualización y resolución de incidencias |

### Reglas de benchmark / Benchmark rules

**EN.** Benchmark rules: same machine, architecture, workload, configuration, and reference version; at least ten alternating A/B repetitions; publish median, p95, spread, and individual results; retain logs, commands, commits, manifests, and raw JSON; repeat on more than one hardware profile before generalizing; reject changes that harm security, essential compatibility, or recovery. A difference within measurement noise is a tie, not a win.

1. Misma máquina, arquitectura, carga, configuración y versión de referencia.
2. Diez o más repeticiones por variante; orden A/B alternado.
3. Publicar mediana, p95, dispersión y resultados individuales.
4. Guardar logs, comandos, commits, manifiestos y JSON bruto.
5. Repetir en más de un perfil de hardware antes de generalizar.
6. Rechazar cualquier mejora que rompa seguridad, compatibilidad esencial o recuperación.
7. Si la diferencia cabe dentro del ruido, no hay victoria.

No compararemos una instalación mínima con otra cargada de servicios, ni confundiremos el arranque de un contenedor con el arranque real de una máquina. Cada métrica tendrá su protocolo.


## ◎ Dos líneas de medición / Two benchmark tracks

**ES.** Mantenemos dos comparaciones independientes: (A) **Rattle upstream vs Rattle Ronin**, para medir compilación, memoria, pruebas, obligaciones de verificación, compatibilidad e integración de ronin-lang; y (B) **Rattle Ronin vs Alpine**, para medir la distribución Linux completa. No mezclaremos los resultados. La baseline upstream inicial está fijada en el commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`; el protocolo bilingüe está en [UPSTREAM-RATTLE-COMPARISON.md](docs/UPSTREAM-RATTLE-COMPARISON.md).

**EN.** We maintain two independent comparisons: (A) **upstream Rattle vs Rattle Ronin**, measuring compilation, memory, tests, verification obligations, compatibility, and ronin-lang integration; and (B) **Rattle Ronin vs Alpine**, measuring the complete Linux distribution. Results will never be mixed. The initial upstream baseline is pinned to commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`; the bilingual protocol is documented in [UPSTREAM-RATTLE-COMPARISON.md](docs/UPSTREAM-RATTLE-COMPARISON.md).

## ◉ Android como objetivo futuro / Android as a future target

**ES.** Android es una posible plataforma de despliegue para Rattle Ronin 1.0, no una plataforma de desarrollo o soporte comprometida en esta fase. Mantendremos el rootfs Alpine y RONIN Core lo bastante desacoplados del arranque UEFI/x86 como permita el diseño, y evaluaremos dos rutas cuando llegue el momento:

1. **Vía sin root — Termux/proot:** ejecutar el rootfs Alpine como entorno de usuario dentro de Android. Es la ruta de menor fricción y no requiere sustituir el sistema Android ni obtener privilegios root. El acceso a hardware y servicios queda limitado por Android, Termux y proot.
2. **Vía con root — chroot:** ejecutar el rootfs junto a Android con mayor acceso al kernel y a dispositivos, sujeto a permisos, compatibilidad del dispositivo y riesgos de seguridad.

No elegimos ahora entre ambas. Antes de anunciar soporte habrá que probar ABI/arquitectura (incluido ARM64), almacenamiento, red, terminal, consumo de memoria, ciclo de vida en segundo plano y acceso real a aceleradores. El último archivo rootfs de CI (run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142)) midió 63.507.617 bytes (60,56 MiB, aproximadamente 63,5 MB decimales) como tar comprimido con gzip; no es el tamaño del sistema instalado. Las cifras futuras identificarán el artefacto exacto y el método de compresión.

**EN.** Android is a possible Rattle Ronin 1.0 deployment target, not a platform committed for development or support at this stage. We will keep the Alpine rootfs and RONIN Core as independent of the current UEFI/x86 boot path as practical, then evaluate two routes when the time comes:

1. **No-root route — Termux/proot:** run the Alpine rootfs as a user-space environment inside Android. This is the lower-friction option and does not require replacing Android or obtaining root. Hardware and service access remain constrained by Android, Termux, and proot.
2. **Rooted route — chroot:** run the rootfs alongside Android with broader access to the kernel and devices, subject to permissions, device compatibility, and security risks.

We are not choosing between them now. Before claiming support, we must test ABI/architecture (including ARM64), storage, networking, terminal use, memory footprint, background lifecycle, and real accelerator access. The latest CI rootfs archive (run [50472105142](https://github.com/orbitalronin94/rattle/actions/runs/50472105142)) measured 63,507,617 bytes (60.56 MiB, approximately 63.5 MB decimal) as a gzip-compressed tar file; this is not the installed filesystem size. Future size figures will identify the exact artifact and compression method.

## ⛳ Roadmap / Roadmap

**EN.** Development is organized into checkpoints with explicit acceptance criteria. A phase is not complete merely because documentation or unexecuted code exists. The detailed empirical roadmap and release gates are maintained in [`distro/ROADMAP.md`](distro/ROADMAP.md).

El desarrollo está organizado en checkpoints con criterios de aceptación. No se marcará una fase como completada solo porque exista documentación o código sin ejecutar.

**EN.** The project is organized into checkpoints with acceptance criteria. A phase is not complete just because documentation or unexecuted code exists.

| Checkpoint | Entrega | Estado |
|---|---|---|
| **C0** | Baseline reproducible de Alpine | En preparación |
| **C1** | D0: imagen GPT/UEFI de laboratorio; guest boot probado, fiabilidad y apagado en validación | En validación |
| **C2** | Sistema mínimo utilizable: usuarios, red, persistencia y servicios | Pendiente |
| **C3** | Instalador y modo de recuperación | Pendiente |
| **C4** | Actualizaciones autenticadas y rollback probado | Pendiente |
| **C5** | Seguridad y cadena de suministro | Pendiente |
| **C6** | Primera utilidad integrada desde Rattle/AnTT | Pendiente |
| **C7** | Herramientas RONIN opcionales | Pendiente |
| **C8** | Torneo de optimizaciones frente a Alpine | Pendiente |
| **C9** | Validación en hardware real | Pendiente |
| **C10** | Beta pública | Pendiente |
| **C11** | Rattle Ronin 1.0 mantenible | Pendiente |

| Checkpoint | Deliverable | Status |
|---|---|---|
| **C0** | Reproducible Alpine baseline | In preparation |
| **C1** | Lab GPT/UEFI image; guest boot proven, reliability and shutdown under validation | In validation |
| **C2** | Usable minimal system: users, networking, persistence, services | Pending |
| **C3** | Installer and recovery mode | Pending |
| **C4** | Authenticated updates and tested rollback | Pending |
| **C5** | Security and supply chain | Pending |
| **C6** | First utility integrated from Rattle/AnTT | Pending |
| **C7** | Optional RONIN tools | Pending |
| **C8** | Optimization tournament against Alpine | Pending |
| **C9** | Real-hardware validation | Pending |
| **C10** | Public beta | Pending |
| **C11** | Maintainable Rattle Ronin 1.0 | Pending |

El roadmap detallado, las pruebas y las puertas de salida están en [Roadmap empírico](distro/ROADMAP.md). La definición de arquitectura de la distro está en [Arquitectura de la distribución](distro/README.md).

## ◉ Estado del proyecto / Project status

**Fase actual / Current phase: D0 de laboratorio construido y con arranque UEFI demostrado; fiabilidad repetida y apagado limpio siguen en validación. / Lab D0 has been built and UEFI boot has been demonstrated; repeated reliability and clean shutdown remain under validation.**

Ya está decidido / Decided:
- Alpine + musl como base de userland.
- Kernel Linux upstream para x86-64.
- QEMU/OVMF como primer entorno de validación.
- OpenRC y apk como componentes iniciales.
- Comparación empírica continua contra Alpine equivalente.

**EN.** Decided: Alpine + musl for userland; upstream Linux for x86-64; QEMU/OVMF as the first validation environment; OpenRC and apk as initial components; and continuous empirical comparison against equivalent Alpine.

**EN.** A 1 GiB GPT/UEFI laboratory disk has been built from an Alpine 3.25 rootfs and booted under OVMF/QEMU. The guest mounts its ext4 root, starts OpenRC, obtains virtual DHCP networking, reaches the serial login prompt, and includes the signed RONIN Core APK. PR #23 also validated the RONIN Core CLI in the booted guest. These results validate a lab image—not an installer, production system, or hardware-wide compatibility.

En preparación / In progress:
- Baseline container-level de Alpine 3.25.1 obtenida: mediana 94,809 ms en 10 muestras; p95 3.398,536 ms por un primer arranque frío. Es una medición de contenedor mínimo, no de arranque del sistema.
- Smoke UEFI/OVMF completado en run [50461400398](https://github.com/orbitalronin94/rattle/actions/runs/50461400398): la ISO oficial Alpine 3.25.1 arranca con OVMF/QEMU, valida release, interfaz virtio eth0 y apagado del guest. Es una baseline upstream, no una imagen Ronin.
- Workflows de GitHub Actions para conservar resultados y logs.
- Roadmap de C0 a 1.0 con criterios de aceptación.

**EN.** Current supporting work includes the Alpine 3.25.1 container baseline (ten samples; not a full-system boot benchmark), the upstream Alpine UEFI/OVMF smoke test, GitHub Actions artifact retention, and the C0–1.0 acceptance roadmap.

**EN.** We do not yet claim:
- a production-ready ISO or installable image;
- an installer or first-boot user-creation flow;
- a distribution update/rollback system;
- a custom kernel;
- a measured performance advantage over Alpine.



**D0 ya existe como imagen de laboratorio:** se construye de forma automatizada y ha arrancado bajo UEFI/OVMF en QEMU. La aceptación completa todavía exige la matriz de fiabilidad, apagado limpio, usuario no privilegiado, persistencia, recuperación y pruebas adicionales. Después vendrán instalador, actualizaciones y rollback.

**EN.** **Lab D0 now exists:** it is built automatically and has booted under UEFI/OVMF in QEMU. Full acceptance still requires the reliability matrix, clean shutdown, a non-root user, persistence, recovery, and additional tests. Installer, updates, and rollback come later.

## 🧰 Desarrollo / Development

**EN.** Current work focuses on architecture, automation, tests, and incremental image construction. There is no installer for physical machines yet. Contributors can build and inspect the existing Rattle, AnTT, x86 model, and RONIN Core components using the linked component guides. Distribution build dependencies, reproducible commands, artifacts, and QEMU procedures will be documented as those workflows stabilize.

En esta etapa, el trabajo se centra en arquitectura, automatización, pruebas y construcción incremental de la imagen. No hay todavía un comando de instalación de Rattle Ronin para equipos reales.

Para explorar las tecnologías que ya existen en el repositorio:

- [Compilador Rattle: instrucciones de build](rattle/README.md#building-from-source)
- [Guía del lenguaje](rattle/docs/GUIDE.md)
- [Primeros pasos con AnTT](antt/docs/primer.md)
- [Modelo x86: instrucciones de build](x86-model/README.md#building)

Cuando se incorpore el builder de la distro, esta sección documentará dependencias exactas, comandos reproducibles, artefactos y cómo ejecutar las pruebas en QEMU.

## 🔐 Seguridad y alcance de las garantías / Security and scope of guarantees

**EN.** Rattle Ronin is early-stage software and must not be used as a production system or to run untrusted workloads. The presence of Rattle or AnTT does not automatically verify the kernel, bootloader, Alpine, packages, or complete image. Every claim is limited to the exact component, version, configuration, and assumptions covered by its tests.

Rattle Ronin está en desarrollo temprano. **No debe utilizarse como sistema de producción ni para ejecutar cargas no confiables.**

La presencia de Rattle o AnTT no convierte automáticamente en verificado al kernel, al bootloader, a Alpine, a los paquetes ni a la imagen completa. Cada garantía se limitará al componente, versión, configuración y supuestos que realmente cubran sus pruebas.

La política del proyecto es:
- no introducir secretos en el repositorio ni en artefactos;
- fijar y verificar fuentes y dependencias;
- conservar SBOM, hashes y procedencia;
- probar actualización interrumpida y recuperación antes de automatizarlas;
- documentar límites, vulnerabilidades conocidas y excepciones;
- mantener los componentes upstream hasta que una alternativa propia demuestre equivalencia.

Consulta también el [modelo de amenazas de Rattle](rattle/docs/THREAT_MODEL.md) y el [trusted base de AnTT](antt/README.md#trusted-base).

## 🤝 Desarrollo y colaboración / Contributing

**EN.** Useful contributions include architecture and threat-model reviews; reproducible build and benchmark scripts; boot, networking, storage, and recovery tests; dependency and supply-chain audits; controlled comparisons against Alpine; and minimal reproductions of failures. Every proposed optimization should state its target metric, invariants, and verification method, and experimental changes must be reversible.

Las contribuciones útiles en esta etapa incluyen:
- revisión de arquitectura y threat model;
- scripts reproducibles de build y benchmark;
- pruebas de arranque, red, almacenamiento y recuperación;
- auditorías de dependencias y cadena de suministro;
- análisis comparativos con Alpine bajo condiciones controladas;
- documentación de fallos y reproducción mínima.

Antes de proponer una optimización, define qué métrica mejora, qué comportamiento debe permanecer igual y cómo se demostrará. Los cambios experimentales deben poder revertirse.

## 📜 Licencia y procedencia / License and provenance

**ES.** Este repositorio deriva parcialmente de [Anthropic Rattle](https://github.com/anthropics/rattle) e integra componentes derivados de **ronin-lang**. Conserva los avisos y licencias de cada componente. No asumas una licencia única para todo el árbol: el código de Rattle heredado se rige por los términos Apache-2.0 aplicables; los componentes recuperados de ronin-lang conservan sus avisos MIT cuando corresponda, y la especificación/documentación RONIN 1.1 mantiene su licencia documental independiente. Consulta los archivos [LICENSE](LICENSE), [NOTICE](NOTICE) y los avisos de cada subdirectorio.

**EN.** This repository is partly derived from [Anthropic Rattle](https://github.com/anthropics/rattle) and integrates components derived from **ronin-lang**. Original notices and component licenses are retained. Do not assume one license applies to the entire tree: inherited Rattle code follows its applicable Apache-2.0 terms; recovered ronin-lang code retains its MIT notices where applicable; and the RONIN 1.1 specification/documentation keeps its separate documentary license. See [LICENSE](LICENSE), [NOTICE](NOTICE), and each subdirectory's notices.

---

<div align="center">

**RATTLE RONIN**

*Small systems. Strong guarantees. Measured progress.*

<sub>Un sistema no es mejor porque lo digamos. Es mejor cuando cualquiera puede reproducir la prueba.</sub>

</div>


## 🌐 Política documental / Documentation policy

**ES.** Toda documentación nueva o modificada debe estar disponible en castellano e inglés. La migración de documentos históricos se realizará progresivamente; no se considerará terminada mientras queden guías activas monolingües.

**EN.** All new or modified documentation must be available in both Spanish and English. Historical documents will be migrated progressively; the documentation migration is not complete while active guides remain monolingual.
