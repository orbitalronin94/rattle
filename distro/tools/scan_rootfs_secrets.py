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
SCAN_CHUNK_BYTES = 1024 * 1024
SECRET_OVERLAP_BYTES = 512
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


def normalized_member_path(name: str) -> str:
    # Canonicalize harmless tar spellings, but reject paths that can escape
    # the rootfs when a downstream consumer extracts the archive.
    if name.startswith("/"):
        raise SecretScanError(f"Absolute path in rootfs archive: {name}.")
    normalized = posixpath.normpath(name)
    if normalized == ".." or normalized.startswith("../"):
        raise SecretScanError(f"Path traversal in rootfs archive: {name}.")
    return normalized


def read_member(archive: tarfile.TarFile, member: tarfile.TarInfo) -> bytes:
    if member.size < 0 or member.size > MAX_SHADOW_BYTES:
        raise SecretScanError(f"Invalid or oversized /etc/shadow member ({member.size} bytes).")
    stream: BinaryIO | None = archive.extractfile(member)
    if stream is None:
        raise SecretScanError(f"Cannot read rootfs member {member.name}.")
    with stream:
        return stream.read(MAX_SHADOW_BYTES + 1)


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
    with stream:
        while True:
            chunk = stream.read(SCAN_CHUNK_BYTES)
            if not chunk:
                break
            window = overlap + chunk
            for kind, pattern in SECRET_PATTERNS.items():
                if pattern.search(window):
                    found.add(kind)
            overlap = window[-overlap_size:] if overlap_size else b""
    return sorted(found)


def scan_rootfs(rootfs_tar: Path) -> dict[str, Any]:
    try:
        with tarfile.open(rootfs_tar, "r:gz") as archive:
            members = archive.getmembers()
            shadow_entries = [
                m for m in members if normalized_member_path(m.name) == "etc/shadow"
            ]
            if len(shadow_entries) != 1 or not shadow_entries[0].isfile():
                raise SecretScanError("Rootfs must contain exactly one regular /etc/shadow file and no shadow aliases.")
            shadow = read_member(archive, shadow_entries[0]).decode("utf-8", errors="strict")
            root_entries = [line.split(":") for line in shadow.splitlines() if line.startswith("root:")]
            if len(root_entries) != 1 or len(root_entries[0]) < 2:
                raise SecretScanError("Root account entry is missing or ambiguous in /etc/shadow.")
            root_hash = root_entries[0][1]
            if not root_hash.startswith(("!", "*")):
                raise SecretScanError("Root account is not locked.")

            doas_policy = [
                normalized_member_path(m.name)
                for m in members
                if normalized_member_path(m.name) == "etc/doas.conf"
                or normalized_member_path(m.name).startswith("etc/doas.d")
            ]
            if doas_policy:
                raise SecretScanError(
                    "Bootstrap rootfs must not ship a doas policy before C2 first-boot provisioning."
                )

            scanned_files = 0
            findings: list[dict[str, str]] = []
            for member in members:
                if not member.isfile():
                    continue
                scanned_files += 1
                for kind in member_contains_secret(archive, member):
                    findings.append({"type": kind, "path": normalized_member_path(member.name)})
            if findings:
                kinds = ", ".join(sorted({item["type"] for item in findings}))
                raise SecretScanError(f"Credential material detected in rootfs ({kinds}).")

            return {
                "schema": "rattle-ronin-rootfs-secret-scan-v1",
                "passed": True,
                "root_account_locked": True,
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
