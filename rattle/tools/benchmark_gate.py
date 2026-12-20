#!/usr/bin/env python3
"""Fail-closed release gate for paired Rattle/Ronin benchmark JSON reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import sys
from typing import Any


def number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def evaluate(
    report: dict[str, Any],
    min_pairs: int = 10,
    min_speedup: float = 1.0,
    require_memory_nonregression: bool = False,
) -> tuple[bool, list[str], dict[str, Any]]:
    errors: list[str] = []
    if report.get("schema") != "rattle-ronin-paired-benchmark-v1":
        errors.append("unsupported or missing benchmark schema")

    baseline = report.get("baseline") or {}
    candidate = report.get("candidate") or {}
    baseline_label = baseline.get("label")
    candidate_label = candidate.get("label")
    baseline_commit = baseline.get("git_commit")
    candidate_commit = candidate.get("git_commit")
    if not baseline_label or not candidate_label or baseline_label == candidate_label:
        errors.append("distinct baseline and candidate labels are required")
    if not baseline_commit or not candidate_commit:
        errors.append("both pinned Git commit SHAs are required")
    elif baseline_commit == candidate_commit:
        errors.append("baseline and candidate commits must differ")

    for label, worktree in (("baseline", baseline), ("candidate", candidate)):
        if worktree.get("git_clean_before") is not True:
            errors.append(f"{label} worktree was not proven clean before measurement")
        if worktree.get("git_clean_after") is not True:
            errors.append(f"{label} worktree was not proven clean after measurement")
        if worktree.get("git_commit") is None:
            errors.append(f"{label} commit SHA is missing")

    if report.get("worktrees_clean_at_start") is not True:
        errors.append("report does not prove both worktrees were clean at start")
    if report.get("worktrees_clean_after") is not True:
        errors.append("report does not prove both worktrees remained clean")
    runner_label = (report.get("runner") or {}).get("label")
    if not runner_label:
        errors.append("runner label is required")
    cache_state = report.get("cache_state_label")
    if cache_state not in ("cold", "warm", "variant-specific"):
        errors.append("cache state must be explicitly cold, warm, or variant-specific")
    if cache_state == "variant-specific" and not isinstance(report.get("variant_environment_overrides"), dict):
        errors.append("variant-specific cache state requires declared per-variant environment overrides")

    variant_environment = report.get("variant_environment_overrides")
    if variant_environment is not None:
        if not isinstance(variant_environment, dict):
            errors.append("variant environment overrides must be an object")
            variant_environment = {}
        for label in (baseline_label, candidate_label):
            if not isinstance(variant_environment.get(str(label), {}), dict):
                errors.append(f"{label} environment overrides must be an object")

    comparison = report.get("paired_comparison") or {}
    try:
        attempted = int(comparison.get("attempted_pairs", 0))
        valid = int(comparison.get("valid_pairs", 0))
        invalid = int(comparison.get("invalid_pairs", attempted - valid))
    except (TypeError, ValueError):
        attempted, valid, invalid = 0, 0, 0
        errors.append("pair counts must be integers")

    if valid < min_pairs:
        errors.append(f"only {valid} valid pairs; at least {min_pairs} are required")
    if attempted != valid or invalid != 0:
        errors.append(f"all attempted pairs must be valid (attempted={attempted}, valid={valid}, invalid={invalid})")

    pair_rows = comparison.get("pairs")
    if not isinstance(pair_rows, list):
        pair_rows = []
        errors.append("raw paired comparison rows are missing")
    if len(pair_rows) != valid:
        errors.append(f"paired comparison rows ({len(pair_rows)}) do not match valid pair count ({valid})")

    computed_speedups: list[float] = []
    computed_memory_ratios: list[float] = []
    pair_ids: set[int] = set()
    for pair in pair_rows:
        try:
            pair_id = int(pair["pair_index"])
            base_time = pair["baseline_wall_seconds"]
            candidate_time = pair["candidate_wall_seconds"]
            base_rss = pair["baseline_peak_sampled_rss_bytes"]
            candidate_rss = pair["candidate_peak_sampled_rss_bytes"]
        except (KeyError, TypeError, ValueError):
            errors.append("paired row is missing required timing, RSS, or pair-index fields")
            continue
        if pair_id in pair_ids:
            errors.append(f"duplicate pair index: {pair_id}")
        pair_ids.add(pair_id)
        if not number(base_time) or not number(candidate_time) or base_time <= 0 or candidate_time <= 0:
            errors.append(f"pair {pair_id} has invalid wall-time values")
        else:
            computed_speedups.append(float(base_time) / float(candidate_time))
        if number(base_rss) and number(candidate_rss) and base_rss > 0 and candidate_rss > 0:
            computed_memory_ratios.append(float(base_rss) / float(candidate_rss))

    wins = sum(1 for value in computed_speedups if value > 1.0)
    ties = sum(1 for value in computed_speedups if value == 1.0)
    losses = sum(1 for value in computed_speedups if value < 1.0)
    if len(computed_speedups) != valid:
        errors.append("not every valid pair has a usable wall-time comparison")
    if wins != valid or ties != 0 or losses != 0:
        errors.append(f"strict win required in every valid pair (wins={wins}, ties={ties}, losses={losses}, valid={valid})")
    if computed_speedups and min(computed_speedups) <= min_speedup:
        errors.append(f"every paired speedup must be greater than {min_speedup:.6f}; minimum was {min(computed_speedups):.6f}")

    samples = report.get("samples")
    if not isinstance(samples, list) or not samples:
        errors.append("raw sample list is missing")
        samples = []
    if len(samples) != attempted * 2:
        errors.append(f"raw sample count ({len(samples)}) does not equal two samples per attempted pair ({attempted * 2})")

    expected = {
        str(baseline_label): baseline_commit,
        str(candidate_label): candidate_commit,
    }
    sample_groups: dict[int, dict[str, dict[str, Any]]] = {}
    seen_sample_keys: set[tuple[int, str]] = set()
    for sample in samples:
        if not isinstance(sample, dict):
            errors.append("raw sample entry must be an object")
            continue
        try:
            pair_id = int(sample["pair_index"])
        except (KeyError, TypeError, ValueError):
            errors.append("raw sample has no valid pair index")
            continue
        if pair_id < 1:
            errors.append(f"raw sample has invalid pair index: {pair_id}")
            continue
        label = str(sample.get("label"))
        if label not in expected:
            errors.append(f"unexpected sample label: {label}")
            continue
        sample_key = (pair_id, label)
        if sample_key in seen_sample_keys:
            errors.append(f"duplicate raw sample for pair {pair_id} variant {label}")
            continue
        seen_sample_keys.add(sample_key)
        sample_groups.setdefault(pair_id, {})[label] = sample
        if variant_environment is not None:
            expected_environment = variant_environment.get(label, {})
            if sample.get("environment_overrides") != expected_environment:
                errors.append(f"{label} sample environment overrides differ from the declared variant configuration")
            if sample.get("benchmark_variant") != label:
                errors.append(f"{label} sample does not identify its benchmark variant")
        if sample.get("git_commit") != expected[label]:
            errors.append(f"{label} sample uses a commit different from the pinned report commit")
        if sample.get("exit_code") != 0 or sample.get("timed_out") is not False:
            errors.append(f"{label} sample in pair {pair_id} failed or timed out")

    if len(sample_groups) != attempted:
        errors.append("raw samples do not cover every attempted pair")
    paired_by_id = {
        int(row["pair_index"]): row
        for row in pair_rows
        if isinstance(row, dict) and str(row.get("pair_index", "")).isdigit()
    }
    for pair_id, variants in sample_groups.items():
        if set(variants) != set(expected):
            errors.append(f"pair {pair_id} does not contain exactly one baseline and one candidate sample")
            continue
        paired_row = paired_by_id.get(pair_id)
        if paired_row is None:
            errors.append(f"raw pair {pair_id} has no matching paired-comparison row")
            continue
        baseline_sample = variants[str(baseline_label)]
        candidate_sample = variants[str(candidate_label)]
        for label, sample, time_key, rss_key in (
            ("baseline", baseline_sample, "baseline_wall_seconds", "baseline_peak_sampled_rss_bytes"),
            ("candidate", candidate_sample, "candidate_wall_seconds", "candidate_peak_sampled_rss_bytes"),
        ):
            if sample.get("wall_seconds") != paired_row.get(time_key):
                errors.append(f"{label} raw wall time does not match paired row for pair {pair_id}")
            if sample.get("peak_sampled_rss_bytes") != paired_row.get(rss_key):
                errors.append(f"{label} raw RSS does not match paired row for pair {pair_id}")
    if pair_ids != set(sample_groups):
        errors.append("raw sample pair indexes do not match paired comparison indexes")
    expected_pair_ids = set(range(1, attempted + 1))
    if pair_ids != expected_pair_ids or set(sample_groups) != expected_pair_ids:
        errors.append("pair indexes must cover the contiguous range 1..attempted exactly once")

    if require_memory_nonregression:
        if len(computed_memory_ratios) != valid:
            errors.append("not every valid pair has a usable RSS comparison")
        elif any(value < 1.0 for value in computed_memory_ratios):
            errors.append("sampled memory must not regress in any valid pair")
        if computed_memory_ratios and statistics.median(computed_memory_ratios) < 1.0:
            errors.append("median sampled memory ratio must be >= 1.0")

    summary = {
        "passed": not errors,
        "baseline_commit": baseline_commit,
        "candidate_commit": candidate_commit,
        "runner": runner_label,
        "cache_state": report.get("cache_state_label"),
        "attempted_pairs": attempted,
        "valid_pairs": valid,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "median_speedup": statistics.median(computed_speedups) if computed_speedups else None,
        "minimum_speedup": min(computed_speedups) if computed_speedups else None,
        "errors": errors,
    }
    return not errors, errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="JSON emitted by benchmark_pair.py")
    parser.add_argument("--min-pairs", type=int, default=10)
    parser.add_argument("--min-speedup", type=float, default=1.0)
    parser.add_argument(
        "--require-memory-nonregression",
        action="store_true",
        help="also require sampled RSS not to regress in any pair",
    )
    args = parser.parse_args()
    if args.min_pairs < 1 or args.min_speedup < 1.0:
        parser.error("min-pairs must be positive and min-speedup must be >= 1.0")
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read benchmark report: {exc}", file=sys.stderr)
        return 2

    passed, _, summary = evaluate(
        report,
        min_pairs=args.min_pairs,
        min_speedup=args.min_speedup,
        require_memory_nonregression=args.require_memory_nonregression,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
