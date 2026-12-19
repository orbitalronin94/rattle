#!/usr/bin/env python3
"""Measure a Rattle bootstrap without changing compiler behavior.

Run from any directory:
  python3 rattle/tools/benchmark_bootstrap.py
  python3 rattle/tools/benchmark_bootstrap.py --compiler build/rattle

The report records machine/toolchain metadata, wall time, sampled process-tree
RSS, stage durations, exit status, and a complete bootstrap log. RSS sampling is
best-effort on Linux and should be treated as a lower bound between samples.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import re
import selectors
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone


STAGE_RE = re.compile(r"^Stage (\d+)$")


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
    """Sum resident pages for the root process and currently visible descendants."""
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


def command_version(command: list[str]) -> str | None:
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=10, check=False
        )
        output = (result.stdout or result.stderr).strip().splitlines()
        return output[0] if output else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def cpu_model() -> str | None:
    for line in read_text(Path("/proc/cpuinfo")).splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[-1].strip()
    return platform.processor() or None


def record_stage(line: str, now: float, stage_started: dict[str, float],
                 stage_durations: dict[str, float]) -> None:
    """Record a stage marker from either the live stream or the final pipe drain."""
    match = STAGE_RE.match(line.strip())
    if not match:
        return
    stage = match.group(1)
    if stage in stage_started:
        stage_durations[stage] = now - stage_started[stage]
    stage_started[stage] = now


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compiler",
        help="existing compiler path passed to bootstrap.sh (optional)",
    )
    parser.add_argument(
        "--output",
        help="JSON report path (default: build/benchmark/bootstrap-UTC_TIMESTAMP.json)",
    )
    parser.add_argument(
        "--sample-ms",
        type=int,
        default=250,
        help="process-tree RSS sampling interval in milliseconds (default: 250)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    build_dir = repo_root / "build" / "benchmark"
    build_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = Path(args.output).resolve() if args.output else build_dir / f"bootstrap-{stamp}.json"
    log_path = report_path.with_suffix(".log")
    command = ["bash", "./bootstrap.sh"]
    if args.compiler:
        # Resolve against the caller's directory before Popen changes cwd.
        command.append(str(Path(args.compiler).expanduser().resolve()))

    disk_before = shutil.disk_usage(repo_root)
    metadata = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "repository": str(repo_root),
        "git_commit": command_version(["git", "-C", str(repo_root), "rev-parse", "HEAD"]),
        "git_branch": command_version(["git", "-C", str(repo_root), "branch", "--show-current"]),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": cpu_model(),
        "logical_cpus": os.cpu_count(),
        "memory_total_bytes": None,
        "memory_available_before_bytes": memory_available_bytes(),
        "rustc": command_version(["rustc", "--version"]),
        "cargo": command_version(["cargo", "--version"]),
        # Do not invoke Bazelisk here: "bazel --version" can trigger a network
        # download and contaminate a supposedly observational benchmark.
        "bazel_executable": shutil.which("bazel"),
        "disk_free_before_bytes": disk_before.free,
        "disk_total_bytes": disk_before.total,
    }
    for line in read_text(Path("/proc/meminfo")).splitlines():
        if line.startswith("MemTotal:"):
            try:
                metadata["memory_total_bytes"] = int(line.split()[1]) * 1024
            except (IndexError, ValueError):
                pass
            break

    stage_started: dict[str, float] = {}
    stage_durations: dict[str, float] = {}
    start = time.monotonic()
    peak_rss = 0
    sample_interval = max(args.sample_ms, 50) / 1000.0
    next_sample = start
    return_code: int | None = None

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command,
            cwd=repo_root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert process.stdout is not None
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)

        while process.poll() is None:
            now = time.monotonic()
            if now >= next_sample:
                peak_rss = max(peak_rss, process_tree_rss_bytes(process.pid))
                next_sample = now + sample_interval

            events = selector.select(timeout=min(0.1, sample_interval))
            for key, _ in events:
                line = key.fileobj.readline()
                if not line:
                    continue
                sys.stdout.write(line)
                sys.stdout.flush()
                log.write(line)
                log.flush()
                record_stage(line, time.monotonic(), stage_started, stage_durations)

        # Drain any output buffered immediately before process exit.
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            log.write(line)
            record_stage(line, time.monotonic(), stage_started, stage_durations)
        return_code = process.wait()
        selector.close()

    finished = time.monotonic()
    for stage, stage_start in stage_started.items():
        if stage not in stage_durations:
            stage_durations[stage] = finished - stage_start

    disk_after = shutil.disk_usage(repo_root)
    report = {
        "metadata": metadata,
        "command": command,
        "working_directory": str(repo_root),
        "verification_mode": "standard Rattle bootstrap pipeline",
        "wall_seconds": finished - start,
        "peak_sampled_process_tree_rss_bytes": peak_rss,
        "rss_sample_interval_ms": max(args.sample_ms, 50),
        "stage_durations_seconds": stage_durations,
        "memory_available_after_bytes": memory_available_bytes(),
        "disk_free_after_bytes": disk_after.free,
        "disk_free_delta_bytes": disk_after.free - disk_before.free,
        "log_path": str(log_path),
        "exit_code": return_code,
        "success": return_code == 0,
        "measurement_note": (
            "RSS is the sampled sum of process RSS from /proc; it may miss short-lived peaks "
            "and can count shared pages more than once. Disk delta is not peak temporary disk usage."
        ),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\nBenchmark report: {report_path}")
    print(f"Bootstrap log:    {log_path}")
    print(f"Exit code:        {return_code}")
    print(f"Wall time:        {report['wall_seconds']:.1f}s")
    print(f"Peak sampled RSS: {peak_rss / (1024 ** 3):.2f} GiB")
    return return_code or 0


if __name__ == "__main__":
    raise SystemExit(main())
