import json
import tempfile
import unittest
from pathlib import Path

from rattle_disk_inventory import build_inventory, collect_mountinfo_namespaces, parse_mountinfo, render_text


class DiskInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.sys_block = self.root / "sys" / "block"
        self.sys_block.mkdir(parents=True)
        self.mountinfo = self.root / "proc" / "mountinfo"
        self.mountinfo.parent.mkdir(parents=True)
        self.swaps = self.root / "proc" / "swaps"

        self._disk("sda", "8:0", 2_000_000, "System disk", "SYS-001")
        self._partition("sda", "sda1", "8:1", 524_288, 2048, 1)
        self._partition("sda", "sda2", "8:2", 1_475_712, 526_336, 2)

        self._disk("sdb", "8:16", 4_000_000, "Data disk", "DATA-002")
        self._partition("sdb", "sdb1", "8:17", 3_000_000, 2048, 1)
        self._partition("sdb", "sdb2", "8:18", 1_000_000, 3_002_048, 2)

        # A device-mapper root backed by sda2 must resolve to physical disk sda.
        dm = self.sys_block / "dm-0"
        dm.mkdir()
        self._write(dm / "dev", "253:0")
        self._write(dm / "size", "1475712")
        self._write(dm / "ro", "0")
        self._write(dm / "removable", "0")
        (dm / "slaves").mkdir()
        (dm / "slaves" / "sda2").symlink_to(self.sys_block / "sda" / "sda2")
        (self.sys_block / "sda" / "sda2" / "holders" / "dm-0").symlink_to(dm)

        self.mountinfo.write_text(
            "36 25 253:0 / / rw,relatime - ext4 /dev/dm-0 rw\n"
            "37 25 8:1 / /boot/efi rw,relatime - vfat /dev/sda1 rw\n"
            "38 25 8:17 / /mnt/data rw,relatime - ext4 /dev/sdb1 rw\n",
            encoding="utf-8",
        )
        self.swaps.write_text(
            "Filename Type Size Used Priority\n/dev/sdb2 partition 1024 0 -2\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def _write(path, value):
        path.write_text(str(value), encoding="utf-8")

    def _disk(self, name, dev, sectors, model, serial):
        node = self.sys_block / name
        node.mkdir()
        self._write(node / "dev", dev)
        self._write(node / "size", sectors)
        self._write(node / "ro", "0")
        self._write(node / "removable", "0")
        device = node / "device"
        device.mkdir()
        self._write(device / "model", model)
        self._write(device / "vendor", "TEST")
        self._write(device / "serial", serial)
        self._write(device / "wwid", f"wwn-{serial}")
        self._write(device / "transport", "virtio")
        (node / "holders").mkdir()
        return node

    def _partition(self, disk, name, dev, sectors, start, number):
        node = self.sys_block / disk / name
        node.mkdir()
        self._write(node / "dev", dev)
        self._write(node / "size", sectors)
        self._write(node / "ro", "0")
        self._write(node / "removable", "0")
        self._write(node / "partition", number)
        self._write(node / "start", start)
        (node / "holders").mkdir()
        return node

    def test_mount_inventory_includes_mounts_from_other_namespaces(self):
        proc_root = self.root / "all-proc"
        first = proc_root / "101"
        second = proc_root / "102"
        for process in (first, second):
            (process / "ns").mkdir(parents=True)
            (process / "ns" / "mnt").write_text("namespace", encoding="utf-8")
        first_mounts = self.mountinfo.read_text(encoding="utf-8")
        (first / "mountinfo").write_text(first_mounts, encoding="utf-8")
        (second / "mountinfo").write_text(
            "36 25 253:0 / / rw,relatime - ext4 /dev/dm-0 rw\\n"
            "39 25 8:17 / /srv/foreign rw,relatime - ext4 /dev/sdb1 rw\\n",
            encoding="utf-8",
        )

        result = build_inventory(self.sys_block, self.mountinfo, self.swaps, proc_root)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertTrue(result["mount_namespace_inventory_complete"])
        self.assertEqual(result["mount_namespace_count"], 2)
        self.assertTrue(by_name["sdb"]["mounted"])
        self.assertIn("/srv/foreign", by_name["sdb"]["partitions"][0]["mountpoints"])

    def test_incomplete_mount_namespace_scan_fails_closed(self):
        proc_root = self.root / "incomplete-proc"
        process = proc_root / "103"
        (process / "ns").mkdir(parents=True)
        (process / "ns" / "mnt").write_text("namespace", encoding="utf-8")
        (process / "mountinfo").write_text("malformed mountinfo\\n", encoding="utf-8")

        result = build_inventory(self.sys_block, self.mountinfo, self.swaps, proc_root)
        self.assertFalse(result["mount_namespace_inventory_complete"])
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(result["boot_backing_resolved"])

    def test_unreadable_swap_table_fails_closed(self):
        self.swaps.unlink()
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["swap_backing_resolved"])

    def test_empty_or_malformed_swap_table_fails_closed(self):
        for content in (
            "",
            "Filename Type Size Used\n",
            "bad header\n",
            "Filename Type Size Used Priority\n/swapfile file nope 0 -2\n",
            "Filename Type Size Used Priority\n/dev/sdb1 partition 1024 invalid 0\n",
        ):
            with self.subTest(content=content):
                self.swaps.write_text(content, encoding="utf-8")
                result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
                self.assertFalse(result["swap_backing_resolved"])

    def test_missing_or_malformed_sysfs_safety_flags_remain_unknown(self):
        target = self.sys_block / "sdb"
        (target / "ro").unlink()
        self._write(target / "removable", "2")
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertIsNone(by_name["sdb"]["read_only"])
        self.assertIsNone(by_name["sdb"]["removable"])
        rendered = render_text(result)
        self.assertIn("READ-ONLY-UNKNOWN", rendered)
        self.assertIn("REMOVABLE-UNKNOWN", rendered)

    def test_sysfs_safety_flags_accept_only_exact_zero_or_one(self):
        target = self.sys_block / "sdb"
        self._write(target / "ro", "1")
        self._write(target / "removable", "0")
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertIs(by_name["sdb"]["read_only"], True)
        self.assertIs(by_name["sdb"]["removable"], False)

    def test_inventory_maps_root_and_boot_to_physical_disk(self):
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["mount_namespace_inventory_complete"])
        by_name = {item["name"]: item for item in result["devices"]}

        self.assertTrue(result["read_only"])
        self.assertFalse(result["destructive_operations_performed"])
        self.assertTrue(result["root_backing_resolved"])
        self.assertTrue(result["boot_backing_resolved"])
        self.assertTrue(by_name["sda"]["backs_root"])
        self.assertTrue(by_name["sda"]["backs_boot"])
        self.assertEqual(by_name["sda"]["wwid"], "wwn-SYS-001")
        self.assertFalse(by_name["sdb"]["backs_root"])
        self.assertFalse(by_name["sdb"]["backs_boot"])

    def test_mountpoints_and_swap_are_attached_to_partitions(self):
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        sda_parts = {part["name"]: part for part in by_name["sda"]["partitions"]}
        sdb_parts = {part["name"]: part for part in by_name["sdb"]["partitions"]}

        self.assertIn("/boot/efi", sda_parts["sda1"]["mountpoints"])
        self.assertIn("/mnt/data", sdb_parts["sdb1"]["mountpoints"])
        self.assertTrue(sdb_parts["sdb2"]["active_swap"])
        self.assertTrue(by_name["sdb"]["has_active_swap"])
        self.assertTrue(by_name["sdb"]["mounted"])

    def test_swap_file_marks_the_filesystem_backing_disk(self):
        self.swaps.write_text(
            "Filename Type Size Used Priority\n/swapfile file 1024 0 -2\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}

        self.assertTrue(result["swap_backing_resolved"])
        self.assertNotIn("dm-0", by_name)
        self.assertTrue(by_name["sda"]["has_active_swap"])

    def test_swap_file_on_data_mount_marks_data_disk(self):
        self.swaps.write_text(
            "Filename Type Size Used Priority\n/mnt/data/swapfile file 1024 0 -2\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}

        self.assertTrue(result["swap_backing_resolved"])
        self.assertTrue(by_name["sdb"]["has_active_swap"])

    def test_root_backing_is_unresolved_for_overlay_or_unknown_device(self):
        self.mountinfo.write_text(
            "36 25 0:99 / / rw,relatime - overlay overlay rw\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(any(d["backs_root"] for d in result["devices"]))

    def test_btrfs_root_fails_closed_even_when_mountinfo_names_one_device(self):
        self.mountinfo.write_text(
            "36 25 8:2 / / rw,relatime - btrfs /dev/sda2 rw\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(any(d["backs_root"] for d in result["devices"]))

    def test_unsupported_boot_filesystem_fails_closed(self):
        self.mountinfo.write_text(
            "36 25 253:0 / / rw,relatime - ext4 /dev/dm-0 rw\n"
            "37 25 8:1 / /boot/efi rw,relatime - btrfs /dev/sda1 rw\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["boot_backing_resolved"])

    def test_swap_file_on_multidevice_filesystem_fails_closed(self):
        self.mountinfo.write_text(
            "36 25 8:2 / / rw,relatime - btrfs /dev/sda2 rw\n",
            encoding="utf-8",
        )
        self.swaps.write_text(
            "Filename Type Size Used Priority\n/swapfile file 1024 0 -2\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["swap_backing_resolved"])

    def test_unmounted_disk_with_a_stacked_device_holder_is_reported(self):
        part = self.sys_block / "sdb" / "sdb2"
        (part / "holders" / "dm-9").symlink_to(self.sys_block / "dm-0")
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertTrue(by_name["sdb"]["holders_resolved"])
        self.assertTrue(by_name["sdb"]["has_holders"])
        sdb_parts = {item["name"]: item for item in by_name["sdb"]["partitions"]}
        self.assertEqual(sdb_parts["sdb2"]["holders"], ["dm-9"])

    def test_virtual_device_mapper_is_not_an_install_target(self):
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertNotIn("dm-0", by_name)
        self.assertTrue(by_name["sda"]["backs_root"])

    def test_partition_on_virtual_device_resolves_to_physical_backing(self):
        dm = self.sys_block / "dm-1"
        dm.mkdir()
        self._write(dm / "dev", "253:1")
        self._write(dm / "size", "1475712")
        self._write(dm / "ro", "0")
        self._write(dm / "removable", "0")
        (dm / "slaves").mkdir()
        (dm / "slaves" / "sda2").symlink_to(self.sys_block / "sda" / "sda2")
        part = dm / "dm-1p1"
        part.mkdir()
        self._write(part / "dev", "253:2")
        self._write(part / "size", "1475000")
        self._write(part / "ro", "0")
        self._write(part / "removable", "0")
        self._write(part / "partition", "1")
        self._write(part / "start", "2048")
        self.mountinfo.write_text(
            "36 25 253:2 / / rw,relatime - ext4 /dev/dm-1p1 rw\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        by_name = {item["name"]: item for item in result["devices"]}
        self.assertTrue(result["root_backing_resolved"])
        self.assertTrue(by_name["sda"]["backs_root"])
        self.assertNotIn("dm-1", by_name)

    def test_loop_device_is_not_mistaken_for_a_physical_root_disk(self):
        loop = self.sys_block / "loop0"
        loop.mkdir()
        self._write(loop / "dev", "7:0")
        self._write(loop / "size", "100")
        self._write(loop / "ro", "0")
        self._write(loop / "removable", "0")
        self.mountinfo.write_text(
            "36 25 7:0 / / rw,relatime - ext4 /dev/loop0 rw\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])

    def test_unreadable_swaps_fails_closed_without_crashing(self):
        self.swaps.unlink()
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["swap_backing_resolved"])
        self.assertTrue(result["read_only"])

    def test_unreadable_mountinfo_fails_closed_for_root_and_boot(self):
        self.mountinfo.unlink()
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(result["boot_backing_resolved"])

    def test_empty_mountinfo_fails_closed_for_root_and_boot(self):
        self.mountinfo.write_text("", encoding="utf-8")
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(result["boot_backing_resolved"])

    def test_malformed_mountinfo_fails_closed_for_root_and_boot(self):
        self.mountinfo.write_text(
            "36 25 malformed-device-id / / rw,relatime - ext4 /dev/sda2 rw\\n",
            encoding="utf-8",
        )
        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        self.assertFalse(result["root_backing_resolved"])
        self.assertFalse(result["boot_backing_resolved"])

    def test_mountinfo_unescapes_spaces_and_text_output_is_explicitly_read_only(self):
        self.mountinfo.write_text(
            "36 25 8:17 / /mnt/data\\040drive rw,relatime - ext4 /dev/sdb1 rw\n",
            encoding="utf-8",
        )
        mounts = parse_mountinfo(self.mountinfo)
        self.assertEqual(mounts[0]["mountpoint"], "/mnt/data drive")

        result = build_inventory(self.sys_block, self.mountinfo, self.swaps)
        rendered = render_text(result)
        self.assertIn("No target selected", rendered)
        self.assertIn("No disk writes", rendered)
        self.assertIn("Rattle Ronin read-only disk inventory", rendered)


if __name__ == "__main__":
    unittest.main()
