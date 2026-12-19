#!/usr/bin/env python3
"""Boot the Rattle Ronin GPT disk under OVMF/QEMU and inspect serial output."""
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


def wait_serial(sock: socket.socket, log, pattern: bytes, timeout: int) -> bytes:
    sock.settimeout(1)
    data = bytearray()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            chunk = sock.recv(4096)
        except TimeoutError:
            continue
        if not chunk:
            time.sleep(0.1)
            continue
        log.write(chunk)
        log.flush()
        data.extend(chunk)
        if re.search(pattern, bytes(data), re.MULTILINE):
            return bytes(data)
    raise TimeoutError(f"serial pattern not seen within {timeout}s: {pattern!r}; tail={bytes(data[-4000:])!r}")


def main() -> int:
    image = Path(os.environ.get("RONIN_DISK_IMAGE", "rattle-ronin-uefi.img")).resolve()
    if not image.is_file():
        raise SystemExit(f"disk image not found: {image}")
    hasher = hashlib.sha256()
    with image.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            hasher.update(chunk)
    digest = hasher.hexdigest()

    code_candidates = [
        Path("/usr/share/OVMF/OVMF_CODE_4M.fd"),
        Path("/usr/share/OVMF/OVMF_CODE.fd"),
    ]
    vars_candidates = [
        Path("/usr/share/OVMF/OVMF_VARS_4M.fd"),
        Path("/usr/share/OVMF/OVMF_VARS.fd"),
    ]
    code = next((p for p in code_candidates if p.is_file()), None)
    vars_template = next((p for p in vars_candidates if p.is_file()), None)
    if code is None or vars_template is None:
        raise SystemExit("OVMF firmware files not found")
    qemu = shutil.which("qemu-system-x86_64")
    if not qemu:
        raise SystemExit("qemu-system-x86_64 is not installed")
    qemu_version = subprocess.run([qemu, "--version"], check=True, text=True,
                                  stdout=subprocess.PIPE).stdout.splitlines()[0]

    with tempfile.TemporaryDirectory(prefix="ronin-uefi-") as tmp:
        work = Path(tmp)
        vars_copy = work / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_copy)
        serial_path = work / "serial.sock"
        monitor_path = work / "monitor.sock"
        serial_log_path = Path(os.environ.get("SERIAL_LOG", "artifacts/ronin-uefi-serial.log")).resolve()
        qemu_log_path = Path(os.environ.get("QEMU_LOG", "artifacts/ronin-uefi-qemu.log")).resolve()
        serial_log_path.parent.mkdir(parents=True, exist_ok=True)
        qemu_log_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            qemu, "-machine", "pc,accel=tcg", "-m", "1024", "-smp", "2",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={vars_copy}",
            "-drive", f"if=none,id=disk,format=raw,file={image}",
            "-device", "virtio-blk-pci,drive=disk",
            "-netdev", "user,id=net0",
            "-device", "virtio-net-pci,netdev=net0",
            "-display", "none", "-monitor", f"unix:{monitor_path},server=on,wait=off",
            "-serial", f"unix:{serial_path},server=on,wait=off",
            "-no-reboot",
        ]

        with qemu_log_path.open("wb") as qemu_log, serial_log_path.open("wb") as serial_log:
            proc = subprocess.Popen(cmd, stdout=qemu_log, stderr=subprocess.STDOUT)
            serial_data = b""
            try:
                deadline = time.monotonic() + 30
                client = None
                while time.monotonic() < deadline and proc.poll() is None:
                    try:
                        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                        client.connect(str(serial_path))
                        break
                    except OSError:
                        if client:
                            client.close()
                        client = None
                        time.sleep(0.2)
                if client is None:
                    raise RuntimeError("QEMU serial socket did not become available")

                with client:
                    serial_data = wait_serial(client, serial_log, rb"rattle-ronin login:\\s*$", 240)
                    if b"lease of " not in serial_data and b"Obtaining IP via DHCP" not in serial_data:
                        # Keep DHCP as an explicit acceptance check; the initramfs uses ip=dhcp.
                        raise RuntimeError(f"initramfs did not report DHCP; serial tail={serial_data[-4000:]!r}")
                    if b"RONIN_CORE_SMOKE_OK" not in serial_data:
                        guest_data = wait_serial(client, serial_log, rb"RONIN_CORE_SMOKE_OK", 60)
                        serial_data += guest_data
                    if b"RONIN_CORE_SMOKE_FAIL" in serial_data or not re.search(rb"RONIN [0-9]", serial_data):
                        raise RuntimeError(f"RONIN Core guest-side CLI smoke failed; serial tail={serial_data[-4000:]!r}")

                # Quit QEMU through its monitor after the guest reaches the login prompt.
                deadline = time.monotonic() + 10
                monitor = None
                while time.monotonic() < deadline and proc.poll() is None:
                    try:
                        monitor = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                        monitor.connect(str(monitor_path))
                        break
                    except OSError:
                        if monitor:
                            monitor.close()
                        monitor = None
                        time.sleep(0.1)
                if monitor is not None:
                    with monitor:
                        monitor.settimeout(2)
                        try:
                            monitor.recv(1024)
                        except TimeoutError:
                            pass
                        monitor.sendall(b"quit\n")
                try:
                    exit_code = proc.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    exit_code = proc.wait(timeout=10)
                if exit_code != 0:
                    raise RuntimeError(f"QEMU exited with status {exit_code}")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)

    result = {
        "schema": "rattle-ronin-uefi-smoke-v1",
        "scope": "rattle-ronin-lab-disk-not-release",
        "disk_image": image.name,
        "disk_sha256": digest,
        "qemu_version": qemu_version,
        "firmware": str(code),
        "machine": "pc + OVMF + TCG",
        "memory_mib": 1024,
        "vcpus": 2,
        "checks": {
            "uefi_firmware": True,
            "gpt_disk_boot": True,
            "rootfs_login_prompt": True,
            "guest_hostname": True,
            "initramfs_dhcp": True,
            "ronin_core_guest_runtime": True,
        },
        "serial_log": str(serial_log_path),
    }
    Path("ronin-uefi-smoke.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
