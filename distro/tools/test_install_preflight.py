import unittest

from rattle_install_preflight import (
    DEFAULT_MINIMUM_SIZE_BYTES,
    ESP_SIZE_BYTES,
    GIB,
    GPT_BACKUP_RESERVE_BYTES,
    MIB,
    PreflightError,
    build_install_plan,
    positive_finite_gib,
    revalidate_install_plan,
)


def sample_inventory():
    return {
        "schema": "rattle-ronin-readonly-disk-inventory-v1",
        "read_only": True,
        "destructive_operations_performed": False,
        "mount_namespace_inventory_complete": True,
        "mount_namespace_count": 1,
        "root_backing_resolved": True,
        "boot_backing_resolved": True,
        "swap_backing_resolved": True,
        "devices": [
            {
                "name": "vda",
                "path": "/dev/vda",
                "size_bytes": 8 * 1024 ** 3,
                "read_only": False,
                "removable": False,
                "model": "Virtual system disk",
                "serial": "SYS-001",
                "wwid": None,
                "transport": "virtio",
                "mountpoints": [],
                "active_swap": False,
                "backs_root": True,
                "backs_boot": True,
                "mounted": True,
                "has_active_swap": False,
                "holders_resolved": True,
                "holders": [],
                "has_holders": False,
                "partitions": [],
            },
            {
                "name": "vdb",
                "path": "/dev/vdb",
                "major_minor": "8:16",
                "size_bytes": 16 * 1024 ** 3,
                "read_only": False,
                "removable": False,
                "model": "Virtual target disk",
                "serial": "TARGET-002",
                "wwid": None,
                "transport": "virtio",
                "mountpoints": [],
                "active_swap": False,
                "backs_root": False,
                "backs_boot": False,
                "mounted": False,
                "has_active_swap": False,
                "holders_resolved": True,
                "holders": [],
                "has_holders": False,
                "partitions": [],
            },
        ],
    }


