#!/usr/bin/env python3
"""Run repeated OVMF boots and require RONIN Core to execute in every guest."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    cycles = int(os.environ.get("RONIN_BOOT_CYCLES", "20"))
    if cycles < 1 or cycles > 100:
        raise SystemExit("RONIN_BOOT_CYCLES must be between 1 and 100")
    image = Path(os.environ.get("RONIN_DISK_IMAGE", "image/rattle-ronin-uefi.img")).resolve()
    smoke = Path(__file__).with_name("rattle_uefi_smoke.py").resolve()
    if not image.is_file():
        raise SystemExit(f"disk image not found: {image}")
    hasher = hashlib.sha256()
    with image.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            hasher.update(chunk)
    digest = hasher.hexdigest()
    output_dir = Path(os.environ.get("RONIN_EVIDENCE_DIR", "artifacts/ronin-repeated-boots"))
    output_dir.mkdir(parents=True, exist_ok=True)

    required = {
        "uefi_firmware",
        "gpt_disk_boot",
        "rootfs_login_prompt",
        "guest_hostname",
        "initramfs_dhcp",
        "ronin_core_guest_runtime",
    }
    results = []
    for cycle in range(1, cycles + 1):
        env = os.environ.copy()
        env["RONIN_DISK_IMAGE"] = str(image)
        env["SERIAL_LOG"] = str((output_dir / f"boot-{cycle:02d}-serial.log").resolve())
        env["QEMU_LOG"] = str((output_dir / f"boot-{cycle:02d}-qemu.log").resolve())
        run = subprocess.run(
            [sys.executable, str(smoke)],
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=360,
            check=False,
        )
        if run.returncode != 0:
            (output_dir / f"boot-{cycle:02d}-failure.txt").write_text(run.stdout, encoding="utf-8")
            raise SystemExit(f"boot cycle {cycle}/{cycles} failed (exit {run.returncode}); see {output_dir}")
        report_path = Path("ronin-uefi-smoke.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        checks = report.get("checks", {})
        missing = sorted(key for key in required if checks.get(key) is not True)
        if missing:
            raise SystemExit(f"boot cycle {cycle}/{cycles} missing passing checks: {missing}")
        results.append({"cycle": cycle, "checks": checks, "serial_log": env["SERIAL_LOG"]})
        print(f"PASS boot {cycle}/{cycles}: RONIN Core ran in guest; disk_sha256={digest}", flush=True)

    summary = {
        "schema": "rattle-ronin-repeated-boot-v1",
        "scope": "lab-image-not-release",
        "disk_sha256": digest,
        "requested_cycles": cycles,
        "successful_cycles": len(results),
        "failed_cycles": 0,
        "required_checks": sorted(required),
        "results": results,
    }
    Path("ronin-uefi-repeated-smoke.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
