#!/usr/bin/env python3
"""Fail-closed release gate for paired Rattle/RonIn benchmark JSON reports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any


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
    baseline_commit = baseline.get("git_commit")
    candidate_commit = candidate.get("git_commit")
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

    comparison = report.get("paired_comparison") or {}
    attempted = int(comparison.get("attempted_pairs", 0))
    valid = int(comparison.get("valid_pairs", 0))
    invalid = int(comparison.get("invalid_pairs", attempted - valid))
    wins = int(comparison.get("candidate_wins", 0))
    ties = int(comparison.get("ties", 0))
    losses = int(comparison.get("candidate_losses", 0))
    if valid < min_pairs:
        errors.append(f"only {valid} valid pairs; at least {min_pairs} are required")
    if attempted != valid or invalid != 0:
        errors.append(f"all attempted pairs must be valid (attempted={attempted}, valid={valid}, invalid={invalid})")
    if wins != valid or ties != 0 or losses != 0:
        errors.append(f"strict win required in every valid pair (wins={wins}, ties={ties}, losses={losses}, valid={valid})")

    speed = comparison.get("candidate_speedup") or {}
    median_speedup = speed.get("median")
    minimum_speedup = speed.get("min")
    if not isinstance(median_speedup, (int, float)) or median_speedup <= min_speedup:
        errors.append(f"median speedup must be greater than {min_speedup:.6f}; got {median_speedup!r}")
    if not isinstance(minimum_speedup, (int, float)) or minimum_speedup <= min_speedup:
        errors.append(f"every paired speedup must be greater than {min_speedup:.6f}; minimum was {minimum_speedup!r}")

    samples = report.get("samples")
    if not isinstance(samples, list) or not samples:
        errors.append("raw sample list is missing")
        samples = []
    expected = {
        str(baseline.get("label")): baseline_commit,
        str(candidate.get("label")): candidate_commit,
    }
    for sample in samples:
        label = str(sample.get("label"))
        if label not in expected:
            errors.append(f"unexpected sample label: {label}")
            continue
        if sample.get("git_commit") != expected[label]:
            errors.append(f"{label} sample uses a commit different from the pinned report commit")
        if sample.get("exit_code") != 0 or sample.get("timed_out") is not False:
            errors.append(f"{label} sample {sample.get('sample_index')} failed or timed out")

    if require_memory_nonregression:
        memory = comparison.get("candidate_memory_ratio") or {}
        ratio = memory.get("median")
        pair_ratios = [
            pair.get("candidate_memory_ratio")
            for pair in comparison.get("pairs", [])
        ]
        if not isinstance(ratio, (int, float)) or ratio < 1.0:
            errors.append(f"median memory ratio must be >= 1.0; got {ratio!r}")
        if len(pair_ratios) != valid or any(
            not isinstance(value, (int, float)) or value < 1.0
            for value in pair_ratios
        ):
            errors.append("memory must not regress in any valid pair")

    summary = {
        "passed": not errors,
        "baseline_commit": baseline_commit,
        "candidate_commit": candidate_commit,
        "runner": (report.get("runner") or {}).get("label"),
        "cache_state": report.get("cache_state_label"),
        "attempted_pairs": attempted,
        "valid_pairs": valid,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "median_speedup": median_speedup,
        "minimum_speedup": minimum_speedup,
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

    passed, errors, summary = evaluate(
        report,
        min_pairs=args.min_pairs,
        min_speedup=args.min_speedup,
        require_memory_nonregression=args.require_memory_nonregression,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
