#!/usr/bin/env python3
"""Paired container lifecycle comparison against package-equivalent stock Alpine.

This is deliberately NOT a VM/kernel boot benchmark. Both rootfs images must
contain the same package versions, OpenRC, linux-virt, and RONIN Core.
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

ALPINE = os.environ.get("ALPINE_IMAGE", "alpine-reference:ci")
RONIN = os.environ.get("RONIN_IMAGE", "rattle-ronin:ci")
REPEATS = int(os.environ.get("REPEATS", "10"))
OUT = Path(os.environ.get("OUT", "rootfs-paired-benchmark.json"))
PROBE = r"""set -eu
printf 'release='; cat /etc/alpine-release
printf 'arch='; uname -m
printf 'packages='; awk 'BEGIN{n=0} /^P:/{n++} END{print n}' /lib/apk/db/installed
printf 'package_manifest_sha256='
apk info -v | LC_ALL=C sort | sha256sum | cut -d ' ' -f1
printf 'rootfs_kib='; du -skx / 2>/dev/null | cut -f1
if apk info -e openrc >/dev/null 2>&1; then echo openrc=present; else echo openrc=absent; fi
if apk info -e linux-virt >/dev/null 2>&1; then echo kernel=linux-virt-present; else echo kernel=absent; fi
if [ -x /usr/bin/ronin-core ]; then printf 'ronin_core='; /usr/bin/ronin-core --version; else echo ronin_core=absent; fi
if [ -x /usr/sbin/rattle-firstboot-console ] && grep -q 'rattle-firstboot-console' /etc/inittab; then
  echo c2_firstboot=enabled
  printf 'c2_source_sha256='
  if grep -q '^PAYLOAD_OFFSET=' /usr/sbin/rattle-firstboot-console; then
    payload_offset="$(sed -n 's/^PAYLOAD_OFFSET=//p' /usr/sbin/rattle-firstboot-console | head -n 1)"
    tail -c "+$payload_offset" /usr/sbin/rattle-firstboot-console | gzip -dc | sha256sum | cut -d ' ' -f1
  elif [ -f /usr/lib/rattle/firstboot-console.sh.gz ]; then
    gzip -dc /usr/lib/rattle/firstboot-console.sh.gz | sha256sum | cut -d ' ' -f1
  elif grep -q '^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD    awk '/^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=1; next } /^# END_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=0; next } payload { print }' /usr/sbin/rattle-firstboot-console | base64 -d | gzip -dc | sha256sum | cut -d ' ' -f1
  else
    sha256sum /usr/sbin/rattle-firstboot-console | cut -d ' ' -f1
  fi
else
  echo c2_firstboot=absent
  echo c2_source_sha256=absent
