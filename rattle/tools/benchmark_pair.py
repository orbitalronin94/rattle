#!/usr/bin/env python3
"""Run serial, paired measurements of one command in two Rattle worktrees.

Example:
  python3 rattle/tools/benchmark_pair.py \
    --baseline-dir /tmp/rattle-upstream \
    --candidate-dir /workspace/rattle \
    --output artifacts/rattle-upstream-ab.json \
    --repeats 10 --cache-state cold -- \
    bash ./bootstrap.sh

The caller is responsible for preparing two pinned worktrees with equivalent
dependencies and for resetting caches when measuring cold runs. This harness
never deletes build outputs or changes either worktree.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import platform
import shutil
import signal
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any


def read_text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def memory_available_bytes() -> int | None:
    for line in read_text(Path("/proc/meminfo")).splitlines():
        if line.startswith("MemAvailable:"):
            try:
                return int(line.split()[1]) * 1024
            except (IndexError, ValueError):
                return None
    return None


def process_tree_rss_bytes(root_pid: int) -> int:
    """Best-effort sampled sum of RSS for visible descendants."""
    pending = [root_pid]
    seen: set[int] = set()
    pages = 0
    page_size = os.sysconf("SC_PAGE_SIZE")
    while pending:
        pid = pending.pop()
        if pid in seen:
            continue
        seen.add(pid)
        statm = read_text(Path(f"/proc/{pid}/statm")).split()
        if len(statm) >= 2:
            try:
                pages += int(statm[1])
            except ValueError:
                pass
        children = read_text(Path(f"/proc/{pid}/task/{pid}/children")).split()
        for child in children:
            try:
                pending.append(int(child))
            except ValueError:
                continue
    return pages * page_size


def git_value(directory: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if result.returncode == 0:
            return result.stdout.strip() or None
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None


def git_status_porcelain(directory: Path) -> str | None:
    """Return full tracked/untracked status, or None if Git inspection fails."""
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), "status", "--porcelain", "--untracked-files=all"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def cgroup_limit(name: str) -> str | None:
    for path in (Path("/sys/fs/cgroup") / name, Path("/sys/fs/cgroup") / "memory" / name):
        value = read_text(path).strip()
        if value:
            return value
    return None


def cpu_model() -> str | None:
    for line in read_text(Path("/proc/cpuinfo")).splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[-1].strip()
    return platform.processor() or None


def percentile(values: list[float], percentile_value: float) -> float | None:
    """Nearest-rank percentile, retaining cold-start outliers."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil((percentile_value / 100.0) * len(ordered)))
    return ordered[rank - 1]


def summarize(samples: list[dict[str, Any]]) -> dict[str, Any]:
    successful = [s for s in samples if s["exit_code"] == 0 and not s["timed_out"]]
    durations = [float(s["wall_seconds"]) for s in successful]
    rss = [int(s["peak_sampled_rss_bytes"]) for s in successful]
    return {
        "attempts": len(samples),
        "successes": len(successful),
        "failures": len(samples) - len(successful),
        "wall_seconds": {
            "median": statistics.median(durations) if durations else None,
            "p95_nearest_rank": percentile(durations, 95),
            "min": min(durations) if durations else None,
            "max": max(durations) if durations else None,
            "mean": statistics.mean(durations) if durations else None,
            "stdev": statistics.stdev(durations) if len(durations) > 1 else 0.0 if durations else None,
        },
        "peak_sampled_rss_bytes": {
            "median": statistics.median(rss) if rss else None,
            "p95_nearest_rank": percentile([float(v) for v in rss], 95),
            "max": max(rss) if rss else None,
        },
    }


