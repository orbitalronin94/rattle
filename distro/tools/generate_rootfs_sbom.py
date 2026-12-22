#!/usr/bin/env python3
"""Create a deterministic SPDX 2.3 SBOM from an Alpine rootfs tar archive."""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

MAX_APK_DB_BYTES = 16 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 100_000


class SbomError(ValueError):
    """Raised when the APK installed database cannot be represented safely."""


def parse_apk_installed(text: str) -> list[dict[str, str]]:
    packages: list[dict[str, str]] = []
    current: dict[str, str] = {}

    def finish() -> None:
        if not current:
            return
        for field in ("P", "V", "A"):
            if not current.get(field):
                raise SbomError(f"APK package record is missing required field {field}.")
        packages.append(dict(current))
        current.clear()

    for line in text.splitlines() + [""]:
        if not line:
            finish()
            continue
        key, separator, value = line.partition(":")
        if not separator or len(key) != 1:
            continue
        # APK's installed database can repeat ownership/checksum fields (F/R/etc.).
        # Only the single-valued package metadata used by this SBOM is retained.
        if key in {"P", "V", "A", "L", "T", "U"}:
            if key in current:
                raise SbomError(f"Duplicate APK package metadata field {key}.")
            current[key] = value.strip()

    packages.sort(key=lambda item: (item["P"], item["V"], item["A"]))
    names = [item["P"] for item in packages]
    if len(names) != len(set(names)):
        raise SbomError("Duplicate package names in APK installed database.")
    if not packages:
        raise SbomError("APK installed database contains no package records.")
    return packages


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()




def bounded_archive_members(archive: tarfile.TarFile) -> list[tarfile.TarInfo]:
    """Read archive headers incrementally with a hard metadata-count limit."""
    members: list[tarfile.TarInfo] = []
    while True:
        member = archive.next()
        if member is None:
            return members
        members.append(member)
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise SbomError(
                f"Rootfs archive exceeds the {MAX_ARCHIVE_MEMBERS}-member metadata limit."
            )

def normalized_member_path(name: str) -> str:
    if name.startswith("/"):
        raise SbomError(f"Absolute path in rootfs archive: {name}.")
    normalized = posixpath.normpath(name)
    if normalized == ".." or normalized.startswith("../"):
        raise SbomError(f"Path traversal in rootfs archive: {name}.")
    return normalized


def read_bounded_member(
    archive: tarfile.TarFile,
    member: tarfile.TarInfo,
    max_bytes: int,
) -> bytes:
    if member.size < 0 or member.size > max_bytes:
        raise SbomError(
            f"APK installed database is oversized or invalid ({member.size} bytes)."
        )
    stream = archive.extractfile(member)
    if stream is None:
        raise SbomError("Could not read APK installed database from rootfs archive.")
    with stream:
        payload = stream.read(max_bytes + 1)
    if len(payload) != member.size:
        raise SbomError("APK installed database member is truncated.")
    if len(payload) > max_bytes:
        raise SbomError("APK installed database exceeds the configured size limit.")
    return payload


def read_installed_database(rootfs_tar: Path) -> str:
    try:
        with tarfile.open(rootfs_tar, "r:gz") as archive:
            members = bounded_archive_members(archive)
            normalized = [(member, normalized_member_path(member.name)) for member in members]
            candidates = [
                member for member, path in normalized
                if path == "lib/apk/db/installed"
            ]
            if len(candidates) != 1 or not candidates[0].isfile():
                raise SbomError("Rootfs archive must contain exactly one regular lib/apk/db/installed file.")
            payload = read_bounded_member(archive, candidates[0], MAX_APK_DB_BYTES)
            return payload.decode("utf-8", errors="strict")
    except (OSError, tarfile.TarError, UnicodeDecodeError) as exc:
        raise SbomError(f"Cannot read rootfs archive: {exc}") from exc

