# Rattle Ronin — arquitectura de la distribución

**Estado: propuesta de arquitectura; todavía no existe una imagen instalable de Rattle Ronin.**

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

## 5. Hitos con criterios de salida

### D0 — Prototipo arrancable

- imagen x86-64 UEFI que arranca en QEMU;
- kernel Linux upstream y rootfs musl;
- consola funcional y shell;
- red local básica;
- artefactos y configuración de build reproducibles.

**Salida:** prueba automatizada de arranque, login y apagado en QEMU; log conservado.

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

## 8. Próximo trabajo: D0 en incrementos verificables

1. Fijar una versión estable concreta de Alpine y registrar checksum/firma de sus artefactos.
2. Ejecutar el baseline de contenedor y el smoke UEFI/OVMF de Alpine upstream; conservar JSON y logs.
3. Crear un rootfs mínimo x86-64 con `apk`, musl, BusyBox y OpenRC; registrar paquetes y versiones.
4. Añadir kernel upstream y configuración de arranque UEFI; documentar cada componente y su procedencia.
5. Arrancar la imagen en QEMU/OVMF con disco y red virtuales; conservar serial log, configuración y resultado.
6. Automatizar login, conectividad básica y apagado; medir tamaño de imagen, tiempo de arranque y RAM.
7. Repetir el build desde cero y comparar hashes/manifest para evaluar reproducibilidad.

Cada paso tendrá un artefacto y una prueba. No se anunciará D0 como completado hasta que la prueba automatizada arranque, permita login y apague limpiamente la VM.

Hasta completar D0, Rattle Ronin sigue siendo una distribución en construcción, no una ISO lista para instalar.
