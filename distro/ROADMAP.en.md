# Rattle Ronin — empirical distribution roadmap

**Español:** [ROADMAP.md](ROADMAP.md)  
**Status:** roadmap approved; D0 is not implemented yet.  
**Platform:** x86-64, Alpine + musl, upstream Linux kernel, UEFI/OVMF, OpenRC, and apk.

## Project origin

Rattle Ronin began with the recognition that Rattle, created by Anthropic, had significant potential. With no practical contribution path to the original project and a development pace I considered too slow, I studied its architecture and began integrating those ideas into a Linux distribution alongside solutions I had already developed in ronin-lang. This motivation explains the project; it does not replace the requirement to prove every advantage with tests.

## 0. Evidence and comparison rules

Compare against equivalent upstream Alpine and the previous stable Rattle Ronin release. Never compare a minimal install with one loaded with services.

For each benchmark, pin commit, version, packages, and configuration; use the same machine and conditions; run at least ten alternating A/B repetitions; publish median, p95, dispersion, and individual results; preserve logs, commands, manifests, SBOMs, checksums, and raw JSON. Repeat on two hardware profiles before generalizing. A difference within noise is not a win.

| Axis | Metric | Win condition |
|---|---|---|
| Performance | latency, throughput, boot | better on same workload |
| Memory | idle and peak RSS | lower without removing features |
| Size | image, packages, temporary space | smaller at equal capability |
| Boot | firmware to login/services | faster without skipping services |
| Updates | time, bytes, success, rollback | more reliable |
| Security | CVEs, attack surface, hardening, SBOM | no critical regressions |
| Reliability | failures, recovery, integrity | equal or better |
| Reproducibility | builds and hashes | traceable |
| Compatibility | hardware and applications | documented coverage |
| Maintenance | rebuild and incident resolution | lower cost without quality loss |

“Win everywhere” is an ambition, not a guarantee before measurement.

## 1. Checkpoints

### C0 — Alpine baseline

Pin version, digest, and repositories; measure container, UEFI boot, RAM, packages, and services; define minimal, server, and rescue profiles; preserve JSON, logs, and commands.

**Acceptance:** repeatable baseline, ten samples per timing metric, public artifacts. Container time does not replace VM boot.

### C1 — D0: custom bootable image

Build an x86-64 UEFI image with upstream kernel and Alpine/musl rootfs. Include apk, musl, BusyBox, OpenRC, pinned bootloader, serial console, virtual disk/network, manifest, and clean build.

**Acceptance:** the custom image boots in QEMU/OVMF, permits login, verifies basic networking, and shuts down cleanly. Booting the upstream Alpine ISO does not satisfy this gate.

### C2 — Usable minimal system

Users, groups, permissions, persistent storage, OpenRC, DNS, certificates, time, logs, networking, and diagnostic tools.

**Acceptance:** user/permission tests, persistence after reboot, networking, and service recovery.

### C3 — Installer and recovery

Live/installer media, safe partitioning, UEFI installation, initial setup, rescue, and boot repair.

**Acceptance:** 30 clean installs in a QEMU matrix; small/full disks, unexpected reboot, and rescue tests. No destructive operation without confirmation.

### C4 — Updates and rollback

Keep apk; build a signed Ronin repository, version policy, and tested rollback. Inject power/network loss during updates.

**Acceptance:** 100 automated cycles, zero unrecoverable systems, and zero data loss.

### C5 — Security and supply chain

Threat model, SBOM, isolated builds, pinning, provenance, signing, hardening, vulnerability scans, and patch policy.

**Acceptance:** completed checklist, no unmitigated critical/high vulnerability, and verifiable SBOM.

### C6 — Rattle + AnTT integration

Package pinned toolchain, compile a small utility, specify contracts, test, and compare behaviour, size, time, and RAM. Keep upstream fallback.

**Acceptance:** one replaced utility with functional equivalence, paired security/performance tests, and documented rollback.

### C7 — RONIN as a tool

Package ronin-lang as an optional CLI for unprivileged modelling/diagnostics. It does not control scheduler, OOM, networking, or storage.

**Acceptance:** reproducible cases and documented limits.

### C8 — Performance tournament

Evaluate kernel config, initramfs, services, flags, filesystem, logging, rootfs, and parallelism. One hypothesis per change, then combinations.

**Acceptance:** repeatable gains on at least three important workloads, with no quality regressions. Publish losses too.

### C9 — Real hardware

Test UEFI/BIOS where applicable, NVMe/SATA, USB, Ethernet/Wi-Fi, and at least two x86-64 machines.

**Acceptance:** public PASS/FAIL/NOT TESTED matrix.

### C10 — Public beta

Stable/testing channels, release notes, opt-in diagnostics, bug tracking, and bilingual documentation.

**Acceptance:** no blocker bugs, validated updates/rollback, and signed releases.

### C11 — Rattle Ronin 1.0

Documented installation/recovery; signed updates and proven rollback; defined hardware support; SBOM and security policy; automated builds/tests; one Rattle utility integrated with explicit scope; public Alpine comparison; real maintenance/release process.

Version 1.0 need not win every metric. It must demonstrate concrete advantages, publish losses, and maintain a secure foundation.

## 2. Test matrix

| Domain | Test | Evidence |
|---|---|---|
| Build | clean rebuild, hashes, pinned dependencies | logs + manifest + SBOM |
| Boot | UEFI/OVMF, console, login, shutdown | serial log + timings |
| System | users, permissions, services, persistence | integration |
| Network | DHCP, DNS, route, transfer | logs + throughput |
| Storage | read/write, fsck, full disk, reboot | results + integrity |
| Updates | signature, upgrade, interruption, rollback | before/after state |
| Security | CVEs, hardening, permissions, secrets | reports |
| Performance | boot, idle, workload, build | raw JSON |
| Compatibility | hardware/peripherals | PASS/FAIL/NOT TESTED |
| Recovery | rescue and restore | logs + checksum |

## 3. Decision policy

Measure before changing; one hypothesis per change; A/B under identical conditions; keep stable and experimental branches; adopt only changes that improve the goal and pass all gates; choose simplicity on a tie; reject performance gains that hurt security/reliability. Every number includes hardware, version, commands, repetitions, and dispersion.

All project-maintained documentation must be available in Spanish and English.

## 4. Initial status — 2026-12-19

| Checkpoint | Status |
|---|---|
| Alpine + musl + upstream Linux architecture | decided |
| C0 container baseline | partial: ten valid samples |
| C0 UEFI/QEMU smoke test | running; do not claim pass before probes finish |
| Alpine baseline with OpenRC and additional profiles | pending |
| C1 custom bootable image | pending |
| C2 usable system | pending |
| C3 installer and recovery | pending |
| C4 updates and rollback | pending |
| C5 security/supply chain | pending |
| C6 Rattle/AnTT integration | pending |
| C7 RONIN tool | pending |
| C8 performance tournament | pending |
| C9 real hardware | pending |
| C10 beta | pending |
| C11 1.0 | pending |

**Next action:** complete C0, then build C1 in small steps. The upstream ISO smoke test is not a Rattle Ronin image.
