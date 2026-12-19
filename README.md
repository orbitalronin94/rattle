# RATTLE RONIN

### Una distribución Linux ligera, verificable y diseñada para medirse.
### A lightweight Linux distribution engineered for verification and measurement.

**Rattle Ronin es una distribución Linux en desarrollo. / Rattle Ronin is a Linux distribution under active development.**

[Arquitectura / Architecture](#arquitectura--architecture) · [Origen / Origin](#origen-y-procedencia--origin-and-provenance) · [Android v1](#android-como-objetivo-de-despliegue-para-v1--android-as-a-v1-deployment-target) · [Roadmap](#roadmap) · [Estado / Status](#estado-actual--current-status) · [Contribuir / Contributing](#desarrollo-y-contribución--development-and-contributing)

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

**ES.** El benchmark Docker pareado más reciente, run [50481523599](https://github.com/orbitalronin94/rattle/actions/runs/50481523599), ejecutó diez parejas con 2 vCPU, 1 GiB de RAM y red desactivada. La mediana de ciclo create/start/probe/stop fue 180,697 ms para Alpine y 191,191 ms para Rattle Ronin: Rattle fue aproximadamente un 5,8 % más lento en esta métrica. Alpine ganó 9/10 parejas y Rattle 1/10. Las imágenes no son equivalentes: Rattle incluye OpenRC, kernel/initramfs y RONIN Core (43 paquetes frente a 16; rootfs medido de 81.864 KiB frente a 8.888 KiB). Esto no mide arranque UEFI, rendimiento del kernel, memoria pico ni rendimiento general de la distro.

**EN.** The latest paired Docker benchmark, run [50481523599](https://github.com/orbitalronin94/rattle/actions/runs/50481523599), ran ten pairs with 2 vCPUs, 1 GiB RAM, and networking disabled. Median create/start/probe/stop lifecycle was 180.697 ms for Alpine and 191.191 ms for Rattle Ronin: Rattle was about 5.8% slower on this metric. Alpine won 9/10 pairs and Rattle won 1/10. The images are not feature-equivalent: Rattle includes OpenRC, kernel/initramfs, and RONIN Core (43 packages versus 16; measured rootfs 81,864 KiB versus 8,888 KiB). This does not measure UEFI boot, kernel performance, peak memory, or overall distribution performance.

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

## Roadmap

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

**ES.** Ya existe una imagen de laboratorio GPT/UEFI construida sobre Alpine 3.25. Ha arrancado bajo OVMF/QEMU, montado ext4, iniciado OpenRC, obtenido DHCP y ejecutado el smoke test de RONIN Core dentro del guest. La construcción del rootfs y del disco UEFI ha vuelto a pasar en el run [50481523564](https://github.com/orbitalronin94/rattle/actions/runs/50481523564).

La matriz actual ejecuta cinco grupos de cuatro ciclos (20 en total). Se añadió instrumentación evtest para observar si el evento del botón de encendido llega al kernel; los cinco grupos siguen en ejecución en el último estado consultado. **Todavía no se cuentan 20 apagados limpios ni se considera C1 terminado.** La PR de trabajo es [#24](https://github.com/orbitalronin94/rattle/pull/24). La imagen es de laboratorio, no un instalador ni una release.

**EN.** A GPT/UEFI laboratory image based on Alpine 3.25 now exists. It has booted under OVMF/QEMU, mounted ext4, started OpenRC, obtained DHCP, and executed the RONIN Core smoke test inside the guest. Rootfs and UEFI disk construction passed again in run [50481523564](https://github.com/orbitalronin94/rattle/actions/runs/50481523564).

The current matrix runs five groups of four cycles (20 total). evtest instrumentation was added to observe whether the power-button event reaches the kernel; all five groups were still running at the latest status check. **We do not yet count 20 clean shutdowns or consider C1 complete.** The work is tracked in [PR #24](https://github.com/orbitalronin94/rattle/pull/24). This is a laboratory image, not an installer or release.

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