class InstallPreflightTests(unittest.TestCase):
    def test_incomplete_or_missing_mount_namespace_inventory_is_refused(self):
        for value in (False, None):
            inventory = sample_inventory()
            inventory["mount_namespace_inventory_complete"] = value
            with self.subTest(value=value), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

        inventory = sample_inventory()
        del inventory["mount_namespace_inventory_complete"]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

        for value in (0, -1, True, None, "1"):
            inventory = sample_inventory()
            inventory["mount_namespace_count"] = value
            with self.subTest(count=value), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_revalidation_accepts_unchanged_target_as_plan_only(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        result = revalidate_install_plan(original, sample_inventory())
        self.assertTrue(result["read_only"])
        self.assertFalse(result["writes_authorized"])
        self.assertFalse(result["destructive_operations_performed"])
        self.assertTrue(result["identity_unchanged"])
        self.assertEqual(result["target_confirmation_token"], original["target_confirmation_token"])

    def test_revalidation_rejects_changed_device_identity(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        fresh = sample_inventory()
        fresh["devices"][1]["serial"] = "REPLACED-DEVICE"
        with self.assertRaises(PreflightError):
            revalidate_install_plan(original, fresh)

    def test_revalidation_rejects_target_mounted_after_plan(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        fresh = sample_inventory()
        fresh["devices"][1]["mounted"] = True
        fresh["devices"][1]["mountpoints"] = ["/mnt/new-use"]
        with self.assertRaises(PreflightError):
            revalidate_install_plan(original, fresh)

    def test_revalidation_rejects_new_partition_after_plan(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        fresh = sample_inventory()
        fresh["devices"][1]["partitions"] = [{
            "path": "/dev/vdb1",
            "major_minor": "8:17",
            "size_bytes": 8 * 1024 ** 3,
            "partition_number": 1,
            "start_sector": 2048,
            "mountpoints": [],
            "active_swap": False,
            "holders_resolved": True,
            "holders": [],
        }]
        with self.assertRaises(PreflightError):
            revalidate_install_plan(original, fresh)

    def test_partition_identity_rejects_zero_or_missing_start_sector(self):
        for start in (0, None):
            inventory = sample_inventory()
            inventory["devices"][1]["partitions"] = [{
                "path": "/dev/vdb1", "major_minor": "8:17", "size_bytes": 1024 * MIB,
                "partition_number": 1, "start_sector": start,
                "mountpoints": [], "active_swap": False,
                "holders_resolved": True, "holders": [],
            }]
            with self.subTest(start=start), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_partition_identity_rejects_duplicate_partition_numbers(self):
        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {
                "path": "/dev/vdb1", "major_minor": "8:17", "size_bytes": 1024 * MIB,
                "partition_number": 1, "start_sector": 2048,
                "mountpoints": [], "active_swap": False,
                "holders_resolved": True, "holders": [],
            },
            {
                "path": "/dev/vdb2", "major_minor": "8:18", "size_bytes": 1024 * MIB,
                "partition_number": 1, "start_sector": 4096,
                "mountpoints": [], "active_swap": False,
                "holders_resolved": True, "holders": [],
            },
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_revalidation_rejects_changed_device_node_or_removable_state(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        for field, value in (("major_minor", "8:32"), ("removable", True)):
            fresh = sample_inventory()
            fresh["devices"][1][field] = value
            with self.subTest(field=field), self.assertRaises(PreflightError):
                revalidate_install_plan(original, fresh)

    def test_revalidation_rejects_tampered_plan_or_confirmation_token(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        tampered = dict(original)
        tampered["target_confirmation_token"] = "000000000000"
        with self.assertRaises(PreflightError):
            revalidate_install_plan(tampered, sample_inventory())

        tampered = dict(original)
        tampered["writes_authorized"] = True
        with self.assertRaises(PreflightError):
            revalidate_install_plan(tampered, sample_inventory())

    def test_revalidation_rejects_incomplete_fresh_namespace_inventory(self):
        original = build_install_plan(sample_inventory(), "/dev/vdb")
        fresh = sample_inventory()
        fresh["mount_namespace_inventory_complete"] = False
        with self.assertRaises(PreflightError):
            revalidate_install_plan(original, fresh)

    def test_valid_target_returns_plan_only_and_exact_layout(self):
        plan = build_install_plan(sample_inventory(), "/dev/vdb")
        self.assertEqual(plan["status"], "PLAN_ONLY_REQUIRES_OPERATOR_CONFIRMATION")
        self.assertTrue(plan["read_only"])
        self.assertFalse(plan["writes_authorized"])
        self.assertFalse(plan["destructive_operations_performed"])
        self.assertEqual(plan["proposed_partition_table"], "GPT")
        self.assertEqual(plan["proposed_partitions"][0]["size_bytes"], ESP_SIZE_BYTES)
        esp, root = plan["proposed_partitions"]
        self.assertEqual(esp["start_offset_bytes"], MIB)
        self.assertEqual(esp["end_offset_exclusive_bytes"], root["start_offset_bytes"])
        self.assertEqual(root["end_offset_exclusive_bytes"] % MIB, 0)
        self.assertEqual(root["size_bytes"], root["end_offset_exclusive_bytes"] - root["start_offset_bytes"])
        self.assertLessEqual(
            root["end_offset_exclusive_bytes"],
            16 * 1024 ** 3 - GPT_BACKUP_RESERVE_BYTES,
        )
        self.assertGreaterEqual(root["size_bytes"], 3 * GIB)
        self.assertEqual(plan["target"]["serial"] if "serial" in plan["target"] else plan["target"]["stable_id"], "TARGET-002")

    def test_confirmation_token_is_deterministic_for_same_identity(self):
        inventory = sample_inventory()
        first = build_install_plan(inventory, "/dev/vdb")
        second = build_install_plan(inventory, "/dev/vdb")
        self.assertEqual(first["target_confirmation_token"], second["target_confirmation_token"])

    def test_confirmation_token_changes_when_device_identity_changes(self):
        inventory = sample_inventory()
        first = build_install_plan(inventory, "/dev/vdb")
        inventory["devices"][1]["serial"] = "REPLACED-DEVICE"
        second = build_install_plan(inventory, "/dev/vdb")
        self.assertNotEqual(first["target_confirmation_token"], second["target_confirmation_token"])

    def test_wwid_is_preferred_over_serial(self):
        inventory = sample_inventory()
        inventory["devices"][1]["wwid"] = "wwn-0x5000abc"
        plan = build_install_plan(inventory, "/dev/vdb")
        self.assertEqual(plan["target"]["stable_id_type"], "wwid")
        self.assertEqual(plan["target"]["stable_id"], "wwn-0x5000abc")

    def test_missing_target_is_refused(self):
        with self.assertRaises(PreflightError):
            build_install_plan(sample_inventory(), "/dev/vdc")

    def test_running_root_or_boot_disk_is_refused(self):
        for flag in ("backs_root", "backs_boot"):
            inventory = sample_inventory()
            inventory["devices"][1][flag] = True
            with self.subTest(flag=flag), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_mounted_disk_or_child_partition_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["mounted"] = True
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {"path": "/dev/vdb1", "mountpoints": ["/mnt/backup"], "active_swap": False}
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_active_swap_on_disk_or_child_partition_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["has_active_swap"] = True
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {"path": "/dev/vdb1", "mountpoints": [], "active_swap": True}
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_disk_held_by_device_mapper_or_raid_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["has_holders"] = True
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {
                "path": "/dev/vdb1", "mountpoints": [], "active_swap": False,
                "holders_resolved": True, "holders": ["dm-2"],
            }
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_unknown_child_partition_holder_state_fails_closed(self):
        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {
                "path": "/dev/vdb1", "mountpoints": [], "active_swap": False,
                "holders": [], "holders_resolved": False,
            }
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_unknown_holder_inventory_fails_closed(self):
        inventory = sample_inventory()
        inventory["devices"][1]["holders_resolved"] = False
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_unknown_read_only_or_removable_state_is_refused(self):
        for flag in ("read_only", "removable"):
            inventory = sample_inventory()
            inventory["devices"][1][flag] = None
            with self.subTest(flag=flag), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_read_only_disk_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["read_only"] = True
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_missing_stable_identity_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["serial"] = None
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_unresolved_root_boot_or_swap_mapping_is_refused(self):
        for flag in ("root_backing_resolved", "boot_backing_resolved", "swap_backing_resolved"):
            inventory = sample_inventory()
            inventory[flag] = False
            with self.subTest(flag=flag), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_undersized_disk_is_refused(self):
        inventory = sample_inventory()
        inventory["devices"][1]["size_bytes"] = DEFAULT_MINIMUM_SIZE_BYTES - 1
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_missing_target_safety_flags_fail_closed(self):
        for flag in ("backs_root", "backs_boot", "mounted", "has_active_swap", "active_swap", "read_only", "holders_resolved", "holders", "has_holders", "mountpoints", "partitions"):
            inventory = sample_inventory()
            del inventory["devices"][1][flag]
            with self.subTest(flag=flag), self.assertRaises(PreflightError):
                build_install_plan(inventory, "/dev/vdb")

    def test_malformed_child_partition_state_fails_closed(self):
        inventory = sample_inventory()
        inventory["devices"][1]["partitions"] = [
            {"path": "/dev/vdb1", "active_swap": False}
        ]
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

    def test_non_device_target_path_is_refused(self):
        for path in ("vdb", "relative/vdb", "/tmp/vdb", "/dev/"):
            with self.subTest(path=path), self.assertRaises(PreflightError):
                build_install_plan(sample_inventory(), path)

    def test_invalid_minimum_size_type_is_refused(self):
        for value in (True, 1.5, 0, -1):
            with self.subTest(value=value), self.assertRaises(PreflightError):
                build_install_plan(sample_inventory(), "/dev/vdb", value)

    def test_cli_minimum_size_rejects_non_finite_and_non_positive_values(self):
        import argparse

        for value in ("nan", "inf", "-inf", "0", "-1", "1e308", "8589934592"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                positive_finite_gib(value)
        self.assertEqual(positive_finite_gib("4"), 4.0)

    def test_unknown_inventory_schema_or_write_state_is_refused(self):
        inventory = sample_inventory()
        inventory["schema"] = "unknown"
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")

        inventory = sample_inventory()
        inventory["read_only"] = False
        with self.assertRaises(PreflightError):
            build_install_plan(inventory, "/dev/vdb")


if __name__ == "__main__":
    unittest.main()
