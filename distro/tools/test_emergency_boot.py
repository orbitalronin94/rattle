#!/usr/bin/env python3
"""Boot the initramfs-first recovery entry in disposable QEMU snapshot mode."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def receive_until(sock: socket.socket, log, pattern: bytes, timeout: int) -> bytes:
    data = bytearray()
    deadline = time.monotonic() + timeout
    sock.settimeout(1)
    while time.monotonic() < deadline:
        try:
            chunk = sock.recv(4096)
        except TimeoutError:
            continue
        if not chunk:
            if proc.poll() is not None:
                raise RuntimeError("QEMU exited before expected serial marker")
            raise RuntimeError("QEMU serial connection closed before expected marker")
        log.write(chunk)
        log.flush()
        data.extend(chunk)
        if re.search(pattern, bytes(data), re.MULTILINE):
            return bytes(data)
    raise TimeoutError(
        f"serial pattern not seen within {timeout}s: {pattern!r}; "
        f"tail={bytes(data[-4000:])!r}"
    )


def main() -> int:
    global proc
    image = Path(os.environ.get("RONIN_DISK_IMAGE", "rattle-ronin-installable-uefi.img")).resolve()
    if not image.is_file():
        raise SystemExit(f"boot media not found: {image}")
    media_type = os.environ.get("RONIN_RECOVERY_MEDIA", "disk")
    if media_type not in ("disk", "iso"):
        raise SystemExit("RONIN_RECOVERY_MEDIA must be disk or iso")
    qemu = shutil.which("qemu-system-x86_64")
    if not qemu:
        raise SystemExit("qemu-system-x86_64 is not installed")
    firmware_type = os.environ.get("RONIN_FIRMWARE", "uefi")
    if firmware_type not in ("uefi", "bios"):
        raise SystemExit("RONIN_FIRMWARE must be uefi or bios")
    code = None
    vars_template = None
    if firmware_type == "uefi":
        code_candidates = [Path("/usr/share/OVMF/OVMF_CODE_4M.fd"), Path("/usr/share/OVMF/OVMF_CODE.fd")]
        vars_candidates = [Path("/usr/share/OVMF/OVMF_VARS_4M.fd"), Path("/usr/share/OVMF/OVMF_VARS.fd")]
        code = next((p for p in code_candidates if p.is_file()), None)
        vars_template = next((p for p in vars_candidates if p.is_file()), None)
        if code is None or vars_template is None:
            raise SystemExit("OVMF firmware files not found")
    else:
        firmware_desc = "SeaBIOS (QEMU default)"

    evidence_path = Path(os.environ.get("RONIN_EMERGENCY_EVIDENCE", "emergency-boot.json"))
    serial_path_out = Path(os.environ.get("RONIN_EMERGENCY_SERIAL_LOG", "emergency-serial.log"))
    qemu_path_out = Path(os.environ.get("RONIN_EMERGENCY_QEMU_LOG", "emergency-qemu.log"))
    for path in (evidence_path, serial_path_out, qemu_path_out):
        path.parent.mkdir(parents=True, exist_ok=True)

    digest = hashlib.sha256()
    with image.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)

    result = {
        "schema": "rattle-ronin-recovery-initramfs-boot-v1",
        "scope": "standalone-iso-initramfs-shell" if media_type == "iso" else "install-disk-initramfs-shell-before-installed-root-mount",
        "boot_media": media_type,
        "image": image.name,
        "image_sha256": digest.hexdigest(),
        "firmware": str(code) if firmware_type == "uefi" else firmware_desc,
        "machine": "pc + OVMF + TCG" if firmware_type == "uefi" else "pc + SeaBIOS + TCG",
        "snapshot_mode": True,
        "checks": {},
    }

    try:
        with tempfile.TemporaryDirectory(prefix="ronin-emergency-") as tmp:
            work = Path(tmp)
            serial_socket = work / "serial.sock"
            cmd = [
                qemu, "-machine", "pc,accel=tcg", "-m", "1024", "-smp", "2",
            ]
            if firmware_type == "uefi":
                vars_copy = work / "OVMF_VARS.fd"
                shutil.copyfile(vars_template, vars_copy)
                cmd.extend([
                    "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                    "-drive", f"if=pflash,format=raw,file={vars_copy}",
                ])
            cmd.extend([
                "-display", "none", "-monitor", "none",
                "-serial", f"unix:{serial_socket},server=on,wait=off",
                "-no-reboot", "-snapshot", "-nic", "none",
            ])
            if media_type == "disk":
                cmd.extend([
                    "-drive", f"if=none,id=disk,format=raw,file={image}",
                    "-device", "virtio-blk-pci,drive=disk",
                ])
            else:
                cmd.extend(["-cdrom", str(image), "-boot", "order=d"])
            with qemu_path_out.open("wb") as qemu_log, serial_path_out.open("wb") as serial_log:
                proc = subprocess.Popen(cmd, stdout=qemu_log, stderr=subprocess.STDOUT)
                try:
                    deadline = time.monotonic() + 30
                    serial = None
                    while time.monotonic() < deadline and proc.poll() is None:
                        candidate = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                        try:
                            candidate.connect(str(serial_socket))
                            serial = candidate
                            break
                        except OSError:
                            candidate.close()
                            time.sleep(0.2)
                    if serial is None:
                        raise RuntimeError("QEMU serial socket did not become available")
    
                    with serial:
                        # GRUB is configured to display its menu on this serial console.
                        menu_data = receive_until(
                            serial, serial_log,
                            rb"Rattle Ronin recovery initramfs shell \(no root mount\)",
                            timeout=60,
                        )
                        result["checks"]["recovery_menu_visible"] = True
                        # The install disk has two entries; the standalone ISO has one.
                        serial.sendall(b"\x1b[B\r" if media_type == "disk" else b"\r")
                        init_data = receive_until(
                            serial, serial_log, rb"RONIN_RECOVERY_INIT_READY",
                            timeout=60,
                        )
                        result["checks"]["recovery_init_started"] = True
                        # The init's serial output must expose the same geometry that
                        # the read-only sysfs inventory is intended to report.
                        inventory_text = init_data.decode("utf-8", errors="replace")
                        if media_type == "disk":
                            disk_identity = re.search(
                                r"vda size_sectors=[0-9]+\\s+    major_minor=[0-9]+:[0-9]+",
                                inventory_text,
                            )
                            partition_geometry = re.search(
                                r"vda[0-9]+ partition=[0-9]+\\s+"
                                r"    start_sectors=[0-9]+\\s+"
                                r"    size_sectors=[0-9]+\\s+"
                                r"    major_minor=[0-9]+:[0-9]+\\s+"
                                r"    read_only=[01]",
                                inventory_text,
                            )
                            result["checks"]["whole_disk_identity_reported"] = bool(disk_identity)
                            result["checks"]["partition_geometry_reported"] = bool(partition_geometry)
                        else:
                            result["checks"]["diskless_inventory_reported"] = (
                                "Detected block devices:" in inventory_text
                                and not re.search(r"^\\s*vda size_sectors=", inventory_text, re.MULTILINE)
                            )
                        if not all(
                            result["checks"].get(name) is True
                            for name in (
                                ("whole_disk_identity_reported", "partition_geometry_reported")
                                if media_type == "disk"
                                else ("diskless_inventory_reported",)
                            )
                        ):
                            raise RuntimeError("recovery serial inventory did not report the expected disk identity/partition geometry")
                        # A newline forces a fresh prompt even if the marker read also consumed it.
                        serial.sendall(b"\n")
                        shell_data = receive_until(
                            serial, serial_log, rb"(?:^|\n)[^\r\n]{0,100}[#$] ?$",
                            timeout=30,
                        )
                        result["checks"]["recovery_shell_reached"] = True
                        # The custom /init must mount only pseudo-filesystems, never ext4 or swap.
                        command = (
                            b"if grep -E '^[^ ]+ [^ ]+ ext4([, ]|$)' /proc/mounts >/dev/null; "
                            b"then echo RONIN_RECOVERY_ROOT_MOUNTED_FAIL; "
                            b"elif grep -E -q '^[^ ]+ /proc proc([, ]|$)' /proc/mounts && "
                            b"grep -E -q '^[^ ]+ /sys sysfs([, ]|$)' /proc/mounts && "
                            b"grep -E -q '^[^ ]+ /dev devtmpfs([, ]|$)' /proc/mounts && "
                            + (
                                b"[ -b /dev/vda ] && [ -e /sys/block/vda/size ] && "
                                if media_type == "disk"
                                else b"[ ! -b /dev/vda ] && [ ! -e /sys/block/vda ] && "
                            )
                            + b"[ \"$(wc -l < /proc/swaps)\" -eq 1 ]; "
                            + b"then echo RONIN_RECOVERY_INITRAMFS_OK; "
                            + b"else echo RONIN_RECOVERY_ENVIRONMENT_FAIL; fi\n"
                        )
                        serial.sendall(command)
                        verification = receive_until(
                            serial, serial_log,
                            rb"RONIN_RECOVERY_(?:INITRAMFS_OK|ROOT_MOUNTED_FAIL|ENVIRONMENT_FAIL)",
                            timeout=20,
                        )
                        result["checks"]["recovery_environment_safe"] = (
                            b"RONIN_RECOVERY_INITRAMFS_OK" in verification
                            and b"RONIN_RECOVERY_ROOT_MOUNTED_FAIL" not in verification
                            and b"RONIN_RECOVERY_ENVIRONMENT_FAIL" not in verification
                        )
                        result["serial_tail"] = (menu_data + init_data + shell_data + verification)[-2000:].decode(
                            "utf-8", errors="replace"
                        )
                        if not result["checks"]["recovery_environment_safe"]:
                            raise RuntimeError("recovery initramfs did not prove the safe pseudo-filesystem/no-root/no-swap contract")
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                            proc.wait(timeout=5)
    
    
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["checks"]["harness_completed"] = False
        result["qemu_exit_after_harness_cleanup"] = proc.returncode if "proc" in globals() else None
        evidence_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        raise

    result["qemu_exit_after_harness_cleanup"] = proc.returncode
    result["checks"]["qemu_harness_cleanup"] = proc.returncode in (-15, 0)
    evidence_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    failed = sorted(name for name, value in result["checks"].items() if value is not True)
    if failed:
        raise SystemExit("emergency boot validation failed: " + ", ".join(failed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
