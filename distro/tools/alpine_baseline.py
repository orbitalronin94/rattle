#!/usr/bin/env python3
"""Capture a reproducible *container-level* Alpine baseline.

This is not a VM/kernel boot benchmark. It records the exact image digest,
package inventory and repeated Docker create/start/command/stop latency.
Run on the same host for later A/B comparisons with a Ronin rootfs container.
"""
from __future__ import annotations

import json
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

IMAGE = os.environ.get("ALPINE_IMAGE", "alpine:3.25.1")
REPEATS = int(os.environ.get("REPEATS", "10"))
OUT = Path(os.environ.get("OUT", "alpine-baseline.json"))


def run(args: list[str], *, capture: bool = True, timeout: int = 180) -> str:
    p = subprocess.run(
        args, check=True, text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
        timeout=timeout,
    )
    return p.stdout.strip() if capture else ""


def main() -> int:
    if REPEATS < 10:
        raise SystemExit("REPEATS must be >= 10 for the baseline protocol")
    docker_version = run(["docker", "version"])
    pull_started = time.perf_counter_ns()
    run(["docker", "pull", IMAGE], timeout=600)
    pull_ms = (time.perf_counter_ns() - pull_started) / 1e6

    inspect = json.loads(run(["docker", "image", "inspect", IMAGE]))[0]
    digests = inspect.get("RepoDigests") or []
    if not digests:
        raise SystemExit("Docker image has no RepoDigest; refusing an unpinned baseline")
    digest_ref = digests[0]
    image_size = int(inspect.get("Size", 0))

    probe = (
        "set -eu; "
        "printf 'release='; cat /etc/alpine-release; "
        "printf 'arch='; uname -m; "
        "printf 'packages='; awk 'BEGIN{n=0} /^P:/{n++} END{print n}' /lib/apk/db/installed; "
        "printf 'musl='; apk info -e musl || true; "
        "printf 'busybox='; apk info -e busybox || true; "
        "printf 'openrc='; apk info -e openrc || true; "
        "printf 'rootfs_kib='; du -skx / 2>/dev/null | cut -f1"
    )
    samples_ms = []
    probe_outputs = []
    for _ in range(REPEATS):
        started = time.perf_counter_ns()
        output = run(
            ["docker", "run", "--rm", "--network", "none", digest_ref, "sh", "-ec", probe],
            timeout=60,
        )
        samples_ms.append((time.perf_counter_ns() - started) / 1e6)
        probe_outputs.append(output)

    if len(set(probe_outputs)) != 1:
        raise SystemExit("Alpine probe output changed between repetitions")

    result = {
        "schema": "rattle-ronin-baseline-v1",
        "scope": "container-start-baseline-not-vm-or-kernel-boot",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "image_tag_requested": IMAGE,
        "image": digest_ref,
        "image_digest": digest_ref,
        "image_size_bytes": image_size,
        "image_size_definition": "Docker image inspect Size (uncompressed layer size)",
        "docker_version": docker_version,
        "pull_time_ms": pull_ms,
        "repeats": REPEATS,
        "container_start_command_stop_ms": {
            "samples": [round(x, 3) for x in samples_ms],
            "median": round(statistics.median(samples_ms), 3),
            "p95_nearest_rank": round(sorted(samples_ms)[max(0, int(0.95 * len(samples_ms) + 0.999) - 1)], 3),
            "min": round(min(samples_ms), 3),
            "max": round(max(samples_ms), 3),
        },
        "probe": probe_outputs[0],
        "host": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_model": next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines() if line.lower().startswith("model name")), None),
            "python": sys.version.split()[0],
            "cpu_count": os.cpu_count(),
        },
        "limitations": [
            "Docker container startup is not firmware-to-login or kernel boot time.",
            "No memory peak, disk write amplification, hardware compatibility or update safety is measured.",
            "Use the same host and Docker version for paired comparisons.",
            "All repetitions use the resolved immutable image digest, not the mutable tag.",
            "Image digest, not tag alone, identifies the tested artifact.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
