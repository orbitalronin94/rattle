import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("benchmark_rootfs_pair.py")
SPEC = importlib.util.spec_from_file_location("benchmark_rootfs_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class RootfsPairTests(unittest.TestCase):
    def test_equal_package_and_feature_fingerprint_is_comparable(self):
        fields = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled",
            "c2_source_sha256": "b" * 64,
            "root_account": "locked",
            "wheel_group": "present",
            "doas_policy": "firstboot-only",
            "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64,
            "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        self.assertEqual(MODULE.feature_mismatches(fields, dict(fields)), {})

    def test_missing_c2_feature_is_not_comparable(self):
        fields = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "absent",
            "c2_source_sha256": "b" * 64,
            "root_account": "locked",
            "wheel_group": "present",
            "doas_policy": "firstboot-only",
            "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64,
            "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        mismatches = MODULE.feature_mismatches(fields, dict(fields))
        self.assertIn("c2_firstboot", mismatches)

    def test_matching_extra_shutdown_service_is_allowed(self):
        left = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled",
            "c2_source_sha256": "b" * 64,
            "root_account": "locked",
            "wheel_group": "present",
            "doas_policy": "firstboot-only",
            "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64,
            "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog,extra",
            "shutdown_services": "killprocs,mount-ro,savecache,extra",
        }
        right = dict(left)
        self.assertEqual(MODULE.feature_mismatches(left, right), {})


    def test_one_sided_extra_runlevel_service_is_not_comparable(self):
        fields = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled",
            "c2_source_sha256": "b" * 64,
            "root_account": "locked",
            "wheel_group": "present",
            "doas_policy": "firstboot-only",
            "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64,
            "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        service_fields = (
            "sysinit_services", "boot_services",
            "default_services", "shutdown_services",
        )
        alpine = dict(fields)
        rattle = dict(fields)
        # Service ordering is irrelevant in every OpenRC runlevel.
        for key in service_fields:
            alpine[key] = ",".join(reversed(fields[key].split(",")))
        self.assertEqual(MODULE.feature_mismatches(alpine, rattle), {})

        # A one-sided extra service in any runlevel invalidates equivalence.
        for key in service_fields:
            with self.subTest(runlevel=key):
                asymmetric = dict(rattle)
                asymmetric[key] = asymmetric[key] + ",extra"
                mismatches = MODULE.feature_mismatches(alpine, asymmetric)
                self.assertIn(key, mismatches)
                self.assertEqual(mismatches[key]["extra_rattle"], ["extra"])

    def test_c2_network_and_acpi_fingerprints_are_required_and_equal(self):
        fields = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled",
            "c2_source_sha256": "b" * 64,
            "root_account": "locked",
            "wheel_group": "present",
            "doas_policy": "firstboot-only",
            "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64,
            "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        alpine = dict(fields)
        rattle = dict(fields)
        self.assertEqual(MODULE.feature_mismatches(alpine, rattle), {})

        rattle["acpi_handler_sha256"] = "e" * 64
        self.assertIn("acpi_handler_sha256", MODULE.feature_mismatches(alpine, rattle))

        alpine.pop("network_config_sha256")
        rattle.pop("network_config_sha256")
        self.assertIn("network_config_sha256", MODULE.feature_mismatches(alpine, rattle))

    def test_c2_source_hash_must_match(self):
        fields = {
            "release": "3.25.1", "arch": "x86_64", "packages": "44",
            "package_manifest_sha256": "a" * 64, "openrc": "present",
            "kernel": "linux-virt-present", "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled", "c2_source_sha256": "b" * 64,
            "root_account": "locked", "wheel_group": "present",
            "doas_policy": "firstboot-only", "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64, "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        changed = dict(fields)
        changed["c2_source_sha256"] = "e" * 64
        self.assertIn("c2_source_sha256", MODULE.feature_mismatches(fields, changed))

    def test_unlocked_root_or_preinstalled_doas_policy_is_rejected(self):
        fields = {
            "release": "3.25.1", "arch": "x86_64", "packages": "44",
            "package_manifest_sha256": "a" * 64, "openrc": "present",
            "kernel": "linux-virt-present", "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled", "c2_source_sha256": "b" * 64,
            "root_account": "locked", "wheel_group": "present",
            "doas_policy": "firstboot-only", "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64, "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_gid": "10", "wheel_gid_unique": "unique",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        changed = dict(fields)
        changed["root_account"] = "unlocked"
        changed["doas_policy"] = "preinstalled"
        mismatches = MODULE.feature_mismatches(fields, changed)
        self.assertIn("root_account", mismatches)
        self.assertIn("doas_policy", mismatches)

    def test_shutdown_runlevel_mismatch_is_not_comparable(self):
        left = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "present",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
            "sysinit_services": "devfs,dmesg,mdev",
            "boot_services": "hostname,hwdrivers,modules,networking",
            "default_services": "acpid,bootmisc,crond,syslog",
            "shutdown_services": "killprocs,mount-ro,savecache",
        }
        right = dict(left)
        right["shutdown_services"] = ""
        mismatches = MODULE.feature_mismatches(left, right)
        self.assertIn("shutdown_services", mismatches)

    def test_package_version_fingerprint_mismatch_is_not_comparable(self):
        left = {"package_manifest_sha256": "a" * 64, "packages": "44"}
        right = {"package_manifest_sha256": "b" * 64, "packages": "44"}
        mismatches = MODULE.feature_mismatches(left, right)
        self.assertIn("package_manifest_sha256", mismatches)
        self.assertNotIn("packages", mismatches)

    def test_missing_required_feature_is_not_comparable(self):
        left = {"openrc": "present"}
        right = {"openrc": "absent"}
        mismatches = MODULE.feature_mismatches(left, right)
        self.assertEqual(mismatches["openrc"]["alpine_reference"], "present")
        self.assertEqual(mismatches["openrc"]["rattle_ronin"], "absent")
        self.assertIn("ronin_core", mismatches)

    def test_equally_missing_feature_still_fails_closed(self):
        fields = {
            "release": "3.25.1",
            "arch": "x86_64",
            "packages": "44",
            "package_manifest_sha256": "a" * 64,
            "openrc": "absent",
            "kernel": "linux-virt-present",
            "ronin_core": "RONIN Core 0.1.0",
        }
        mismatches = MODULE.feature_mismatches(fields, dict(fields))
        self.assertIn("openrc", mismatches)

    def test_uid_zero_and_wheel_identity_are_required(self):
        fields = {
            "release": "3.25.1", "arch": "x86_64", "packages": "44",
            "package_manifest_sha256": "a" * 64, "openrc": "present",
            "kernel": "linux-virt-present", "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled", "c2_source_sha256": "b" * 64,
            "root_account": "locked", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_group": "present",
            "wheel_gid": "10", "wheel_gid_unique": "unique",
            "doas_policy": "firstboot-only", "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64, "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd",
        }
        changed = dict(fields)
        changed["root_passwd_identity"] = "ambiguous"
        changed["root_shadow_identity"] = "ambiguous-or-unlocked"
        changed["wheel_gid"] = "0"
        changed["wheel_gid_unique"] = "shared"
        mismatches = MODULE.feature_mismatches(fields, changed)
        self.assertIn("root_passwd_identity", mismatches)
        self.assertIn("root_shadow_identity", mismatches)
        self.assertIn("wheel_gid", mismatches)
        self.assertIn("wheel_gid_unique", mismatches)

    def test_wheel_gid_must_be_canonical_bounded_integer(self):
        fields = {
            "release": "3.25.1", "arch": "x86_64", "packages": "44",
            "package_manifest_sha256": "a" * 64, "openrc": "present",
            "kernel": "linux-virt-present", "ronin_core": "RONIN Core 0.1.0",
            "c2_firstboot": "enabled", "c2_source_sha256": "b" * 64,
            "root_account": "locked", "root_passwd_identity": "unique-uid0-root",
            "root_shadow_identity": "unique-locked", "wheel_group": "present",
            "wheel_gid": "10", "wheel_gid_unique": "unique",
            "doas_policy": "firstboot-only", "network_config_sha256": "c" * 64,
            "acpi_handler_sha256": "d" * 64, "acpi_modules": "button-evdev",
            "login_banner": "issue-no-motd",
        }
        for invalid_gid in ("010", "4294967296", "not-a-number", "9" * 5000):
            changed = dict(fields)
            changed["wheel_gid"] = invalid_gid
            with self.subTest(wheel_gid=invalid_gid[:20]):
                self.assertIn("wheel_gid", MODULE.feature_mismatches(fields, changed))

    def test_probe_parser_keeps_version_value(self):
        output = "release=3.25.1\nronin_core=RONIN Core 0.1.0\n"
        parsed = MODULE.parse_probe(output)
        self.assertEqual(parsed["release"], "3.25.1")
        self.assertEqual(parsed["ronin_core"], "RONIN Core 0.1.0")

    def test_strict_gate_passes_only_all_pair_and_size_wins(self):
        gate = MODULE.strict_performance_gate(
            [1.01] * 10, 10, 1000, 900, 100, 90
        )
        self.assertTrue(gate["passed"])
        self.assertTrue(gate["time_passed"])
        self.assertTrue(gate["image_size_passed"])
        self.assertTrue(gate["rootfs_size_passed"])

    def test_strict_gate_rejects_one_pair_loss(self):
        gate = MODULE.strict_performance_gate(
            [1.01] * 9 + [0.99], 10, 1000, 900, 100, 90
        )
        self.assertFalse(gate["passed"])
        self.assertFalse(gate["time_passed"])

    def test_strict_gate_rejects_larger_rootfs_even_when_time_wins(self):
        gate = MODULE.strict_performance_gate(
            [1.01] * 10, 10, 1000, 900, 100, 101
        )
        self.assertFalse(gate["passed"])
        self.assertTrue(gate["time_passed"])
        self.assertFalse(gate["rootfs_size_passed"])


if __name__ == "__main__":
    unittest.main()
