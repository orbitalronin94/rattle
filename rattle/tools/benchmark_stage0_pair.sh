#!/usr/bin/env bash
# Run only the AnTT-driven stage-0 compiler build, preserving or discarding
# the AnTT cache according to the explicitly supplied variant environment.
set -euo pipefail

if [[ ! -f bootstrap/steps.sh ]]; then
  echo "error: run this script from a Rattle source directory" >&2
  exit 2
fi

source bootstrap/steps.sh
: "${RATTLE_PERSIST_ANTT_CACHE:=0}"
case "$RATTLE_PERSIST_ANTT_CACHE" in
  0)
    cache_policy="per-stage-cold"
    cache_dir="$PWD/build/stage1/antt-cache"
    ;;
  1)
    cache_policy="persistent-warm"
    cache_dir="$PWD/build/antt-cache"
    ;;
  *)
    echo "error: RATTLE_PERSIST_ANTT_CACHE must be 0 or 1" >&2
    exit 2
    ;;
esac

output="build/stage1/bootstrap"
# stage0.sh resumes from OUTPUT.work unless that directory is removed. Clear
# it for every sample so timings measure a complete stage-0 build, not a
# progressively warmed/resumed build. Keep only the explicitly selected
# AnTT cache across candidate samples.
work_dir="$PWD/$output.work"
rm -rf build/stage1 "$work_dir"
mkdir -p build/stage1 "$cache_dir"
export ANTT_CACHE_DIR="$cache_dir"
echo "RONIN_ANTT_CACHE_POLICY=$cache_policy"
echo "RONIN_ANTT_CACHE_DIR=$ANTT_CACHE_DIR"
cache_files_before="$(find "$cache_dir" -type f | wc -l | tr -d ' ')"
echo "RONIN_ANTT_CACHE_FILES_BEFORE=$cache_files_before"
compile_with_antt "$output"
cache_files_after="$(find "$cache_dir" -type f | wc -l | tr -d ' ')"
echo "RONIN_ANTT_CACHE_FILES_AFTER=$cache_files_after"

if [[ ! -f "$output" ]]; then
  echo "error: stage-0 compiler output is missing: $output" >&2
  exit 1
fi
digest="$(sha256sum "$output" | awk '{print $1}')"
echo "RONIN_STAGE0_BOOTSTRAP_SHA256=$digest"
