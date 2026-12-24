import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("benchmark_stage0_pair.sh")


class Stage0WorkDirectoryTests(unittest.TestCase):
    def test_cold_cache_is_removed_between_samples(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "bootstrap").mkdir()
            (root / "reference" / "stage0").mkdir(parents=True)
            (root / "bootstrap" / "steps.sh").write_text(
                """compile_with_antt() {
  local output="$1"
  : > "$output.crates"
  JOBS=2 WORK="$PWD/$output.work" reference/stage0/stage0.sh --unproved "$output.crates" "$output"
}
""",
                encoding="utf-8",
            )
            stage0 = root / "reference" / "stage0" / "stage0.sh"
            stage0.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$WORK" "$(dirname "$3")"
touch "$WORK/marker"
printf 'same-bootstrap-artifact\\n' > "$3"
""",
                encoding="utf-8",
            )
            stage0.chmod(0o755)
            for sample_index in range(2):
                result = subprocess.run(
                    ["bash", str(SCRIPT)],
                    cwd=root,
                    env={**os.environ, "RATTLE_PERSIST_ANTT_CACHE": "0"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                cold_cache = root / "build" / "stage1" / "antt-cache"
                if sample_index == 0:
                    (cold_cache / "sentinel").write_text("must be cleared", encoding="utf-8")
                else:
                    self.assertFalse((cold_cache / "sentinel").exists())

    def test_each_sample_starts_with_a_fresh_stage0_work_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "bootstrap").mkdir()
            (root / "reference" / "stage0").mkdir(parents=True)
            (root / "bootstrap" / "steps.sh").write_text(
                """compile_with_antt() {
  local output="$1"
  : > "$output.crates"
  JOBS=2 WORK="$PWD/$output.work" reference/stage0/stage0.sh --unproved "$output.crates" "$output"
}
""",
                encoding="utf-8",
            )
            stage0 = root / "reference" / "stage0" / "stage0.sh"
            stage0.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
if [[ -e "$WORK/marker" ]]; then
  echo "stage0 work directory was reused" >&2
  exit 19
fi
mkdir -p "$WORK" "$(dirname "$3")"
touch "$WORK/marker"
printf 'same-bootstrap-artifact\\n' > "$3"
""",
                encoding="utf-8",
            )
            stage0.chmod(0o755)
            cache_dir = root / "build" / "antt-cache"
            sentinel = cache_dir / "persistent-cache-sentinel"
            for sample_index in range(2):
                result = subprocess.run(
                    ["bash", str(SCRIPT)],
                    cwd=root,
                    env={**os.environ, "RATTLE_PERSIST_ANTT_CACHE": "1"},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                if sample_index == 0:
                    sentinel.write_text("must survive next sample", encoding="utf-8")
            self.assertTrue(sentinel.is_file(), "persistent AnTT cache was removed between samples")
            self.assertTrue((root / "build" / "stage1" / "bootstrap").is_file())


if __name__ == "__main__":
    unittest.main()
