# RATTLE RONIN

### A lightweight, verifiable Linux distribution built to be measured.

**Español:** [README.md](README.md) · **Architecture:** [EN](distro/README.en.md) / [ES](distro/README.md) · **Roadmap:** [EN](distro/ROADMAP.en.md) / [ES](distro/ROADMAP.md)

## Project origin

Rattle Ronin began when I recognized the potential of **Rattle, created by Anthropic**. After finding no practical path to contribute to the original project and judging its development pace too slow for the direction I wanted to pursue, I studied its architecture and started building an independent path: bringing those ideas into a **complete Linux distribution**, combined with the solutions and research I had already developed in **ronin-lang**.

This is not an attempt to claim upstream work as our own, nor merely to rename Rattle. The goal is to build an operating system around a combination of technologies: the Linux and Alpine foundation, Rattle/AnTT ideas and tools wherever they provide demonstrable guarantees, and Ronin's own solutions. The project must earn its identity through code, tests, and reproducible results.

Rattle Ronin is independent and preserves the provenance, notices, and licenses of the components it derives from. See LICENSE and NOTICE.

## Bilingual documentation policy

All project-maintained documentation must be available in **Spanish and English**. Core documents are published in both languages; new guides, architecture decisions, procedures, tests, and release notes must follow the same rule. When one language version changes, its counterpart must be updated in the same change or explicitly marked as pending.

## What we are building

Rattle Ronin aims to be a small, fast, secure, reproducible, maintainable Linux distribution. We start from Alpine Linux + musl + the upstream Linux kernel and improve the system layer by layer, measuring each decision against an equivalent Alpine installation.

The first platform is x86-64, with UEFI/OVMF under QEMU, OpenRC, and apk. Rattle and AnTT will be integrated where they provide demonstrable guarantees; ronin-lang is a modelling/analysis tool, not the kernel or scheduler.

## Current status

The Alpine 3.25.1 container baseline has ten samples and a 94.809 ms median; p95 retains a first cold-start outlier of 3,398.536 ms. This measures a minimal container, not operating-system boot.

The current UEFI smoke test boots the official Alpine ISO under OVMF/QEMU. This validates the lab path, not a Rattle Ronin image. The custom image, installer, and custom update system do not exist yet.

**First delivery:** D0, a reproducible lab image that boots under UEFI/QEMU, allows login, provides basic connectivity, and shuts down cleanly.

## Engineering and security

Every optimization is compared with Alpine under the same conditions, with at least ten repetitions where applicable, median, p95, dispersion, logs, and raw data. A difference within noise is not a win.

Rattle Ronin is early-stage software and must not be used as a production system. The presence of Rattle or AnTT does not automatically make the kernel, bootloader, Alpine, packages, or complete image verified.

**Documentation:** [Architecture](distro/README.en.md) · [Roadmap](distro/ROADMAP.en.md)

**Provenance:** this repository derives from [Anthropic Rattle](https://github.com/anthropics/rattle). Upstream notices and licenses are preserved.
