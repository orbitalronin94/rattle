#!/usr/bin/env python3
"""Paired first-boot and clean-shutdown comparison: Alpine C2 vs Rattle Ronin."""
from __future__ import annotations

import json
import math
import os
import platform
import statistics
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REQUIRED_CHECK_KEYS = frozenset({
    "uefi_firmware", "gpt_disk_boot", "rootfs_login_prompt", "guest_hostname",
    "firstboot_username", "ronin_core_guest_runtime", "initramfs_dhcp", "clean_guest_shutdown",
    "acpi_handler_marker", "kernel_powerdown", "firstboot_user_created",
    "firstboot_bypassed_after_marker", "firstboot_marker_persisted",
    "non_root_login", "authenticated_doas",
    "password_not_echoed",
})

REQUIRED_PHASE_KEYS = frozenset({
    "qemu_start_to_serial_connect_seconds",
    "qemu_start_to_firstboot_prompt_seconds",
    "firstboot_prompt_wait_seconds",
    "username_to_password_prompt_seconds",
    "password_to_retype_prompt_seconds",
    "firstboot_prompt_to_complete_seconds",
    "qemu_start_to_login_prompt_seconds",
    "firstboot_complete_to_login_prompt_seconds",
    "login_prompt_wait_seconds",
    "login_prompt_to_authenticated_doas_seconds",
    "qemu_start_to_authenticated_doas_seconds",
})

ROOT = Path(__file__).resolve().parents[2]
SMOKE = ROOT / "distro/tools/rattle_uefi_smoke.py"
PAIR_GROUP = int(os.environ.get("PAIR_GROUP", "1"))
PAIRS_PER_GROUP = int(os.environ.get("PAIRS_PER_GROUP", "2"))
ALPINE_IMAGE = Path(os.environ.get("ALPINE_DISK_IMAGE", "out/alpine/alpine-reference-uefi.img")).resolve()
RONIN_IMAGE = Path(os.environ.get("RONIN_DISK_IMAGE", "out/rattle/rattle-ronin-uefi.img")).resolve()


def strict_boot_gate(samples: list[dict]) -> dict:
    cycle_speedups = [float(item["cycle_speedup"]) for item in samples]
    boot_speedups = [float(item["boot_speedup"]) for item in samples]
    shutdown_speedups = [float(item["shutdown_speedup"]) for item in samples]

    # Every required phase is its own acceptance cell. A fast shutdown must
    # never hide a slower boot, and no sub-stage may be hidden by a faster total.
    boot_passed = bool(samples) and all(math.isfinite(value) and value > 1.0 for value in boot_speedups)
    shutdown_passed = bool(samples) and all(math.isfinite(value) and value > 1.0 for value in shutdown_speedups)
    cycle_passed = bool(samples) and all(math.isfinite(value) and value > 1.0 for value in cycle_speedups)

    phase_key_sets = [set(item.get("phase_speedups") or {}) for item in samples]
    phase_keys = phase_key_sets[0] if phase_key_sets else set()
    phase_shape_valid = bool(phase_key_sets) and phase_keys == REQUIRED_PHASE_KEYS and all(keys == REQUIRED_PHASE_KEYS for keys in phase_key_sets)
    phase_gates = {}
    if phase_shape_valid:
        for key in sorted(phase_keys):
            ratios = [float(item["phase_speedups"][key]) for item in samples]
            phase_gates[key] = {
                "passed": all(math.isfinite(value) and value > 1.0 for value in ratios),
                "wins": sum(value > 1.0 for value in ratios),
                "ties": sum(value == 1.0 for value in ratios),
                "losses": sum(value < 1.0 for value in ratios),
                "median_speedup": round(statistics.median(ratios), 4),
            }
    phase_passed = phase_shape_valid and all(item["passed"] for item in phase_gates.values())

    boot_median = statistics.median(boot_speedups) if samples else 0.0
    shutdown_median = statistics.median(shutdown_speedups) if samples else 0.0
    cycle_median = statistics.median(cycle_speedups) if samples else 0.0
    return {
        "passed": boot_passed and shutdown_passed and cycle_passed and phase_passed,
        "boot_passed": boot_passed,
        "shutdown_passed": shutdown_passed,
        "cycle_passed": cycle_passed,
        "phase_shape_valid": phase_shape_valid,
        "phase_passed": phase_passed,
        "phase_gates": phase_gates,
        "rule": (
            "Rattle must win every paired boot phase, every paired shutdown phase, "
            "every paired total cycle, and every measured sub-stage; ties or losses "
            "in any required cell fail"
        ),
        "rattle_boot_wins": sum(value > 1.0 for value in boot_speedups),
        "boot_ties": sum(value == 1.0 for value in boot_speedups),
        "rattle_boot_losses": sum(value < 1.0 for value in boot_speedups),
        "rattle_shutdown_wins": sum(value > 1.0 for value in shutdown_speedups),
        "shutdown_ties": sum(value == 1.0 for value in shutdown_speedups),
        "rattle_shutdown_losses": sum(value < 1.0 for value in shutdown_speedups),
        "rattle_cycle_wins": sum(value > 1.0 for value in cycle_speedups),
        "cycle_ties": sum(value == 1.0 for value in cycle_speedups),
        "rattle_cycle_losses": sum(value < 1.0 for value in cycle_speedups),
        "median_boot_speedup": round(boot_median, 4),
        "median_shutdown_speedup": round(shutdown_median, 4),
        "median_cycle_speedup": round(cycle_median, 4),
    }


