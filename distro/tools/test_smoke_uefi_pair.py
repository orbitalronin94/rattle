import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("rattle_uefi_smoke.py")
SPEC = importlib.util.spec_from_file_location("rattle_uefi_smoke", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class SmokeEvidenceTests(unittest.TestCase):
    def test_required_smoke_checks_fail_closed(self):
        self.assertEqual(MODULE.failed_required_checks({"boot": True, "login": True}), [])
        self.assertEqual(
            MODULE.failed_required_checks({"boot": True, "marker": False}),
            ["marker"],
        )
        self.assertEqual(
            MODULE.failed_required_checks({"boot": True, "missing": None}),
            ["missing"],
        )
        self.assertEqual(MODULE.failed_required_checks(None), ["checks"])

    def test_guest_hostname_requires_runtime_command_output(self):
        self.assertTrue(MODULE.guest_hostname_verified(b"RONIN_C2_HOSTNAME=rattle-ronin\r\n"))
        self.assertFalse(MODULE.guest_hostname_verified(b"rattle-ronin login:"))
        self.assertFalse(MODULE.guest_hostname_verified(b"RONIN_C2_HOSTNAME=other-host\r\n"))

    def test_firstboot_username_requires_exact_login_identity(self):
        self.assertTrue(MODULE.guest_user_verified(b"RONIN_C2_USER=ronintest\r\n"))
        self.assertFalse(MODULE.guest_user_verified(b"RONIN_C2_USER=root\r\n"))
        self.assertFalse(MODULE.guest_user_verified(b"RONIN_C2_USER=other\r\n"))
        self.assertFalse(MODULE.guest_user_verified(b"RONIN_C2_UID=1000\r\n"))

    def test_dhcp_requires_a_successful_lease_not_an_attempt(self):
        self.assertTrue(MODULE.dhcp_lease_verified(
            b"udhcpc: lease of 10.0.2.15 obtained, lease time 3600\r\n"
        ))
        self.assertTrue(MODULE.dhcp_lease_verified(
            b"lease of 192.168.1.20 obtained\n"
        ))
        self.assertFalse(MODULE.dhcp_lease_verified(b"Obtaining IP via DHCP...\n"))
        self.assertFalse(MODULE.dhcp_lease_verified(b"udhcpc: sending discover\n"))
        self.assertFalse(MODULE.dhcp_lease_verified(b"udhcpc: lease of 10.0.2.15 failed\n"))
        self.assertFalse(MODULE.dhcp_lease_verified(b"lease of 999.999.999.999 obtained\\n"))
        for unusable in (
            "0.0.0.0", "127.0.0.1", "169.254.1.2",
            "224.0.0.1", "255.255.255.255",
        ):
            with self.subTest(address=unusable):
                self.assertFalse(MODULE.dhcp_lease_verified(
                    f"lease of {unusable} obtained\\n".encode()
                ))
        self.assertFalse(MODULE.dhcp_lease_verified(
            b"lease of 10.0.2.15 obtained\\nlease of 10.0.2.16 obtained\\n"
        ))

    def test_firstboot_marker_must_be_explicitly_verified(self):
        self.assertTrue(MODULE.firstboot_marker_verified(b"RONIN_C2_FIRSTBOOT_MARKER_OK\r\n"))
        self.assertFalse(MODULE.firstboot_marker_verified(b"rattle-ronin login:"))
        self.assertFalse(MODULE.firstboot_marker_verified(b"prefix RONIN_C2_FIRSTBOOT_MARKER_OK\n"))
        self.assertFalse(MODULE.firstboot_marker_verified(b"RONIN_C2_FIRSTBOOT_MARKER_OK_suffix\n"))
        self.assertFalse(MODULE.firstboot_marker_verified(b"RONIN_C2_FIRSTBOOT_MARKER_OK"))
        self.assertFalse(MODULE.firstboot_marker_verified(
            b"RONIN_C2_FIRSTBOOT_MARKER_OK\nRONIN_C2_FIRSTBOOT_MARKER_OK\n"
        ))
        self.assertFalse(MODULE.firstboot_marker_verified(
            b"RONIN_C2_FIRSTBOOT_MARKER_OK\nRONIN_C2_FIRSTBOOT_MARKER_FAIL\n"
        ))
        self.assertFalse(MODULE.firstboot_marker_verified(b"RONIN_C2_FIRSTBOOT_MARKER_FAIL\n"))

    def test_firstboot_bypass_requires_a_later_boot(self):
        self.assertFalse(MODULE.firstboot_bypass_was_observed([
            {"firstboot_bypassed_after_marker": False}
        ]))
        self.assertTrue(MODULE.firstboot_bypass_was_observed([
            {"firstboot_bypassed_after_marker": False},
            {"firstboot_bypassed_after_marker": True},
        ]))
        self.assertFalse(MODULE.firstboot_bypass_was_observed([
            {"firstboot_bypassed_after_marker": False},
            {"firstboot_bypassed_after_marker": False},
        ]))

    def test_gpt_boot_evidence_requires_gpt_and_efi_partition(self):
        guid = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
        self.assertTrue(MODULE.gpt_layout_has_efi_system_partition({
            "label": "gpt", "partitions": [{"type": guid}]
        }))
        # A generic Linux filesystem GPT type is not an EFI System Partition.
        self.assertFalse(MODULE.gpt_layout_has_efi_system_partition({
            "label": "gpt", "partitions": [{"type": "U"}]
        }))
        self.assertFalse(MODULE.gpt_layout_has_efi_system_partition({
            "label": "dos", "partitions": [{"type": guid}]
        }))
        self.assertFalse(MODULE.gpt_layout_has_efi_system_partition({
            "label": "gpt", "partitions": [{"type": "8300"}]
        }))


if __name__ == "__main__":
    unittest.main()