def paired_comparison(
    samples: list[dict[str, Any]],
    baseline_label: str,
    candidate_label: str,
) -> dict[str, Any]:
    """Compare only complete successful pairs; speedup > 1 favors candidate."""
    by_pair: dict[int, dict[str, dict[str, Any]]] = {}
    for sample in samples:
        by_pair.setdefault(int(sample["pair_index"]), {})[str(sample["label"])] = sample

    pairs: list[dict[str, Any]] = []
    for pair_index in sorted(by_pair):
        variants = by_pair[pair_index]
        baseline = variants.get(baseline_label)
        candidate = variants.get(candidate_label)
        if not baseline or not candidate:
            continue
        valid = all(
            item["exit_code"] == 0 and not item["timed_out"]
            for item in (baseline, candidate)
        )
        if not valid:
            continue
        base_time = float(baseline["wall_seconds"])
        candidate_time = float(candidate["wall_seconds"])
        base_rss = int(baseline["peak_sampled_rss_bytes"])
        candidate_rss = int(candidate["peak_sampled_rss_bytes"])
        pairs.append({
            "pair_index": pair_index,
            "baseline_wall_seconds": base_time,
            "candidate_wall_seconds": candidate_time,
            "candidate_speedup": base_time / candidate_time if candidate_time > 0 else None,
            "candidate_time_delta_seconds": candidate_time - base_time,
            "baseline_peak_sampled_rss_bytes": base_rss,
            "candidate_peak_sampled_rss_bytes": candidate_rss,
            "candidate_memory_ratio": base_rss / candidate_rss if candidate_rss > 0 else None,
        })

    speedups = [float(p["candidate_speedup"]) for p in pairs if p["candidate_speedup"] is not None]
    memory_ratios = [float(p["candidate_memory_ratio"]) for p in pairs if p["candidate_memory_ratio"] is not None]
    wins = sum(1 for value in speedups if value > 1.0)
    losses = sum(1 for value in speedups if value < 1.0)
    return {
        "definition": "candidate_speedup = baseline_wall_seconds / candidate_wall_seconds; values > 1 favor candidate",
        "attempted_pairs": len(by_pair),
        "valid_pairs": len(pairs),
        "invalid_pairs": len(by_pair) - len(pairs),
        "candidate_wins": wins,
        "ties": len(speedups) - wins - losses,
        "candidate_losses": losses,
        "candidate_speedup": {
            "median": statistics.median(speedups) if speedups else None,
            "p95_nearest_rank": percentile(speedups, 95),
            "mean": statistics.mean(speedups) if speedups else None,
            "min": min(speedups) if speedups else None,
            "max": max(speedups) if speedups else None,
        },
        "candidate_memory_ratio": {
            "median": statistics.median(memory_ratios) if memory_ratios else None,
            "definition": "baseline sampled peak RSS / candidate sampled peak RSS; values > 1 favor candidate",
        },
        "pairs": pairs,
    }


def stop_process_group(process: subprocess.Popen[Any]) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()


def parse_environment_overrides(values: list[str]) -> dict[str, str]:
    """Parse safe, explicit KEY=VALUE overrides without accepting secret-like names."""
    overrides: dict[str, str] = {}
    reserved = {"RONIN_BENCHMARK_VARIANT", "RONIN_BENCHMARK_PAIR_INDEX"}
    for item in values:
        key, separator, value = item.partition("=")
        if (
            not separator
            or not key
            or not key.isascii()
            or not (key[0].isalpha() or key[0] == "_")
            or not all(character.isalnum() or character == "_" for character in key)
        ):
            raise ValueError(f"invalid environment override: {item!r}; expected KEY=VALUE")
        if key in reserved:
            raise ValueError(f"{key} is reserved by the benchmark harness")
        if any(part in key.upper() for part in ("TOKEN", "PASSWORD", "SECRET", "CREDENTIAL", "PRIVATE_KEY", "API_KEY")):
            raise ValueError(f"refusing to record secret-like environment variable: {key}")
        if key in overrides:
            raise ValueError(f"duplicate environment override: {key}")
        overrides[key] = value
    return overrides


def sample_environment(
    label: str, pair_index: int, overrides: dict[str, str]
) -> dict[str, str]:
    """Build the child environment and identify the current paired variant."""
    environment = os.environ.copy()
    environment.update(overrides)
    environment["RONIN_BENCHMARK_VARIANT"] = label
    environment["RONIN_BENCHMARK_PAIR_INDEX"] = str(pair_index)
    return environment


