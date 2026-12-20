import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("benchmark_uefi_pair.py")
SPEC = importlib.util.spec_from_file_location("benchmark_uefi_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class UefiPairGateTests(unittest.TestCase):
    def sample(self, boot: float, shutdown: float) -> dict:
        return {
            "boot_speedup": boot,
            "shutdown_speedup": shutdown,
            "cycle_speedup": (boot + shutdown) / 2,
        }

    def test_gate_passes_only_when_all_cycles_win_and_medians_guarded(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 1.02, "cycle_speedup": 1.08},
            {"boot_speedup": 1.05, "shutdown_speedup": 1.01, "cycle_speedup": 1.04},
        ])
        self.assertTrue(result["passed"])
        self.assertEqual(result["rattle_cycle_wins"], 2)

    def test_one_cycle_loss_blocks_gate(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 1.02, "cycle_speedup": 1.08},
            {"boot_speedup": 0.99, "shutdown_speedup": 1.01, "cycle_speedup": 0.995},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["cycle_passed"])

    def test_median_boot_regression_blocks_gate(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 0.99, "shutdown_speedup": 1.10, "cycle_speedup": 1.04},
            {"boot_speedup": 0.98, "shutdown_speedup": 1.10, "cycle_speedup": 1.03},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["boot_median_guardrail_passed"])

    def test_median_shutdown_regression_blocks_gate(self):
        result = MODULE.strict_boot_gate([
            {"boot_speedup": 1.10, "shutdown_speedup": 0.99, "cycle_speedup": 1.04},
            {"boot_speedup": 1.08, "shutdown_speedup": 0.98, "cycle_speedup": 1.03},
        ])
        self.assertFalse(result["passed"])
        self.assertFalse(result["shutdown_median_guardrail_passed"])


if __name__ == "__main__":
    unittest.main()
