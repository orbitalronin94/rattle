# Paired benchmark release gate / Gate de benchmark pareado

## Purpose / Objetivo

**EN:** This gate prevents a benchmark report from being described as a v1 performance win unless the candidate beats its pinned baseline in every valid pair. It is intentionally strict. It validates evidence; it does not make two workloads or images functionally equivalent.

**ES:** Este gate impide presentar un informe como victoria de rendimiento para v1 salvo que el candidato supere a su baseline fijado en todas las parejas válidas. Es deliberadamente estricto. Valida la evidencia; no convierte dos cargas o imágenes en funcionalmente equivalentes.

## Measurement protocol / Protocolo

1. Prepare separate upstream and candidate Git worktrees at different, pinned commits.
2. Keep both worktrees clean. The runner rejects tracked or untracked changes before measuring and records their status before and after the run.
3. Use the same command, dependencies, environment, runner class, CPU/RAM limits, and cache policy.
4. Set \`--cache-state cold\` or \`--cache-state warm\`; do not use \`unspecified\` for a release gate.
5. Run at least ten paired repetitions. The harness alternates execution order to reduce order bias.
6. Preserve the JSON report and all sample logs. The report records host/runner identity, cgroup CPU and memory limits where available, relevant thread/build environment variables, commits, and sampled resource use.
7. Do not compare unlike feature sets. If equivalent functionality cannot be constructed, document the difference and do not claim a winner.

## Run / Ejecución

Example (prepare the worktrees and output directory before running):

\`\`\`sh
python3 rattle/tools/benchmark_pair.py \\
  --baseline-dir /tmp/rattle-upstream \\
  --candidate-dir /tmp/rattle-ronin \\
  --output artifacts/rattle-paired.json \\
  --repeats 10 \\
  --cache-state cold \\
  -- bash ./bootstrap.sh

python3 rattle/tools/benchmark_gate.py artifacts/rattle-paired.json
\`\`\`

The default gate requires at least ten valid pairs, zero invalid pairs, distinct pinned commits, clean worktrees before and after, successful raw samples, and a strict candidate wall-time win in every pair. A tie is a failure. The default minimum speedup is strictly greater than 1.0 in every pair.

To add a sampled-RSS non-regression requirement:

\`\`\`sh
python3 rattle/tools/benchmark_gate.py \\
  artifacts/rattle-paired.json \\
  --require-memory-nonregression
\`\`\`

The RSS values are sampled and can miss short-lived peaks; summed process RSS may double-count shared pages. They are guardrail evidence, not perfect physical-memory accounting.

## Release interpretation / Interpretación de release

- **PASS:** the report satisfies the configured strict gate for this exact workload, runner, cache state, and pinned commits.
- **FAIL:** at least one pair ties/loses, a pair is invalid, a worktree is dirty, a sample fails, commits are not pinned distinctly, or the evidence is incomplete.
- **NOT COMPARABLE:** workloads, dependencies, features, or runner conditions differ. Do not convert this into PASS.
- A PASS for one component does not imply a PASS for the whole distribution. Every critical component and supported runner class needs its own valid comparison.
- Correctness, reliability, security, and performance remain separate gates. Passing a performance gate cannot compensate for a correctness or security failure.

## Limits / Límites

This gate evaluates paired wall time and optionally sampled RSS from \`benchmark_pair.py\`. It does not provide statistical confidence intervals, control thermal/frequency state, guarantee exclusive runner hardware, or prove functional equivalence. Runner contention and measurement noise must be monitored; preserve repeated runs and investigate any unstable result. A future revision may add confidence intervals and hardware performance counters once the runner environment supports them reliably.
