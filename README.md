# RATTLE RONIN

### Una distribución Linux ligera, verificable y diseñada para medirse.

**English:** [README.en.md](README.en.md) · **Arquitectura:** [ES](distro/README.md) / [EN](distro/README.en.md) · **Roadmap:** [ES](distro/ROADMAP.md) / [EN](distro/ROADMAP.en.md)

## Origen del proyecto / Project origin

Rattle Ronin nace de reconocer el potencial de **Rattle, de Anthropic**. Al comprobar que no existía una vía práctica para contribuir al proyecto original y considerar demasiado lento su ritmo de evolución, estudié su arquitectura y empecé a trabajar en una dirección propia: llevar esas ideas al contexto de una **distribución Linux completa**, integrándolas con las soluciones y la línea de investigación que ya había desarrollado en **ronin-lang**.

No se trata de presentar el trabajo upstream como propio ni de limitarse a cambiarle el nombre a Rattle. Se trata de construir un sistema operativo alrededor de una combinación de tecnologías: la base Linux y Alpine, las ideas y herramientas de Rattle/AnTT allí donde aporten garantías reales, y las soluciones propias de Ronin. El resultado debe ganarse su identidad mediante código, pruebas y resultados reproducibles.

Rattle Ronin es independiente y conserva la procedencia, avisos y licencias de los componentes de los que deriva. Consulta LICENSE y NOTICE.

## Project origin (English)

Rattle Ronin began when I recognized the potential of **Rattle, created by Anthropic**. After finding no practical path to contribute to the original project and judging its development pace too slow for the direction I wanted to pursue, I studied its architecture and started building an independent path: bringing those ideas into a **complete Linux distribution**, combined with the solutions and research I had already developed in **ronin-lang**.

This is not an attempt to claim upstream work as our own, nor merely to rename Rattle. The goal is to build an operating system around a combination of technologies: the Linux and Alpine foundation, Rattle/AnTT ideas and tools wherever they provide demonstrable guarantees, and Ronin's own solutions. The project must earn its identity through code, tests, and reproducible results.

Rattle Ronin is independent and preserves the provenance, notices, and licenses of the components it derives from. See LICENSE and NOTICE.

## Política documental bilingüe / Bilingual documentation policy

Toda la documentación mantenida por el proyecto debe estar disponible en castellano e inglés. Los documentos principales se publican en ambos idiomas; las nuevas guías, decisiones de arquitectura, procedimientos, pruebas y notas de versión deben seguir la misma regla. Si una versión cambia, su equivalente debe actualizarse en el mismo cambio o quedar explícitamente marcado como pendiente.

All project-maintained documentation must be available in Spanish and English. Core documents are published in both languages; new guides, architecture decisions, procedures, tests, and release notes must follow the same rule. When one language version changes, its counterpart must be updated in the same change or explicitly marked as pending.

## Qué estamos construyendo / What we are building

Rattle Ronin busca ser una distribución Linux pequeña, rápida, segura, reproducible y mantenible. Partimos de Alpine Linux + musl + kernel Linux upstream y mejoramos el sistema por capas, midiendo cada decisión frente a una instalación Alpine equivalente.

Rattle Ronin aims to be a small, fast, secure, reproducible, maintainable Linux distribution. We start from Alpine Linux + musl + the upstream Linux kernel and improve the system layer by layer, measuring each decision against an equivalent Alpine installation.

La primera plataforma es x86-64, con UEFI/OVMF en QEMU, OpenRC y apk. Rattle y AnTT se integrarán donde aporten garantías demostrables; ronin-lang será una herramienta de modelado/análisis, no el kernel ni el scheduler.

The first platform is x86-64, with UEFI/OVMF under QEMU, OpenRC, and apk. Rattle and AnTT will be integrated where they provide demonstrable guarantees; ronin-lang is a modelling/analysis tool, not the kernel or scheduler.

## Estado real / Current status

La baseline de contenedor Alpine 3.25.1 tiene diez muestras y una mediana de 94.809 ms; el p95 conserva un primer arranque frío de 3,398.536 ms. Esto mide un contenedor mínimo, no el arranque de un sistema operativo.

The Alpine 3.25.1 container baseline has ten samples and a 94.809 ms median; p95 retains a first cold-start outlier of 3,398.536 ms. This measures a minimal container, not operating-system boot.

El smoke test UEFI actual arranca la ISO oficial de Alpine bajo OVMF/QEMU. Esto valida el camino de laboratorio, no una imagen de Rattle Ronin. La imagen propia, el instalador y el sistema de actualizaciones propio todavía no existen.

The current UEFI smoke test boots the official Alpine ISO under OVMF/QEMU. This validates the lab path, not a Rattle Ronin image. The custom image, installer, and custom update system do not exist yet.

**Primera entrega / First delivery:** D0, una imagen de laboratorio reproducible que arranque en UEFI/QEMU, permita login, tenga conectividad básica y se apague limpiamente. / D0, a reproducible lab image that boots under UEFI/QEMU, allows login, provides basic connectivity, and shuts down cleanly.

## Ingeniería y seguridad / Engineering and security

Cada optimización se compara con Alpine bajo las mismas condiciones, con al menos diez repeticiones cuando corresponda, mediana, p95, dispersión, logs y datos brutos. Una diferencia dentro del ruido no es una victoria.

Every optimization is compared with Alpine under the same conditions, with at least ten repetitions where applicable, median, p95, dispersion, logs, and raw data. A difference within noise is not a win.

Rattle Ronin está en desarrollo temprano y no debe utilizarse como sistema de producción. La presencia de Rattle o AnTT no convierte automáticamente en verificados al kernel, bootloader, Alpine, los paquetes o la imagen completa.

Rattle Ronin is early-stage software and must not be used as a production system. The presence of Rattle or AnTT does not automatically make the kernel, bootloader, Alpine, packages, or complete image verified.

**Documentación / Documentation:** [Arquitectura / Architecture](distro/README.md) · [Roadmap ES](distro/ROADMAP.md) · [Roadmap EN](distro/ROADMAP.en.md)

**Procedencia / Provenance:** este repositorio deriva de [Anthropic Rattle](https://github.com/anthropics/rattle). Se conservan avisos y licencias upstream. / This repository derives from Anthropic Rattle; upstream notices and licenses are preserved.