def run_side(side: str, image: Path, pair: int) -> dict:
    group = f"pair-{pair:02d}-{side}"
    # Each paired sample gets an isolated disk copy. The first boot must write
    # the first-user marker, and the second boot must observe it on the same
    # writable disk. A fresh copy prevents one pair contaminating later pairs.
    with tempfile.TemporaryDirectory(prefix=f"ronin-uefi-pair-{pair:02d}-{side}-") as tmp:
        sample_image = Path(tmp) / image.name
        shutil.copyfile(image, sample_image)
        env = os.environ.copy()
        env.update({
            "RONIN_DISK_IMAGE": str(sample_image),
            "RONIN_BOOT_COUNT": "2",
            "RONIN_BOOT_GROUP": group,
            "RONIN_QEMU_SNAPSHOT": "0",
            "SERIAL_LOG": f"artifacts/uefi-pair-{pair:02d}-{side}-serial.log",
            "QEMU_LOG": f"artifacts/uefi-pair-{pair:02d}-{side}-qemu.log",
        })
        proc = subprocess.run(
            [sys.executable, str(SMOKE)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=600,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"{side} UEFI smoke failed in pair {pair} (exit {proc.returncode}):\\n"
                f"{proc.stdout[-6000:]}"
            )
        report = ROOT / f"ronin-uefi-smoke-{group}.json"
        data = json.loads(report.read_text(encoding="utf-8"))
        checks = data.get("checks")
        runs = data.get("runs")
        if (data.get("successful_boots") != 2 or not isinstance(runs, list) or len(runs) != 2
                or not isinstance(checks, dict) or set(checks) != REQUIRED_CHECK_KEYS
                or not all(value is True for value in checks.values())):
            raise RuntimeError(
                f"{side} UEFI checks incomplete, unexpected, or missing a persistent second boot: "
                f"{json.dumps(checks, sort_keys=True)}"
            )
        run = runs[0]
        return {
            "side": side,
            "disk_sha256": data["disk_sha256"],
            "qemu_version": data["qemu_version"],
            "boot_seconds": float(run["boot_seconds"]),
            "phase_timings": {
                str(key): float(value)
                for key, value in (run.get("phase_timings") or {}).items()
            },
            "shutdown_seconds": float(run["shutdown_seconds"]),
            "cycle_seconds": float(run["boot_seconds"]) + float(run["shutdown_seconds"]),
            "checks": data["checks"],
            "serial_log": run["serial_log"],
            "qemu_log": run["qemu_log"],
            "smoke_report": str(report),
        }

def main() -> int:
    if PAIR_GROUP < 1 or PAIR_GROUP > 5 or PAIRS_PER_GROUP != 2:
        raise SystemExit("PAIR_GROUP must be 1..5 and PAIRS_PER_GROUP must be 2")
    for path in (SMOKE, ALPINE_IMAGE, RONIN_IMAGE):
        if not path.is_file():
            raise SystemExit(f"required file not found: {path}")
    first_pair = (PAIR_GROUP - 1) * PAIRS_PER_GROUP + 1
    samples = []
    for pair in range(first_pair, first_pair + PAIRS_PER_GROUP):
        order = ["alpine", "rattle_ronin"] if pair % 2 else ["rattle_ronin", "alpine"]
        observed = {}
        for side in order:
            image = ALPINE_IMAGE if side == "alpine" else RONIN_IMAGE
            observed[side] = run_side(side, image, pair)
        alpine = observed["alpine"]
        rattle = observed["rattle_ronin"]
        if set(alpine["phase_timings"]) != REQUIRED_PHASE_KEYS or set(rattle["phase_timings"]) != REQUIRED_PHASE_KEYS:
            raise RuntimeError("paired images did not emit the complete required phase timing set")
        samples.append({
            "pair": pair,
            "first": order[0],
            "alpine_boot_seconds": alpine["boot_seconds"],
            "rattle_boot_seconds": rattle["boot_seconds"],
            "alpine_shutdown_seconds": alpine["shutdown_seconds"],
            "rattle_shutdown_seconds": rattle["shutdown_seconds"],
            "alpine_cycle_seconds": alpine["cycle_seconds"],
            "rattle_cycle_seconds": rattle["cycle_seconds"],
            "boot_speedup": alpine["boot_seconds"] / rattle["boot_seconds"],
            "shutdown_speedup": alpine["shutdown_seconds"] / rattle["shutdown_seconds"],
            "cycle_speedup": alpine["cycle_seconds"] / rattle["cycle_seconds"],
            "alpine_phase_timings": alpine["phase_timings"],
            "rattle_phase_timings": rattle["phase_timings"],
            "phase_speedups": {
                key: alpine["phase_timings"][key] / rattle["phase_timings"][key]
                for key in sorted(REQUIRED_PHASE_KEYS)
                if rattle["phase_timings"][key] > 0
            },
            "alpine": alpine,
            "rattle_ronin": rattle,
        })
    gate = strict_boot_gate(samples)
    result = {
        "schema": "rattle-ronin-alpine-c2-paired-uefi-v2",
        "scope": "first-boot-to-authenticated-user-and-clean-acpi-shutdown",
        "comparison": "same Alpine 3.25 package set, same RONIN Core APK, same C2 source, same kernel/initramfs, same GPT geometry, same QEMU/OVMF host",
        "host_runner": os.environ.get("RUNNER_NAME", "unknown"),
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
        },
        "pair_group": PAIR_GROUP,
        "pairs": samples,
        "strict_v1_boot_gate": gate,
        "limitations": [
            "Measures QEMU TCG first-boot path, user provisioning, login, doas and ACPI shutdown; not physical hardware.",
            "Each sample uses a fresh per-pair disk copy and fresh OVMF variables; two boots run against the same writable disk with QEMU snapshot rollback disabled.",
            "Both rootfs builds use the same expected Alpine package manifest, signed RONIN Core APK, C2 guest-smoke script, kernel/initramfs and normalized GPT geometry; unique filesystem and disk identifiers mean the complete images are not byte-for-byte identical.",
            "The build job verifies identical sysinit, boot, default, and shutdown OpenRC runlevel symlink sets before benchmarking.",
            "A/B order alternates; each sample is a new QEMU process on the same runner.",
        ],
    }
    output = ROOT / f"uefi-paired-benchmark-group-{PAIR_GROUP}.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not gate["passed"]:
        print("STRICT_V1_UEFI_GATE=FAIL")
    else:
        print("STRICT_V1_UEFI_GATE=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
