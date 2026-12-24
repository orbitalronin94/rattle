#!/usr/bin/env python3
"""Boot Rattle Ronin under OVMF/QEMU and require a clean ACPI poweroff."""
from __future__ import annotations

import hashlib
import json
import ipaddress
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def wait_serial(sock: socket.socket, log, pattern: bytes, timeout: int) -> bytes:
    wait_serial._dsr_answered = False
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
        # A raw QEMU serial console has no terminal emulator. BusyBox ash may
        # issue a VT100 cursor-position query after drawing its prompt; answer
        # Device Status Report so readline can proceed instead of hanging.
        if b"\x1b[6n" in data and not getattr(wait_serial, "_dsr_answered", False):
            sock.sendall(b"\x1b[1;1R")
            wait_serial._dsr_answered = True
        if re.search(pattern, bytes(data), re.MULTILINE):
            wait_serial._dsr_answered = False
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
                diagnostic.sendall(b"info status\n")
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
        qemu_log.write(b"[RONIN_HMP_INFO_STATUS_AFTER_TIMEOUT] " + bytes(status_reply) + b"\n")
        qemu_log.write(b"[RONIN_SHUTDOWN_SERIAL_BYTES] " + str(len(shutdown_data)).encode() + b"\n")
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



C2_TEST_USERNAME = "ronintest"
C2_TEST_PASSWORD = b"Rattle-C2-Test-Only-2026!"


def guest_hostname_verified(data: bytes) -> bool:
    return bool(re.search(rb"RONIN_C2_HOSTNAME=rattle-ronin(?:\r?\n|$)", data))


def guest_user_verified(data: bytes) -> bool:
    return bool(re.search(rb"RONIN_C2_USER=ronintest(?:\r?\n|$)", data))


def dhcp_lease_verified(data: bytes) -> bool:
    # Require exactly one unambiguous successful lease record, not a DHCP attempt.
    leases = list(re.finditer(
        rb"(?im)^(?:udhcpc: )?lease of ((?:[0-9]{1,3}\.){3}[0-9]{1,3}) obtained(?:,|\s|$)",
        data,
    ))
    if len(leases) != 1:
        return False
    try:
        address = ipaddress.IPv4Address(leases[0].group(1).decode("ascii"))
    except ipaddress.AddressValueError:
        return False
    # A syntactically valid address is not necessarily a usable DHCP lease.
    # Reject unspecified, loopback, link-local, multicast and reserved ranges;
    # private addresses (including QEMU user-mode networking) remain valid.
    if (
        address.is_unspecified
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
    ):
        return False
    return True
def firstboot_marker_verified(data: bytes) -> bool:
    # Accept one complete, standalone success record only. Substrings, truncated
    # output, duplicate records, or contradictory FAIL records are not evidence.
    success_records = re.findall(rb"(?m)^RONIN_C2_FIRSTBOOT_MARKER_OK\r?$", data)
    failure_records = re.findall(rb"(?m)^RONIN_C2_FIRSTBOOT_MARKER_FAIL\r?$", data)
    return len(success_records) == 1 and not failure_records



def failed_required_checks(checks: dict) -> list[str]:
    if not isinstance(checks, dict):
        return ["checks"]
    return sorted(name for name, passed in checks.items() if passed is not True)


def firstboot_bypass_was_observed(runs: list[dict]) -> bool:
    return len(runs) > 1 and all(
        item["firstboot_bypassed_after_marker"] for item in runs[1:]
    )


def gpt_layout_has_efi_system_partition(partition_table: dict) -> bool:
    if not isinstance(partition_table, dict) or partition_table.get("label") != "gpt":
        return False
    partitions = partition_table.get("partitions")
    if not isinstance(partitions, list):
        return False
    esp_guid = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
    return any(
        isinstance(partition, dict)
        and str(partition.get("type", "")).strip().strip("{}").lower() == esp_guid
        for partition in partitions
    )