fi
if grep -q '^root:!:' /etc/shadow; then echo root_account=locked; else echo root_account=unlocked; fi
if grep -q '^wheel:' /etc/group; then echo wheel_group=present; else echo wheel_group=absent; fi
if [ -x /usr/bin/doas ] && [ ! -e /etc/doas.conf ] && [ ! -e /etc/doas.d ]; then echo doas_policy=firstboot-only; else echo doas_policy=other; fi
if [ -f /etc/network/interfaces ]; then printf 'network_config_sha256='; sha256sum /etc/network/interfaces | cut -d ' ' -f1; else echo network_config_sha256=absent; fi
if [ -f /etc/acpi/PWRF/00000080 ]; then printf 'acpi_handler_sha256='; sha256sum /etc/acpi/PWRF/00000080 | cut -d ' ' -f1; else echo acpi_handler_sha256=absent; fi
if grep -qx button /etc/modules && grep -qx evdev /etc/modules; then echo acpi_modules=button-evdev; else echo acpi_modules=absent; fi
if [ -f /etc/issue ] && [ ! -e /etc/motd ]; then echo login_banner=issue-no-motd; else echo login_banner=other; fi
"""

REQUIRED_EQUIVALENCE_FIELDS = (
    "release", "arch", "packages", "package_manifest_sha256",
    "openrc", "kernel", "ronin_core",
)


def run(args: list[str], timeout: int = 120) -> str:
    p = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.strip()


def parse_probe(output: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in output.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            fields[key.strip()] = value.strip()
    return fields


def feature_mismatches(left: dict[str, str], right: dict[str, str]) -> dict[str, dict[str, str | None]]:
    mismatches: dict[str, dict[str, str | None]] = {}
    for key in REQUIRED_EQUIVALENCE_FIELDS:
        if left.get(key) != right.get(key):
            mismatches[key] = {
                "alpine_reference": left.get(key),
                "rattle_ronin": right.get(key),
            }

    # Equality alone is insufficient: two equally incomplete images are not a
    # valid baseline. Enforce the minimum features this comparison claims.
    required_values = {
        "openrc": "present",
        "kernel": "linux-virt-present",
    }
    # C2 is an explicit fail-closed invariant: equally incomplete images
    # are not a valid baseline.
    if left.get("c2_firstboot") != "enabled" or right.get("c2_firstboot") != "enabled":
        mismatches["c2_firstboot"] = {
            "alpine_reference": left.get("c2_firstboot"),
            "rattle_ronin": right.get("c2_firstboot"),
        }
    for key, expected in required_values.items():
        if left.get(key) != expected or right.get(key) != expected:
            mismatches[key] = {
                "alpine_reference": left.get(key),
                "rattle_ronin": right.get(key),
            }
    for key, label in (("alpine_reference", left), ("rattle_ronin", right)):
        version = label.get("ronin_core", "")
        if not version.startswith("RONIN"):
            mismatches.setdefault("ronin_core", {
                "alpine_reference": left.get("ronin_core"),
                "rattle_ronin": right.get("ronin_core"),
            })
        package_hash = label.get("package_manifest_sha256", "")
        if len(package_hash) != 64 or any(ch not in "0123456789abcdef" for ch in package_hash.lower()):
            mismatches.setdefault("package_manifest_sha256", {
                "alpine_reference": left.get("package_manifest_sha256"),
                "rattle_ronin": right.get("package_manifest_sha256"),
            })
        try:
            if int(label.get("packages", "0")) <= 0:
                raise ValueError
        except ValueError:
            mismatches.setdefault("packages", {
                "alpine_reference": left.get("packages"),
                "rattle_ronin": right.get("packages"),
            })
    if not left.get("release", "").startswith("3.25") or not right.get("release", "").startswith("3.25"):
        mismatches.setdefault("release", {
            "alpine_reference": left.get("release"),
            "rattle_ronin": right.get("release"),
        })
    if left.get("arch") != "x86_64" or right.get("arch") != "x86_64":
        mismatches.setdefault("arch", {
            "alpine_reference": left.get("arch"),
            "rattle_ronin": right.get("arch"),
        })
    return mismatches


def strict_performance_gate(
    paired_speedups: list[float],
    repeats: int,
    alpine_image_bytes: int,
    ronin_image_bytes: int,
    alpine_rootfs_kib: int,
    ronin_rootfs_kib: int,
) -> dict:
    time_passed = (
        len(paired_speedups) >= max(10, repeats)
        and all(value > 1.0 for value in paired_speedups)
    )
    image_size_passed = ronin_image_bytes < alpine_image_bytes
    rootfs_size_passed = ronin_rootfs_kib < alpine_rootfs_kib
    return {
        "passed": time_passed and image_size_passed and rootfs_size_passed,
        "time_passed": time_passed,
        "image_size_passed": image_size_passed,
        "rootfs_size_passed": rootfs_size_passed,
        "rule": "at least 10 pairs, Rattle wins every time pair, and both Docker image and installed rootfs are smaller",
        "rattle_pair_wins": sum(value > 1.0 for value in paired_speedups),
        "ties": sum(value == 1.0 for value in paired_speedups),
        "rattle_pair_losses": sum(value < 1.0 for value in paired_speedups),
        "image_size_delta_bytes": ronin_image_bytes - alpine_image_bytes,
        "rootfs_size_delta_kib": ronin_rootfs_kib - alpine_rootfs_kib,
    }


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

    # Run one untimed probe on each image and fail closed if package/feature
    # fingerprints differ. Do not publish a performance comparison for unlike images.
    alpine_probe = run([
        "docker", "run", "--rm", "--network", "none",
        "--cpus=2", "--memory=1g", ALPINE, "sh", "-ec", PROBE,
    ], timeout=60)
    ronin_probe = run([
        "docker", "run", "--rm", "--network", "none",
        "--cpus=2", "--memory=1g", RONIN, "sh", "-ec", PROBE,
    ], timeout=60)
    alpine_fields, ronin_fields = parse_probe(alpine_probe), parse_probe(ronin_probe)
    mismatches = feature_mismatches(alpine_fields, ronin_fields)
    if mismatches:
        raise SystemExit("NOT_COMPARABLE: package/feature fingerprints differ: "
                         + json.dumps(mismatches, sort_keys=True))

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
    alpine_rootfs_kib = int(alpine_fields["rootfs_kib"])
    ronin_rootfs_kib = int(ronin_fields["rootfs_kib"])
    performance_gate = strict_performance_gate(
        paired_speedups, REPEATS,
        alpine_info["size_bytes"], ronin_info["size_bytes"],
        alpine_rootfs_kib, ronin_rootfs_kib,
    )
    result = {
        "schema": "rattle-ronin-alpine-paired-container-v2",
        "comparison_status": "package-equivalent",
        "comparison_profile": "Alpine 3.25 stock configuration vs Rattle Ronin; identical installed package versions and RONIN Core",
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
        "feature_equivalence": {
            "fields_checked": list(REQUIRED_EQUIVALENCE_FIELDS),
            "matched": True,
            "fingerprint": alpine_fields,
        },
        "images": {"alpine_reference": alpine_info, "rattle_ronin": ronin_info},
        "container_lifecycle_ms": {
            "alpine_reference": stats(times["alpine"]),
            "rattle_ronin": stats(times["rattle_ronin"]),
            "median_speedup_alpine_over_rattle": round(alpine_median / ronin_median, 4),
            "interpretation": "value > 1 means Rattle Ronin was faster; < 1 means Rattle Ronin took longer",
        },
        "strict_v1_performance_gate": performance_gate,
        "paired_analysis": {
            "pair_order": "alternating Alpine-first and Rattle-first; same iteration index is one pair",
            "samples": paired_samples,
            "median_rattle_speedup": round(statistics.median(paired_speedups), 4),
            "minimum_rattle_speedup": min(paired_speedups),
            "median_alpine_minus_rattle_ms": round(statistics.median(paired_deltas), 3),
            "rattle_wins": sum(value > 0 for value in paired_deltas),
            "alpine_wins": sum(value < 0 for value in paired_deltas),
            "ties": sum(value == 0 for value in paired_deltas),
            "interpretation": "rattle_speedup > 1 and positive alpine_minus_rattle_ms favor Rattle Ronin",
        },
        "probe_outputs": {"alpine_reference": outputs["alpine"][0], "rattle_ronin": outputs["rattle_ronin"][0]},
        "limitations": [
            "This measures Docker container create/start/probe/stop, not UEFI firmware-to-login or kernel boot.",
            "The images have matching installed package versions, OpenRC, linux-virt, and RONIN Core; stock Alpine configuration is compared with Rattle Ronin configuration.",
            "The comparison does not establish full boot, service readiness, physical hardware, security, or production suitability.",
            "Image size is Docker's uncompressed image size; rootfs_kib is installed filesystem usage from the same probe.",
            "No claim about memory peak or throughput is made.",
            "The immutable image IDs and host details are recorded so results can be reproduced.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
 /usr/sbin/rattle-firstboot-console; then
    awk '/^# BEGIN_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=1; next } /^# END_RATTLE_FIRSTBOOT_PAYLOAD$/ { payload=0; next } payload { print }' /usr/sbin/rattle-firstboot-console | base64 -d | gzip -dc | sha256sum | cut -d ' ' -f1
  else
    sha256sum /usr/sbin/rattle-firstboot-console | cut -d ' ' -f1
  fi
else
  echo c2_firstboot=absent
  echo c2_source_sha256=absent
fi
if grep -q '^root:!:' /etc/shadow; then echo root_account=locked; else echo root_account=unlocked; fi
if grep -q '^wheel:' /etc/group; then echo wheel_group=present; else echo wheel_group=absent; fi
if [ -x /usr/bin/doas ] && [ ! -e /etc/doas.conf ] && [ ! -e /etc/doas.d ]; then echo doas_policy=firstboot-only; else echo doas_policy=other; fi
if [ -f /etc/network/interfaces ]; then printf 'network_config_sha256='; sha256sum /etc/network/interfaces | cut -d ' ' -f1; else echo network_config_sha256=absent; fi
if [ -f /etc/acpi/PWRF/00000080 ]; then printf 'acpi_handler_sha256='; sha256sum /etc/acpi/PWRF/00000080 | cut -d ' ' -f1; else echo acpi_handler_sha256=absent; fi
if grep -qx button /etc/modules && grep -qx evdev /etc/modules; then echo acpi_modules=button-evdev; else echo acpi_modules=absent; fi
if [ -f /etc/issue ] && [ ! -e /etc/motd ]; then echo login_banner=issue-no-motd; else echo login_banner=other; fi
"""

