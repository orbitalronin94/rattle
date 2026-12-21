#!/usr/bin/env python3
"""Fail-closed aggregation for the five-group paired C2 UEFI benchmark."""
from __future__ import annotations

import json
import math
import os
import statistics
from pathlib import Path

from benchmark_uefi_pair import REQUIRED_CHECK_KEYS, REQUIRED_PHASE_KEYS, strict_boot_gate

RESULTS_DIR = Path(os.environ.get("UEFI_RESULTS_DIR", "uefi-paired-results"))
OUTPUT = Path(os.environ.get("UEFI_SUMMARY_OUT", "uefi-paired-benchmark-summary.json"))


def percentile95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


def summarize(group_reports: list[dict]) -> dict:
    group_ids = [int(report["pair_group"]) for report in group_reports]
    if len(group_reports) != 5 or len(set(group_ids)) != 5 or set(group_ids) != {1, 2, 3, 4, 5}:
        raise ValueError(f"expected exactly one report for each group 1..5, got {sorted(group_ids)}")
    groups = {int(report["pair_group"]): report for report in group_reports}
    samples = []
    for group_id in sorted(groups):
        report = groups[group_id]
        pairs = report.get("pairs", [])
        expected_pair_ids = list(range((group_id - 1) * 2 + 1, group_id * 2 + 1))
        actual_pair_ids = sorted(int(item["pair"]) for item in pairs)
        if len(pairs) != 2 or actual_pair_ids != expected_pair_ids:
            raise ValueError(
                f"group {group_id} must contain pair IDs {expected_pair_ids}, got {actual_pair_ids}"
            )
        host_runner = report.get("host_runner")
        if (not isinstance(host_runner, str) or not host_runner.strip()
                or host_runner.strip().lower() in {"unknown", "none", "null"}):
            raise ValueError(f"group {group_id} is missing a verifiable host runner identity")
        host = report.get("host")
        if not isinstance(host, dict):
            raise ValueError(f"group {group_id} is missing host platform metadata")
        for field in ("system", "release", "machine"):
            value = host.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"group {group_id} has missing host {field} identity")
        cpu_count = host.get("cpu_count")
        if isinstance(cpu_count, bool) or not isinstance(cpu_count, int) or cpu_count <= 0:
            raise ValueError(f"group {group_id} has invalid host CPU count")
        for item in pairs:
            pair_id = int(item["pair"])
            expected_first = "alpine" if pair_id % 2 else "rattle_ronin"
            if item.get("first") != expected_first:
                raise ValueError(
                    f"pair {pair_id} has invalid A/B order: expected {expected_first}, got {item.get('first')!r}"
                )
        samples.extend(pairs)
    samples.sort(key=lambda item: int(item["pair"]))
    pair_ids = [int(item["pair"]) for item in samples]
    if pair_ids != list(range(1, 11)):
        raise ValueError(f"expected unique pair IDs 1..10, got {pair_ids}")

    qemu_versions = set()
    alpine_hashes = set()
    rattle_hashes = set()
    runners = {}
    for sample in samples:
        pair_id = sample["pair"]
        side_timings = {}
        for side in ("alpine", "rattle_ronin"):
            detail = sample.get(side) or {}
            checks = detail.get("checks")
            if (not isinstance(checks, dict) or set(checks) != REQUIRED_CHECK_KEYS
                    or not all(value is True for value in checks.values())):
                raise ValueError(f"pair {pair_id} {side} has incomplete, unexpected, or failed checks")
            qemu_version = detail.get("qemu_version")
            if not isinstance(qemu_version, str) or not qemu_version.strip():
                raise ValueError(f"pair {pair_id} {side} has missing QEMU version identity")
            qemu_versions.add(qemu_version.strip())
            digest = detail.get("disk_sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
                raise ValueError(f"pair {pair_id} {side} has an invalid disk SHA-256")
            if side == "alpine":
                alpine_hashes.add(digest)
            else:
                rattle_hashes.add(digest)
            values = {
                "boot": detail.get("boot_seconds"),
                "shutdown": detail.get("shutdown_seconds"),
                "cycle": detail.get("cycle_seconds"),
            }
            for label, raw in values.items():
                try:
                    value = float(raw)
                except (TypeError, ValueError):
                    raise ValueError(f"pair {pair_id} {side} has missing {label} timing")
                if not math.isfinite(value) or value <= 0:
                    raise ValueError(f"pair {pair_id} {side} has invalid {label} timing")
                values[label] = value
            if not math.isclose(values["cycle"], values["boot"] + values["shutdown"], rel_tol=1e-6, abs_tol=1e-6):
                raise ValueError(f"pair {pair_id} {side} cycle timing does not equal boot + shutdown")
            side_timings[side] = values

            # The report duplicates raw timings at the pair level for summaries.
            # Cross-check those copies against the nested per-side evidence so a
            # modified summary field cannot silently alter published medians.
            prefix = "alpine" if side == "alpine" else "rattle"
            for metric in ("boot", "shutdown", "cycle"):
                field = f"{prefix}_{metric}_seconds"
                try:
                    reported_value = float(sample.get(field))
                except (TypeError, ValueError):
                    raise ValueError(f"pair {pair_id} has missing/invalid {field}")
                if (not math.isfinite(reported_value) or reported_value <= 0
                        or not math.isclose(reported_value, values[metric], rel_tol=1e-6, abs_tol=1e-6)):
                    raise ValueError(f"pair {pair_id} {field} does not match nested raw timing")

            nested_phases = detail.get("phase_timings") or {}
            reported_phases = sample.get(f"{prefix}_phase_timings") or {}
            if set(nested_phases) != set(reported_phases):
                raise ValueError(f"pair {pair_id} {side} phase timings do not match nested raw evidence")
            for phase_name, raw_phase in nested_phases.items():
                try:
                    nested_value = float(raw_phase)
                    reported_value = float(reported_phases[phase_name])
                except (TypeError, ValueError):
                    raise ValueError(f"pair {pair_id} {side} has invalid duplicated phase timing for {phase_name}")
                if (not math.isfinite(nested_value) or nested_value <= 0
                        or not math.isfinite(reported_value)
                        or not math.isclose(reported_value, nested_value, rel_tol=1e-6, abs_tol=1e-6)):
                    raise ValueError(f"pair {pair_id} {side} phase timing {phase_name} does not match nested raw evidence")

        for metric in ("boot", "shutdown", "cycle"):
            key = f"{metric}_speedup"
            try:
                reported = float(sample.get(key))
            except (TypeError, ValueError):
                raise ValueError(f"pair {pair_id} has missing/invalid {key}")
            expected = side_timings["alpine"][metric] / side_timings["rattle_ronin"][metric]
            if not math.isfinite(reported) or not math.isclose(reported, expected, rel_tol=1e-6, abs_tol=1e-6):
                raise ValueError(f"pair {pair_id} {key} does not match raw timings")
    if len(qemu_versions) != 1 or None in qemu_versions:
        raise ValueError(f"QEMU versions differ or are missing: {sorted(str(x) for x in qemu_versions)}")
    if len(alpine_hashes) != 1 or None in alpine_hashes:
        raise ValueError("Alpine disk image changed between pairs")
    if len(rattle_hashes) != 1 or None in rattle_hashes:
        raise ValueError("Rattle disk image changed between pairs")

    gate = strict_boot_gate(samples)
    phase_keys = set(samples[0].get("alpine_phase_timings") or {})
    if phase_keys != REQUIRED_PHASE_KEYS:
        raise ValueError(
            f"paired samples must contain the complete required phase timing set; got {sorted(phase_keys)}"
        )
    for sample in samples:
        alpine_phases = sample.get("alpine_phase_timings") or {}
        rattle_phases = sample.get("rattle_phase_timings") or {}
        ratios = sample.get("phase_speedups") or {}
        if set(alpine_phases) != phase_keys or set(rattle_phases) != phase_keys or set(ratios) != phase_keys:
            raise ValueError(f"pair {sample['pair']} has incomplete phase timing keys")
        for key in phase_keys:
            try:
                alpine_value = float(alpine_phases[key])
                rattle_value = float(rattle_phases[key])
                reported_ratio = float(ratios[key])
            except (TypeError, ValueError):
                raise ValueError(f"pair {sample['pair']} has invalid phase timing for {key}")
            if (not math.isfinite(alpine_value) or not math.isfinite(rattle_value)
                    or alpine_value <= 0 or rattle_value <= 0
                    or not math.isfinite(reported_ratio)
                    or not math.isclose(reported_ratio, alpine_value / rattle_value, rel_tol=1e-6, abs_tol=1e-6)):
                raise ValueError(f"pair {sample['pair']} phase ratio does not match raw timing for {key}")
    phase_summary = {}
    for key in sorted(phase_keys):
        alpine_values = [float(sample["alpine_phase_timings"][key]) for sample in samples]
        rattle_values = [float(sample["rattle_phase_timings"][key]) for sample in samples]
        ratios = [float(sample["phase_speedups"][key]) for sample in samples]
        phase_summary[key] = {
            "alpine_median": round(statistics.median(alpine_values), 3),
            "rattle_median": round(statistics.median(rattle_values), 3),
            "rattle_speedup_median": round(statistics.median(ratios), 4),
            "rattle_wins": sum(value > 1.0 for value in ratios),
            "rattle_losses": sum(value < 1.0 for value in ratios),
        }
    alpine_boot = [float(item["alpine_boot_seconds"]) for item in samples]
    rattle_boot = [float(item["rattle_boot_seconds"]) for item in samples]
    alpine_shutdown = [float(item["alpine_shutdown_seconds"]) for item in samples]
    rattle_shutdown = [float(item["rattle_shutdown_seconds"]) for item in samples]
    alpine_cycle = [float(item["alpine_cycle_seconds"]) for item in samples]
    rattle_cycle = [float(item["rattle_cycle_seconds"]) for item in samples]
    return {
        "schema": "rattle-ronin-alpine-c2-paired-uefi-summary-v2",
        "scope": "ten paired QEMU TCG first-boots, first-user provisioning, authenticated login, RONIN Core smoke and clean ACPI shutdown",
        "groups": sorted(groups),
        "pair_count": len(samples),
        "qemu_version": next(iter(qemu_versions)),
        "disk_sha256": {
            "alpine_reference": next(iter(alpine_hashes)),
            "rattle_ronin": next(iter(rattle_hashes)),
        },
        "host_runners": {
            str(group_id): groups[group_id].get("host_runner", "unknown")
            for group_id in sorted(groups)
        },
        "host_platforms": {
            str(group_id): groups[group_id]["host"]
            for group_id in sorted(groups)
        },
        "phase_timings_seconds": phase_summary,
        "timings_seconds": {
            "alpine_boot_median": round(statistics.median(alpine_boot), 3),
            "rattle_boot_median": round(statistics.median(rattle_boot), 3),
            "alpine_shutdown_median": round(statistics.median(alpine_shutdown), 3),
            "rattle_shutdown_median": round(statistics.median(rattle_shutdown), 3),
            "alpine_cycle_median": round(statistics.median(alpine_cycle), 3),
            "rattle_cycle_median": round(statistics.median(rattle_cycle), 3),
            "rattle_boot_speedup_median": round(statistics.median([a / b for a, b in zip(alpine_boot, rattle_boot)]), 4),
            "rattle_shutdown_speedup_median": round(statistics.median([a / b for a, b in zip(alpine_shutdown, rattle_shutdown)]), 4),
            "rattle_cycle_speedup_median": round(statistics.median([a / b for a, b in zip(alpine_cycle, rattle_cycle)]), 4),
            "rattle_cycle_speedup_p95": round(percentile95([float(x["cycle_speedup"]) for x in samples]), 4),
        },
        "strict_v1_boot_gate": gate,
        "pairs": samples,
        "limitations": [
            "All pairs are run on the same runner within each pair, with alternating order and fresh QEMU snapshot overlays/OVMF variables.",
            "The five groups may run on different GitHub-hosted runner instances; runner identity is recorded per group.",
            "This is QEMU TCG evidence, not a physical-hardware performance claim.",
            "Phase timings are host-monotonic observations of guest serial milestones; they include QEMU/TCG scheduling and are diagnostic, not guest-only CPU timings.",
        ],
    }


def main() -> int:
    files = sorted(RESULTS_DIR.glob("uefi-paired-benchmark-group-*.json"))
    if len(files) != 5:
        raise SystemExit(f"expected five group reports in {RESULTS_DIR}, found {len(files)}")
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in files]
    try:
        result = summarize(reports)
    except (KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"UEFI benchmark aggregation failed closed: {exc}") from exc
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print("STRICT_V1_UEFI_GATE=" + ("PASS" if result["strict_v1_boot_gate"]["passed"] else "FAIL"))
    return 0 if result["strict_v1_boot_gate"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