def verify_gpt_uefi_layout(image: Path) -> bool:
    sfdisk = shutil.which("sfdisk")
    if not sfdisk:
        raise RuntimeError("sfdisk is required to verify the GPT/EFI System Partition")
    result = subprocess.run(
        [sfdisk, "--json", str(image)],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    document = json.loads(result.stdout)
    if not gpt_layout_has_efi_system_partition(document.get("partitiontable")):
        raise RuntimeError("disk image is not GPT with an EFI System Partition")
    return True


def provision_firstboot_user(
    serial: socket.socket, serial_log, boot_started: float
) -> tuple[bytes, dict]:
    """Drive first boot and record timings at the interactive C2 milestones."""
    data = bytearray()
    phases = {}
    prompt_wait_started = time.monotonic()
    data.extend(wait_serial(serial, serial_log, rb"RATTLE_FIRSTBOOT_USERNAME:\s*$", 180))
    username_prompt_at = time.monotonic()
    phases["qemu_start_to_firstboot_prompt_seconds"] = round(username_prompt_at - boot_started, 3)
    phases["firstboot_prompt_wait_seconds"] = round(username_prompt_at - prompt_wait_started, 3)
    serial.sendall((C2_TEST_USERNAME + "\n").encode())
    data.extend(wait_serial(serial, serial_log, rb"New password:\s*$", 45))
    new_password_prompt_at = time.monotonic()
    phases["username_to_password_prompt_seconds"] = round(new_password_prompt_at - username_prompt_at, 3)
    time.sleep(1.0)
    serial.sendall(C2_TEST_PASSWORD + b"\n")
    data.extend(wait_serial(serial, serial_log, rb"Retype (?:new )?password:\s*$", 45))
    retype_prompt_at = time.monotonic()
    phases["password_to_retype_prompt_seconds"] = round(retype_prompt_at - new_password_prompt_at, 3)
    time.sleep(1.0)
    serial.sendall(C2_TEST_PASSWORD + b"\n")
    data.extend(wait_serial(serial, serial_log, rb"RATTLE_FIRSTBOOT_COMPLETE", 90))
    complete_at = time.monotonic()
    phases["firstboot_prompt_to_complete_seconds"] = round(complete_at - username_prompt_at, 3)
    return bytes(data), phases


def verify_non_root_and_doas(serial: socket.socket, serial_log) -> bytes:
    """Log in as the provisioned user and prove authenticated doas elevation."""
    data = bytearray()
    serial.sendall((C2_TEST_USERNAME + "\n").encode())
    data.extend(wait_serial(serial, serial_log, rb"[Pp]assword:\s*$", 45))
    # Let BusyBox login finish switching the tty to no-echo mode after its prompt.
    time.sleep(1.0)
    serial.sendall(C2_TEST_PASSWORD + b"\n")
    data.extend(wait_serial(serial, serial_log, rb"[$#] ?(?:\x1b\[6n)?\s*$", 45))
    serial.sendall(
        b"printf 'RONIN_C2_HOSTNAME='; hostname; printf 'RONIN_C2_USER='; id -un; "
        b"printf 'RONIN_C2_UID='; id -u; "
        b"doas sh -c 'id -u; state_dir=/var/lib/rattle-ronin; marker=$state_dir/firstboot-v1; "
        b"if [ -d \"$state_dir\" ] && [ ! -L \"$state_dir\" ] && "
        b"[ \"$(stat -c '%u:%a' \"$state_dir\")\" = 0:755 ] && "
        b"[ -f \"$marker\" ] && [ ! -L \"$marker\" ] && "
        b"[ \"$(sed -n '1p' \"$marker\")\" = schema=1 ] && "
        b"[ \"$(sed -n '2p' \"$marker\")\" = username=ronintest ] && "
        b"[ \"$(wc -l < \"$marker\" | tr -d ' ')\" = 2 ] && "
        b"[ \"$(stat -c '%u:%a' \"$marker\")\" = 0:600 ]; "
        b"then echo RONIN_C2_FIRSTBOOT_MARKER_OK; else echo RONIN_C2_FIRSTBOOT_MARKER_FAIL; fi; "
        b"echo RONIN_C2_DOAS_OK'\n"
    )
    data.extend(wait_serial(serial, serial_log, rb"[Pp]assword:\s*$", 45))
    time.sleep(0.5)
    serial.sendall(C2_TEST_PASSWORD + b"\n")
    data.extend(wait_serial(serial, serial_log, rb"RONIN_C2_DOAS_OK", 45))
    if not re.search(rb"RONIN_C2_HOSTNAME=rattle-ronin(?:\r?\n|$)", bytes(data)):
        raise RuntimeError(f"guest hostname does not match rattle-ronin: {bytes(data[-2000:])!r}")
    if not guest_user_verified(bytes(data)):
        raise RuntimeError(f"first-boot login is not ronintest: {bytes(data[-2000:])!r}")
    if not re.search(rb"RONIN_C2_UID=[1-9][0-9]*", bytes(data)):
        raise RuntimeError(f"first-boot account is not a non-root user: {bytes(data[-2000:])!r}")
    if not firstboot_marker_verified(bytes(data)):
        raise RuntimeError(f"persistent first-boot marker is missing, malformed, or mismatched: {bytes(data[-2000:])!r}")
    if not re.search(rb"\n0\r?\nRONIN_C2_FIRSTBOOT_MARKER_OK\r?\nRONIN_C2_DOAS_OK", bytes(data)):
        raise RuntimeError(f"authenticated doas did not execute as root: {bytes(data[-2000:])!r}")
    if C2_TEST_PASSWORD in bytes(data):
        raise RuntimeError("test password was echoed to the serial console")
    return bytes(data)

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
        if os.environ.get("RONIN_QEMU_SNAPSHOT", "0") == "1":
            # Use a disposable copy-on-write overlay so every A/B boot starts
            # from the same unmodified disk image and first-boot state.
            cmd.append("-snapshot")
        boot_started = time.monotonic()
        with qemu_log_path.open("wb") as qemu_log, serial_log_path.open("wb") as serial_log:
            proc = subprocess.Popen(cmd, stdout=qemu_log, stderr=subprocess.STDOUT)
            try:
                serial = connect_unix(serial_path, proc, timeout=30)
                with serial:
                    phase_timings = {
                        "qemu_start_to_serial_connect_seconds": round(time.monotonic() - boot_started, 3)
                    }
                    if boot_index == 1:
                        firstboot_data, firstboot_phases = provision_firstboot_user(
                            serial, serial_log, boot_started
                        )
                        serial_data = bytearray(firstboot_data)
                        phase_timings.update(firstboot_phases)
                        firstboot_complete_at = time.monotonic()
                    else:
                        serial_data = bytearray()
                        firstboot_complete_at = time.monotonic()
                    login_wait_started = time.monotonic()
                    serial_data.extend(
                        wait_serial(serial, serial_log, rb"rattle-ronin login:\s*$", 240)
                    )
                    login_prompt_at = time.monotonic()
                    phase_timings["qemu_start_to_login_prompt_seconds"] = round(login_prompt_at - boot_started, 3)
                    if boot_index == 1:
                        phase_timings["firstboot_complete_to_login_prompt_seconds"] = round(
                            login_prompt_at - firstboot_complete_at, 3
                        )
                    phase_timings["login_prompt_wait_seconds"] = round(login_prompt_at - login_wait_started, 3)
                    if boot_index > 1 and b"RATTLE_FIRSTBOOT_USERNAME" in serial_data:
                        raise RuntimeError("first-boot wizard unexpectedly repeated after completion")
                    if not dhcp_lease_verified(bytes(serial_data)):
                        raise RuntimeError(
                            f"initramfs did not report DHCP; serial tail={bytes(serial_data[-4000:])!r}"
                        )
                    if b"RONIN_CORE_SMOKE_OK" not in serial_data:
                        serial_data.extend(wait_serial(
                            serial, serial_log,
                            rb"RONIN_CORE_SMOKE_OK|RONIN_ACPI_BUTTON_MISSING", 60
                        ))
                    if b"RONIN_ACPI_BUTTON_MISSING" in serial_data:
                        raise RuntimeError(
                            "ACPI Power Button input device is missing; "
                            f"serial tail={bytes(serial_data[-4000:])!r}"
                        )
                    if b"RONIN_CORE_SMOKE_FAIL" in serial_data or not re.search(rb"RONIN [0-9]", bytes(serial_data)):
                        raise RuntimeError(
                            f"RONIN Core guest-side CLI smoke failed; serial tail={bytes(serial_data[-4000:])!r}"
                        )
                    login_started = time.monotonic()
                    login_data = verify_non_root_and_doas(serial, serial_log)
                    authenticated_at = time.monotonic()
                    phase_timings["login_prompt_to_authenticated_doas_seconds"] = round(
                        authenticated_at - login_started, 3
                    )
                    phase_timings["qemu_start_to_authenticated_doas_seconds"] = round(
                        authenticated_at - boot_started, 3
                    )
                    serial_data.extend(login_data)
                    if C2_TEST_PASSWORD in bytes(serial_data):
                        raise RuntimeError("C2 test password appeared in serial output")
                    boot_seconds = authenticated_at - boot_started
                    shutdown_data, shutdown_seconds = request_clean_poweroff(
                        proc, serial, serial_log, monitor_path, qemu_log
                    )
                return {
                    "boot": boot_index,
                    "boot_seconds": round(boot_seconds, 3),
                    "phase_timings": phase_timings,
                    "clean_shutdown": True,
                    "shutdown_seconds": round(shutdown_seconds, 3),
                    "serial_log": str(serial_log_path),
                    "qemu_log": str(qemu_log_path),
                    "login_prompt": b"rattle-ronin login:" in bytes(serial_data),
                    "guest_hostname": guest_hostname_verified(login_data),
                    "firstboot_username": guest_user_verified(login_data),
                    "ronin_core_guest_runtime": b"RONIN_CORE_SMOKE_OK" in serial_data,
                    "dhcp": dhcp_lease_verified(bytes(serial_data)),
                    "firstboot_user_created": boot_index == 1 and b"RATTLE_FIRSTBOOT_COMPLETE" in serial_data,
                    "firstboot_bypassed_after_marker": boot_index > 1 and b"RATTLE_FIRSTBOOT_USERNAME" not in serial_data,
                    "firstboot_marker_persisted": firstboot_marker_verified(login_data),
                    "non_root_login": bool(re.search(rb"RONIN_C2_UID=[1-9][0-9]*", login_data)),
                    "authenticated_doas": b"RONIN_C2_DOAS_OK" in login_data,
                    "password_not_echoed": C2_TEST_PASSWORD not in bytes(serial_data),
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
    gpt_uefi_layout_verified = verify_gpt_uefi_layout(image)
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
        "schema": "rattle-ronin-c2-firstboot-reliability-v4",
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
            "uefi_firmware": code.name.startswith("OVMF_CODE") and vars_template.name.startswith("OVMF_VARS"),
            "gpt_disk_boot": gpt_uefi_layout_verified and len(runs) == boot_count,
            "rootfs_login_prompt": all(item["login_prompt"] for item in runs),
            "guest_hostname": all(item["guest_hostname"] for item in runs),
            "firstboot_username": all(item["firstboot_username"] for item in runs),
            "ronin_core_guest_runtime": all(item["ronin_core_guest_runtime"] for item in runs),
            "initramfs_dhcp": all(item["dhcp"] for item in runs),
            "clean_guest_shutdown": all(item["clean_shutdown"] for item in runs),
            "acpi_handler_marker": all(item["acpi_handler_marker"] for item in runs),
            "kernel_powerdown": all(item["kernel_powerdown"] for item in runs),
            "firstboot_user_created": runs[0]["firstboot_user_created"],
            "firstboot_bypassed_after_marker": firstboot_bypass_was_observed(runs),
            "firstboot_marker_persisted": all(item["firstboot_marker_persisted"] for item in runs),
            "non_root_login": all(item["non_root_login"] for item in runs),
            "authenticated_doas": all(item["authenticated_doas"] for item in runs),
            "password_not_echoed": all(item["password_not_echoed"] for item in runs),
        },
        "runs": runs,
    }
    failed_checks = failed_required_checks(result["checks"])
    output = Path(f"ronin-uefi-smoke-{boot_group}.json")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if failed_checks:
        raise SystemExit("UEFI smoke failed required checks: " + ", ".join(failed_checks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