REQUIRED_EQUIVALENCE_FIELDS = (
    "release", "arch", "packages", "package_manifest_sha256",
    "openrc", "kernel", "ronin_core",
)


def run(args: list[str], timeout: int = 120) -> str:
    p = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.strip()


def parse_probe(output: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in output.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            fields[key.strip()] = value.strip()
    return fields


def feature_mismatches(left: dict[str, str], right: dict[str, str]) -> dict[str, dict[str, str | None]]:
    mismatches: dict[str, dict[str, str | None]] = {}
    for key in REQUIRED_EQUIVALENCE_FIELDS:
        if left.get(key) != right.get(key):
            mismatches[key] = {
                "alpine_reference": left.get(key),
                "rattle_ronin": right.get(key),
            }

    # Equality alone is insufficient: two equally incomplete images are not a
    # valid baseline. Enforce the minimum features this comparison claims.
    required_values = {
        "openrc": "present",
        "kernel": "linux-virt-present",
    }
    # C2 is an explicit fail-closed invariant: equally incomplete images
    # are not a valid baseline.
    if left.get("c2_firstboot") != "enabled" or right.get("c2_firstboot") != "enabled":
        mismatches["c2_firstboot"] = {
            "alpine_reference": left.get("c2_firstboot"),
            "rattle_ronin": right.get("c2_firstboot"),
        }
    for key, expected in required_values.items():
        if left.get(key) != expected or right.get(key) != expected:
            mismatches[key] = {
                "alpine_reference": left.get(key),
                "rattle_ronin": right.get(key),
            }
    for key, label in (("alpine_reference", left), ("rattle_ronin", right)):
        version = label.get("ronin_core", "")
        if not version.startswith("RONIN"):
            mismatches.setdefault("ronin_core", {
                "alpine_reference": left.get("ronin_core"),
                "rattle_ronin": right.get("ronin_core"),
            })
        package_hash = label.get("package_manifest_sha256", "")
        if len(package_hash) != 64 or any(ch not in "0123456789abcdef" for ch in package_hash.lower()):
            mismatches.setdefault("package_manifest_sha256", {
                "alpine_reference": left.get("package_manifest_sha256"),
                "rattle_ronin": right.get("package_manifest_sha256"),
            })
        try:
            if int(label.get("packages", "0")) <= 0:
                raise ValueError
        except ValueError:
            mismatches.setdefault("packages", {
                "alpine_reference": left.get("packages"),
                "rattle_ronin": right.get("packages"),
            })
    if not left.get("release", "").startswith("3.25") or not right.get("release", "").startswith("3.25"):
        mismatches.setdefault("release", {
            "alpine_reference": left.get("release"),
            "rattle_ronin": right.get("release"),
        })
    if left.get("arch") != "x86_64" or right.get("arch") != "x86_64":
        mismatches.setdefault("arch", {
            "alpine_reference": left.get("arch"),
            "rattle_ronin": right.get("arch"),
        })
    return mismatches


def strict_performance_gate(
    paired_speedups: list[float],
    repeats: int,
    alpine_image_bytes: int,
    ronin_image_bytes: int,
    alpine_rootfs_kib: int,
    ronin_rootfs_kib: int,
) -> dict:
    time_passed = (
        len(paired_speedups) >= max(10, repeats)
        and all(value > 1.0 for value in paired_speedups)
    )
    image_size_passed = ronin_image_bytes < alpine_image_bytes
    rootfs_size_passed = ronin_rootfs_kib < alpine_rootfs_kib
    return {
        "passed": time_passed and image_size_passed and rootfs_size_passed,
        "time_passed": time_passed,
        "image_size_passed": image_size_passed,
        "rootfs_size_passed": rootfs_size_passed,
        "rule": "at least 10 pairs, Rattle wins every time pair, and both Docker image and installed rootfs are smaller",
        "rattle_pair_wins": sum(value > 1.0 for value in paired_speedups),
        "ties": sum(value == 1.0 for value in paired_speedups),
        "rattle_pair_losses": sum(value < 1.0 for value in paired_speedups),
        "image_size_delta_bytes": ronin_image_bytes - alpine_image_bytes,
        "rootfs_size_delta_kib": ronin_rootfs_kib - alpine_rootfs_kib,
    }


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

    # Run one untimed probe on each image and fail closed if package/feature
    # fingerprints differ. Do not publish a performance comparison for unlike images.
    alpine_probe = run([
        "docker", "run", "--rm", "--network", "none",
        "--cpus=2", "--memory=1g", ALPINE, "sh", "-ec", PROBE,
    ], timeout=60)
    ronin_probe = run([
        "docker", "run", "--rm", "--network", "none",
        "--cpus=2", "--memory=1g", RONIN, "sh", "-ec", PROBE,
    ], timeout=60)
    alpine_fields, ronin_fields = parse_probe(alpine_probe), parse_probe(ronin_probe)
    mismatches = feature_mismatches(alpine_fields, ronin_fields)
    if mismatches:
        raise SystemExit("NOT_COMPARABLE: package/feature fingerprints differ: "
                         + json.dumps(mismatches, sort_keys=True))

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
    alpine_rootfs_kib = int(alpine_fields["rootfs_kib"])
    ronin_rootfs_kib = int(ronin_fields["rootfs_kib"])
    performance_gate = strict_performance_gate(
        paired_speedups, REPEATS,
        alpine_info["size_bytes"], ronin_info["size_bytes"],
        alpine_rootfs_kib, ronin_rootfs_kib,
    )
    result = {
        "schema": "rattle-ronin-alpine-paired-container-v2",
        "comparison_status": "package-equivalent",
        "comparison_profile": "Alpine 3.25 stock configuration vs Rattle Ronin; identical installed package versions and RONIN Core",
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
        "feature_equivalence": {
            "fields_checked": list(REQUIRED_EQUIVALENCE_FIELDS),
            "matched": True,
            "fingerprint": alpine_fields,
        },
        "images": {"alpine_reference": alpine_info, "rattle_ronin": ronin_info},
        "container_lifecycle_ms": {
            "alpine_reference": stats(times["alpine"]),
            "rattle_ronin": stats(times["rattle_ronin"]),
            "median_speedup_alpine_over_rattle": round(alpine_median / ronin_median, 4),
            "interpretation": "value > 1 means Rattle Ronin was faster; < 1 means Rattle Ronin took longer",
        },
        "strict_v1_performance_gate": performance_gate,
        "paired_analysis": {
            "pair_order": "alternating Alpine-first and Rattle-first; same iteration index is one pair",
            "samples": paired_samples,
            "median_rattle_speedup": round(statistics.median(paired_speedups), 4),
            "minimum_rattle_speedup": min(paired_speedups),
            "median_alpine_minus_rattle_ms": round(statistics.median(paired_deltas), 3),
            "rattle_wins": sum(value > 0 for value in paired_deltas),
            "alpine_wins": sum(value < 0 for value in paired_deltas),
            "ties": sum(value == 0 for value in paired_deltas),
            "interpretation": "rattle_speedup > 1 and positive alpine_minus_rattle_ms favor Rattle Ronin",
        },
        "probe_outputs": {"alpine_reference": outputs["alpine"][0], "rattle_ronin": outputs["rattle_ronin"][0]},
        "limitations": [
            "This measures Docker container create/start/probe/stop, not UEFI firmware-to-login or kernel boot.",
            "The images have matching installed package versions, OpenRC, linux-virt, and RONIN Core; stock Alpine configuration is compared with Rattle Ronin configuration.",
            "The comparison does not establish full boot, service readiness, physical hardware, security, or production suitability.",
            "Image size is Docker's uncompressed image size; rootfs_kib is installed filesystem usage from the same probe.",
            "No claim about memory peak or throughput is made.",
            "The immutable image IDs and host details are recorded so results can be reproduced.",
        ],
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
