import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("benchmark_gate.py")
SPEC = importlib.util.spec_from_file_location("benchmark_gate", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def sample_report(wins=10, ties=0, losses=0, valid=10):
    samples = []
    pairs = []
    for index in range(1, valid + 1):
        speedup = 1.10 if index <= wins else (1.0 if index <= wins + ties else 0.90)
        baseline_time = 11.0 if speedup > 1.0 else (10.0 if speedup == 1.0 else 9.0)
        candidate_time = 10.0
        samples.extend([
            {"pair_index": index, "sample_index": 1, "label": "upstream",
             "benchmark_variant": "upstream", "environment_overrides": {},
             "git_commit": "a" * 40, "exit_code": 0, "timed_out": False,
             "wall_seconds": baseline_time, "peak_sampled_rss_bytes": 1050},
            {"pair_index": index, "sample_index": 2, "label": "ronin",
             "benchmark_variant": "ronin", "environment_overrides": {"RATTLE_PERSIST_ANTT_CACHE": "1"},
             "git_commit": "b" * 40, "exit_code": 0, "timed_out": False,
             "wall_seconds": candidate_time, "peak_sampled_rss_bytes": 1000},
        ])
        pairs.append({
            "pair_index": index,
            "baseline_wall_seconds": baseline_time,
            "candidate_wall_seconds": candidate_time,
            "baseline_peak_sampled_rss_bytes": 1050,
            "candidate_peak_sampled_rss_bytes": 1000,
            "candidate_speedup": speedup,
            "candidate_time_delta_seconds": candidate_time - baseline_time,
            "candidate_memory_ratio": 1.05,
        })
    return {
        "schema": "rattle-ronin-paired-benchmark-v1",
        "runner": {"label": "ubuntu-latest"},
        "cache_state_label": "variant-specific",
        "variant_environment_overrides": {
            "upstream": {},
            "ronin": {"RATTLE_PERSIST_ANTT_CACHE": "1"},
        },
        "worktrees_clean_at_start": True,
        "worktrees_clean_after": True,
        "baseline": {"label": "upstream", "git_commit": "a" * 40,
                     "git_clean_before": True, "git_clean_after": True},
        "candidate": {"label": "ronin", "git_commit": "b" * 40,
                      "git_clean_before": True, "git_clean_after": True},
        "samples": samples,
        "paired_comparison": {
            "attempted_pairs": valid,
            "valid_pairs": valid,
            "invalid_pairs": 0,
            "candidate_wins": wins,
            "ties": ties,
            "candidate_losses": losses,
            "candidate_speedup": {
                "median": __import__("statistics").median(p["candidate_speedup"] for p in pairs),
                "min": min((p["candidate_speedup"] for p in pairs), default=None),
            },
            "candidate_memory_ratio": {"median": 1.05},
            "pairs": pairs,
        },
    }


class BenchmarkGateTests(unittest.TestCase):
    def test_strict_ten_pair_win_passes(self):
        passed, errors, summary = MODULE.evaluate(sample_report())
        self.assertTrue(passed, errors)
        self.assertEqual(summary["wins"], 10)

    def test_tie_blocks_release_gate(self):
        passed, errors, _ = MODULE.evaluate(sample_report(wins=9, ties=1))
        self.assertFalse(passed)
        self.assertTrue(any("strict win required" in item for item in errors))

    def test_loss_blocks_release_gate(self):
        passed, errors, _ = MODULE.evaluate(sample_report(wins=9, losses=1))
        self.assertFalse(passed)
        self.assertTrue(any("strict win required" in item for item in errors))

    def test_too_few_pairs_blocks_gate(self):
        passed, errors, _ = MODULE.evaluate(sample_report(valid=9, wins=9))
        self.assertFalse(passed)
        self.assertTrue(any("at least 10" in item for item in errors))

    def test_dirty_worktree_blocks_gate(self):
        report = sample_report()
        report["candidate"]["git_clean_after"] = False
        report["worktrees_clean_after"] = False
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("candidate worktree" in item for item in errors))

    def test_same_commit_blocks_gate(self):
        report = sample_report()
        report["candidate"]["git_commit"] = report["baseline"]["git_commit"]
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("must differ" in item for item in errors))

    def test_memory_guard_can_be_enabled(self):
        report = sample_report()
        report["paired_comparison"]["pairs"][0]["candidate_memory_ratio"] = 0.95
        report["paired_comparison"]["pairs"][0]["candidate_peak_sampled_rss_bytes"] = 1100
        passed, errors, _ = MODULE.evaluate(report, require_memory_nonregression=True)
        self.assertFalse(passed)
        self.assertTrue(any("memory must not regress" in item for item in errors))

    def test_variant_specific_cache_requires_declared_overrides(self):
        report = sample_report()
        report.pop("variant_environment_overrides")
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("requires declared per-variant" in item for item in errors))

    def test_variant_environment_mismatch_blocks_gate(self):
        report = sample_report()
        report["samples"][1]["environment_overrides"] = {}
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("environment overrides differ" in item for item in errors))

    def test_failed_raw_sample_blocks_gate(self):
        report = sample_report()
        report["samples"][0]["exit_code"] = 1
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("failed or timed out" in item for item in errors))

    def test_duplicate_raw_variant_sample_blocks_gate(self):
        report = sample_report()
        report["samples"].append(dict(report["samples"][0]))
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("duplicate raw sample" in item for item in errors))

    def test_noncontiguous_pair_indexes_block_gate(self):
        report = sample_report()
        report["paired_comparison"]["pairs"][0]["pair_index"] = 11
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("contiguous range" in item for item in errors))

    def test_non_finite_wall_time_is_rejected(self):
        report = sample_report()
        report["paired_comparison"]["pairs"][0]["baseline_wall_seconds"] = float("inf")
        report["samples"][0]["wall_seconds"] = float("inf")
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("invalid wall-time" in item for item in errors))

    def test_tampered_pair_speedup_is_rejected(self):
        report = sample_report()
        report["paired_comparison"]["pairs"][0]["candidate_speedup"] = 99.0
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("reported speedup does not match" in item for item in errors))

    def test_tampered_report_summary_is_rejected(self):
        report = sample_report()
        report["paired_comparison"]["candidate_wins"] = 9
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("reported candidate_wins" in item for item in errors))

    def test_invalid_gate_thresholds_fail_closed(self):
        report = sample_report()
        passed, errors, _ = MODULE.evaluate(report, min_pairs=0)
        self.assertFalse(passed)
        self.assertTrue(any("minimum pair count" in item for item in errors))
        passed, errors, _ = MODULE.evaluate(report, min_speedup=float("nan"))
        self.assertFalse(passed)
        self.assertTrue(any("minimum speedup" in item for item in errors))

    def test_oversized_integer_numeric_value_fails_closed(self):
        self.assertFalse(MODULE.number(10 ** 1000))

    def test_non_object_report_fails_closed(self):
        passed, errors, summary = MODULE.evaluate([])
        self.assertFalse(passed)
        self.assertTrue(errors)
        self.assertFalse(summary["passed"])

    def test_raw_sample_metrics_must_match_paired_row(self):
        report = sample_report()
        report["samples"][1]["wall_seconds"] = 0.1
        passed, errors, _ = MODULE.evaluate(report)
        self.assertFalse(passed)
        self.assertTrue(any("raw wall time does not match" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
