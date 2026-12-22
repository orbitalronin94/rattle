import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

import generate_rootfs_sbom as sbom_module

from generate_rootfs_sbom import (
    MAX_APK_DB_BYTES,
    SbomError,
    create_spdx_document,
    parse_apk_installed,
    read_installed_database,
)


APK_DB = """P:alpine-baselayout
V:3.6.8-r0
A:x86_64
L:GPL-2.0-only
T:Alpine base filesystem
U:https://alpinelinux.org/

P:ronin-core
V:0.1.0-r0
A:x86_64
L:MIT
T:RONIN Core runtime
U:https://github.com/orbitalronin94/rattle
"""


class RootfsSbomTests(unittest.TestCase):
    def test_parse_apk_installed_database(self):
        packages = parse_apk_installed(APK_DB)
        self.assertEqual([p["P"] for p in packages], ["alpine-baselayout", "ronin-core"])
        self.assertEqual(packages[1]["V"], "0.1.0-r0")
        self.assertEqual(packages[0]["L"], "GPL-2.0-only")

    def test_repeated_apk_file_ownership_fields_are_ignored(self):
        text = """P:sample
V:1.0-r0
A:x86_64
F:etc
R:sample.conf
F:usr
R:bin/sample
"""
        packages = parse_apk_installed(text)
        self.assertEqual(len(packages), 1)
        self.assertEqual(packages[0]["P"], "sample")

    def test_missing_required_metadata_is_rejected(self):
        with self.assertRaises(SbomError):
            parse_apk_installed("P:broken-package\nA:x86_64\n")

    def test_duplicate_package_names_are_rejected(self):
        duplicate = APK_DB + "\nP:ronin-core\nV:0.1.1-r0\nA:x86_64\n"
        with self.assertRaises(SbomError):
            parse_apk_installed(duplicate)

    def test_spdx_document_contains_package_purls_and_describes_relationships(self):
        packages = parse_apk_installed(APK_DB)
        doc = create_spdx_document(packages, "3.25.1", "abc123", 1760000000, "a" * 64)
        self.assertEqual(doc["spdxVersion"], "SPDX-2.3")
        self.assertEqual(len(doc["packages"]), 2)
        self.assertEqual(len(doc["relationships"]), 2)
        self.assertEqual(doc["packages"][1]["externalRefs"][0]["referenceLocator"],
                         "pkg:apk/alpine/ronin-core@0.1.0-r0?arch=x86_64")
        self.assertEqual(doc["packages"][0]["licenseDeclared"], "NOASSERTION")
        self.assertIn("GPL-2.0-only", doc["packages"][0]["licenseComments"])

    def test_spdx_output_is_deterministic_for_fixed_inputs(self):
        packages = parse_apk_installed(APK_DB)
        first = create_spdx_document(packages, "3.25.1", "abc123", 1760000000, "a" * 64)
        second = create_spdx_document(packages, "3.25.1", "abc123", 1760000000, "a" * 64)
        self.assertEqual(
            json.dumps(first, sort_keys=True),
            json.dumps(second, sort_keys=True),
        )
        self.assertNotEqual(
            first["documentNamespace"],
            create_spdx_document(packages, "3.25.1", "def456", 1760000000, "a" * 64)["documentNamespace"],
        )

    def test_truncated_installed_database_member_is_rejected(self):
        class Member:
            name = "lib/apk/db/installed"
            size = 10

        class Archive:
            @staticmethod
            def extractfile(_member):
                return io.BytesIO(b"short")

        from generate_rootfs_sbom import read_bounded_member
        with self.assertRaisesRegex(SbomError, "truncated"):
            read_bounded_member(Archive(), Member(), 100)

    def test_read_installed_database_from_rootfs_tar(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "rootfs.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                payload = APK_DB.encode("utf-8")
                info = tarfile.TarInfo("./lib/apk/db/installed")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            self.assertEqual(read_installed_database(archive_path), APK_DB)

    def test_archive_member_metadata_limit_is_enforced(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "too-many-members.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                payload = APK_DB.encode("utf-8")
                installed = tarfile.TarInfo("./lib/apk/db/installed")
                installed.size = len(payload)
                archive.addfile(installed, io.BytesIO(payload))
                for index in range(4):
                    extra = tarfile.TarInfo(f"./metadata/{index}")
                    extra.size = 0
                    archive.addfile(extra)
            original_limit = sbom_module.MAX_ARCHIVE_MEMBERS
            sbom_module.MAX_ARCHIVE_MEMBERS = 4
            try:
                with self.assertRaisesRegex(SbomError, "member metadata limit"):
                    read_installed_database(archive_path)
            finally:
                sbom_module.MAX_ARCHIVE_MEMBERS = original_limit

    def test_oversized_installed_database_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "oversized.tar.gz"
            payload = b"x" * (MAX_APK_DB_BYTES + 1)
            with tarfile.open(archive_path, "w:gz") as archive:
                info = tarfile.TarInfo("./lib/apk/db/installed")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            with self.assertRaisesRegex(SbomError, "oversized or invalid"):
                read_installed_database(archive_path)

    def test_absolute_installed_database_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "absolute.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                payload = APK_DB.encode("utf-8")
                info = tarfile.TarInfo("/lib/apk/db/installed")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            with self.assertRaisesRegex(SbomError, "Absolute path"):
                read_installed_database(archive_path)

    def test_traversal_member_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "traversal.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                payload = APK_DB.encode("utf-8")
                info = tarfile.TarInfo("./lib/apk/db/installed")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
                unsafe = b"unexpected"
                info = tarfile.TarInfo("./../../outside")
                info.size = len(unsafe)
                archive.addfile(info, io.BytesIO(unsafe))
            with self.assertRaisesRegex(SbomError, "Path traversal"):
                read_installed_database(archive_path)

    def test_duplicate_normalized_installed_database_alias_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "duplicate.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                for name in ("./lib/apk/db/installed", "././lib/apk/db/installed"):
                    payload = APK_DB.encode("utf-8")
                    info = tarfile.TarInfo(name)
                    info.size = len(payload)
                    archive.addfile(info, io.BytesIO(payload))
            with self.assertRaisesRegex(SbomError, "exactly one regular"):
                read_installed_database(archive_path)

    def test_missing_or_ambiguous_installed_database_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            archive_path = Path(temp) / "empty.tar.gz"
            with tarfile.open(archive_path, "w:gz"):
                pass
            with self.assertRaises(SbomError):
                read_installed_database(archive_path)

    def test_invalid_rootfs_digest_is_rejected(self):
        packages = parse_apk_installed(APK_DB)
        with self.assertRaises(SbomError):
            create_spdx_document(packages, "3.25.1", "abc123", 1760000000, "not-a-digest")

    def test_out_of_range_source_epoch_is_rejected_without_traceback(self):
        packages = parse_apk_installed(APK_DB)
        with self.assertRaisesRegex(SbomError, "outside the supported UTC timestamp range"):
            create_spdx_document(packages, "3.25.1", "abc123", 10**30, "a" * 64)

    def test_invalid_metadata_is_not_silently_emitted(self):
        packages = parse_apk_installed(APK_DB)
        with self.assertRaises(SbomError):
            create_spdx_document(packages, "3.25.1", "", 1760000000, "a" * 64)
        with self.assertRaises(SbomError):
            create_spdx_document(packages, "3.25.1", "abc123", -1, "a" * 64)


if __name__ == "__main__":
    unittest.main()