def run_sample(
    label: str,
    directory: Path,
    command: list[str],
    pair_index: int,
    sample_index: int,
    output_dir: Path,
    timeout_seconds: int,
    sample_ms: int,
    environment_overrides: dict[str, str],
) -> dict[str, Any]:
    disk_before = shutil.disk_usage(directory)
    mem_before = memory_available_bytes()
    log_path = output_dir / f"{label}-pair-{pair_index:02d}-sample-{sample_index:02d}.log"
    start = time.monotonic()
    peak_rss = 0
    timed_out = False
    process: subprocess.Popen[Any] | None = None

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command,
            cwd=directory,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            text=True,
            env=sample_environment(label, pair_index, environment_overrides),
        )
        while process.poll() is None:
            peak_rss = max(peak_rss, process_tree_rss_bytes(process.pid))
            if time.monotonic() - start > timeout_seconds:
                timed_out = True
                stop_process_group(process)
                break
            time.sleep(max(sample_ms, 50) / 1000.0)
        exit_code = process.wait()

    finished = time.monotonic()
    disk_after = shutil.disk_usage(directory)
    return {
        "label": label,
        "pair_index": pair_index,
        "sample_index": sample_index,
        "directory": str(directory),
        "git_commit": git_value(directory, "rev-parse", "HEAD"),
        "git_branch": git_value(directory, "branch", "--show-current"),
        "command": command,
        "benchmark_variant": label,
        "environment_overrides": dict(environment_overrides),
        "wall_seconds": finished - start,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "peak_sampled_rss_bytes": peak_rss,
        "rss_sample_interval_ms": max(sample_ms, 50),
        "memory_available_before_bytes": mem_before,
        "memory_available_after_bytes": memory_available_bytes(),
        "disk_free_before_bytes": disk_before.free,
        "disk_free_after_bytes": disk_after.free,
        "disk_free_delta_bytes": disk_after.free - disk_before.free,
        "log_path": str(log_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-dir", required=True, type=Path)
    parser.add_argument("--candidate-dir", required=True, type=Path)
    parser.add_argument("--baseline-label", default="upstream")
    parser.add_argument("--candidate-label", default="ronin")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--timeout-seconds", type=int, default=21600)
    parser.add_argument("--sample-ms", type=int, default=250)
    parser.add_argument("--cache-state", choices=("cold", "warm", "variant-specific", "unspecified"), default="unspecified")
    parser.add_argument("--baseline-env", action="append", default=[], metavar="KEY=VALUE",
                        help="environment override applied only to upstream/baseline samples")
    parser.add_argument("--candidate-env", action="append", default=[], metavar="KEY=VALUE",
                        help="environment override applied only to RONIN/candidate samples")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    baseline = args.baseline_dir.expanduser().resolve()
    candidate = args.candidate_dir.expanduser().resolve()
    if not baseline.is_dir() or not candidate.is_dir():
        parser.error("both worktree directories must already exist")
    if baseline == candidate:
        parser.error("baseline and candidate must be different directories")
    if args.baseline_label == args.candidate_label:
        parser.error("baseline and candidate labels must be distinct")
    baseline_status_before = git_status_porcelain(baseline)
    candidate_status_before = git_status_porcelain(candidate)
    if baseline_status_before is None or candidate_status_before is None:
        parser.error("could not inspect Git status for both worktrees")
    if baseline_status_before or candidate_status_before:
        parser.error(
            "benchmark worktrees must be clean before measurement; "
            "commit or remove tracked/untracked changes first"
        )
    if args.repeats < 1 or args.timeout_seconds < 1 or args.sample_ms < 50:
        parser.error("repeats/timeout must be positive and sample-ms must be at least 50")
    try:
        baseline_environment = parse_environment_overrides(args.baseline_env)
        candidate_environment = parse_environment_overrides(args.candidate_env)
    except ValueError as exc:
        parser.error(str(exc))
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("provide the identical workload command after --")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = args.output.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_dir = output_path.parent / f"{output_path.stem}-logs-{stamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "schema": "rattle-ronin-paired-benchmark-v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "host": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cpu_model": cpu_model(),
            "logical_cpus": os.cpu_count(),
            "memory_total_bytes": None,
            "cgroup_cpu_max": cgroup_limit("cpu.max"),
            "cgroup_memory_max": cgroup_limit("memory.max"),
        },
        "runner": {
            "label": os.environ.get("RONIN_BENCHMARK_RUNNER_LABEL")
                or os.environ.get("RUNNER_NAME")
                or platform.node(),
            "github_actions": os.environ.get("GITHUB_ACTIONS"),
            "runner_os": os.environ.get("RUNNER_OS"),
            "runner_arch": os.environ.get("RUNNER_ARCH"),
            "image_os": os.environ.get("ImageOS"),
            "image_version": os.environ.get("ImageVersion"),
        },
        "benchmark_environment": {
            name: os.environ.get(name)
            for name in (
                "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                "RAYON_NUM_THREADS", "CARGO_BUILD_JOBS",
            )
            if os.environ.get(name) is not None
        },
        "variant_environment_overrides": {
            args.baseline_label: baseline_environment,
            args.candidate_label: candidate_environment,
        },
        "worktrees_clean_at_start": True,
        "cache_state_label": args.cache_state,
        "repeats": args.repeats,
        "timeout_seconds": args.timeout_seconds,
        "command": command,
        "baseline": {
            "label": args.baseline_label,
            "directory": str(baseline),
            "git_commit": git_value(baseline, "rev-parse", "HEAD"),
            "git_branch": git_value(baseline, "branch", "--show-current"),
            "git_status_porcelain_before": baseline_status_before,
            "git_clean_before": not baseline_status_before,
        },
        "candidate": {
            "label": args.candidate_label,
            "directory": str(candidate),
            "git_commit": git_value(candidate, "rev-parse", "HEAD"),
            "git_branch": git_value(candidate, "branch", "--show-current"),
            "git_status_porcelain_before": candidate_status_before,
            "git_clean_before": not candidate_status_before,
        },
        "samples": [],
        "limitations": [
            "RSS is sampled and may miss short-lived peaks.",
            "Summed process RSS may count shared pages more than once.",
            "Disk free delta is not peak temporary disk usage.",
            "The harness does not prepare worktrees or clear caches; the operator must pin and prepare both variants.",
            "Samples run serially; host contention and thermal state must still be monitored.",
        ],
    }
    for line in read_text(Path("/proc/meminfo")).splitlines():
        if line.startswith("MemTotal:"):
            try:
                metadata["host"]["memory_total_bytes"] = int(line.split()[1]) * 1024
            except (IndexError, ValueError):
                pass
            break

    labels = [
        (args.baseline_label, baseline),
        (args.candidate_label, candidate),
    ]
    for pair_index in range(1, args.repeats + 1):
        order = labels if pair_index % 2 else list(reversed(labels))
        for sample_index, (label, directory) in enumerate(order, start=1):
            sample = run_sample(
                label, directory, command, pair_index, sample_index,
                output_dir, args.timeout_seconds, args.sample_ms,
                baseline_environment if label == args.baseline_label else candidate_environment,
            )
            metadata["samples"].append(sample)
            print(
                f"pair={pair_index} variant={label} "
                f"seconds={sample['wall_seconds']:.2f} "
                f"exit={sample['exit_code']} timeout={sample['timed_out']}",
                flush=True,
            )

    metadata["summary"] = {
        args.baseline_label: summarize(
            [s for s in metadata["samples"] if s["label"] == args.baseline_label]
        ),
        args.candidate_label: summarize(
            [s for s in metadata["samples"] if s["label"] == args.candidate_label]
        ),
    }
    baseline_status_after = git_status_porcelain(baseline)
    candidate_status_after = git_status_porcelain(candidate)
    metadata["baseline"]["git_status_porcelain_after"] = baseline_status_after
    metadata["baseline"]["git_clean_after"] = baseline_status_after == ""
    metadata["candidate"]["git_status_porcelain_after"] = candidate_status_after
    metadata["candidate"]["git_clean_after"] = candidate_status_after == ""
    metadata["worktrees_clean_after"] = (
        baseline_status_after == "" and candidate_status_after == ""
    )
    metadata["paired_comparison"] = paired_comparison(
        metadata["samples"], args.baseline_label, args.candidate_label
    )
    output_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"JSON report: {output_path}")
    print(f"Logs: {output_dir}")
    failures = sum(1 for s in metadata["samples"] if s["exit_code"] != 0 or s["timed_out"])
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
