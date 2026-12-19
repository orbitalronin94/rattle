# RATTLE-RONIN: fast, affordable, verified toolchain

## Mission

Keep Rattle's defining guarantees—memory safety, contracts, proof checking, and a verified path from MIR to executable—while making the toolchain practical on modest machines and making the edit-to-result loop much faster.

Performance work must never silently turn a verified build into an unproved one. Every speed/footprint claim must identify the verification level and the exact build mode used.

RONIN integration is a second, concrete acceptance workload: a small `.ronin` model must be parsed, represented in a stable IR, checked against explicit mathematical contracts, and executed through Rattle-generated code.

## Repository roles

- **Rattle** remains the general-purpose language, compiler, proof pipeline, and executable backend.
- **AnTT** remains the proof assistant and checker. We optimize how often and how much it must check, not weaken its kernel.
- **ronin-lang** supplies the domain syntax, current Rust reference parser/solver/simulator, fixtures, and Python/Rust conformance corpus. Its compiler annex is a design proposal, not an implemented general-purpose compiler.
- **RONIN IR** is initially an interchange boundary and test oracle. It is not treated as a verified IR until its schema, semantics, and translation theorem are specified.

## Current baseline from repository documentation and source

| Area | Current documented/observed state |
|---|---|
| Clean Rattle bootstrap | About 4–6 hours on 12 cores; bootstrap asks for 32 GiB RAM |
| General build environment | x86-64 Linux, AVX2, 16 GiB RAM, about 10 GB disk, network, GCC and Bazelisk |
| Full test suite | About 90 + 45 minutes on 12 cores; allow 32 GiB RAM and 100 GB disk |
| Rebuild from an existing compiler | About 45 minutes, according to `rattle/README.md` |
| Incremental developer loop | `rattle build --unproved --incremental/--watch` and `.dev` targets exist; unproved builds have no guarantees |
| AnTT build | Cargo release build; workspace release profile uses fat LTO and one codegen unit |
| AnTT proof cache | Declaration-level checking/cache exists; bootstrap sets `ANTT_CACHE_DIR` under `build/stage1` |
| Bootstrap stages | Stage 1–5 directories are removed at the start; stages 4 and 5 are rebuilt and compared byte-for-byte |
| Memory-aware bootstrap | `compile_with_antt` estimates concurrency from available RAM at roughly 4.3 GiB per job |
| RONIN implementation | Rust parser/AST/validator/solver/simulator and JSON IR exist; the compiler architecture document explicitly describes a proposed architecture |

These are repository-reported baselines, not independently benchmarked measurements from this branch. The first implementation task is to reproduce them and record machine details.

## Design rules

1. **Proof-preserving by default.** A verified build must still discharge every required obligation. No cache hit may be trusted without content-addressed inputs and integrity/provenance checks.
2. **Separate modes honestly.** Fast edit loops may use unproved output, but it must be visibly labelled experimental and must never be confused with a verified artifact.
3. **Incrementality before cleverness.** Reuse unchanged declarations, interfaces, proof results, generated sources, and compiler stages where their complete dependency fingerprints match.
4. **Bound memory, not just CPU.** Schedule jobs from measured peak resident memory and available RAM; avoid OOM-driven retries and excessive parallelism.
5. **Cheap clean builds.** Reduce peak memory, disk amplification, network dependence, and unnecessary rebuilds; provide a low-resource profile without making unsupported claims about its limits.
6. **Reproducible evidence.** Compare clean and warm builds, verify cache invalidation, and preserve byte-for-byte bootstrap checks where applicable.
7. **No silent semantic drift.** RONIN's Rust/Python parity fixtures and mathematical reference cases remain regression oracles; any discrepancy must be resolved, not normalized away.

## First cache experiment (opt-in)

The bootstrap currently deletes `build/stage1` through `build/stage5` before rebuilding, while `ANTT_CACHE_DIR` lives inside `build/stage1`. That makes the AnTT cache cold on every bootstrap even though AnTT's documented cache is declaration-grained and content-addressed with recorded reads/unfolds. The repository has an `antt:incremental_oracle` test that compares warm-cache results with fresh-cache results across randomized edits.

This branch adds an experimental opt-in:

```sh
RATTLE_PERSIST_ANTT_CACHE=1 ./bootstrap.sh
```

