#!/usr/bin/env python3
"""Generate a non-destructive, explicit-target installation plan.

This module validates an existing read-only disk inventory and prints a
proposed GPT layout. It never opens devices or performs storage operations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

GIB = 1024 ** 3
MIB = 1024 ** 2
ESP_SIZE_BYTES = 512 * MIB
GPT_BACKUP_RESERVE_BYTES = 34 * 512
DEFAULT_MINIMUM_SIZE_BYTES = 4 * GIB


class PreflightError(ValueError):
    """Raised when an installation target cannot be proven safe."""


def positive_finite_gib(value: str) -> float:
    """Parse a finite positive GiB value for the CLI."""
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number of GiB") from exc
    scaled_bytes = parsed * GIB
    # The inventory size originates from Linux block-device byte counts,
    # represented as signed 64-bit values. Reject values that would overflow
    # when main() converts GiB to bytes with int().
    if (
        not math.isfinite(parsed)
        or parsed <= 0
        or not math.isfinite(scaled_bytes)
        or scaled_bytes > (2**63 - 1)
    ):
        raise argparse.ArgumentTypeError(
            "must be a finite positive GiB value within the 64-bit byte range"
        )
    return parsed


def partition_layout_identity(partitions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return stable partition geometry or refuse an incomplete inventory."""
    result: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    seen_numbers: set[int] = set()
    for part in partitions:
        path = part.get("path")
        major_minor = part.get("major_minor")
        size_bytes = part.get("size_bytes")
        partition_number = part.get("partition_number")
        start_sector = part.get("start_sector")
        if (
            not isinstance(path, str)
            or not path.startswith("/dev/")
            or path in seen_paths
            or not isinstance(major_minor, str)
            or major_minor.count(":") != 1
            or not all(value.isascii() and value.isdecimal() for value in major_minor.split(":"))
            or not isinstance(size_bytes, int)
            or isinstance(size_bytes, bool)
            or size_bytes <= 0
            or not isinstance(partition_number, int)
            or isinstance(partition_number, bool)
            or partition_number <= 0
            or partition_number in seen_numbers
            or not isinstance(start_sector, int)
            or isinstance(start_sector, bool)
            or start_sector <= 0
        ):
            raise PreflightError("Target child partition identity or geometry is incomplete.")
        seen_paths.add(path)
        seen_numbers.add(partition_number)
        result.append({
            "path": path,
            "major_minor": major_minor,
            "size_bytes": size_bytes,
            "partition_number": partition_number,
            "start_sector": start_sector,
        })
    return sorted(result, key=lambda item: (item["partition_number"], item["path"]))


