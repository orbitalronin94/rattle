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

**Estado:** protocolo y runner pareado implementados; CI estática y tests unitarios ejecutados en GitHub Actions. Sigue pendiente una ronda real de bootstrap A/B en worktrees fijados; no hay todavía una cifra válida de ventaja del fork frente a upstream.

**Status:** protocol and paired runner implemented; static CI and unit tests have run in GitHub Actions. A real paired bootstrap round in pinned worktrees is still pending; there is no valid measured claim yet that the fork outperforms upstream.
