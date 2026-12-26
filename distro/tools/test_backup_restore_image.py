from __future__ import annotations

import json
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backup_restore_image import BackupError, backup, restore, verify_backup


class ImageBackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "source.img"
        self.source.write_bytes(b"RATTLE-IMAGE\0" * 8192)
        self.backup_dir = self.root / "backup"

    def tearDown(self):
        self.tmp.cleanup()

    def test_backup_manifest_and_payload_verify(self):
        manifest = backup(self.source, self.backup_dir)
        self.assertEqual(manifest["size_bytes"], self.source.stat().st_size)
        self.assertEqual(verify_backup(self.backup_dir)["sha256"], manifest["sha256"])
        self.assertEqual((self.backup_dir / "disk.img").read_bytes(), self.source.read_bytes())

    def test_restore_creates_new_verified_file(self):
        backup(self.source, self.backup_dir)
        target = self.root / "restored.img"
        result = restore(self.backup_dir, target)
        self.assertTrue(result["verified"])
        self.assertEqual(target.read_bytes(), self.source.read_bytes())

    def test_tampered_payload_fails_closed(self):
        backup(self.source, self.backup_dir)
        with (self.backup_dir / "disk.img").open("ab") as stream:
            stream.write(b"tamper")
        with self.assertRaises(BackupError):
            verify_backup(self.backup_dir)

    def test_manifest_tampering_fails_closed(self):
        backup(self.source, self.backup_dir)
        manifest_path = self.backup_dir / "manifest.json"
        data = json.loads(manifest_path.read_text())
        data["size_bytes"] += 1
        manifest_path.write_text(json.dumps(data))
        with self.assertRaises(BackupError):
            verify_backup(self.backup_dir)

    def test_backup_refuses_existing_destination(self):
        self.backup_dir.mkdir()
        with self.assertRaises(BackupError):
            backup(self.source, self.backup_dir)

    def test_restore_refuses_existing_destination(self):
        backup(self.source, self.backup_dir)
        target = self.root / "existing.img"
        target.write_bytes(b"keep")
        with self.assertRaises(BackupError):
            restore(self.backup_dir, target)
        self.assertEqual(target.read_bytes(), b"keep")

    def test_backup_refuses_device_node(self):
        device = Path("/dev/null")
        if not device.exists():
            self.skipTest("/dev/null is unavailable")
        with self.assertRaises(BackupError):
            backup(device, self.backup_dir)

    def test_backup_refuses_symlink_source(self):
        link = self.root / "source-link.img"
        link.symlink_to(self.source)
        with self.assertRaises(BackupError):
            backup(link, self.backup_dir)

    def test_restore_refuses_symlink_destination(self):
        backup(self.source, self.backup_dir)
        link = self.root / "destination-link.img"
        link.symlink_to(self.source)
        with self.assertRaises(BackupError):
            restore(self.backup_dir, link)

    def test_restore_refuses_tampered_backup(self):
        backup(self.source, self.backup_dir)
        (self.backup_dir / "disk.img").write_bytes(b"corrupt")
        with self.assertRaises(BackupError):
            restore(self.backup_dir, self.root / "bad-restore.img")


if __name__ == "__main__":
    unittest.main()