def create_spdx_document(
    packages: list[dict[str, str]],
    alpine_release: str,
    source_commit: str,
    source_epoch: int,
    rootfs_sha256: str,
) -> dict[str, Any]:
    if not alpine_release.strip():
        raise SbomError("Alpine release must be supplied.")
    if not source_commit.strip():
        raise SbomError("Source commit must be supplied.")
    if source_epoch < 0:
        raise SbomError("Source epoch must be non-negative.")
    if len(rootfs_sha256) != 64 or any(ch not in "0123456789abcdef" for ch in rootfs_sha256.lower()):
        raise SbomError("Rootfs artifact SHA-256 must be 64 hexadecimal characters.")

    package_projection = [
        {key: package.get(key, "") for key in ("P", "V", "A", "L", "T", "U")}
        for package in packages
    ]
    canonical = json.dumps(
        {
            "alpine_release": alpine_release,
            "source_commit": source_commit,
            "rootfs_sha256": rootfs_sha256.lower(),
            "packages": package_projection,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    namespace_hash = hashlib.sha256(canonical).hexdigest()
    try:
        created = datetime.fromtimestamp(source_epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError) as exc:
        raise SbomError("Source epoch is outside the supported UTC timestamp range.") from exc

    spdx_packages: list[dict[str, Any]] = []
    relationships: list[dict[str, str]] = []
    for index, package in enumerate(packages, start=1):
        name, version, arch = package["P"], package["V"], package["A"]
        package_id = f"SPDXRef-Package-{index}"
        purl = f"pkg:apk/alpine/{quote(name, safe='-._')}@{quote(version, safe='-._')}?arch={quote(arch, safe='-._')}"
        record: dict[str, Any] = {
            "name": name,
            "SPDXID": package_id,
            "versionInfo": version,
            "downloadLocation": "NOASSERTION",
            "filesAnalyzed": False,
            "licenseConcluded": "NOASSERTION",
            "licenseDeclared": "NOASSERTION",
            "copyrightText": "NOASSERTION",
            "externalRefs": [
                {
                    "referenceCategory": "PACKAGE-MANAGER",
                    "referenceType": "purl",
                    "referenceLocator": purl,
                }
            ],
            "sourceInfo": f"Installed Alpine package; architecture={arch}.",
        }
        if package.get("L"):
            record["licenseComments"] = (
                "Raw license metadata from Alpine APK installed database: " + package["L"]
            )
        if package.get("T"):
            record["summary"] = package["T"]
        if package.get("U"):
            record["homepage"] = package["U"]
        spdx_packages.append(record)
        relationships.append(
            {
                "spdxElementId": "SPDXRef-DOCUMENT",
                "relationshipType": "DESCRIBES",
                "relatedSpdxElement": package_id,
            }
        )

    return {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": f"Rattle Ronin Alpine {alpine_release} rootfs",
        "documentNamespace": f"https://spdx.org/spdxdocs/rattle-ronin-rootfs-{namespace_hash}",
        "creationInfo": {
            "creators": ["Tool: rattle-ronin-sbom/0.1.0"],
            "created": created,
        },
        "comment": (
            "Package inventory extracted from /lib/apk/db/installed inside the built rootfs. "
            f"Alpine release: {alpine_release}; source commit: {source_commit}; "
            f"rootfs archive SHA-256: {rootfs_sha256.lower()}. "
            "Package license expressions are reported as NOASSERTION; raw APK license strings "
            "are retained in licenseComments and are not silently reinterpreted as SPDX expressions."
        ),
        "packages": spdx_packages,
        "relationships": relationships,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic SPDX 2.3 SBOM for Rattle Ronin rootfs.")
    parser.add_argument("--rootfs-tar", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--alpine-release", required=True)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--source-epoch", required=True, type=int)
    args = parser.parse_args()

    try:
        installed = read_installed_database(args.rootfs_tar)
        packages = parse_apk_installed(installed)
        rootfs_digest = sha256_file(args.rootfs_tar)
        document = create_spdx_document(
            packages,
            args.alpine_release,
            args.source_commit,
            args.source_epoch,
            rootfs_digest,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (OSError, SbomError) as exc:
        parser.exit(2, f"SBOM_GENERATION_FAILED: {exc}\n")

    print(f"SBOM_OK packages={len(document['packages'])} spdx=2.3 output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
