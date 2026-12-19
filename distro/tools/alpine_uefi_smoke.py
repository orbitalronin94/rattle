#!/usr/bin/env python3
"""Boot the official Alpine virt ISO through UEFI/OVMF and test its serial console.

This validates the upstream Alpine/QEMU test path. It is NOT a Rattle Ronin
image and must never be reported as a Ronin distro boot milestone.
"""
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
import urllib.request
from pathlib import Path

VERSION = os.environ.get("ALPINE_VERSION", "3.25.1")
BASE_URL = f"https://dl-cdn.alpinelinux.org/alpine/v3.25/releases/x86_64"
ISO_NAME = f"alpine-virt-{VERSION}-x86_64.iso"


def run(args: list[str], *, timeout: int = 120) -> str:
    p = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=timeout)
    return p.stdout.strip()


def download(url: str, dest: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "RattleRonin-D0-Smoke/1"})
    with urllib.request.urlopen(request, timeout=60) as response, dest.open("wb") as out:
        shutil.copyfileobj(response, out)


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
    raise TimeoutError(f"serial pattern not seen within {timeout}s: {pattern!r}")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="ronin-alpine-uefi-") as tmp:
        work = Path(tmp)
        iso = work / ISO_NAME
        checksum_file = work / f"{ISO_NAME}.sha256"
        download(f"{BASE_URL}/{ISO_NAME}", iso)
        download(f"{BASE_URL}/{ISO_NAME}.sha256", checksum_file)

        expected = checksum_file.read_text(encoding="utf-8").split()[0].lower()
        digest = hashlib.sha256(iso.read_bytes()).hexdigest()
        if digest != expected:
            raise SystemExit(f"Alpine ISO checksum mismatch: expected {expected}, got {digest}")

        grub_cfg = work / "grub.cfg"
        grub_cfg.write_text(
            "set timeout=0\n"
            "set default=0\n"
            "search --no-floppy --file --set=root /boot/vmlinuz-virt\n"
            "linux /boot/vmlinuz-virt modules=loop,squashfs,sd-mod,usb-storage "
            "console=ttyS0,115200 alpine_dev=cdrom\n"
            "initrd /boot/initramfs-virt\n"
            "boot\n",
            encoding="utf-8",
        )
        efi = work / "BOOTX64.EFI"
        run([
            "grub-mkstandalone", "--format=x86_64-efi", f"--output={efi}",
            "--modules=part_gpt fat iso9660 search search_fs_file linux normal",
            f"boot/grub/grub.cfg={grub_cfg}",
        ])

        esp = work / "esp.img"
        with esp.open("wb") as f:
            f.truncate(16 * 1024 * 1024)
        run(["mkfs.vfat", "-F", "16", str(esp)])
        run(["mmd", "-i", str(esp), "::/EFI"])
        run(["mmd", "-i", str(esp), "::/EFI/BOOT"])
        run(["mcopy", "-i", str(esp), str(efi), "::/EFI/BOOT/BOOTX64.EFI"])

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
            raise SystemExit("OVMF firmware files not found under /usr/share/OVMF")
        vars_copy = work / "OVMF_VARS.fd"
        shutil.copyfile(vars_template, vars_copy)

        qemu = shutil.which("qemu-system-x86_64")
        if not qemu:
            raise SystemExit("qemu-system-x86_64 is not installed")
        qemu_version = run([qemu, "--version"]).splitlines()[0]

        serial_path = work / "serial.sock"
        serial_log_path = Path(os.environ.get("SERIAL_LOG", "alpine-uefi-serial.log")).resolve()
        serial_log_path.parent.mkdir(parents=True, exist_ok=True)
        qemu_log_path = Path(os.environ.get("QEMU_LOG", "alpine-uefi-qemu.log")).resolve()
        qemu_log_path.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            qemu, "-machine", "pc,accel=tcg", "-m", "1024", "-smp", "2",
            "-drive", f"if=pflash,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,file={vars_copy}",
            "-drive", f"if=ide,index=0,format=raw,file={esp}",
            "-drive", f"if=ide,index=1,media=cdrom,format=raw,file={iso}",
            "-netdev", "user,id=net0",
            "-device", "virtio-net-pci,netdev=net0",
            "-display", "none", "-monitor", "none",
            "-serial", f"unix:{serial_path},server=on,wait=off",
            "-no-reboot",
        ]

        with qemu_log_path.open("wb") as qemu_log, serial_log_path.open("wb") as serial_log:
            proc = subprocess.Popen(cmd, stdout=qemu_log, stderr=subprocess.STDOUT)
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
                    first = wait_serial(
                        client, serial_log, rb"(?:login:\s*$|[^\r\n]*#\s*$)", 240
                    )
                    if re.search(rb"login:\s*$", first, re.MULTILINE):
                        client.sendall(b"root\n\n")
                        wait_serial(client, serial_log, rb"#\s*$", 30)

                    client.sendall(b"echo RR_RELEASE_BEGIN\\n")
                    wait_serial(client, serial_log, rb"(?:^|\\r\\n)RR_RELEASE_BEGIN\\r?\\n", 10)

                    client.sendall(b"cat /etc/alpine-release\\n")
                    release = wait_serial(
                        client, serial_log,
                        rb"(?:^|\\r\\n)" + re.escape(VERSION.encode()) + rb"\\r?\\n", 10
                    )
                    if VERSION.encode() not in release:
                        raise RuntimeError(f"guest did not report Alpine {VERSION}; serial tail: {release[-4000:]!r}")

                    client.sendall(b"ip link show eth0\\n")
                    network = wait_serial(client, serial_log, rb"(?:^|\\r\\n)\\d+: eth0:", 10)
                    if b"eth0:" not in network:
                        raise RuntimeError(f"virtio network interface eth0 not detected; serial tail: {network[-4000:]!r}")

                    client.sendall(b"echo RR_ETH0_PRESENT\\n")
                    wait_serial(client, serial_log, rb"(?:^|\\r\\n)RR_ETH0_PRESENT\\r?\\n", 10)
                    client.sendall(b"poweroff\\n")

                try:
                    exit_code = proc.wait(timeout=30)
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
            "schema": "rattle-ronin-alpine-uefi-smoke-v1",
            "scope": "upstream-alpine-uefi-qemu-baseline-not-rattle-ronin-image",
            "alpine_version": VERSION,
            "iso": ISO_NAME,
            "iso_sha256": digest,
            "qemu_version": qemu_version,
            "firmware": str(code),
            "machine": "pc + OVMF + TCG",
            "memory_mib": 1024,
            "vcpus": 2,
            "checks": {
                "uefi_firmware": True,
                "serial_login": True,
                "expected_alpine_release": True,
                "virtio_eth0_present": True,
                "guest_poweroff": True,
            },
            "serial_log": str(serial_log_path),
        }
        Path("alpine-uefi-smoke.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