It stores the cache under `build/antt-cache`; the default remains unchanged. This is intentionally opt-in until a serial warm/cold bootstrap comparison and the full `antt:incremental_oracle` gate pass. AnTT explicitly treats cache contents as trusted: never share this cache with untrusted builds or concurrent bootstraps, and use a fresh cache for ground-truth verification. No proof is skipped by this experiment; it changes only cache lifetime.

## Workstreams and order

### A. Measurement harness — first

Record for each build:
- wall-clock time per stage and total;
- peak RSS and peak concurrent jobs;
- disk usage before/after and temporary peak;
- CPU model, logical cores, RAM, OS, toolchain versions;
- cache state (cold/warm), network use, and exact commit;
- verified/unproved mode, number of proof obligations checked/reused/failed;
- artifact hash and whether bootstrap reproducibility checks passed.

Required workloads:
1. clean bootstrap;
2. bootstrap with an unchanged warm cache;
3. one leaf implementation edit;
4. one proof-only edit;
5. one shared interface/specification edit;
6. one RONIN fixture/model edit;
7. full verification and the smallest relevant test target.

### B. Build graph and cache audit

Inspect every invalidation edge in `rattle/bootstrap/steps.sh`, Bazel rules, generated-source hashes, AnTT cache keys, and Cargo build settings.

Initial hypotheses to test, not assume:
- Preserve reusable stage outputs across invocations when source, toolchain, flags, dependency hashes, and trust provenance match.
- Move the AnTT declaration cache out of the stage directory only if its keys include all semantic inputs and cache integrity is checked.
- Avoid regenerating and rechecking unchanged generated sources and call tables.
- Make crate scheduling memory-aware and dependency-aware, with a configurable RAM budget.
- Measure whether AnTT's fat LTO / one codegen unit is worth its compile-time and memory cost; compare alternative profiles without changing proof semantics.
- Separate frontend/interface, proof, and backend invalidation so a local implementation edit does not rebuild unrelated work.
- Add a small, explicit target set for fast CI feedback, while keeping full proof/test gates for release.

### C. Low-resource toolchain profile

Create a documented, conservative build profile for fewer cores and less RAM. It must:
- cap parallel jobs from a user-configurable memory budget;
- avoid debug-info and intermediate-artifact disk explosions where not needed;
- reuse pinned dependencies and toolchain artifacts;
- fail early with a useful resource estimate instead of failing deep into bootstrap;
- never silently skip proof checking.

Candidate validation machines: 2 cores / 4 GiB, 4 cores / 8 GiB, and 4 cores / 16 GiB. These are targets to test, not current compatibility claims. If a full verified bootstrap cannot fit, report the exact limiting stage and provide a safe remote/bootstrap-artifact workflow without pretending the local build was verified.

### D. RONIN vertical slice

Start with the existing `examples/maquinas.ronin` fixture:
1. Parse it with the existing ronin-lang Rust parser.
2. Define a versioned, typed RONIN input IR; keep the current JSON IR as an interchange format during migration.
3. Specify the PUSFRE equations and resource-allocation invariants mathematically.
4. Implement the smallest Rattle library for those equations, with contracts for valid inputs, finite/non-negative fitness, allocation conservation, and deterministic results.
5. Prove the contracts in AnTT and compile a small executable through Rattle's verified path.
6. Compare outputs with the Python and Rust reference runtimes over shared positive/negative fixtures and numeric tolerances.
7. Keep the Rust parser/solver as a reference implementation until the Rattle implementation passes the conformance suite.

Do not port the whole Rust solver blindly: its current implementation is not itself proof-verified, and some MDES features are explicitly incomplete. Preserve the MIT notices if code is reused. Prefer reimplementing small mathematical kernels against explicit specifications.

## Acceptance gates

A change is accepted only if:
- verified build status and proof obligations are unchanged or stronger;
- all relevant tests and RONIN conformance fixtures pass;
- cache invalidation tests prove that changing a dependency/specification cannot reuse a stale result;
- clean and warm measurements are reported separately;
- peak memory and disk are measured, not inferred from job counts;
- bootstrap reproducibility checks still pass where the change touches bootstrap stages.

No numeric speedup target is declared until the baseline harness has measured the same workloads on the same machine.

## First implementation sequence

1. Land this plan on an isolated branch.
2. Add a baseline/measurement script and machine-readable JSON report without changing compiler semantics.
3. Instrument bootstrap stages and cache behavior.
4. Reproduce clean/warm measurements.
5. Select the highest-value cache/scheduling experiment and run it behind a reversible flag.
6. Begin the RONIN PUSFRE vertical slice once the measurement harness can track its compile and proof costs.
