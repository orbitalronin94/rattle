#!/usr/bin/env python3
"""Verify byte-for-byte stage-0 compiler equality for every paired sample."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

HASH_RE = re.compile(r"^RONIN_STAGE0_BOOTSTRAP_SHA256=([0-9a-f]{64})$", re.MULTILINE)
CACHE_POLICY_RE = re.compile(r"^RONIN_ANTT_CACHE_POLICY=(per-stage-cold|persistent-warm)$", re.MULTILINE)


def validate(report: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    baseline = str((report.get("baseline") or {}).get("label", "upstream"))
    candidate = str((report.get("candidate") or {}).get("label", "ronin"))
    grouped: dict[int, dict[str, str]] = {}
    errors: list[str] = []

    for sample in report.get("samples", []):
        label = str(sample.get("label"))
        try:
            pair_index = int(sample["pair_index"])
        except (KeyError, TypeError, ValueError):
            errors.append("sample missing a valid pair index")
            continue
        if label not in (baseline, candidate):
            errors.append(f"unexpected sample label: {label}")
            continue
        if sample.get("exit_code") != 0 or sample.get("timed_out") is not False:
            errors.append(f"{label} pair {pair_index} did not complete successfully")
            continue
        log_path = Path(str(sample.get("log_path", "")))
        try:
            log = log_path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            errors.append(f"cannot read {label} pair {pair_index} log: {exc}")
            continue
        policies = CACHE_POLICY_RE.findall(log)
        expected_policy = "per-stage-cold" if label == baseline else "persistent-warm"
        if policies != [expected_policy]:
            errors.append(
                f"{label} pair {pair_index} must report cache policy {expected_policy!r}; got {policies!r}"
            )
            continue
        matches = HASH_RE.findall(log)
        if len(matches) != 1:
            errors.append(f"{label} pair {pair_index} must report exactly one stage-0 SHA-256")
            continue
        grouped.setdefault(pair_index, {})[label] = matches[0]

    comparisons = []
    for pair_index in sorted(grouped):
        variants = grouped[pair_index]
        if set(variants) != {baseline, candidate}:
            errors.append(f"pair {pair_index} does not contain both stage-0 variants")
            continue
        equal = variants[baseline] == variants[candidate]
        comparisons.append({
            "pair_index": pair_index,
            "baseline_sha256": variants[baseline],
            "candidate_sha256": variants[candidate],
            "byte_identical": equal,
        })
        if not equal:
            errors.append(f"stage-0 compiler artifacts differ in pair {pair_index}")

    expected_pairs = int((report.get("paired_comparison") or {}).get("attempted_pairs", 0))
    if len(comparisons) != expected_pairs:
        errors.append(f"validated hash pairs ({len(comparisons)}) do not match attempted pairs ({expected_pairs})")

    summary = {
        "passed": not errors,
        "baseline": baseline,
        "candidate": candidate,
        "validated_pairs": len(comparisons),
        "byte_identical_pairs": sum(1 for item in comparisons if item["byte_identical"]),
        "comparisons": comparisons,
        "errors": errors,
    }
    return not errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"passed": False, "errors": [str(exc)]}, indent=2))
        return 2
    passed, summary = validate(report)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
