#!/usr/bin/env python3
"""Read-only secret and credential-policy scan for a rootfs tar archive."""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import tarfile
from pathlib import Path
from typing import Any, BinaryIO

MAX_SHADOW_BYTES = 1024 * 1024
MAX_ACCOUNT_DB_BYTES = 1024 * 1024
SCAN_CHUNK_BYTES = 1024 * 1024
SECRET_OVERLAP_BYTES = 512
MAX_ROOTFS_SCAN_BYTES = 8 * 1024 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 100_000
SECRET_PATTERNS = {
    "private_key_pem": re.compile(
        rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
        rb"|-----BEGIN ENCRYPTED PRIVATE KEY-----"
        rb"|-----BEGIN PGP PRIVATE KEY BLOCK-----"
    ),
    "github_token": re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{20,256}|github_pat_[A-Za-z0-9_]{20,256})"),
    "aws_access_key": re.compile(rb"AKIA[0-9A-Z]{16}"),
    "slack_token": re.compile(rb"xox[baprs]-[A-Za-z0-9-]{10,128}"),
}


class SecretScanError(ValueError):
    """Raised when the rootfs fails a credential-safety check."""




def bounded_archive_members(archive: tarfile.TarFile) -> list[tarfile.TarInfo]:
    """Read archive headers with a hard cap before retaining unbounded metadata."""
    members: list[tarfile.TarInfo] = []
    while True:
        member = archive.next()
        if member is None:
            return members
        members.append(member)
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise SecretScanError(
                f"Rootfs archive exceeds the {MAX_ARCHIVE_MEMBERS}-member metadata limit."
            )

def normalized_member_path(name: str) -> str:
    # Canonicalize harmless tar spellings, but reject paths that can escape
    # the rootfs when a downstream consumer extracts the archive.
    if name.startswith("/"):
        raise SecretScanError(f"Absolute path in rootfs archive: {name}.")
    normalized = posixpath.normpath(name)
    if normalized == ".." or normalized.startswith("../"):
        raise SecretScanError(f"Path traversal in rootfs archive: {name}.")
    return normalized


def read_member(
    archive: tarfile.TarFile,
    member: tarfile.TarInfo,
    max_bytes: int = MAX_ACCOUNT_DB_BYTES,
) -> bytes:
    if member.size < 0 or member.size > max_bytes:
        raise SecretScanError(f"Invalid or oversized account database member {member.name} ({member.size} bytes).")
    stream: BinaryIO | None = archive.extractfile(member)
    if stream is None:
        raise SecretScanError(f"Cannot read rootfs member {member.name}.")
    with stream:
        payload = stream.read(max_bytes + 1)
    if len(payload) != member.size:
        raise SecretScanError(f"Truncated account database member {member.name}.")
    if len(payload) > max_bytes:
        raise SecretScanError(f"Account database member {member.name} exceeds its size limit.")
    return payload


def member_contains_secret(archive: tarfile.TarFile, member: tarfile.TarInfo) -> list[str]:
    """Scan a regular tar member incrementally, retaining overlap across chunks."""
    if member.size < 0:
        raise SecretScanError(f"Invalid negative size for rootfs member {member.name}.")
    stream: BinaryIO | None = archive.extractfile(member)
    if stream is None:
        raise SecretScanError(f"Cannot read rootfs member {member.name}.")
    overlap_size = SECRET_OVERLAP_BYTES
    overlap = b""
    found: set[str] = set()
    bytes_read = 0
    with stream:
        while True:
            chunk = stream.read(SCAN_CHUNK_BYTES)
            if not chunk:
                break
            bytes_read += len(chunk)
            if bytes_read > member.size:
                raise SecretScanError(f"Rootfs member {member.name} exceeds its declared tar size.")
            window = overlap + chunk
            for kind, pattern in SECRET_PATTERNS.items():
                if pattern.search(window):
                    found.add(kind)
            overlap = window[-overlap_size:] if overlap_size else b""
    if bytes_read != member.size:
        raise SecretScanError(f"Truncated rootfs member {member.name}: read {bytes_read} of {member.size} bytes.")
    return sorted(found)


