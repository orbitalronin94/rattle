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
CACHE_BEFORE_RE = re.compile(r"^RONIN_ANTT_CACHE_FILES_BEFORE=([0-9]+)$", re.MULTILINE)
CACHE_AFTER_RE = re.compile(r"^RONIN_ANTT_CACHE_FILES_AFTER=([0-9]+)$", re.MULTILINE)
CACHE_BEFORE_RE = re.compile(r"^RONIN_ANTT_CACHE_FILES_BEFORE=([0-9]+)$", re.MULTILINE)
CACHE_AFTER_RE = re.compile(r"^RONIN_ANTT_CACHE_FILES_AFTER=([0-9]+)$", re.MULTILINE)


def validate(report: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    baseline = str((report.get("baseline") or {}).get("label", "upstream"))
    candidate = str((report.get("candidate") or {}).get("label", "ronin"))
    grouped: dict[int, dict[str, str]] = {}
    seen_samples: set[tuple[int, str]] = set()
    errors: list[str] = []
    samples = report.get("samples", [])
    if not isinstance(samples, list):
        return False, {"passed": False, "errors": ["samples must be a list"]}

    for sample in samples:
        if not isinstance(sample, dict):
            errors.append("sample entry must be an object")
            continue
        label = str(sample.get("label"))
        try:
            pair_index = int(sample["pair_index"])
        except (KeyError, TypeError, ValueError):
            errors.append("sample missing a valid pair index")
            continue
        if pair_index < 1:
            errors.append(f"invalid pair index: {pair_index}")
            continue
        if label not in (baseline, candidate):
            errors.append(f"unexpected sample label: {label}")
            continue
        sample_key = (pair_index, label)
        if sample_key in seen_samples:
            errors.append(f"duplicate {label} sample in pair {pair_index}")
            continue
        seen_samples.add(sample_key)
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
        cache_before = CACHE_BEFORE_RE.findall(log)
        cache_after = CACHE_AFTER_RE.findall(log)
        if len(cache_before) != 1 or len(cache_after) != 1:
            errors.append(f"{label} pair {pair_index} must report exactly one cache file count before and after")
            continue
        before_count, after_count = int(cache_before[0]), int(cache_after[0])
        if label == baseline and before_count != 0:
            errors.append(f"{label} pair {pair_index} must start with an empty per-sample cache")
            continue
        if label == candidate and before_count < 1:
            errors.append(f"{label} pair {pair_index} did not start with a populated persistent cache")
            continue
        if label == candidate and after_count < 1:
            errors.append(f"{label} pair {pair_index} lost its persistent cache during the sample")
            continue
        before_matches = CACHE_BEFORE_RE.findall(log)
        after_matches = CACHE_AFTER_RE.findall(log)
        if len(before_matches) != 1 or len(after_matches) != 1:
            errors.append(f"{label} pair {pair_index} must report cache file counts before and after the build")
            continue
        cache_before, cache_after = map(int, (before_matches[0], after_matches[0]))
        if cache_after < cache_before:
            errors.append(f"{label} pair {pair_index} cache file count decreased during the build")
            continue
        if label == baseline and cache_before != 0:
            errors.append(f"upstream pair {pair_index} must start with an empty cold cache; found {cache_before} files")
            continue
        if label == candidate and cache_before < 1:
            errors.append(f"ronin pair {pair_index} must start with a populated persistent cache")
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
    if expected_pairs < 1:
        errors.append("report must declare at least one attempted pair")
    if len(samples) != expected_pairs * 2:
        errors.append(f"raw sample count ({len(samples)}) does not equal two samples per attempted pair ({expected_pairs * 2})")
    expected_pair_ids = set(range(1, expected_pairs + 1))
    if set(grouped) != expected_pair_ids:
        errors.append("raw samples do not cover each attempted pair exactly once")
    if len(comparisons) != expected_pairs:
        errors.append(f"validated hash pairs ({len(comparisons)}) do not match attempted pairs ({expected_pairs})")

    summary = {
        "passed": not errors,
        "baseline": baseline,
        "candidate": candidate,
        "validated_pairs": len(comparisons),
        "byte_identical_pairs": sum(1 for item in comparisons if item["byte_identical"]),
        "cache_policy_verified": not any("cache" in item.lower() for item in errors),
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
