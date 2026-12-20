# Rattle Ronin — comparación con Rattle upstream
# Rattle Ronin — comparison against upstream Rattle

> **Idioma / Language:** castellano y English. Cada sección en español va seguida de su versión inglesa.

## 1. Origen del proyecto / Project origin

Rattle Ronin nace al detectar el potencial técnico de [Rattle, publicado por Anthropic](https://github.com/anthropics/rattle). Su README lo presenta como una *research preview*, indica que no está mantenido y que no acepta contribuciones. Al no existir una vía práctica para contribuir al desarrollo upstream y necesitar un ritmo de evolución distinto, decidí estudiar su arquitectura, trabajar desde un fork y llevar sus ideas hacia una distribución Linux, integrándolas con soluciones que ya había desarrollado en **ronin-lang**.

No es un proyecto que pretenda atribuirse el trabajo original: conservamos la procedencia, licencias y avisos, y distinguimos claramente el código heredado, los cambios del fork y las tecnologías propias. Rattle Ronin es el proyecto de distribución; Rattle, AnTT y ronin-lang son tecnologías que pueden integrarse en ella.

Rattle Ronin began after identifying the technical potential of [Rattle, published by Anthropic](https://github.com/anthropics/rattle). Its README describes it as a *research preview*, says it is not maintained, and states that it is not accepting contributions. With no practical upstream contribution path and a need for a different development pace, I studied its architecture, forked the project, and began bringing its ideas into a Linux distribution together with solutions I had already developed in **ronin-lang**.

This project does not claim authorship of the original work. We preserve provenance, licenses, and notices, and clearly distinguish inherited code, fork changes, and our own technologies. Rattle Ronin is the distribution project; Rattle, AnTT, and ronin-lang are technologies that may be integrated into it.

## 2. Dos líneas de comparación independientes / Two independent comparison tracks

No mezclaremos el rendimiento del compilador con el rendimiento de la distribución. Son productos y preguntas distintas.

We will not mix compiler performance with distribution performance. They are different products and different questions.

### Línea A — Rattle upstream vs Rattle Ronin / Track A — upstream Rattle vs Rattle Ronin

**Pregunta:** ¿qué mejora realmente nuestro fork y qué aportan nuestras soluciones de ronin-lang frente al Rattle original?

**Question:** what does our fork actually improve, and what do our ronin-lang solutions add compared with original Rattle?

Referencia upstream fijada para la primera comparación:

- Repositorio: [anthropics/rattle](https://github.com/anthropics/rattle)
- Rama consultada: `main`
- Commit observado el 19-12-2026: `3237c1496bb7566637d2bacf51c67d8c984d4e56`
- El commit se debe conservar como baseline inmutable de esta ronda. Una nueva versión upstream abre una nueva ronda; nunca sustituye retroactivamente la referencia.

First upstream reference for the initial comparison:

- Repository: [anthropics/rattle](https://github.com/anthropics/rattle)
- Branch inspected: `main`
- Commit observed on 2026-12-19: `3237c1496bb7566637d2bacf51c67d8c984d4e56`
- Preserve this commit as the immutable baseline for this round. A later upstream revision starts a new round; it never silently replaces the reference.

**Métricas / Metrics**

| Área / Area | Qué registrar / What to record |
|---|---|
| Build limpio / Clean build | tiempo total, tiempo por etapa, éxito y reproducibilidad / total time, per-stage time, success and reproducibility |
| Build incremental / Incremental build | tiempo tras cambios locales, de interfaz y de especificación / time after leaf, interface and specification edits |
| Memoria / Memory | RSS máximo muestreado, memoria disponible y OOM / sampled peak RSS, available memory and OOMs |
| Disco / Disk | espacio temporal, tamaño de artefactos y cachés / temporary space, artifact and cache sizes |
| Verificación / Verification | obligaciones comprobadas, reutilizadas, fallidas y modo verificado/no verificado / checked, reused and failed obligations; verified/unverified mode |
| Corrección / Correctness | suites, fixtures, equivalencia de resultados y regresiones / test suites, fixtures, output equivalence and regressions |
| Compatibilidad / Compatibility | programas y ejemplos upstream que siguen compilando / upstream programs and examples that still compile |
| ronin-lang | parseo, IR, conformance, ejecución y coste de integración / parsing, IR, conformance, execution and integration cost |
| Desarrollo / Developer loop | tiempo de edición a resultado y pasos manuales / edit-to-result time and manual steps |

No se aceptará una mejora de velocidad si se consigue omitiendo pruebas, reduciendo obligaciones, usando artefactos no verificados o debilitando garantías. Los resultados verificados y no verificados se reportan por separado.

A speed improvement is rejected if it comes from skipping tests, reducing proof obligations, using unverified artifacts, or weakening guarantees. Verified and unverified results must be reported separately.

### Línea B — Rattle Ronin distro vs Alpine / Track B — Rattle Ronin distribution vs Alpine

Esta línea mide el sistema operativo completo: arranque, servicios, memoria, tamaño, rendimiento de workloads, instalación, actualización, recuperación, seguridad y compatibilidad. Alpine equivalente es el control; no es una comparación de compiladores.

This track measures the complete operating system: boot, services, memory, image size, workload performance, installation, updates, recovery, security, and compatibility. Equivalent Alpine is the control; this is not a compiler comparison.

La metodología y el scorecard de la distro están en [distro/ROADMAP.md](../distro/ROADMAP.md).

The distribution methodology and scorecard are in [distro/ROADMAP.md](../distro/ROADMAP.md).

## 3. Protocolo pareado / Paired protocol

1. Ejecutar upstream y fork en el mismo host, con el mismo sistema, CPU, RAM, almacenamiento, dependencias, toolchain y límites de recursos.
2. Fijar ambos commits, configuración, flags, variables de entorno y estado de caché.
3. Ejecutar al menos 10 pares; alternar el orden A/B para reducir sesgos térmicos y de caché.
4. Separar pruebas frías y calientes. No mezclar builds limpios con incrementales.
5. Conservar cada resultado individual, mediana, p95, dispersión, exit code, logs y JSON bruto.
6. Verificar los artefactos y sus hashes. En builds verificados, registrar explícitamente las obligaciones y el estado de AnTT.
7. Repetir en perfiles modestos y en una máquina de referencia con recursos suficientes.
8. Publicar también empates, regresiones y pruebas fallidas.

1. Run upstream and fork on the same host, OS, CPU, RAM, storage, dependencies, toolchain, and resource limits.
2. Pin both commits, configuration, flags, environment variables, and cache state.
3. Run at least 10 pairs; alternate A/B order to reduce thermal and cache bias.
4. Keep cold and warm tests separate. Never mix clean and incremental builds.
5. Preserve every individual result, median, p95, spread, exit code, logs, and raw JSON.
6. Verify artifacts and hashes. For verified builds, explicitly record proof obligations and AnTT status.
7. Repeat on modest profiles and on a reference machine with sufficient resources.
8. Publish ties, regressions, and failed tests as well as wins.

## 4. Workloads iniciales / Initial workloads

| ID | Workload | Objetivo / Purpose |
|---|---|---|
| A1 | Bootstrap limpio / Clean bootstrap | coste real de construir el compilador / real compiler build cost |
| A2 | Bootstrap con caché caliente / Warm-cache bootstrap | reutilización segura / safe reuse |
| A3 | Cambio en implementación hoja / Leaf implementation edit | invalidación mínima / minimal invalidation |
| A4 | Cambio de interfaz compartida / Shared interface edit | invalidación correcta de dependencias / correct dependency invalidation |
| A5 | Cambio solo de prueba o prueba formal / Proof-only edit | coste de verificación / verification cost |
| A6 | Cambio de especificación / Specification edit | seguridad de caché y re-verificación / cache safety and re-verification |
| A7 | Corpus ronin-lang / ronin-lang corpus | integración, conformance y resultados / integration, conformance and outputs |
| A8 | Suite completa / Full suite | cobertura y regresiones / coverage and regressions |

El runner inicial ya está implementado en `rattle/tools/benchmark_pair.py`. Ejecuta el mismo comando en dos worktrees preparados y fijados, alterna el orden por pareja y conserva logs, commits, tiempos, RSS muestreado, memoria disponible, cambios de disco y JSON bruto. El informe calcula además comparaciones pareadas: speedup del candidato (baseline/candidato), razón de memoria, parejas válidas, victorias, empates y derrotas. Solo entran en la comparación las parejas donde ambas variantes terminan correctamente; los fallos permanecen en el informe y no se maquillan. El harness no crea worktrees ni limpia cachés: la preparación fría/caliente debe declararse y hacerse explícitamente.

The initial runner is implemented in `rattle/tools/benchmark_pair.py`. It executes the same command in two prepared, pinned worktrees, alternates order by pair, and preserves logs, commits, timings, sampled RSS, available memory, disk deltas, and raw JSON. The report also computes paired comparisons: candidate speedup (baseline/candidate), memory ratio, valid pairs, wins, ties, and losses. Only pairs where both variants finish successfully enter the comparison; failures remain in the report and are not hidden. The harness does not create worktrees or clear caches: cold/warm preparation must be declared and performed explicitly.

## 5. Reglas de aceptación / Acceptance rules

- Misma funcionalidad y mismas garantías antes de comparar velocidad.
- Un resultado solo cuenta si ambas variantes completan el mismo trabajo.
- La caché debe invalidarse ante cualquier cambio semántico relevante.
- El modo no verificado nunca se presentará como equivalente al verificado.
- Una diferencia dentro del ruido se considera empate.
- Cada mejora debe incluir coste, regresiones y límites.
- No se modifica la referencia upstream fijada dentro de una ronda.
- Cada cambio aceptado debe poder revertirse.

- Same functionality and guarantees before comparing speed.
- A result counts only if both variants complete the same work.
- Caches must invalidate on every relevant semantic change.
- Unverified mode must never be presented as equivalent to verified mode.
- A difference within measurement noise is a tie.
- Every improvement must include its costs, regressions, and limits.
- The pinned upstream reference does not change during a round.
- Every accepted change must be reversible.

## 6. Estado / Status

**Estado:** runner pareado y gate estricto implementados; el runner admite variables por variante. El gate actual rechaza NaN/Inf/overflow, commits no fijados, ratios/deltas por pareja que no coincidan con tiempos/RSS brutos y resúmenes agregados manipulados. Se añadieron regresiones; 18 tests definidos, pero el HEAD actual aún no tiene CI. El primer torneo stage 0 tiene workflow manual, scripts de preparación, validación de política de caché y verificación byte a byte, pero aún no se ha ejecutado. No existe una cifra válida de ventaja frente a upstream.

**Status:** paired runner and strict gate implemented; the runner supports per-variant environment variables. The current gate rejects NaN/Inf/overflow, unpinned commits, pair ratios/deltas that disagree with raw time/RSS, and tampered aggregate summaries. Regression tests were added; 18 tests are defined, but current HEAD has no CI. The first stage-0 tournament has a manual workflow, preparation scripts, cache-policy validation, and byte-identity validation, but has not run. There is no valid measured upstream win.


## 7. Auditoría del bootstrap y primer torneo de caché / Bootstrap audit and first cache tournament

### Hallazgos confirmados / Confirmed findings

Comparing the fork's `main` against upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` shows 24 fork commits and 84 changed files. Most of that work is the Linux distribution, RONIN Core, tests and documentation. Inside the upstream compiler/toolchain tree, the only behavioral source change so far is `rattle/bootstrap.sh`; the Rattle compiler sources, AnTT sources and x86 model have not yet been optimized by this fork.

La comparación de `main` del fork con el commit upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56` muestra 24 commits propios y 84 archivos cambiados. La mayor parte corresponde a la distribución Linux, RONIN Core, tests y documentación. Dentro del árbol upstream del compilador/toolchain, el único cambio de comportamiento hasta ahora está en `rattle/bootstrap.sh`; este fork aún no ha optimizado el código fuente del compilador Rattle, AnTT ni el modelo x86.

That bootstrap change is opt-in: `RATTLE_PERSIST_ANTT_CACHE=1` moves `ANTT_CACHE_DIR` from `build/stage1/antt-cache` to `build/antt-cache`, outside the stage directories deleted at the beginning of each bootstrap. The default remains upstream-compatible. This is a cache-lifetime experiment, not yet a demonstrated compiler speedup.

Ese cambio de bootstrap es opcional: `RATTLE_PERSIST_ANTT_CACHE=1` mueve `ANTT_CACHE_DIR` de `build/stage1/antt-cache` a `build/antt-cache`, fuera de los directorios de etapa que se borran al iniciar cada bootstrap. El comportamiento predeterminado sigue siendo compatible con upstream. Es un experimento sobre la vida útil de la caché, no una mejora de velocidad del compilador demostrada.

Other important observations from source / Otras observaciones importantes del código:

- `rattle/bootstrap.sh` deletes `build/stage1` through `build/stage5`, but does not delete `build/cargo`; Cargo target artifacts can therefore survive a repeated bootstrap.
- `rattle/bootstrap/steps.sh:build_antt` builds AnTT from its pinned Cargo lock and checks that the generated lock does not introduce crates outside the approved AnTT lock.
- `compile_with_antt` estimates parallel jobs from `MemAvailable` at roughly 4.3 GB per job, capped by `nproc`. This is a useful memory guardrail, but it reads host `/proc/meminfo`; cgroup limits should be recorded and checked separately.
- `optimize` caps concurrent crate jobs by `nproc`, without the same explicit per-job memory estimate. This is a candidate for a memory-budget-aware scheduler, not proof that the current scheduler is wrong.
- `compile` walks crates in dependency order, overlapping an object compile with interface/codegen-interface work for that crate, then waits before moving to the next crate. A dependency-DAG scheduler may expose more parallelism, but must preserve interface ordering.
- `generate_sources` and `hash_logic` regenerate derived source and call-table material. `bootstrap/mounts/generate.sh` already compares generated directories before replacing them; any cache must preserve that hash-based correctness and not simply skip generation.
- AnTT release builds use fat LTO and one codegen unit. The trusted existing-compiler path already asks Cargo for LTO off and 16 codegen units when rebuilding AnTT; these modes must be reported separately and never compared as if they offered identical guarantees.

- `rattle/bootstrap.sh` borra `build/stage1` a `build/stage5`, pero no borra `build/cargo`; por tanto, los artefactos de Cargo pueden sobrevivir entre bootstraps.
- `rattle/bootstrap/steps.sh:build_antt` construye AnTT con su Cargo.lock fijado y comprueba que el lock generado no introduzca crates fuera de la lista aprobada.
- `compile_with_antt` estima los jobs a partir de `MemAvailable`, aproximadamente 4,3 GB por job, con límite en `nproc`. Es una salvaguarda útil, pero lee `/proc/meminfo` del host; hay que registrar y comprobar por separado los límites cgroup.
- `optimize` limita los jobs simultáneos por `nproc`, sin la misma estimación explícita de memoria por job. Es una hipótesis para un scheduler consciente del presupuesto de memoria, no una prueba de que el actual sea incorrecto.
- `compile` recorre los crates en orden de dependencias, solapando la compilación del objeto con el trabajo de interfaz/codegen-interface del crate actual y esperando antes de avanzar. Un scheduler del DAG podría exponer más paralelismo, pero debe preservar el orden de interfaces.
- `generate_sources` y `hash_logic` regeneran fuentes derivadas y material de la call table. `bootstrap/mounts/generate.sh` ya compara directorios generados antes de reemplazarlos; cualquier caché debe preservar esa corrección basada en hashes y no limitarse a saltarse la generación.
- Los builds release de AnTT usan fat LTO y una unidad de codegen. La ruta de bootstrap con compilador existente ya pide a Cargo LTO desactivado y 16 unidades de codegen al reconstruir AnTT; estos modos deben informarse por separado y nunca compararse como si ofrecieran las mismas garantías.

### H1 — caché persistente de AnTT en stage 0 / persistent AnTT cache in stage 0

The first isolated tournament compares the AnTT-driven stage-0 compiler build. Upstream uses a per-stage cache that is removed before every measured invocation; the candidate uses a persistent cache that is warmed once before measurement. Both use the same pinned source, host, dependencies, and `JOBS=2`. This is intentionally a **variant-specific cache-policy comparison**, recorded per sample by the paired runner.

El primer torneo aislado compara la construcción del compilador stage 0 dirigida por AnTT. Upstream usa una caché por etapa que se borra antes de cada ejecución medida; el candidato usa una caché persistente, calentada una vez antes de medir. Ambos usan el mismo código fijado, host, dependencias y `JOBS=2`. Es deliberadamente una **comparación con política de caché específica por variante**, registrada por muestra en el runner pareado.

Acceptance / Aceptación:

1. At least 10 valid A/B pairs; strict candidate wall-time win in every pair; zero ties/losses.
2. Sampled RSS must not regress in any pair.
3. Every baseline/candidate stage-0 compiler output must have the same SHA-256 within its pair.
4. Worktrees remain clean, all samples exit successfully, and raw JSON/logs are retained.
5. The AnTT incremental oracle and full proof/correctness gates remain mandatory before enabling persistent cache by default. The experiment must never share trusted cache contents with untrusted or concurrent builds.

1. Al menos 10 parejas A/B válidas; victoria estricta del candidato en cada pareja; cero empates/derrotas.
2. El RSS muestreado no debe empeorar en ninguna pareja.
3. Cada salida del compilador stage 0 de baseline/candidato debe tener el mismo SHA-256 dentro de su pareja.
4. Worktrees limpios, todas las muestras terminan correctamente y se conservan JSON/logs originales.
5. El oracle incremental de AnTT y las puertas completas de pruebas/corrección siguen siendo obligatorios antes de activar la caché persistente por defecto. Nunca se compartirán contenidos de caché confiables con builds no confiables o concurrentes.

The manual workflow is `.github/workflows/ronin-upstream-rattle-cache-tournament.yml`. It prepares both worktrees, warms only the candidate cache, runs the ten-pair stage-0 tournament, verifies the declared cache policy and byte identity, applies the strict paired gate, and uploads raw evidence. It has not been run yet; there is no upstream performance win to claim.

El workflow manual es `.github/workflows/ronin-upstream-rattle-cache-tournament.yml`. Prepara ambos worktrees, calienta solo la caché candidata, ejecuta el torneo stage 0 de diez parejas, verifica la política de caché declarada y la identidad byte a byte, aplica el gate pareado estricto y sube la evidencia original. Todavía no se ha ejecutado; no hay ninguna victoria de rendimiento frente a upstream que podamos afirmar.

### Próximas hipótesis, no asumidas / Next hypotheses, not assumed

| ID | Hypothesis / Hipótesis | Main risk / Riesgo principal |
|---|---|---|
| H2 | Content-addressed reuse of generated source tables from complete source/model hashes. / Reutilizar tablas generadas con hashes completos de fuentes/modelo. | Stale generated source or proof input. / Fuente o entrada de prueba obsoleta. |
| H3 | Reuse stage-1 compiler artifacts only when every source, toolchain, flag and proof fingerprint matches. / Reutilizar stage 1 solo si coinciden todas las huellas de fuentes, toolchain, flags y pruebas. | Stale compiler or trusted artifact. / Compilador o artefacto confiable obsoleto. |
| H4 | Schedule independent crate work from the dependency DAG while preserving interface order. / Planificar crates independientes según el DAG preservando el orden de interfaces. | Incorrect dependency ordering. / Orden de dependencias incorrecto. |
| H5 | Bound optimize-stage parallelism by measured per-job memory, not only CPU count. / Limitar el paralelismo de optimize por memoria medida, no solo CPU. | Longer wall time if budget is too conservative. / Más tiempo si el presupuesto es demasiado conservador. |
| H6 | Tournament LTO/codegen-unit profiles for the trusted bootstrap path only. / Torneo de perfiles LTO/codegen-units solo para bootstrap confiable. | Comparing different trust/proof modes. / Comparar modos de confianza/pruebas distintos. |
| H7 | Cache call-table and x86-model generation with full lock/source hashes. / Cachear call table y modelo x86 con hashes completos de lock/fuentes. | Stale model or call table. / Modelo o call table obsoletos. |
| H8 | Replace unconditional stage-directory deletion with content-addressed stage generations. / Sustituir el borrado incondicional de etapas por generaciones con contenido direccionado. | High invalidation and trust complexity. / Alta complejidad de invalidación y confianza. |
| H9 | Measure Cargo target reuse separately from AnTT proof-cache reuse. / Medir por separado la reutilización de Cargo target y la caché de pruebas AnTT. | Confounding two different caches. / Confundir dos cachés diferentes. |
| H10 | Reduce repeated hashing and generated-source work only after profiling identifies material cost. / Reducir hashing y generación repetida solo si el perfilado demuestra un coste relevante. | Optimizing work that is not on the critical path. / Optimizar trabajo que no está en la ruta crítica. |