def build_install_plan(
    inventory: dict[str, Any],
    target_path: str,
    minimum_size_bytes: int = DEFAULT_MINIMUM_SIZE_BYTES,
) -> dict[str, Any]:
    if inventory.get("schema") != "rattle-ronin-readonly-disk-inventory-v1":
        raise PreflightError("Unsupported or missing disk inventory schema.")
    if inventory.get("read_only") is not True:
        raise PreflightError("Inventory was not produced in read-only mode.")
    if inventory.get("destructive_operations_performed") is not False:
        raise PreflightError("Inventory reports unexpected destructive activity.")
    if inventory.get("mount_namespace_inventory_complete") is not True:
        raise PreflightError("Cannot prove all visible mount namespaces were inspected.")
    namespace_count = inventory.get("mount_namespace_count")
    if not isinstance(namespace_count, int) or isinstance(namespace_count, bool) or namespace_count <= 0:
        raise PreflightError("Mount namespace inventory count is missing or invalid.")
    for key in ("root_backing_resolved", "boot_backing_resolved", "swap_backing_resolved"):
        if inventory.get(key) is not True:
            raise PreflightError(f"Cannot safely resolve current {key.removesuffix('_resolved')} backing.")
    if not isinstance(target_path, str) or not target_path.startswith("/dev/") or target_path.endswith("/"):
        raise PreflightError("Target must be an absolute /dev whole-disk path.")
    if not isinstance(minimum_size_bytes, int) or isinstance(minimum_size_bytes, bool) or minimum_size_bytes <= 0:
        raise PreflightError("Minimum target size must be a positive integer.")
    devices = inventory.get("devices")
    if not isinstance(devices, list) or any(not isinstance(disk, dict) for disk in devices):
        raise PreflightError("Inventory device records are missing or malformed.")

    matches = [
        disk for disk in devices
        if disk.get("path") == target_path
    ]
    if len(matches) != 1:
        raise PreflightError("Target must match exactly one inventoried whole-disk path.")
    target = matches[0]

    for key in ("backs_root", "backs_boot", "mounted", "has_active_swap", "active_swap", "has_holders"):
        if target.get(key) is not False:
            raise PreflightError(f"Target safety flag {key} is true or unknown; refusing plan.")
    if target.get("holders_resolved") is not True:
        raise PreflightError("Target holder inventory is missing or unresolved; refusing plan.")
    target_holders = target.get("holders")
    if not isinstance(target_holders, list) or target_holders:
        raise PreflightError("Target is held by a stacked block device or holder state is malformed; refusing plan.")
    if target.get("read_only") is not False:
        raise PreflightError("Target read-only state is true or unknown; refusing plan.")
    if target.get("removable") is not True and target.get("removable") is not False:
        raise PreflightError("Target removable-media state is unknown; refusing plan.")
    mountpoints = target.get("mountpoints")
    partitions = target.get("partitions")
    if not isinstance(mountpoints, list) or mountpoints:
        raise PreflightError("Target mountpoint inventory is missing, malformed, or non-empty.")
    if not isinstance(partitions, list) or any(not isinstance(part, dict) for part in partitions):
        raise PreflightError("Target partition inventory is missing or malformed.")
    for part in partitions:
        part_mounts = part.get("mountpoints")
        part_holders = part.get("holders")
        if not isinstance(part_mounts, list) or part_mounts or part.get("active_swap") is not False:
            raise PreflightError(
                f"Child partition mount/swap state is true or unknown: {part.get('path', 'unknown')}."
            )
        if part.get("holders_resolved") is not True or not isinstance(part_holders, list) or part_holders:
            raise PreflightError(
                f"Child partition is held by a stacked block device or holder state is unknown: {part.get('path', 'unknown')}."
            )

    size_bytes = target.get("size_bytes")
    if not isinstance(size_bytes, int) or isinstance(size_bytes, bool) or size_bytes <= 0:
        raise PreflightError("Target disk size is missing or invalid.")
    if minimum_size_bytes < ESP_SIZE_BYTES + 2 * MIB + GPT_BACKUP_RESERVE_BYTES:
        raise PreflightError("Configured minimum is too small for the proposed aligned EFI/root GPT layout.")
    if size_bytes < minimum_size_bytes:
        raise PreflightError(
            f"Target is too small: {size_bytes} bytes available; {minimum_size_bytes} required."
        )

    stable_id = target.get("wwid") or target.get("serial")
    if not isinstance(stable_id, str) or not stable_id.strip():
        raise PreflightError("Target has no WWID or serial; stable identity cannot be confirmed.")

    major_minor = target.get("major_minor")
    if (
        not isinstance(major_minor, str)
        or major_minor.count(":") != 1
        or not all(value.isascii() and value.isdecimal() for value in major_minor.split(":"))
    ):
        raise PreflightError("Target major:minor identity is missing or malformed.")
    partition_layout = partition_layout_identity(partitions)
    identity = {
        "path": target_path,
        "major_minor": major_minor,
        "stable_id_type": "wwid" if target.get("wwid") else "serial",
        "stable_id": stable_id.strip(),
        "model": target.get("model"),
        "size_bytes": size_bytes,
        "transport": target.get("transport"),
        "removable": target.get("removable"),
        "existing_partitions": partition_layout,
    }
    token_payload = json.dumps(identity, sort_keys=True, separators=(",", ":")).encode("utf-8")
    confirmation_token = hashlib.sha256(token_payload).hexdigest()[:12].upper()
    esp_start_bytes = MIB
    root_start_bytes = esp_start_bytes + ESP_SIZE_BYTES
    # Leave room for the backup GPT header and 128-entry partition array,
    # then align the final partition end down to a 1 MiB boundary.
    root_end_bytes = ((size_bytes - GPT_BACKUP_RESERVE_BYTES) // MIB) * MIB
    root_size_bytes = root_end_bytes - root_start_bytes
    if root_size_bytes <= 0:
        raise PreflightError("Target has no usable space after GPT metadata and alignment reserves.")

    return {
        "schema": "rattle-ronin-install-preflight-v1",
        "status": "PLAN_ONLY_REQUIRES_OPERATOR_CONFIRMATION",
        "read_only": True,
        "writes_authorized": False,
        "destructive_operations_performed": False,
        "target": identity,
        "target_confirmation_token": confirmation_token,
        "minimum_size_bytes": minimum_size_bytes,
        "proposed_partition_table": "GPT",
        "proposed_partitions": [
            {
                "number": 1,
                "start_offset_bytes": esp_start_bytes,
                "size_bytes": ESP_SIZE_BYTES,
                "end_offset_exclusive_bytes": root_start_bytes,
                "type": "EFI System Partition",
                "filesystem": "FAT32",
                "mountpoint": "/boot/efi",
            },
            {
                "number": 2,
                "start_offset_bytes": root_start_bytes,
                "size_bytes": root_size_bytes,
                "end_offset_exclusive_bytes": root_end_bytes,
                "type": "Linux filesystem",
                "filesystem": "ext4",
                "mountpoint": "/",
            },
        ],
        "operator_warning": (
            "This is a dry-run plan. No confirmation has been accepted and no disk "
            "has been opened, partitioned, formatted, mounted, or modified."
        ),
        "removable_media_warning": (
            "Target is removable media; physically verify the device before any future write workflow."
            if target.get("removable") is True else None
        ),
    }


def revalidate_install_plan(
    original_plan: dict[str, Any],
    fresh_inventory: dict[str, Any],
) -> dict[str, Any]:
    """Rebuild a dry-run plan from a fresh inventory and compare its identity.

    This is a read-only race-detection checkpoint, not a write authorization.
    A future apply implementation must still own the write boundary and repeat
    the checks immediately before opening the target for modification.
    """
    if not isinstance(original_plan, dict):
        raise PreflightError("Original install plan is missing or malformed.")
    if original_plan.get("schema") != "rattle-ronin-install-preflight-v1":
        raise PreflightError("Unsupported original install plan schema.")
    if (
        original_plan.get("read_only") is not True
        or original_plan.get("writes_authorized") is not False
        or original_plan.get("destructive_operations_performed") is not False
    ):
        raise PreflightError("Original plan does not preserve dry-run safety invariants.")

    original_target = original_plan.get("target")
    if not isinstance(original_target, dict):
        raise PreflightError("Original plan target identity is missing or malformed.")
    target_path = original_target.get("path")
    token = original_plan.get("target_confirmation_token")
    if not isinstance(target_path, str) or not isinstance(token, str) or not token:
        raise PreflightError("Original target path or confirmation token is missing.")
    minimum_size_bytes = original_plan.get("minimum_size_bytes")
    if (
        not isinstance(minimum_size_bytes, int)
        or isinstance(minimum_size_bytes, bool)
        or minimum_size_bytes <= 0
    ):
        raise PreflightError("Original plan minimum target size is missing or invalid.")

    current_plan = build_install_plan(
        fresh_inventory,
        target_path,
        minimum_size_bytes,
    )
    if (
        original_target != current_plan["target"]
        or token != current_plan["target_confirmation_token"]
        or original_plan.get("proposed_partitions") != current_plan["proposed_partitions"]
    ):
        raise PreflightError(
            "Target identity or proposed layout changed since the original plan; refusing revalidation."
        )

    return {
        "schema": "rattle-ronin-install-revalidation-v1",
        "status": "REVALIDATED_PLAN_ONLY_REQUIRES_OPERATOR_CONFIRMATION",
        "read_only": True,
        "writes_authorized": False,
        "destructive_operations_performed": False,
        "identity_unchanged": True,
        "target": current_plan["target"],
        "target_confirmation_token": current_plan["target_confirmation_token"],
        "mount_namespace_count": fresh_inventory["mount_namespace_count"],
        "operator_warning": (
            "Revalidation is a read-only snapshot, not write authorization. "
            "No device has been opened, partitioned, formatted, mounted, or modified."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a dry-run install plan for one explicitly selected disk."
    )
    parser.add_argument("--inventory", required=True, type=Path, help="JSON from rattle_disk_inventory.py --json")
    parser.add_argument("--target", help="Exact whole-disk path, e.g. /dev/vdb")
    parser.add_argument(
        "--revalidate-plan",
        type=Path,
        help="rebuild a read-only plan from fresh inventory and compare its target identity",
    )
    parser.add_argument(
        "--minimum-size-gib",
        type=positive_finite_gib,
        default=4.0,
        help="Provisional minimum target size in GiB (default: 4)",
    )
    args = parser.parse_args()
    try:
        inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
        if args.revalidate_plan:
            original_plan = json.loads(args.revalidate_plan.read_text(encoding="utf-8"))
            plan = revalidate_install_plan(original_plan, inventory)
        else:
            if not args.target:
                parser.error("--target is required unless --revalidate-plan is supplied")
            plan = build_install_plan(
                inventory,
                args.target,
                int(args.minimum_size_gib * GIB),
            )
    except (OSError, json.JSONDecodeError, PreflightError) as exc:
        parser.exit(2, f"PRECHECK_REFUSED: {exc}\n")

    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
