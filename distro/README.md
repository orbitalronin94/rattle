# Rattle Ronin — arquitectura de la distribución

**English version:** [README.en.md](README.en.md)  
**Estado:** propuesta de arquitectura; todavía no existe una imagen instalable.

Rattle Ronin es una distribución Linux propia en construcción: un sistema arrancable, instalable, actualizable y recuperable. No es simplemente el compilador Rattle ni un fork con otro nombre.

## Origen del proyecto

Rattle Ronin nace de reconocer el potencial de Rattle, de Anthropic. Al no encontrar una vía práctica para contribuir al proyecto original y considerar demasiado lento su ritmo de evolución, estudié su arquitectura y empecé a desarrollar una distribución Linux que integrase esas ideas con las soluciones que ya había construido en ronin-lang. El objetivo es una distro completa e independiente, no una simple redistribución del compilador.

Se preservan la procedencia, los avisos y las licencias upstream. La identidad propia del proyecto debe demostrarse mediante sus componentes, integración, pruebas y resultados reproducibles.

## 1. Qué tenemos realmente hoy

- Rattle es un lenguaje de sistemas Rust-like con contratos y pruebas en AnTT.
- El compilador genera ejecutables x86-64 para procesos Linux y documenta un objetivo sin glibc enlazado con musl.
- Existe un modelo formal de procesador x86 y procesos Linux; esto no equivale a disponer de kernel propio ni de distribución.
- ronin-lang incluye runtime Python, núcleo/CLI Rust, parser, validación, solver, simulación, diagnóstico y exportación JSON/CSV.
- Rattle es research preview y no está auditado para producción. RONIN no es kernel, init, scheduler ni gestor de paquetes.

## 2. Definición del producto

Para ser una distribución, Rattle Ronin debe proporcionar: (1) imagen reproducible que arranque en x86-64 UEFI y QEMU; (2) rootfs utilizable con PID 1, shell, usuarios, red, almacenamiento y logs; (3) paquetes y actualizaciones seguras; (4) instalación y recuperación; (5) builds reproducibles, SBOM, procedencia y pruebas automatizadas.

Una ISO que simplemente arranque un kernel no basta.

## 3. Arquitectura inicial

**Decisión:** x86-64, Alpine Linux, musl, kernel Linux upstream, UEFI/OVMF en QEMU, OpenRC y apk. No desarrollaremos un kernel propio para D0.

| Capa | Primera implementación |
|---|---|
| Firmware/arranque | UEFI + bootloader mantenido |
| Kernel | Linux upstream x86-64 |
| Initramfs | herramientas mínimas |
| PID 1 / init | init existente y mantenido |
| Userland | musl, BusyBox y utilidades seleccionadas |
| Paquetes | apk de Alpine |
| Seguridad | usuarios sin privilegios, permisos mínimos, SBOM |
| Herramientas Ronin | Rattle + AnTT + CLI RONIN |

## 4. Papel de cada proyecto

**Rattle + AnTT:** contratos y pruebas para utilidades pequeñas que se ejecutan como procesos Linux normales. Solo se integrarán tras demostrar equivalencia funcional, seguridad y rendimiento. No se afirmará que todo el kernel o la distro están verificados.

**ronin-lang:** herramienta opcional, offline y no privilegiada para modelado y análisis de recursos. No controlará scheduler, OOM, red ni almacenamiento en esta fase.

**RONIN-INFERENCE-LAB:** proyecto independiente de inferencia; no forma parte automáticamente de la imagen base.

## 5. Hitos

- **D0:** imagen x86-64 UEFI, kernel upstream, rootfs musl, consola, shell, red básica y build reproducible.
- **D1:** usuarios, permisos, servicios, persistencia, certificados, DNS, logs, instalación y recuperación.
- **D2:** toolchain Rattle/AnTT, CLI RONIN opcional y primera utilidad Rattle probada dentro de la imagen.
- **D3:** distribución alfa con repositorio firmado, actualizaciones, SBOM, procedencia y pruebas.

## 6. Reglas de ingeniería

No llamar verificado a un componente sin pruebas que cubran el artefacto y sus supuestos. No quitar pruebas para ganar tiempo. Separar builds de desarrollo y release. Medir build, RAM pico, tamaño, arranque, consumo idle y latencia de actualización. Comparar cada optimización con baseline equivalente. x86-64 es el primer objetivo; ARM64 será posterior.

## 7. Siguiente trabajo

1. Fijar una versión estable de Alpine y verificar checksum/firma.
2. Completar baseline container y smoke UEFI/OVMF de Alpine upstream.
3. Crear rootfs mínimo con apk, musl, BusyBox y OpenRC.
4. Añadir kernel upstream y configuración UEFI.
5. Arrancar la imagen propia en QEMU con disco y red virtuales.
6. Automatizar login, conectividad y apagado; medir tamaño, arranque y RAM.
7. Repetir build desde cero y comparar hashes/manifiestos.

Hasta completar D0, Rattle Ronin sigue siendo una distribución en construcción, no una ISO lista para instalar.
