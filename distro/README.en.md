# Rattle Ronin — distribution architecture

**Español:** [README.md](README.md)  
**Status:** architecture proposal; no installable Rattle Ronin image exists yet.

Rattle Ronin is an independent Linux distribution under construction: a bootable, installable, updatable, recoverable system. It is not merely the Rattle compiler or a renamed fork.

## Project origin

Rattle Ronin began with the recognition that Rattle, created by Anthropic, had significant potential. After finding no practical contribution path to the original project and considering its development pace too slow, I studied its architecture and began building a Linux distribution that combines those ideas with solutions I had already developed in ronin-lang. The goal is a complete, independent distribution—not simply a redistribution of the compiler.

Upstream provenance, notices, and licenses are preserved. The project's own identity must be demonstrated through its components, integration, tests, and reproducible results.

## 1. What exists today

- Rattle is a Rust-like systems language with contracts and tests in AnTT.
- The compiler generates x86-64 executables for Linux processes and documents a target without glibc linked against musl.
- An executable formal model of x86 processors and Linux processes exists; this is not a custom kernel or distribution.
- ronin-lang includes a Python runtime, Rust core/CLI, parser, validation, solver, simulation, diagnostics, and JSON/CSV export.
- Rattle is a research preview and has not been production-audited. RONIN is not a kernel, init system, scheduler, or package manager.

## 2. Product definition

To qualify as a distribution, Rattle Ronin must provide: (1) a reproducible image booting on x86-64 UEFI and QEMU; (2) a usable root filesystem with PID 1, shell, users, networking, storage, and logs; (3) safe packages and updates; (4) installation and recovery; and (5) reproducible builds, SBOM, provenance, and automated tests.

An ISO that merely boots a kernel is not enough.

## 3. Initial architecture

**Decision:** x86-64, Alpine Linux, musl, upstream Linux kernel, UEFI/OVMF under QEMU, OpenRC, and apk. We will not develop a custom kernel for D0.

| Layer | Initial implementation |
|---|---|
| Firmware/boot | UEFI + maintained bootloader |
| Kernel | upstream Linux x86-64 |
| Initramfs | minimal tools |
| PID 1 / init | existing maintained init |
| Userland | musl, BusyBox, selected utilities |
| Packages | Alpine apk |
| Security | unprivileged users, least privilege, SBOM |
| Ronin tools | Rattle + AnTT + RONIN CLI |

## 4. Role of each project

**Rattle + AnTT:** contracts and tests for small utilities running as normal Linux processes. Integrate only after functional equivalence, security, and performance are demonstrated. Using the compiler does not verify the whole kernel or distribution.

**ronin-lang:** optional, offline, unprivileged modelling and resource-analysis tool. It will not control the scheduler, OOM, networking, or storage at this stage.

**RONIN-INFERENCE-LAB:** separate inference project; not automatically part of the base image.

## 5. Milestones

- **D0:** x86-64 UEFI image, upstream kernel, musl rootfs, console, shell, basic networking, reproducible build.
- **D1:** users, permissions, services, persistence, certificates, DNS, logs, installation, and recovery.
- **D2:** Rattle/AnTT toolchain, optional RONIN CLI, and first tested Rattle utility inside the image.
- **D3:** distribution alpha with signed repository, updates, SBOM, provenance, and tests.

## 6. Engineering rules

Never call a component verified without tests covering the artifact and assumptions. Do not remove tests to save time. Separate development and release builds. Measure build time, peak RAM, image size, boot time, idle usage, and update latency. Compare each optimization against an equivalent baseline. x86-64 is first; ARM64 comes later.

## 7. Next work

1. Pin a stable Alpine version and verify checksums/signatures.
2. Complete the upstream Alpine container baseline and UEFI/OVMF smoke test.
3. Create a minimal rootfs with apk, musl, BusyBox, and OpenRC.
4. Add the upstream kernel and UEFI configuration.
5. Boot the custom image in QEMU with virtual disk and networking.
6. Automate login, connectivity, and shutdown; measure size, boot, and RAM.
7. Rebuild from scratch and compare hashes/manifests.

Until D0 is complete, Rattle Ronin remains a distribution under construction, not an installable ISO.
