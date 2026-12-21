import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("aggregate_uefi_pair.py")
SPEC = importlib.util.spec_from_file_location("aggregate_uefi_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def group(group_id, pair_ids, speedups):
    pairs = []
    for pair_id, speedup in zip(pair_ids, speedups):
        checks = {key: True for key in MODULE.REQUIRED_CHECK_KEYS}
        alpine_phases = {key: 10.0 for key in MODULE.REQUIRED_PHASE_KEYS}
        rattle_phases = {key: 10.0 / speedup for key in MODULE.REQUIRED_PHASE_KEYS}
        phase_speedups = {
            key: alpine_phases[key] / rattle_phases[key]
            for key in alpine_phases
        }
        alpine = {
            "checks": checks,
            "qemu_version": "QEMU 8.2",
            "disk_sha256": "a" * 64,
            "boot_seconds": 10.0,
            "shutdown_seconds": 2.0,
            "cycle_seconds": 12.0,
            "phase_timings": dict(alpine_phases),
        }
        rattle = {
            "checks": checks,
            "qemu_version": "QEMU 8.2",
            "disk_sha256": "b" * 64,
            "boot_seconds": 10.0 / speedup,
            "shutdown_seconds": 2.0 / speedup,
            "cycle_seconds": 12.0 / speedup,
            "phase_timings": dict(rattle_phases),
        }
        pairs.append({
            "pair": pair_id,
            "first": "alpine" if pair_id % 2 else "rattle_ronin",
            "alpine_phase_timings": alpine_phases,
            "rattle_phase_timings": rattle_phases,
            "phase_speedups": phase_speedups,
            "alpine": alpine,
            "rattle_ronin": rattle,
            "alpine_boot_seconds": 10.0,
            "rattle_boot_seconds": 10.0 / speedup,
            "alpine_shutdown_seconds": 2.0,
            "rattle_shutdown_seconds": 2.0 / speedup,
            "alpine_cycle_seconds": 12.0,
            "rattle_cycle_seconds": 12.0 / speedup,
            "boot_speedup": speedup,
            "shutdown_speedup": speedup,
            "cycle_speedup": speedup,
        })
    return {
        "pair_group": group_id,
        "host_runner": f"runner-{group_id}",
        "host": {
            "system": "Linux",
            "release": "6.8.0",
            "machine": "x86_64",
            "processor": "",
            "cpu_count": 4,
        },
        "pairs": pairs,
    }


class UefiAggregationTests(unittest.TestCase):
    def reports(self, speedups=None):
        speedups = speedups or [1.01] * 10
        return [
            group(g, [2 * g - 1, 2 * g], speedups[2 * g - 2:2 * g])
            for g in range(1, 6)
        ]

    def test_aggregates_exactly_ten_pairs(self):
        result = MODULE.summarize(self.reports())
        self.assertEqual(result["pair_count"], 10)
        self.assertTrue(result["strict_v1_boot_gate"]["passed"])
        self.assertEqual(
            result["phase_timings_seconds"]["qemu_start_to_firstboot_prompt_seconds"]["rattle_wins"],
            10,
        )

    def test_one_cycle_loss_blocks_strict_gate(self):
        result = MODULE.summarize(self.reports([1.01] * 9 + [0.99]))
        self.assertFalse(result["strict_v1_boot_gate"]["passed"])
        self.assertEqual(result["strict_v1_boot_gate"]["rattle_cycle_losses"], 1)

    def test_one_substage_loss_blocks_strict_gate(self):
        reports = self.reports()
        pair = reports[0]["pairs"][0]
        key = "qemu_start_to_firstboot_prompt_seconds"
        pair["rattle_phase_timings"][key] = 11.0
        pair["rattle_ronin"]["phase_timings"][key] = 11.0
        pair["phase_speedups"][key] = pair["alpine_phase_timings"][key] / 11.0
        result = MODULE.summarize(reports)
        gate = result["strict_v1_boot_gate"]
        self.assertFalse(gate["passed"])
        self.assertFalse(gate["phase_passed"])
        self.assertFalse(gate["phase_gates"][key]["passed"])
        self.assertEqual(gate["phase_gates"][key]["losses"], 1)

    def test_missing_group_fails_closed(self):
        with self.assertRaises(ValueError):
            MODULE.summarize(self.reports()[:-1])

    def test_duplicate_group_report_fails_closed(self):
        reports = self.reports()
        reports.append(group(1, [11, 12], [1.01, 1.01]))
        with self.assertRaisesRegex(ValueError, "exactly one report"):
            MODULE.summarize(reports)

    def test_pair_ids_must_belong_to_their_group(self):
        reports = self.reports()
        reports[0]["pairs"][0]["pair"] = 3
        with self.assertRaisesRegex(ValueError, "group 1 must contain pair IDs"):
            MODULE.summarize(reports)

    def test_non_alternating_pair_order_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][1]["first"] = "alpine"
        with self.assertRaisesRegex(ValueError, "invalid A/B order"):
            MODULE.summarize(reports)

    def test_missing_runner_identity_fails_closed(self):
        reports = self.reports()
        reports[2]["host_runner"] = "unknown"
        with self.assertRaisesRegex(ValueError, "host runner identity"):
            MODULE.summarize(reports)

    def test_unknown_runner_identity_is_case_insensitive(self):
        reports = self.reports()
        reports[2]["host_runner"] = " UNKNOWN "
        with self.assertRaisesRegex(ValueError, "host runner identity"):
            MODULE.summarize(reports)

    def test_missing_host_platform_metadata_fails_closed(self):
        reports = self.reports()
        del reports[0]["host"]
        with self.assertRaisesRegex(ValueError, "host platform metadata"):
            MODULE.summarize(reports)

    def test_invalid_host_cpu_count_fails_closed(self):
        reports = self.reports()
        reports[0]["host"]["cpu_count"] = 0
        with self.assertRaisesRegex(ValueError, "host CPU count"):
            MODULE.summarize(reports)

    def test_summary_retains_per_group_host_platforms(self):
        result = MODULE.summarize(self.reports())
        self.assertEqual(result["host_platforms"]["1"]["machine"], "x86_64")
        self.assertEqual(result["host_platforms"]["1"]["cpu_count"], 4)

    def test_missing_qemu_version_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["alpine"]["qemu_version"] = ""
        with self.assertRaisesRegex(ValueError, "missing QEMU version identity"):
            MODULE.summarize(reports)

    def test_failed_guest_check_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["alpine"]["checks"]["doas"] = False
        with self.assertRaises(ValueError):
            MODULE.summarize(reports)

    def test_changed_disk_hash_fails_closed(self):
        reports = self.reports()
        reports[1]["pairs"][0]["rattle_ronin"]["disk_sha256"] = "c" * 64
        with self.assertRaises(ValueError):
            MODULE.summarize(reports)

    def test_tampered_cycle_ratio_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["cycle_speedup"] = 99.0
        with self.assertRaisesRegex(ValueError, "does not match raw timings"):
            MODULE.summarize(reports)

    def test_inconsistent_cycle_duration_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["rattle_ronin"]["cycle_seconds"] = 1.0
        with self.assertRaisesRegex(ValueError, "cycle timing does not equal"):
            MODULE.summarize(reports)

    def test_tampered_top_level_raw_timing_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["alpine_boot_seconds"] += 0.25
        with self.assertRaisesRegex(ValueError, "does not match nested raw timing"):
            MODULE.summarize(reports)

    def test_tampered_top_level_phase_timing_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["alpine_phase_timings"]["qemu_start_to_firstboot_prompt_seconds"] += 0.25
        with self.assertRaisesRegex(ValueError, "does not match nested raw evidence"):
            MODULE.summarize(reports)

    def test_tampered_phase_ratio_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["phase_speedups"]["qemu_start_to_firstboot_prompt_seconds"] = 99.0
        with self.assertRaisesRegex(ValueError, "phase ratio does not match"):
            MODULE.summarize(reports)

    def test_missing_phase_timing_fails_closed(self):
        reports = self.reports()
        del reports[0]["pairs"][0]["phase_speedups"]
        with self.assertRaises(ValueError):
            MODULE.summarize(reports)

    def test_missing_guest_check_fails_closed(self):
        reports = self.reports()
        del reports[0]["pairs"][0]["alpine"]["checks"]["authenticated_doas"]
        with self.assertRaisesRegex(ValueError, "incomplete, unexpected, or failed checks"):
            MODULE.summarize(reports)

    def test_unrecognized_guest_check_fails_closed(self):
        reports = self.reports()
        reports[0]["pairs"][0]["alpine"]["checks"]["made_up_check"] = True
        with self.assertRaisesRegex(ValueError, "incomplete, unexpected, or failed checks"):
            MODULE.summarize(reports)



if __name__ == "__main__":
    unittest.main()
