import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("validate_stage0_pair.py")
SPEC = importlib.util.spec_from_file_location("validate_stage0_pair", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class Stage0PairValidationTests(unittest.TestCase):
    def make_report(self, directory, baseline_hash="a" * 64, candidate_hash="a" * 64,
                    baseline_policy="per-stage-cold", candidate_policy="persistent-warm",
                    baseline_cache_before=0, candidate_cache_before=5):
        samples = []
        for label, digest, policy in (
            ("upstream", baseline_hash, baseline_policy),
            ("ronin", candidate_hash, candidate_policy),
        ):
            log_path = directory / f"{label}.log"
            cache_before = baseline_cache_before if label == "upstream" else candidate_cache_before
            cache_after = max(cache_before, 1)
            log_path.write_text(
                f"RONIN_ANTT_CACHE_POLICY={policy}\n"
                f"RONIN_ANTT_CACHE_FILES_BEFORE={cache_before}\n"
                f"RONIN_ANTT_CACHE_FILES_AFTER={cache_after}\n"
                f"RONIN_STAGE0_BOOTSTRAP_SHA256={digest}\n",
                encoding="utf-8",
            )
            samples.append({
                "label": label,
                "pair_index": 1,
                "exit_code": 0,
                "timed_out": False,
                "log_path": str(log_path),
            })
        return {
            "baseline": {"label": "upstream"},
            "candidate": {"label": "ronin"},
            "samples": samples,
            "paired_comparison": {"attempted_pairs": 1},
        }

    def test_identical_artifact_and_declared_cache_policies_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            passed, summary = MODULE.validate(self.make_report(Path(temporary)))
        self.assertTrue(passed, summary["errors"])
        self.assertEqual(summary["byte_identical_pairs"], 1)

    def test_persistent_candidate_must_start_with_populated_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary), candidate_cache_before=0)
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("populated persistent cache" in item for item in summary["errors"]))

    def test_cold_baseline_must_start_with_empty_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary), baseline_cache_before=2)
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("empty per-sample cache" in item for item in summary["errors"]))

    def test_different_stage0_artifact_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary), candidate_hash="b" * 64)
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("artifacts differ" in item for item in summary["errors"]))

    def test_duplicate_variant_sample_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary))
            report["samples"].append(dict(report["samples"][0]))
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("duplicate upstream sample" in item for item in summary["errors"]))

    def test_missing_pair_index_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary))
            report["samples"][0]["pair_index"] = 2
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("cover each attempted pair" in item for item in summary["errors"]))

    def test_candidate_without_warm_cache_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary))
            path = Path(report["samples"][1]["log_path"])
            log = path.read_text(encoding="utf-8").replace("RONIN_ANTT_CACHE_FILES_BEFORE=5", "RONIN_ANTT_CACHE_FILES_BEFORE=0")
            path.write_text(log, encoding="utf-8")
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("populated persistent cache" in item for item in summary["errors"]))

    def test_upstream_must_start_with_cold_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary))
            path = Path(report["samples"][0]["log_path"])
            log = path.read_text(encoding="utf-8").replace("RONIN_ANTT_CACHE_FILES_BEFORE=0", "RONIN_ANTT_CACHE_FILES_BEFORE=3")
            path.write_text(log, encoding="utf-8")
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("empty per-sample cache" in item for item in summary["errors"]))

    def test_missing_cache_counters_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary))
            path = Path(report["samples"][1]["log_path"])
            path.write_text(path.read_text(encoding="utf-8").replace("RONIN_ANTT_CACHE_FILES_AFTER=5\n", ""), encoding="utf-8")
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("cache file count before and after" in item for item in summary["errors"]))

    def test_wrong_cache_policy_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = self.make_report(Path(temporary), candidate_policy="per-stage-cold")
            passed, summary = MODULE.validate(report)
        self.assertFalse(passed)
        self.assertTrue(any("cache policy" in item for item in summary["errors"]))


if __name__ == "__main__":
    unittest.main()
