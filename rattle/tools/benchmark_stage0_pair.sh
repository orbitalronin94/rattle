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

rm -rf build/stage1
mkdir -p build/stage1 "$cache_dir"
export ANTT_CACHE_DIR="$cache_dir"
echo "RONIN_ANTT_CACHE_POLICY=$cache_policy"
echo "RONIN_ANTT_CACHE_DIR=$ANTT_CACHE_DIR"
compile_with_antt build/stage1/bootstrap

output="build/stage1/bootstrap"
if [[ ! -f "$output" ]]; then
  echo "error: stage-0 compiler output is missing: $output" >&2
  exit 1
fi
digest="$(sha256sum "$output" | awk '{print $1}')"
echo "RONIN_STAGE0_BOOTSTRAP_SHA256=$digest"
