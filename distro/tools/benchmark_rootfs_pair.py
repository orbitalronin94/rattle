#!/usr/bin/env python3
"""Paired container-level footprint/startup comparison: Alpine vs Rattle Ronin.

This is deliberately NOT a VM/kernel boot benchmark. It measures the same
offline probe in identically constrained Docker containers on one host.
"""
from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ALPINE = os.environ.get("ALPINE_IMAGE", "alpine:3.25.1")
RONIN = os.environ.get("RONIN_IMAGE", "rattle-ronin:ci")
REPEATS = int(os.environ.get("REPEATS", "10"))
OUT = Path(os.environ.get("OUT", "rootfs-paired-benchmark.json"))
PROBE = r"""set -eu
printf 'release='; cat /etc/alpine-release
printf 'arch='; uname -m
printf 'packages='; awk 'BEGIN{n=0} /^P:/{n++} END{print n}' /lib/apk/db/installed
printf 'rootfs_kib='; du -skx / 2>/dev/null | cut -f1
if apk info -e openrc >/dev/null 2>&1; then echo openrc=present; else echo openrc=absent; fi
if [ -x /usr/bin/ronin-core ]; then /usr/bin/ronin-core --version; else echo ronin_core=absent; fi
"""

def run(args: list[str], timeout: int = 120) -> str:
    p = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.strip()

def image_info(ref: str) -> dict:
    item = json.loads(run(["docker", "image", "inspect", ref]))[0]
    return {
        "requested_ref": ref,
        "immutable_id": item["Id"],
        "size_bytes": int(item.get("Size", 0)),
        "architecture": item.get("Architecture"),
        "os": item.get("Os"),
    }

def sample(ref: str) -> tuple[float, str]:
    started = time.perf_counter_ns()
    output = run([
        "docker", "run", "--rm", "--network", "none",
        "--cpus=2", "--memory=1g", ref, "sh", "-ec", PROBE,
    ], timeout=60)
    return (time.perf_counter_ns() - started) / 1e6, output

def stats(values: list[float]) -> dict:
    ordered = sorted(values)
    return {
        "samples_ms": [round(x, 3) for x in values],
        "median_ms": round(statistics.median(values), 3),
        "p95_nearest_rank_ms": round(ordered[max(0, int(0.95 * len(ordered) + 0.999) - 1)], 3),
        "min_ms": round(min(values), 3),
        "max_ms": round(max(values), 3),
    }

def main() -> int:
    if REPEATS < 10:
        raise SystemExit("REPEATS must be >= 10")
    docker_version = run(["docker", "version", "--format", "{{.Server.Version}}"])
    alpine_info, ronin_info = image_info(ALPINE), image_info(RONIN)
    times = {"alpine": [], "rattle_ronin": []}
    outputs = {"alpine": [], "rattle_ronin": []}

    # Alternate order to reduce systematic first/last-run bias.
    for index in range(REPEATS):
        order = ["alpine", "rattle_ronin"] if index % 2 == 0 else ["rattle_ronin", "alpine"]
        for key in order:
            ref = ALPINE if key == "alpine" else RONIN
            elapsed, output = sample(ref)
            times[key].append(elapsed)
            outputs[key].append(output)

    if len(set(outputs["alpine"])) != 1 or len(set(outputs["rattle_ronin"])) != 1:
        raise SystemExit("Probe output changed between repetitions")
    alpine_median = statistics.median(times["alpine"])
    ronin_median = statistics.median(times["rattle_ronin"])
    paired_samples = []
    for index, (alpine_ms, ronin_ms) in enumerate(zip(times["alpine"], times["rattle_ronin"])):
        paired_samples.append({
            "pair": index + 1,
            "first": "alpine" if index % 2 == 0 else "rattle_ronin",
            "alpine_ms": round(alpine_ms, 3),
            "rattle_ronin_ms": round(ronin_ms, 3),
            "rattle_speedup": round(alpine_ms / ronin_ms, 4),
            "rattle_minus_alpine_ms": round(alpine_ms - ronin_ms, 3),
        })
    paired_speedups = [item["rattle_speedup"] for item in paired_samples]
    paired_deltas = [item["rattle_minus_alpine_ms"] for item in paired_samples]
    result = {
        "schema": "rattle-ronin-alpine-paired-container-v1",
        "scope": "container-start-command-stop-and-filesystem-footprint; not VM-or-kernel-boot",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
        },
        "docker_server_version": docker_version,
        "constraints": {"network": "none", "cpus": 2, "memory": "1g"},
        "repeats_per_image": REPEATS,
        "images": {"alpine": alpine_info, "rattle_ronin": ronin_info},
        "container_lifecycle_ms": {
            "alpine": stats(times["alpine"]),
            "rattle_ronin": stats(times["rattle_ronin"]),
            "median_speedup_alpine_over_rattle": round(alpine_median / ronin_median, 4),
            "interpretation": "value > 1 means Rattle Ronin was faster; < 1 means Rattle Ronin took longer",
        },
        "paired_analysis": {
            "pair_order": "alternating Alpine-first and Rattle-first; same iteration index is one pair",
            "samples": paired_samples,
            "median_rattle_speedup": round(statistics.median(paired_speedups), 4),
            "median_alpine_minus_rattle_ms": round(statistics.median(paired_deltas), 3),
            "rattle_wins": sum(value > 0 for value in paired_deltas),
            "alpine_wins": sum(value < 0 for value in paired_deltas),
            "ties": sum(value == 0 for value in paired_deltas),
            "interpretation": "rattle_speedup > 1 and positive alpine_minus_rattle_ms favor Rattle Ronin",
        },
        "probe_outputs": {"alpine": outputs["alpine"][0], "rattle_ronin": outputs["rattle_ronin"][0]},
        "limitations": [
            "This measures Docker container create/start/probe/stop, not UEFI firmware-to-login or kernel boot.",
            "The images are not feature-equivalent: Rattle Ronin includes OpenRC, kernel/initramfs payload and RONIN Core.",
            "Image size is Docker's uncompressed image size; rootfs_kib is installed filesystem usage from the same probe.",
            "No claim about memory peak, throughput, hardware support, security or production suitability is made.",
            "The immutable image IDs and host details are recorded so results can be reproduced.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
