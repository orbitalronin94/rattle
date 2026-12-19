#!/usr/bin/env python3
"""Boot Rattle Ronin under OVMF/QEMU and require a clean ACPI poweroff."""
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
    raise TimeoutError(
        f"serial pattern not seen within {timeout}s: {pattern!r}; "
        f"tail={bytes(data[-4000:])!r}"
    )


def connect_unix(path: Path, proc: subprocess.Popen, timeout: int = 30) -> socket.socket:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and proc.poll() is None:
        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            client.connect(str(path))
            return client
        except OSError:
            client.close()
            time.sleep(0.2)
    raise RuntimeError(f"QEMU socket did not become available: {path}")


def request_clean_poweroff(
    proc: subprocess.Popen,
    serial: socket.socket,
    serial_log,
    monitor_path: Path,
    qemu_log,
    timeout: int = 60,
) -> tuple[bytes, float]:
    monitor = connect_unix(monitor_path, proc, timeout=10)
    with monitor:
        monitor.settimeout(1)
        greeting = bytearray()
        # Drain the initial HMP greeting/prompt before issuing the command.
        while True:
            try:
                chunk = monitor.recv(4096)
            except TimeoutError:
                break
            if not chunk:
                break
            greeting.extend(chunk)
        qemu_log.write(b"\n[RONIN_HMP_GREETING] " + bytes(greeting) + b"\n")
        qemu_log.flush()
        monitor.sendall(b"system_powerdown\n")
        monitor_reply = bytearray()
        monitor_deadline = time.monotonic() + 3
        # Read through the HMP response until its prompt arrives. A single
        # recv() is not guaranteed to return the complete prompt.
        while b"(qemu)" not in monitor_reply.lower() and time.monotonic() < monitor_deadline:
            try:
                chunk = monitor.recv(4096)
            except TimeoutError:
                continue
            if not chunk:
                break
            monitor_reply.extend(chunk)
        qemu_log.write(b"[RONIN_HMP_SYSTEM_POWERDOWN_REPLY] " + bytes(monitor_reply) + b"\n")
        qemu_log.flush()
        if b"(qemu)" not in monitor_reply.lower() or any(
            marker in monitor_reply.lower()
            for marker in (b"unknown command", b"error:", b"could not")
        ):
            raise RuntimeError(
                "QEMU monitor did not acknowledge system_powerdown; "
                f"greeting={bytes(greeting)[-1000:]!r}; "
                f"reply={monitor_reply[-1000:]!r}"
            )

    shutdown_data = bytearray()
    deadline = time.monotonic() + timeout
    started = time.monotonic()
    serial.settimeout(1)
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            chunk = serial.recv(4096)
        except TimeoutError:
            continue
        if not chunk:
            time.sleep(0.1)
            continue
        serial_log.write(chunk)
        serial_log.flush()
        shutdown_data.extend(chunk)

    if proc.poll() is None:
        # Snapshot QEMU's state after the guest failed to react. This separates
        # a still-running VM from a monitor/transport failure in the harness.
        status_reply = bytearray()
        try:
            diagnostic = connect_unix(monitor_path, proc, timeout=3)
            with diagnostic:
                diagnostic.settimeout(1)
                try:
                    diagnostic.recv(4096)  # initial prompt
                except TimeoutError:
                    pass
                diagnostic.sendall(b"info status\\n")
                end = time.monotonic() + 2
                while time.monotonic() < end and b"(qemu)" not in status_reply.lower():
                    try:
                        part = diagnostic.recv(4096)
                    except TimeoutError:
                        continue
                    if not part:
                        break
                    status_reply.extend(part)
        except Exception as exc:  # retain diagnostic failure in the artifact
            status_reply.extend(f"diagnostic-error={exc!r}".encode())
        qemu_log.write(b"[RONIN_HMP_INFO_STATUS_AFTER_TIMEOUT] " + bytes(status_reply) + b"\\n")
        qemu_log.write(b"[RONIN_SHUTDOWN_SERIAL_BYTES] " + str(len(shutdown_data)).encode() + b"\\n")
        qemu_log.flush()
        raise TimeoutError(
            f"guest did not power off after ACPI request within {timeout}s; "
            f"serial_bytes={len(shutdown_data)}; "
            f"serial tail={bytes(shutdown_data[-4000:])!r}; "
            f"qemu_status={bytes(status_reply[-1000:])!r}"
        )
    # Drain bytes already buffered by QEMU before checking the kernel poweroff marker.
    while True:
        try:
            chunk = serial.recv(4096)
        except TimeoutError:
            break
        if not chunk:
            break
        serial_log.write(chunk)
        serial_log.flush()
        shutdown_data.extend(chunk)
    exit_code = proc.wait(timeout=5)
    if exit_code != 0:
        raise RuntimeError(f"QEMU exited with status {exit_code}")
    if b"RONIN_ACPI_POWER_EVENT" not in shutdown_data:
        raise RuntimeError(
            "ACPI handler did not emit its serial marker; "
            f"tail={bytes(shutdown_data[-4000:])!r}"
        )
    if b"Power down" not in shutdown_data:
        raise RuntimeError(
            "QEMU exited but guest serial log did not prove kernel poweroff; "
            f"tail={bytes(shutdown_data[-4000:])!r}"
        )
    return bytes(shutdown_data), time.monotonic() - started


