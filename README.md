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

[Arquitectura](#-arquitectura) · [Roadmap](#-roadmap) · [Medición](#-filosofía-de-ingeniería) · [Estado real](#-estado-del-proyecto) · [Contribuir](#-desarrollo)

</div>

---

## ¿Qué estamos construyendo?

Rattle Ronin busca ser una distribución Linux pequeña, rápida, segura, reproducible y agradable de mantener. Partimos de una base conocida —**Alpine Linux + musl + kernel Linux upstream**— y mejoramos el sistema por capas, conservando compatibilidad y midiendo cada decisión frente a una instalación Alpine equivalente.

La ambición es alta: construir una distro que pueda superar a Alpine en rendimiento, consumo de recursos, tamaño, tiempos de arranque, seguridad operativa, reproducibilidad y mantenimiento. Pero no publicaremos una victoria global por intuición: cada ventaja tendrá que estar respaldada por pruebas repetibles, datos brutos y condiciones públicas.

> **Principio rector:** no optimizamos una gráfica; optimizamos un sistema completo que tiene que arrancar, actualizarse, recuperarse y seguir siendo fiable.


## ✦ Origen / Origin

**ES.** Rattle Ronin nace al detectar el potencial de Rattle, publicado por Anthropic. Su README lo presenta como una *research preview*, indica que no está mantenido y que no acepta contribuciones. Al no existir una vía práctica para contribuir upstream y necesitar un ritmo de evolución distinto, estudié su arquitectura y empecé a desarrollar desde un fork una distribución Linux que integrase esas ideas con soluciones que ya había construido en **ronin-lang**. Conservamos la atribución, licencias y avisos del proyecto original; distinguimos el trabajo heredado de nuestras modificaciones y desarrollos propios.

**EN.** Rattle Ronin began after identifying the potential of Anthropic's Rattle. Its README describes it as a *research preview*, says it is not maintained, and states that it is not accepting contributions. With no practical upstream contribution path and a need for a different development pace, I studied its architecture and started building from a fork toward a Linux distribution that combines those ideas with solutions I had already developed in **ronin-lang**. We preserve the original project's attribution, licenses, and notices, and distinguish inherited work from our own changes and development.

## ✦ Objetivos de diseño

| Objetivo | Qué significa en la práctica |
|---|---|
| **Ligereza** | Menor huella de memoria, almacenamiento y procesos sin eliminar funciones equivalentes. |
| **Rendimiento** | Menor latencia y mayor throughput en cargas de trabajo reales, no solo microbenchmarks. |
| **Seguridad** | Superficie reducida, paquetes trazables, actualizaciones autenticadas y recuperación probada. |
| **Reproducibilidad** | Builds identificables, manifiestos, hashes, SBOM y resultados que otros puedan repetir. |
| **Fiabilidad** | Arranque consistente, servicios previsibles, actualizaciones seguras y rollback. |
| **Mantenibilidad** | Una base upstream sensata, automatización y cambios pequeños que se puedan auditar. |
| **Verificación** | Integrar Rattle y AnTT donde sus garantías estén implementadas y probadas de verdad. |

## ◈ Arquitectura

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

### Vista del sistema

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

### El papel de Rattle, AnTT y RONIN

Este repositorio también contiene tecnologías de investigación que pueden aportar valor al sistema:

- **Rattle:** lenguaje y toolchain orientados a programas con contratos y garantías formales.
- **AnTT:** teoría de tipos dependiente y asistente de pruebas utilizado por el ecosistema Rattle.
- **Modelo x86/Linux:** modelo formal ejecutable de procesadores x86 y procesos Linux.
- **RONIN Core:** runtime Rust recuperado e integrado bajo `ronin-core/rust`, con parser, solver, simulador, diagnóstico, IR y CLI. Compila en Linux nativo y para `x86_64-unknown-linux-musl`.
- **ronin-lang / Python oracle:** implementación Python original preservada en `ronin-core/oracle` exclusivamente para pruebas de conformidad; no se instala en la imagen de la distro.
- **Especificación RONIN 1.1:** documento fuente y NOTICE preservados en `ronin-core/specification`, con su licencia documental independiente.

RONIN Core es una herramienta de modelado matemático y análisis de sistemas finitos. **No es el kernel, init, gestor de paquetes ni scheduler de la distro.** La integración operativa y el empaquetado apk siguen pendientes; la paridad probada entre runtimes no equivale a una garantía de corrección matemática de todos los modelos.

Estas piezas no deben confundirse con una distribución ya terminada. La integración será progresiva: primero herramientas y utilidades acotadas, después componentes más importantes si las pruebas demuestran equivalencia, seguridad y utilidad.

Más información técnica: [Rattle](rattle/README.md) · [AnTT](antt/README.md) · [Modelo x86](x86-model/README.md) · [RONIN Core](ronin-core/README.md).

## ◎ Filosofía de ingeniería: medir contra Alpine

Alpine es nuestra referencia principal. Cada cambio relevante se evaluará con un A/B bajo condiciones equivalentes.

### Scorecard público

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

### Reglas de benchmark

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

## ⛳ Roadmap

El desarrollo está organizado en checkpoints con criterios de aceptación. No se marcará una fase como completada solo porque exista documentación o código sin ejecutar.

| Checkpoint | Entrega | Estado |
|---|---|---|
| **C0** | Baseline reproducible de Alpine | En preparación |
| **C1** | D0: primera imagen UEFI que arranca en QEMU | Pendiente |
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

El roadmap detallado, las pruebas y las puertas de salida están en [Roadmap empírico](distro/ROADMAP.md). La definición de arquitectura de la distro está en [Arquitectura de la distribución](distro/README.md).

## ◉ Estado del proyecto

**Fase actual: baseline upstream de Alpine validada parcialmente; construcción de D0 pendiente.**

Ya está decidido:
- Alpine + musl como base de userland.
- Kernel Linux upstream para x86-64.
- QEMU/OVMF como primer entorno de validación.
- OpenRC y apk como componentes iniciales.
- Comparación empírica continua contra Alpine equivalente.

En preparación:
- Baseline container-level de Alpine 3.25.1 obtenida: mediana 94,809 ms en 10 muestras; p95 3.398,536 ms por un primer arranque frío. Es una medición de contenedor mínimo, no de arranque del sistema.
- Smoke UEFI/OVMF completado en run [50461400398](https://github.com/orbitalronin94/rattle/actions/runs/50461400398): la ISO oficial Alpine 3.25.1 arranca con OVMF/QEMU, valida release, interfaz virtio eth0 y apagado del guest. Es una baseline upstream, no una imagen Ronin.
- Workflows de GitHub Actions para conservar resultados y logs.
- Roadmap de C0 a 1.0 con criterios de aceptación.

Todavía no afirmamos que exista:
- una ISO o imagen arrancable de Rattle Ronin;
- un instalador;
- un sistema de actualizaciones propio;
- un kernel propio;
- una ventaja de rendimiento demostrada frente a Alpine.

**La primera entrega técnica será D0:** una imagen de laboratorio reproducible que arranque con UEFI en QEMU, llegue a login, tenga conectividad básica y se apague limpiamente. Después vendrán instalación, persistencia, actualizaciones y recuperación.

## 🧰 Desarrollo

En esta etapa, el trabajo se centra en arquitectura, automatización, pruebas y construcción incremental de la imagen. No hay todavía un comando de instalación de Rattle Ronin para equipos reales.

Para explorar las tecnologías que ya existen en el repositorio:

- [Compilador Rattle: instrucciones de build](rattle/README.md#building-from-source)
- [Guía del lenguaje](rattle/docs/GUIDE.md)
- [Primeros pasos con AnTT](antt/docs/primer.md)
- [Modelo x86: instrucciones de build](x86-model/README.md#building)

Cuando se incorpore el builder de la distro, esta sección documentará dependencias exactas, comandos reproducibles, artefactos y cómo ejecutar las pruebas en QEMU.

## 🔐 Seguridad y alcance de las garantías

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

## 🤝 Desarrollo y colaboración

Las contribuciones útiles en esta etapa incluyen:
- revisión de arquitectura y threat model;
- scripts reproducibles de build y benchmark;
- pruebas de arranque, red, almacenamiento y recuperación;
- auditorías de dependencias y cadena de suministro;
- análisis comparativos con Alpine bajo condiciones controladas;
- documentación de fallos y reproducción mínima.

Antes de proponer una optimización, define qué métrica mejora, qué comportamiento debe permanecer igual y cómo se demostrará. Los cambios experimentales deben poder revertirse.

## 📜 Licencia y procedencia

Este repositorio deriva de [Anthropic Rattle](https://github.com/anthropics/rattle). Conserva los avisos y licencias de cada componente. El código está sujeto a [Apache License 2.0](LICENSE), salvo que un directorio incluya condiciones específicas; consulta [NOTICE](NOTICE).

---

<div align="center">

**RATTLE RONIN**

*Small systems. Strong guarantees. Measured progress.*

<sub>Un sistema no es mejor porque lo digamos. Es mejor cuando cualquiera puede reproducir la prueba.</sub>

</div>


## 🌐 Política documental / Documentation policy

**ES.** Toda documentación nueva o modificada debe estar disponible en castellano e inglés. La migración de documentos históricos se realizará progresivamente; no se considerará terminada mientras queden guías activas monolingües.

**EN.** All new or modified documentation must be available in both Spanish and English. Historical documents will be migrated progressively; the documentation migration is not complete while active guides remain monolingual.
