import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("benchmark_pair.py")
SPEC = importlib.util.spec_from_file_location("benchmark_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class BenchmarkPairTests(unittest.TestCase):
    def test_variant_environment_overrides_are_explicit_and_scoped(self):
        overrides = MODULE.parse_environment_overrides([
            "RATTLE_PERSIST_ANTT_CACHE=1",
            "JOBS=2",
        ])
        self.assertEqual(overrides, {
            "RATTLE_PERSIST_ANTT_CACHE": "1",
            "JOBS": "2",
        })
        environment = MODULE.sample_environment("ronin", 3, overrides)
        self.assertEqual(environment["RATTLE_PERSIST_ANTT_CACHE"], "1")
        self.assertEqual(environment["JOBS"], "2")
        self.assertEqual(environment["RONIN_BENCHMARK_VARIANT"], "ronin")
        self.assertEqual(environment["RONIN_BENCHMARK_PAIR_INDEX"], "3")

    def test_variant_environment_rejects_secret_names_and_duplicates(self):
        with self.assertRaises(ValueError):
            MODULE.parse_environment_overrides(["API_TOKEN=do-not-record"])
        with self.assertRaises(ValueError):
            MODULE.parse_environment_overrides(["JOBS=1", "JOBS=2"])
        with self.assertRaises(ValueError):
            MODULE.parse_environment_overrides(["not-an-assignment"])

    def test_nearest_rank_percentiles_keep_outlier(self):
        values = [1.0, 1.1, 1.2, 1.3, 10.0]
        self.assertEqual(MODULE.percentile(values, 95), 10.0)
        self.assertIsNone(MODULE.percentile([], 95))

    def test_summary_separates_failed_samples(self):
        samples = [
            {"exit_code": 0, "timed_out": False, "wall_seconds": 2.0,
             "peak_sampled_rss_bytes": 100},
            {"exit_code": 1, "timed_out": False, "wall_seconds": 9.0,
             "peak_sampled_rss_bytes": 900},
            {"exit_code": 0, "timed_out": False, "wall_seconds": 4.0,
             "peak_sampled_rss_bytes": 300},
        ]
        summary = MODULE.summarize(samples)
        self.assertEqual(summary["attempts"], 3)
        self.assertEqual(summary["successes"], 2)
        self.assertEqual(summary["failures"], 1)
        self.assertEqual(summary["wall_seconds"]["median"], 3.0)
        self.assertEqual(summary["peak_sampled_rss_bytes"]["max"], 300)

    def test_paired_comparison_counts_candidate_wins(self):
        samples = [
            {"pair_index": 1, "label": "upstream", "exit_code": 0, "timed_out": False,
             "wall_seconds": 10.0, "peak_sampled_rss_bytes": 1000},
            {"pair_index": 1, "label": "ronin", "exit_code": 0, "timed_out": False,
             "wall_seconds": 8.0, "peak_sampled_rss_bytes": 800},
            {"pair_index": 2, "label": "ronin", "exit_code": 0, "timed_out": False,
             "wall_seconds": 12.0, "peak_sampled_rss_bytes": 900},
            {"pair_index": 2, "label": "upstream", "exit_code": 0, "timed_out": False,
             "wall_seconds": 10.0, "peak_sampled_rss_bytes": 1000},
            {"pair_index": 3, "label": "upstream", "exit_code": 1, "timed_out": False,
             "wall_seconds": 3.0, "peak_sampled_rss_bytes": 500},
            {"pair_index": 3, "label": "ronin", "exit_code": 0, "timed_out": False,
             "wall_seconds": 2.0, "peak_sampled_rss_bytes": 400},
        ]
        result = MODULE.paired_comparison(samples, "upstream", "ronin")
        self.assertEqual(result["attempted_pairs"], 3)
        self.assertEqual(result["valid_pairs"], 2)
        self.assertEqual(result["invalid_pairs"], 1)
        self.assertEqual(result["candidate_wins"], 1)
        self.assertEqual(result["candidate_losses"], 1)
        self.assertAlmostEqual(result["candidate_speedup"]["median"], (1.25 + (10.0 / 12.0)) / 2.0)

    def test_paired_comparison_empty_when_no_complete_success(self):
        result = MODULE.paired_comparison([], "upstream", "ronin")
        self.assertEqual(result["valid_pairs"], 0)
        self.assertIsNone(result["candidate_speedup"]["median"])

    def test_even_number_median_and_p95(self):
        values = [3.0, 1.0, 4.0, 2.0]
        self.assertEqual(MODULE.statistics.median(values), 2.5)
        self.assertEqual(MODULE.percentile(values, 95), 4.0)

    def test_git_status_porcelain_detects_dirty_worktree(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            subprocess.run(["git", "init", "-q", str(directory)], check=True)
            subprocess.run(["git", "-C", str(directory), "config", "user.email",
                            "benchmark@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(directory), "config", "user.name",
                            "Benchmark Test"], check=True)
            tracked = directory / "tracked.txt"
            tracked.write_text("baseline\\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(directory), "add", "tracked.txt"], check=True)
            subprocess.run(["git", "-C", str(directory), "commit", "-qm", "baseline"], check=True)
            self.assertEqual(MODULE.git_status_porcelain(directory), "")
            (directory / "untracked.txt").write_text("dirty\\n", encoding="utf-8")
            self.assertIn("?? untracked.txt", MODULE.git_status_porcelain(directory))


if __name__ == "__main__":
    unittest.main()