def scan_rootfs(rootfs_tar: Path) -> dict[str, Any]:
    try:
        with tarfile.open(rootfs_tar, "r:gz") as archive:
            members = bounded_archive_members(archive)
            normalized_members = [
                (member, normalized_member_path(member.name)) for member in members
            ]

            # A symlink or regular-file entry at an ancestor such as "etc"
            # can redirect a downstream extraction of etc/passwd, group or shadow.
            # Require every ancestor to be an actual directory entry.
            for protected_path in ("etc/passwd", "etc/group", "etc/shadow"):
                parts = protected_path.split("/")[:-1]
                for depth in range(1, len(parts) + 1):
                    ancestor = "/".join(parts[:depth])
                    entries = [
                        member for member, normalized in normalized_members
                        if normalized == ancestor
                    ]
                    if entries and any(not member.isdir() for member in entries):
                        raise SecretScanError(
                            f"Non-directory archive entry shadows protected path ancestor {ancestor}."
                        )

            def unique_regular_member(path: str) -> tarfile.TarInfo:
                entries = [member for member, normalized in normalized_members if normalized == path]
                if len(entries) != 1 or not entries[0].isfile():
                    raise SecretScanError(
                        f"Rootfs must contain exactly one regular {path} file and no aliases."
                    )
                return entries[0]

            shadow = read_member(
                archive, unique_regular_member("etc/shadow"), MAX_SHADOW_BYTES
            ).decode("utf-8", errors="strict")
            root_entries = [line.split(":") for line in shadow.splitlines() if line.startswith("root:")]
            if len(root_entries) != 1 or len(root_entries[0]) < 2:
                raise SecretScanError("Root account entry is missing or ambiguous in /etc/shadow.")
            root_hash = root_entries[0][1]
            if not root_hash.startswith(("!", "*")):
                raise SecretScanError("Root account is not locked.")

            passwd_text = read_member(
                archive, unique_regular_member("etc/passwd")
            ).decode("utf-8", errors="strict")
            passwd_entries = [line.split(":") for line in passwd_text.splitlines() if line]
            if any(len(entry) != 7 for entry in passwd_entries):
                raise SecretScanError("Malformed /etc/passwd entry.")
            root_passwd = [entry for entry in passwd_entries if entry[0] == "root"]
            uid_zero = [entry for entry in passwd_entries if entry[2] == "0"]
            if len(root_passwd) != 1 or root_passwd[0][2] != "0" or len(uid_zero) != 1 or uid_zero[0][0] != "root":
                raise SecretScanError("Root passwd identity is missing, duplicated, or has a UID-0 alias.")

            group_text = read_member(
                archive, unique_regular_member("etc/group")
            ).decode("utf-8", errors="strict")
            group_entries = [line.split(":") for line in group_text.splitlines() if line]
            if any(len(entry) != 4 for entry in group_entries):
                raise SecretScanError("Malformed /etc/group entry.")
            for entry in group_entries:
                raw_gid = entry[2]
                if not raw_gid.isascii() or not raw_gid.isdigit():
                    raise SecretScanError("Malformed /etc/group GID; expected canonical ASCII decimal.")
                if len(raw_gid) > 10:
                    raise SecretScanError("Malformed /etc/group GID; expected canonical 32-bit decimal.")
                parsed_gid = int(raw_gid)
                if parsed_gid > 4_294_967_295 or raw_gid != str(parsed_gid):
                    raise SecretScanError("Malformed /etc/group GID; expected canonical 32-bit decimal.")
            wheel_entries = [entry for entry in group_entries if entry[0] == "wheel"]
            if (len(wheel_entries) != 1 or not wheel_entries[0][2].isascii() or not wheel_entries[0][2].isdigit()):
                raise SecretScanError("Wheel group is missing, duplicated, or has an invalid/root GID.")
            wheel_gid = int(wheel_entries[0][2])
            if wheel_gid <= 0 or wheel_gid > 4_294_967_295 or wheel_entries[0][2] != str(wheel_gid):
                raise SecretScanError("Wheel group is missing, duplicated, or has an invalid/root GID.")
            if sum(entry[2].isascii() and entry[2].isdigit() and int(entry[2]) == wheel_gid for entry in group_entries) != 1:
                raise SecretScanError("Wheel group GID is shared by another group.")

            doas_policy = [
                normalized
                for _, normalized in normalized_members
                if normalized == "etc/doas.conf"
                or normalized == "etc/doas.d"
                or normalized.startswith("etc/doas.d/")
            ]
            if doas_policy:
                raise SecretScanError(
                    "Bootstrap rootfs must not ship a doas policy before C2 first-boot provisioning."
                )

            scanned_files = 0
            total_scan_bytes = 0
            findings: list[dict[str, str]] = []
            for member in members:
                if not member.isfile():
                    continue
                scanned_files += 1
                if member.size < 0:
                    raise SecretScanError(f"Invalid negative size for rootfs member {member.name}.")
                total_scan_bytes += member.size
                if total_scan_bytes > MAX_ROOTFS_SCAN_BYTES:
                    raise SecretScanError("Rootfs regular-file content exceeds the 8 GiB scan budget.")
                for kind in member_contains_secret(archive, member):
                    findings.append({"type": kind, "path": normalized_member_path(member.name)})
            if findings:
                kinds = ", ".join(sorted({item["type"] for item in findings}))
                raise SecretScanError(f"Credential material detected in rootfs ({kinds}).")

            return {
                "schema": "rattle-ronin-rootfs-secret-scan-v1",
                "passed": True,
                "root_account_locked": True,
                "root_uid_zero_unique": True,
                "wheel_group_unique": True,
                "doas_policy_absent": True,
                "scanned_regular_files": scanned_files,
                "secret_findings": 0,
                "destructive_operations_performed": False,
            }
    except (OSError, tarfile.TarError, UnicodeDecodeError) as exc:
        raise SecretScanError(f"Cannot inspect rootfs archive: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan rootfs tar for credential material and unsafe bootstrap policy.")
    parser.add_argument("--rootfs-tar", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = scan_rootfs(args.rootfs_tar)
    except SecretScanError as exc:
        parser.exit(2, f"ROOTFS_SECRET_SCAN_FAILED: {exc}\n")

    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
