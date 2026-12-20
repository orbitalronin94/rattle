#!/usr/bin/env bash
# Prepare the same AnTT/stage-0 inputs in one pinned Rattle worktree.
set -euo pipefail

target="${1:?usage: prepare_bootstrap_stage0.sh /path/to/rattle}"
target="$(cd "$target" && pwd -P)"
if [[ ! -f "$target/bootstrap.sh" || ! -f "$target/bootstrap/steps.sh" ]]; then
  echo "error: target is not a Rattle source directory: $target" >&2
  exit 2
fi

cd "$target"
source bootstrap/steps.sh
build_antt
generate_sources
bootstrap/mounts/generate.sh

test -x build/cargo/release/antt
test -d build/mounts
echo "RONIN_STAGE0_PREPARED=1"
echo "RONIN_STAGE0_SOURCE_COMMIT=$(git rev-parse HEAD)"
