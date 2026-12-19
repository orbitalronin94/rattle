import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).with_name("benchmark_pair.py")
SPEC = importlib.util.spec_from_file_location("benchmark_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class BenchmarkPairTests(unittest.TestCase):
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

    def test_even_number_median_and_p95(self):
        values = [3.0, 1.0, 4.0, 2.0]
        self.assertEqual(MODULE.statistics.median(values), 2.5)
        self.assertEqual(MODULE.percentile(values, 95), 4.0)


if __name__ == "__main__":
    unittest.main()
