import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("benchmark_uefi_pair.py")
SPEC = importlib.util.spec_from_file_location("benchmark_uefi_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class UefiPairGateTests(unittest.TestCase):
    def test_gate_passes_only_when_every_pair_wins_each_component(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 1.02, "cycle_speedup": 1.08, "phase_speedups": {"prompt": 1.03}},
            {"boot_speedup": 1.05, "shutdown_speedup": 1.01, "cycle_speedup": 1.04, "phase_speedups": {"prompt": 1.02}},
        ])
        self.assertTrue(result["passed"])
        self.assertTrue(result["boot_passed"])
        self.assertTrue(result["shutdown_passed"])
        self.assertTrue(result["cycle_passed"])
        self.assertEqual(result["rattle_boot_wins"], 2)
        self.assertEqual(result["rattle_shutdown_wins"], 2)
        self.assertEqual(result["rattle_cycle_wins"], 2)

    def test_one_cycle_loss_blocks_gate(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 1.02, "cycle_speedup": 1.08, "phase_speedups": {"prompt": 1.03}},
            {"boot_speedup": 0.99, "shutdown_speedup": 1.01, "cycle_speedup": 0.995, "phase_speedups": {"prompt": 1.02}},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["cycle_passed"])

    def test_one_substage_loss_blocks_even_if_all_totals_win(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 1.10, "cycle_speedup": 1.10,
             "phase_speedups": {"prompt": 0.99}},
            {"boot_speedup": 1.10, "shutdown_speedup": 1.10, "cycle_speedup": 1.10,
             "phase_speedups": {"prompt": 1.10}},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["phase_passed"])
        self.assertFalse(result["phase_gates"]["prompt"]["passed"])
        self.assertEqual(result["phase_gates"]["prompt"]["losses"], 1)

    def test_one_boot_phase_loss_blocks_even_if_boot_median_wins(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 0.99, "shutdown_speedup": 1.20, "cycle_speedup": 1.10, "phase_speedups": {"prompt": 1.02}},
            {"boot_speedup": 1.10, "shutdown_speedup": 1.20, "cycle_speedup": 1.15, "phase_speedups": {"prompt": 1.03}},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["boot_passed"])
        self.assertTrue(result["shutdown_passed"])
        self.assertTrue(result["cycle_passed"])
        self.assertGreater(result["median_boot_speedup"], 1.0)

    def test_one_shutdown_phase_loss_blocks_even_if_shutdown_median_wins(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.20, "shutdown_speedup": 0.99, "cycle_speedup": 1.10, "phase_speedups": {"prompt": 1.02}},
            {"boot_speedup": 1.20, "shutdown_speedup": 1.10, "cycle_speedup": 1.15, "phase_speedups": {"prompt": 1.03}},
        ])
        self.assertFalse(result["passed"])
        self.assertTrue(result["boot_passed"])
        self.assertFalse(result["shutdown_passed"])
        self.assertTrue(result["cycle_passed"])
        self.assertGreater(result["median_shutdown_speedup"], 1.0)

    def test_ties_in_any_component_block_gate(self):
        for component in ("boot_speedup", "shutdown_speedup", "cycle_speedup"):
            samples = [
                {"boot_speedup": 1.10, "shutdown_speedup": 1.10, "cycle_speedup": 1.10, "phase_speedups": {"prompt": 1.10}},
                {"boot_speedup": 1.10, "shutdown_speedup": 1.10, "cycle_speedup": 1.10, "phase_speedups": {"prompt": 1.10}},
            ]
            samples[0][component] = 1.0
            with self.subTest(component=component):
                result = MODULE.strict_boot_gate(samples)
                self.assertFalse(result["passed"])

    def test_phase_tie_blocks_gate(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.1, "shutdown_speedup": 1.1, "cycle_speedup": 1.1,
             "phase_speedups": {"prompt": 1.0}},
            {"boot_speedup": 1.1, "shutdown_speedup": 1.1, "cycle_speedup": 1.1,
             "phase_speedups": {"prompt": 1.1}},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["phase_gates"]["prompt"]["passed"])
        self.assertEqual(result["phase_gates"]["prompt"]["ties"], 1)

    def test_non_finite_total_ratio_fails_closed(self):
        samples = [
            {"boot_speedup": float("inf"), "shutdown_speedup": 1.1,
             "cycle_speedup": 1.1, "phase_speedups": {"prompt": 1.1}},
            {"boot_speedup": 1.1, "shutdown_speedup": 1.1,
             "cycle_speedup": 1.1, "phase_speedups": {"prompt": 1.1}},
        ]
        result = MODULE.strict_boot_gate(samples)
        self.assertFalse(result["passed"])
        self.assertFalse(result["boot_passed"])

    def test_non_finite_phase_ratio_fails_closed(self):
        samples = [
            {"boot_speedup": 1.1, "shutdown_speedup": 1.1,
             "cycle_speedup": 1.1, "phase_speedups": {"prompt": float("inf")}},
            {"boot_speedup": 1.1, "shutdown_speedup": 1.1,
             "cycle_speedup": 1.1, "phase_speedups": {"prompt": 1.1}},
        ]
        result = MODULE.strict_boot_gate(samples)
        self.assertFalse(result["passed"])
        self.assertFalse(result["phase_passed"])

    def test_empty_sample_set_fails_closed(self):
        result = MODULE.strict_boot_gate([])
        self.assertFalse(result["passed"])
        self.assertFalse(result["boot_passed"])
        self.assertFalse(result["shutdown_passed"])
        self.assertFalse(result["cycle_passed"])


if __name__ == "__main__":
    unittest.main()