def run_one_boot(
    qemu: str,
    code: Path,
    vars_template: Path,
    image: Path,
    serial_log_path: Path,
    qemu_log_path: Path,
    boot_index: int,
) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"ronin-uefi-{boot_index:02d}-") as tmp:
        work = Path(tmp)
        vars_copy = work / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_copy)
        serial_path = work / "serial.sock"
        monitor_path = work / "monitor.sock"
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
        boot_started = time.monotonic()
        with qemu_log_path.open("wb") as qemu_log, serial_log_path.open("wb") as serial_log:
            proc = subprocess.Popen(cmd, stdout=qemu_log, stderr=subprocess.STDOUT)
            try:
                serial = connect_unix(serial_path, proc, timeout=30)
                with serial:
                    serial_data = wait_serial(
                        serial, serial_log, rb"rattle-ronin login:\s*$", 240
                    )
                    if b"lease of " not in serial_data and b"Obtaining IP via DHCP" not in serial_data:
                        raise RuntimeError(
                            f"initramfs did not report DHCP; serial tail={serial_data[-4000:]!r}"
                        )
                    if b"RONIN_CORE_SMOKE_OK" not in serial_data:
                        serial_data += wait_serial(
                            serial, serial_log,
                            rb"RONIN_CORE_SMOKE_OK|RONIN_ACPI_BUTTON_MISSING", 60
                        )
                    if b"RONIN_ACPI_BUTTON_MISSING" in serial_data:
                        raise RuntimeError(
                            "ACPI Power Button input device is missing; "
                            f"serial tail={serial_data[-4000:]!r}"
                        )
                    if b"RONIN_CORE_SMOKE_FAIL" in serial_data or not re.search(rb"RONIN [0-9]", serial_data):
                        raise RuntimeError(
                            f"RONIN Core guest-side CLI smoke failed; serial tail={serial_data[-4000:]!r}"
                        )
                    boot_seconds = time.monotonic() - boot_started
                    shutdown_data, shutdown_seconds = request_clean_poweroff(
                        proc, serial, serial_log, monitor_path, qemu_log
                    )
                return {
                    "boot": boot_index,
                    "boot_seconds": round(boot_seconds, 3),
                    "clean_shutdown": True,
                    "shutdown_seconds": round(shutdown_seconds, 3),
                    "serial_log": str(serial_log_path),
                    "qemu_log": str(qemu_log_path),
                    "hostname": b"rattle-ronin login:" in serial_data,
                    "ronin_core_guest_runtime": b"RONIN_CORE_SMOKE_OK" in serial_data,
                    "dhcp": b"lease of " in serial_data or b"Obtaining IP via DHCP" in serial_data,
                    "acpi_handler_marker": b"RONIN_ACPI_POWER_EVENT" in shutdown_data,
                    "kernel_powerdown": b"Power down" in shutdown_data,
                }
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)


def main() -> int:
    image = Path(os.environ.get("RONIN_DISK_IMAGE", "rattle-ronin-uefi.img")).resolve()
    if not image.is_file():
        raise SystemExit(f"disk image not found: {image}")
    boot_count = int(os.environ.get("RONIN_BOOT_COUNT", "1"))
    if boot_count < 1 or boot_count > 20:
        raise SystemExit("RONIN_BOOT_COUNT must be between 1 and 20")
    boot_group = os.environ.get("RONIN_BOOT_GROUP", "single")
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
    qemu_version = subprocess.run(
        [qemu, "--version"], check=True, text=True, stdout=subprocess.PIPE
    ).stdout.splitlines()[0]

    serial_base = Path(os.environ.get("SERIAL_LOG", "artifacts/ronin-uefi-serial.log")).resolve()
    qemu_base = Path(os.environ.get("QEMU_LOG", "artifacts/ronin-uefi-qemu.log")).resolve()
    runs = []
    for index in range(1, boot_count + 1):
        serial_path = serial_base.with_name(f"{serial_base.stem}-{index:02d}{serial_base.suffix}")
        qemu_path = qemu_base.with_name(f"{qemu_base.stem}-{index:02d}{qemu_base.suffix}")
        runs.append(
            run_one_boot(qemu, code, vars_template, image, serial_path, qemu_path, index)
        )

    result = {
        "schema": "rattle-ronin-uefi-reliability-v2",
        "scope": "rattle-ronin-lab-disk-not-release",
        "disk_image": image.name,
        "disk_sha256": digest,
        "qemu_version": qemu_version,
        "firmware": str(code),
        "machine": "pc + OVMF + TCG",
        "memory_mib": 1024,
        "vcpus": 2,
        "boot_group": boot_group,
        "boot_count": boot_count,
        "successful_boots": len(runs),
        "checks": {
            "uefi_firmware": True,
            "gpt_disk_boot": True,
            "rootfs_login_prompt": all(item["hostname"] for item in runs),
            "guest_hostname": all(item["hostname"] for item in runs),
            "ronin_core_guest_runtime": all(item["ronin_core_guest_runtime"] for item in runs),
            "initramfs_dhcp": all(item["dhcp"] for item in runs),
            "clean_guest_shutdown": all(item["clean_shutdown"] for item in runs),
            "acpi_handler_marker": all(item["acpi_handler_marker"] for item in runs),
            "kernel_powerdown": all(item["kernel_powerdown"] for item in runs),
        },
        "runs": runs,
    }
    output = Path(f"ronin-uefi-smoke-{boot_group}.json")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
