#!/usr/bin/env python3
"""Read-only block-device inventory for the future installer preflight.

This tool only reads sysfs/procfs. It never opens a block device for writing,
partitions, formats, mounts, unmounts, or chooses an installation target.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_text(path: Path, default: str = "") -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return default


def read_int(path: Path, default: int = 0) -> int:
    value = read_text(path, "")
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def read_bool_flag(path: Path) -> bool | None:
    """Read a sysfs 0/1 safety flag; missing or malformed state stays unknown."""
    value = read_text(path, "")
    if value == "0":
        return False
    if value == "1":
        return True
    return None


def unescape_mount_field(value: str) -> str:
    return (
        value.replace(r"\040", " ")
        .replace(r"\011", "\t")
        .replace(r"\012", "\n")
        .replace(r"\134", "\\")
    )


def parse_mountinfo_status(path: Path) -> tuple[list[dict[str, str]], bool]:
    """Return parsed mounts and whether the complete mount table was readable."""
    mounts: list[dict[str, str]] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return mounts, False
    if not lines:
        return mounts, False
    for line in lines:
        if not line.strip():
            continue
        left, separator, right = line.partition(" - ")
        fields = left.split()
        right_fields = right.split()
        if (
            not separator
            or len(fields) < 6
            or len(right_fields) < 2
            or not fields[2].count(":") == 1
            or not all(part.isdigit() for part in fields[2].split(":"))
        ):
            return mounts, False
        mounts.append(
            {
                "major_minor": fields[2],
                "mountpoint": unescape_mount_field(fields[4]),
                "filesystem": right_fields[0],
                "source": unescape_mount_field(right_fields[1]),
            }
        )
    return mounts, bool(mounts)


def parse_mountinfo(path: Path) -> list[dict[str, str]]:
    """Compatibility helper returning parsed records; safety decisions use status."""
    return parse_mountinfo_status(path)[0]


def collect_mountinfo_namespaces(proc_root: Path) -> tuple[list[dict[str, str]], bool, int]:
    """Collect mount tables from every visible process mount namespace.

    Processes that disappear during enumeration are ignored. Any namespace
    that remains visible but cannot be inspected makes the result incomplete;
    callers must fail closed rather than treating an unseen mount as absent.
    """
    mounts: list[dict[str, str]] = []
    seen_namespaces: set[tuple[int, int]] = set()
    complete = True
    try:
        process_dirs = sorted(
            (entry for entry in proc_root.iterdir() if entry.name.isdigit()),
            key=lambda entry: int(entry.name),
        )
    except OSError:
        return mounts, False, 0

    for process_dir in process_dirs:
        namespace_path = process_dir / "ns" / "mnt"
        mountinfo_path = process_dir / "mountinfo"
        try:
            namespace_stat = namespace_path.stat()
        except FileNotFoundError:
            # The process may have exited between /proc enumeration and stat.
            if not process_dir.exists():
                continue
            complete = False
            continue
        except OSError:
            complete = False
            continue

        namespace_key = (namespace_stat.st_dev, namespace_stat.st_ino)
        if namespace_key in seen_namespaces:
            continue
        seen_namespaces.add(namespace_key)

        namespace_mounts, resolved = parse_mountinfo_status(mountinfo_path)
        if not resolved:
            # A process can exit between stat() and reading mountinfo.
            if not process_dir.exists():
                seen_namespaces.discard(namespace_key)
                continue
            complete = False
            continue
        mounts.extend(namespace_mounts)

    if not seen_namespaces:
        complete = False
    return mounts, complete, len(seen_namespaces)


def parse_swaps(path: Path) -> set[str] | None:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        # An unreadable swap table is unknown state, never proof of no active swap.
        return None
    if not lines or lines[0].split() != ["Filename", "Type", "Size", "Used", "Priority"]:
        return None
    result: set[str] = set()
    for line in lines[1:]:
        fields = line.split()
        if not fields:
            continue
        if len(fields) != 5 or not fields[0].startswith("/") or fields[1] not in {"file", "partition"}:
            return None
        try:
            int(fields[2])
            int(fields[3])
            int(fields[4])
        except ValueError:
            return None
        result.add(fields[0])
    return result


def _device_record(node: Path, parent_name: str | None = None) -> dict[str, Any]:
    dev = read_text(node / "dev")
    device_dir = node / "device"
    sectors = read_int(node / "size")
    name = node.name
    return {
        "name": name,
        "path": f"/dev/{name}",
        "major_minor": dev or None,
        "parent": parent_name,
        "size_bytes": sectors * 512,
        "read_only": read_bool_flag(node / "ro"),
        "removable": read_bool_flag(node / "removable"),
        "model": read_text(device_dir / "model") or None,
        "vendor": read_text(device_dir / "vendor") or None,
        "serial": read_text(device_dir / "serial") or None,
        "wwid": read_text(node / "wwid") or read_text(device_dir / "wwid") or None,
        "transport": read_text(device_dir / "transport") or None,
        "holders_resolved": (node / "holders").is_dir(),
        "holders": sorted(p.name for p in (node / "holders").iterdir()) if (node / "holders").is_dir() else [],
        "mountpoints": [],
        "active_swap": False,
        "backs_root": False,
        "backs_boot": False,
    }


def resolve_backing_disks(node: Path, seen: set[str] | None = None) -> set[str] | None:
    resolved = node.resolve()
    seen = set() if seen is None else seen
    identity = str(resolved)
    if identity in seen:
        return None
    seen.add(identity)

    if (resolved / "partition").exists():
        # A partition on a virtual device (dm/md) must be traced through the
        # parent device's slaves, not reported as a physical target itself.
        return resolve_backing_disks(resolved.parent, seen)

    name = resolved.name
    if name.startswith(("loop", "ram", "zram")):
        return None

    slaves = resolved / "slaves"
    if slaves.is_dir():
        entries = list(slaves.iterdir())
        if entries:
            backing: set[str] = set()
            for entry in entries:
                child = resolve_backing_disks(entry, seen.copy())
                if child is None:
                    return None
                backing.update(child)
            return backing
        if name.startswith(("dm-", "md")):
            return None

    return {name}


SUPPORTED_SINGLE_DEVICE_FILESYSTEMS = {
    "ext2", "ext3", "ext4", "xfs", "f2fs",
    "vfat", "fat", "msdos", "exfat", "ntfs", "ntfs3",
}


def is_virtual_or_non_targetable(node: Path) -> bool:
    resolved = node.resolve()
    name = node.name
    if name.startswith(("dm-", "md", "loop", "ram", "zram")):
        return True
    if "/virtual/block/" in str(resolved):
        return True
    # A targetable physical disk must expose a device link in sysfs. Unknown
    # virtual block nodes fail closed instead of being offered as install targets.
    return not (node / "device").exists()


def build_inventory(
    sys_block: Path,
    mountinfo_path: Path,
    swaps_path: Path,
    proc_root: Path | None = None,
) -> dict[str, Any]:
    if proc_root is None:
        mounts, mountinfo_resolved = parse_mountinfo_status(mountinfo_path)
        mount_namespace_count = 1 if mountinfo_resolved else 0
        # A caller-supplied single mountinfo file is useful for isolated tests,
        # but cannot prove that other visible namespaces were inspected.
        mount_namespace_inventory_complete = False
    else:
        mounts, mountinfo_resolved, mount_namespace_count = collect_mountinfo_namespaces(proc_root)
        mount_namespace_inventory_complete = mountinfo_resolved
    swaps = parse_swaps(swaps_path)
    mountpoints_by_dev: dict[str, list[str]] = {}
    root_devs: set[str] = set()
    boot_devs: set[str] = set()

    for mount in mounts:
        dev = mount["major_minor"]
        mountpoints_by_dev.setdefault(dev, []).append(mount["mountpoint"])
        if mount["mountpoint"] == "/":
            root_devs.add(dev)
        if mount["mountpoint"] in {"/boot", "/boot/efi", "/efi"}:
            boot_devs.add(dev)

    disks: list[dict[str, Any]] = []
    dev_to_path: dict[str, Path] = {}

    if sys_block.exists():
        nodes = sorted(p for p in sys_block.iterdir() if p.is_dir())
    else:
        nodes = []

    name_to_dev: dict[str, str] = {}
    for node in nodes:
        if (node / "partition").exists():
            continue
        node_dev = read_text(node / "dev")
        if node_dev:
            dev_to_path[node_dev] = node
            name_to_dev[node.name] = node_dev
        virtual = is_virtual_or_non_targetable(node)
        if virtual:
            # Keep virtual devices in the resolution graph, but never expose
            # them as whole-disk installation targets.
            for child in sorted(p for p in node.iterdir() if p.is_dir() and (p / "partition").exists()):
                child_dev = read_text(child / "dev")
                if child_dev:
                    dev_to_path[child_dev] = child
                    name_to_dev[child.name] = child_dev
            continue
        disk = _device_record(node)
        partitions: list[dict[str, Any]] = []
        for child in sorted(p for p in node.iterdir() if p.is_dir() and (p / "partition").exists()):
            part = _device_record(child, node.name)
            part["partition_number"] = read_int(child / "partition")
            part["start_sector"] = read_int(child / "start")
            part["mountpoints"] = mountpoints_by_dev.get(part["major_minor"] or "", [])
            part["active_swap"] = False
            partitions.append(part)
            if part["major_minor"]:
                dev_to_path[part["major_minor"]] = child
                name_to_dev[part["name"]] = part["major_minor"]
        disk["mountpoints"] = mountpoints_by_dev.get(disk["major_minor"] or "", [])
        disk["active_swap"] = False
        disk["partitions"] = partitions
        disk["holders_resolved"] = disk["holders_resolved"] and all(part["holders_resolved"] for part in partitions)
        disk["has_holders"] = bool(disk["holders"]) or any(part["holders"] for part in partitions)
        if disk["major_minor"]:
            dev_to_path[disk["major_minor"]] = node
        disks.append(disk)

    swap_devs: set[str] = set()
    # None means /proc/swaps could not be trusted. Keep producing a
    # fail-closed inventory instead of raising TypeError while iterating it.
    swap_resolved = swaps is not None
    # Use an empty lookup set when the source is unreadable, while keeping
    # swap_resolved=False so preflight refuses to authorize an install.
    swap_paths = swaps if swaps is not None else set()
    for swap_path in swap_paths:
        if swap_path.startswith("/dev/"):
            swap_name = Path(swap_path).resolve().name
            if swap_name.startswith("zram"):
                continue
            swap_dev = name_to_dev.get(swap_name)
            if swap_dev:
                swap_devs.add(swap_dev)
            elif not swap_name.startswith("zram"):
                swap_resolved = False
        else:
            candidates = [
                mount for mount in mounts
                if swap_path == mount["mountpoint"]
                or swap_path.startswith(mount["mountpoint"].rstrip("/") + "/")
            ]
            if not candidates:
                swap_resolved = False
                continue
            mount = max(candidates, key=lambda item: len(item["mountpoint"]))
            if mount["filesystem"] not in SUPPORTED_SINGLE_DEVICE_FILESYSTEMS:
                swap_resolved = False
                continue
            swap_devs.add(mount["major_minor"])

    for disk in disks:
        for part in disk["partitions"]:
            part["active_swap"] = (
                part["major_minor"] in swap_devs
                or part["path"] in swap_paths
                or Path(part["path"]).resolve().name in swap_paths
            )
        disk["active_swap"] = (
            disk["major_minor"] in swap_devs
            or disk["path"] in swap_paths
            or disk["name"] in swap_paths
        )

    swap_backing_disks: set[str] = set()
    for dev in swap_devs:
        node = dev_to_path.get(dev)
        backing = resolve_backing_disks(node) if node else None
        if backing is None:
            swap_resolved = False
        else:
            swap_backing_disks.update(backing)

    root_disk_names: set[str] = set()
    boot_disk_names: set[str] = set()
    root_mount_records = [m for m in mounts if m["mountpoint"] == "/"]
    boot_mount_records = [m for m in mounts if m["mountpoint"] in {"/boot", "/boot/efi", "/efi"}]
    # Filesystems such as Btrfs, ZFS, Bcachefs and overlay may span backing
    # devices not represented by mountinfo's single major:minor source.
    # Refuse preflight rather than risk missing one of those devices.
    root_resolved = mountinfo_resolved and bool(root_devs) and all(
        m["filesystem"] in SUPPORTED_SINGLE_DEVICE_FILESYSTEMS for m in root_mount_records
    )
    boot_resolved = mountinfo_resolved and all(
        m["filesystem"] in SUPPORTED_SINGLE_DEVICE_FILESYSTEMS for m in boot_mount_records
    )
    for dev in root_devs:
        node = dev_to_path.get(dev)
        backing = resolve_backing_disks(node) if node else None
        if backing is None:
            root_resolved = False
        else:
            root_disk_names.update(backing)
    for dev in boot_devs:
        node = dev_to_path.get(dev)
        backing = resolve_backing_disks(node) if node else None
        if backing is None:
            boot_resolved = False
        else:
            boot_disk_names.update(backing)
    root_backing_resolved = root_resolved
    boot_backing_resolved = boot_resolved

    for disk in disks:
        disk["backs_root"] = disk["name"] in root_disk_names
        disk["backs_boot"] = disk["name"] in boot_disk_names
        disk["mounted"] = bool(disk["mountpoints"]) or any(p["mountpoints"] for p in disk["partitions"])
        disk["has_active_swap"] = (
            disk["active_swap"]
            or disk["name"] in swap_backing_disks
            or any(p["active_swap"] for p in disk["partitions"])
        )

    return {
        "schema": "rattle-ronin-readonly-disk-inventory-v1",
        "read_only": True,
        "destructive_operations_performed": False,
        "root_backing_resolved": root_backing_resolved,
        "boot_backing_resolved": boot_backing_resolved,
        "swap_backing_resolved": swap_resolved,
        "root_mounts": [m for m in mounts if m["mountpoint"] == "/"],
        "boot_mounts": [m for m in mounts if m["mountpoint"] in {"/boot", "/boot/efi", "/efi"}],
        "devices": disks,
    }


def render_text(inventory: dict[str, Any]) -> str:
    lines = [
        "Rattle Ronin read-only disk inventory",
        "No target selected. No disk writes or partition operations performed.",
        f"Root backing resolved: {inventory['root_backing_resolved']}",
        f"Boot backing resolved: {inventory['boot_backing_resolved']}",
        f"Swap backing resolved: {inventory['swap_backing_resolved']}",
    ]
    for disk in inventory["devices"]:
        size_gib = disk["size_bytes"] / (1024 ** 3)
        flags = []
        if disk["backs_root"]:
            flags.append("SYSTEM-ROOT")
        if disk["backs_boot"]:
            flags.append("SYSTEM-BOOT")
        if disk["mounted"]:
            flags.append("MOUNTED")
        if disk["has_active_swap"]:
            flags.append("SWAP")
        if disk["read_only"] is True:
            flags.append("READ-ONLY")
        elif disk["read_only"] is None:
            flags.append("READ-ONLY-UNKNOWN")
        if disk["removable"] is True:
            flags.append("REMOVABLE")
        elif disk["removable"] is None:
            flags.append("REMOVABLE-UNKNOWN")
        lines.append(
            f"- {disk['path']} {size_gib:.2f} GiB "
            f"model={disk['model'] or '-'} serial={disk['serial'] or '-'} "
            f"flags={','.join(flags) or 'none'}"
        )
        for part in disk["partitions"]:
            part_size = part["size_bytes"] / (1024 ** 3)
            lines.append(
                f"    {part['path']} {part_size:.2f} GiB "
                f"mounts={','.join(part['mountpoints']) or '-'} "
                f"swap={'yes' if part['active_swap'] else 'no'}"
            )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read-only block-device inventory; this command never changes disks."
    )
    parser.add_argument("--sys-block", type=Path, default=Path("/sys/block"))
    parser.add_argument("--mountinfo", type=Path, default=Path("/proc/self/mountinfo"),
                        help="single mountinfo file for isolated tests; production uses --proc-root")
    parser.add_argument("--proc-root", type=Path, default=Path("/proc"),
                        help="procfs root; inspect every visible process mount namespace")
    parser.add_argument("--swaps", type=Path, default=Path("/proc/swaps"))
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()

    inventory = build_inventory(args.sys_block, args.mountinfo, args.swaps, args.proc_root)
    if args.json:
        print(json.dumps(inventory, indent=2, sort_keys=True))
    else:
        print(render_text(inventory))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
