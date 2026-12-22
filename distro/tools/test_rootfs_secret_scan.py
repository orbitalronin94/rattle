import io
import tarfile
import tempfile
import unittest
from pathlib import Path

import scan_rootfs_secrets as scanner
from scan_rootfs_secrets import SecretScanError, scan_rootfs


class RootfsSecretScanTests(unittest.TestCase):
    def make_archive(self, files):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "rootfs.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for name, payload in files.items():
                data = payload if isinstance(payload, bytes) else payload.encode("utf-8")
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        return temp, path

    def clean_files(self):
        return {
            "./etc/shadow": "root:!:20000:0:99999:7:::" + "\n",
            "./etc/passwd": "root:x:0:0:root:/root:/bin/ash\n",
            "./etc/group": "root:x:0:\nwheel:x:10:root\n",
            "./etc/apk/keys/alpine.rsa.pub": "-----BEGIN CERTIFICATE-----\npublic-key-only\n-----END CERTIFICATE-----\n",
            "./usr/bin/ronin-core": b"binary payload",
        }

    def test_truncated_account_database_member_is_rejected(self):
        class Member:
            name = "etc/passwd"
            size = 10

        class Archive:
            @staticmethod
            def extractfile(_member):
                return io.BytesIO(b"short")

        from scan_rootfs_secrets import read_member
        with self.assertRaisesRegex(SecretScanError, "Truncated account database"):
            read_member(Archive(), Member(), 100)

    def test_archive_member_metadata_limit_is_enforced(self):
        files = self.clean_files()
        files["./extra/one"] = "1"
        files["./extra/two"] = "2"
        temp, path = self.make_archive(files)
        original = scanner.MAX_ARCHIVE_MEMBERS
        scanner.MAX_ARCHIVE_MEMBERS = 4
        try:
            with temp, self.assertRaisesRegex(SecretScanError, "member metadata limit"):
                scan_rootfs(path)
        finally:
            scanner.MAX_ARCHIVE_MEMBERS = original

    def test_total_scan_budget_is_enforced(self):
        files = self.clean_files()
        temp, path = self.make_archive(files)
        original = scanner.MAX_ROOTFS_SCAN_BYTES
        scanner.MAX_ROOTFS_SCAN_BYTES = 10
        try:
            with temp, self.assertRaisesRegex(SecretScanError, "8 GiB scan budget"):
                scan_rootfs(path)
        finally:
            scanner.MAX_ROOTFS_SCAN_BYTES = original

    def test_clean_rootfs_passes_and_reports_read_only_result(self):
        temp, path = self.make_archive(self.clean_files())
        with temp:
            result = scan_rootfs(path)
        self.assertTrue(result["passed"])
        self.assertTrue(result["root_account_locked"])
        self.assertTrue(result["doas_policy_absent"])
        self.assertEqual(result["secret_findings"], 0)
        self.assertFalse(result["destructive_operations_performed"])

    def test_oversized_shadow_file_is_rejected(self):
        files = self.clean_files()
        files["./etc/shadow"] = b"root:!:20000:0:99999:7:::\n" + (b"x" * (1024 * 1024))
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_missing_passwd_or_group_database_is_rejected(self):
        for path in ("./etc/passwd", "./etc/group"):
            files = self.clean_files()
            del files[path]
            temp, archive_path = self.make_archive(files)
            with temp, self.subTest(path=path), self.assertRaises(SecretScanError):
                scan_rootfs(archive_path)

    def test_duplicate_root_passwd_record_is_rejected(self):
        files = self.clean_files()
        files["./etc/passwd"] += "root:x:0:0:root:/root:/bin/ash\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "UID-0 alias"):
            scan_rootfs(path)

    def test_second_uid_zero_account_is_rejected(self):
        files = self.clean_files()
        files["./etc/passwd"] += "toor:x:0:0:root:/root:/bin/ash\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "UID-0 alias"):
            scan_rootfs(path)

    def test_duplicate_wheel_group_is_rejected(self):
        files = self.clean_files()
        files["./etc/group"] += "wheel:x:11:other\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Wheel group"):
            scan_rootfs(path)

    def test_wheel_gid_zero_is_rejected(self):
        files = self.clean_files()
        files["./etc/group"] = files["./etc/group"].replace("wheel:x:10:", "wheel:x:0:")
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Wheel group"):
            scan_rootfs(path)

    def test_wheel_gid_overflow_is_rejected(self):
        files = self.clean_files()
        files["./etc/group"] = files["./etc/group"].replace("wheel:x:10:", "wheel:x:4294967296:")
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Wheel group"):
            scan_rootfs(path)

    def test_wheel_gid_alias_is_rejected(self):
        files = self.clean_files()
        files["./etc/group"] += "staff:x:010:other\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Wheel group GID"):
            scan_rootfs(path)

    def test_unicode_digit_wheel_gid_is_rejected_without_uncaught_value_error(self):
        files = self.clean_files()
        files["./etc/group"] = files["./etc/group"].replace("wheel:x:10:", "wheel:x:²:")
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Wheel group"):
            scan_rootfs(path)

    def test_unicode_digit_other_group_gid_is_rejected_cleanly(self):
        files = self.clean_files()
        files["./etc/group"] += "odd:x:²:other\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Malformed /etc/group GID"):
            scan_rootfs(path)

    def test_oversized_group_gid_is_rejected_without_integer_conversion_error(self):
        files = self.clean_files()
        files["./etc/group"] += "odd:x:" + ("9" * 5000) + ":other\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Malformed /etc/group GID"):
            scan_rootfs(path)

    def test_unlocked_root_account_is_rejected(self):
        files = self.clean_files()
        files["./etc/shadow"] = "root:$6$hashed-password:20000:0:99999:7:::" + "\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_private_key_pem_is_rejected(self):
        files = self.clean_files()
        files["./etc/ssl/private/server.key"] = (
            "-----BEGIN PRIVATE KEY-----\nnot-a-real-key\n-----END PRIVATE KEY-----\n"
        )
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_encrypted_pkcs8_private_key_is_rejected(self):
        files = self.clean_files()
        files["./etc/ssl/private/encrypted.key"] = (
            "-----BEGIN ENCRYPTED PRIVATE KEY-----\nnot-a-real-key\n"
            "-----END ENCRYPTED PRIVATE KEY-----\n"
        )
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_github_token_is_rejected(self):
        files = self.clean_files()
        token = "ghp_" + ("a" * 32)
        files["./etc/example.conf"] = "token=" + token + "\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_github_token_crossing_scan_chunk_boundary_is_rejected(self):
        files = self.clean_files()
        token = b"ghp_" + (b"a" * 32)
        files["./etc/large-config.bin"] = (
            b"x" * (1024 * 1024 - 2) + token + b"y" * 128
        )
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_aws_access_key_is_rejected(self):
        files = self.clean_files()
        key = "AKIA" + "1234567890ABCDEF"
        files["./etc/example.conf"] = "aws_access_key_id=" + key + "\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_slack_token_is_rejected(self):
        files = self.clean_files()
        token = "xoxb-" + ("1" * 12) + "-" + ("a" * 16)
        files["./etc/example.conf"] = token + "\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_preinstalled_doas_conf_is_rejected(self):
        files = self.clean_files()
        files["./etc/doas.conf"] = "permit :wheel as root\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_preinstalled_doas_dropin_is_rejected(self):
        files = self.clean_files()
        files["./etc/doas.d/10-admin.conf"] = "permit :wheel as root\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_symlink_etc_ancestor_is_rejected(self):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "rootfs.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            link = tarfile.TarInfo("etc")
            link.type = tarfile.SYMTYPE
            link.linkname = "../../outside"
            archive.addfile(link)
            for name, payload in self.clean_files().items():
                data = payload if isinstance(payload, bytes) else payload.encode("utf-8")
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        with temp, self.assertRaisesRegex(SecretScanError, "shadows protected path ancestor"):
            scan_rootfs(path)

    def test_shadow_symlink_alias_is_rejected(self):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "rootfs.tar.gz"
        with tarfile.open(path, "w:gz") as archive:
            for name, payload in self.clean_files().items():
                data = payload if isinstance(payload, bytes) else payload.encode("utf-8")
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
            alias = tarfile.TarInfo("./etc/shadow")
            alias.type = tarfile.SYMTYPE
            alias.linkname = "./etc/passwd"
            archive.addfile(alias)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_shadow_duplicate_with_dot_path_alias_is_rejected(self):
        files = self.clean_files()
        files["././etc/shadow"] = "root:!:20000:0:99999:7:::" + "\n"
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_absolute_archive_paths_are_rejected(self):
        files = self.clean_files()
        files["/etc/ronin/unsafe.conf"] = "not-secret"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Absolute path"):
            scan_rootfs(path)

    def test_parent_directory_traversal_is_rejected(self):
        files = self.clean_files()
        files["./../../etc/ronin/unsafe.conf"] = "not-secret"
        temp, path = self.make_archive(files)
        with temp, self.assertRaisesRegex(SecretScanError, "Path traversal"):
            scan_rootfs(path)

    def test_missing_shadow_is_rejected(self):
        files = self.clean_files()
        del files["./etc/shadow"]
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_ambiguous_root_entries_are_rejected(self):
        files = self.clean_files()
        files["./etc/shadow"] = (
            "root:!:20000:0:99999:7:::" + "\n"
            + "root:*:20000:0:99999:7:::" + "\n"
        )
        temp, path = self.make_archive(files)
        with temp, self.assertRaises(SecretScanError):
            scan_rootfs(path)

    def test_public_certificate_is_not_mistaken_for_private_key(self):
        temp, path = self.make_archive(self.clean_files())
        with temp:
            result = scan_rootfs(path)
        self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
