# RONIN-LANG: auditoría de recuperación e integración
# RONIN-LANG: recovery and integration audit

**Fecha / Date:** 2026-12-19  
**Repositorio auditado / Audited repository:** [orbitalronin94/ronin-lang](https://github.com/orbitalronin94/ronin-lang)  
**Baseline de código / Code baseline:** `main` — `7ba6ff231fb425d87f0e540490305b7c0dd7ac8e`  
**Rama experimental adicional / Additional experimental branch:** `work/v1.0-diagnostic-foundation` — `ca837b398536db68a9978c9df78316eecbe0222a`  
**Destino / Destination:** [orbitalronin94/rattle](https://github.com/orbitalronin94/rattle), proyecto Rattle Ronin / Rattle Ronin distribution.

> **Decisión propuesta / Proposed decision:** recuperar e integrar el software valioso de ronin-lang dentro de Rattle Ronin por etapas. No borrar ni archivar el repositorio de origen hasta completar la migración, preservar las licencias y demostrar paridad. El objetivo no es convertir el parser actual en un lenguaje general ni copiar toda la especificación sin discriminar.

> **Proposed decision:** recover and integrate the valuable ronin-lang software into Rattle Ronin in stages. Do not delete or archive the source repository until migration, license preservation, and parity are complete. The goal is not to turn the current parser into a general-purpose language or copy the entire specification indiscriminately.

---

## 1. Resumen ejecutivo / Executive summary

**ES.** ronin-lang es un runtime declarativo y matemático especializado en modelar sistemas finitos y repartir recursos escasos. No es todavía un lenguaje de propósito general ni un sistema operativo. Su valor más transferible es el conjunto de componentes de ingeniería que ya funcionan: frontend declarativo, validación, solver, simulación, diagnóstico, IR JSON, CLI, runtime Rust, corpus de pruebas y disciplina de paridad entre implementaciones.

El repositorio principal contiene 152 archivos: 36 de documentación, 36 ejemplos, 35 tests/fixtures, 14 archivos Python, 12 Rust, 12 scripts de verificación, 2 de Office y los archivos raíz/CI. El proyecto separa correctamente el código implementado de las partes de MDES que siguen siendo propuestas o están bloqueadas.

La rama experimental `work/v1.0-diagnostic-foundation` contiene una extensión científica especialmente interesante: diagnóstico FIM/Jacobiano/SVD, diseño D-óptimo, Sobol de primer orden, diseño específico Hill y diagnóstico SIR temprano. Esa rama está en un PR draft abierto (#35), no en `main`; debe recuperarse selectivamente, no asumirse como release estable.

**EN.** ronin-lang is a declarative mathematical runtime for modeling finite systems and allocating scarce resources. It is not yet a general-purpose language or an operating system. Its most transferable value is the set of engineering components that already work: declarative frontend, validation, solver, simulation, diagnostics, JSON IR, CLI, Rust runtime, test corpus, and cross-implementation parity discipline.

The main repository contains 152 files: 36 documentation files, 36 examples, 35 tests/fixtures, 14 Python files, 12 Rust files, 12 verification scripts, 2 Office files, plus root/CI files. The project correctly distinguishes implemented software from MDES areas that remain proposals or are blocked.

The experimental `work/v1.0-diagnostic-foundation` branch contains a particularly interesting scientific extension: FIM/Jacobian/SVD diagnostics, D-optimal design, first-order Sobol, Hill-specific design, and early-phase SIR diagnostics. That branch is in open draft PR #35, not in `main`; it should be selectively recovered rather than treated as a stable release.

### Inventario de `main` / Main inventory

| Área / Area | Archivos / Files | Valor principal / Main value |
|---|---:|---|
| Documentación / Documentation | 36 | Especificación, roadmap, trazabilidad / Specification, roadmap, traceability |
| Ejemplos / Examples | 36 | Casos de dominio y fixtures / Domain examples and fixtures |
| Tests y fixtures / Tests and fixtures | 35 | Contratos y regresiones / Contracts and regressions |
| Python | 14 | Runtime de referencia y CLI / Reference runtime and CLI |
| Rust | 12 | Runtime compilado y CLI / Compiled runtime and CLI |
| Scripts | 12 | Paridad y auditoría / Parity and audit |
| Office | 2 | Prototipo local / Local prototype |

## 2. Componentes que debemos recuperar / Components to recover

### A. Frontend declarativo y validación / Declarative frontend and validation

**ES.** Recuperar el lexer, parser, AST/modelo tipado, validación de campos, errores y ubicaciones de fuente. El subconjunto ejecutable admite declaraciones `system`, `agents` y `params`, valores escalares, arrays/objetos en contextos permitidos y metadata anidada. Rechaza claves duplicadas/desconocidas y valida invariantes numéricas.

Esto puede ser la base de un formato declarativo propio para describir configuraciones y presupuestos de recursos de Rattle Ronin, pero el modelo actual `System/Agent/Params` no describe todavía usuarios, paquetes, servicios, permisos, dependencias, dispositivos ni políticas del sistema. Para esa finalidad habrá que diseñar un AST/IR de sistema operativo nuevo o una extensión versionada; no reutilizar nombres matemáticos como si ya fueran conceptos Linux.

**EN.** Recover the lexer, parser, AST/typed model, field validation, errors, and source locations. The executable subset accepts `system`, `agents`, and `params` declarations, scalar values, arrays/objects in supported contexts, and nested metadata. It rejects duplicate/unknown keys and validates numerical invariants.

This can be the foundation for a Rattle Ronin declarative format for configuration and resource budgets, but the current `System/Agent/Params` model does not yet describe users, packages, services, permissions, dependencies, devices, or system policies. A new OS-oriented AST/IR or a versioned extension must be designed for that purpose; mathematical names must not be relabeled as Linux concepts.

**Prioridad / Priority:** alta / high.  
**Destino sugerido / Suggested destination:** módulo Rust independiente `ronin-core`, integrado como biblioteca del sistema y CLI, no mezclado con el compilador Rattle/AnTT.

### B. Motor matemático / Mathematical engine

**ES.** El código Python y Rust implementa PUSFRE, CES, Hill y CES-Hill, fitness, asignación proporcional y conservación del recurso. La evaluación Hill usa una forma logística en espacio logarítmico para evitar overflow en ratios extremos. El solver es pequeño y autocontenido; `rust/Cargo.toml` no declara dependencias externas.

Es útil para modelar y experimentar con presupuestos finitos de CPU, memoria, ancho de banda o capacidad de servicios si se define una correspondencia dimensional correcta. No debe convertirse automáticamente en el scheduler del kernel ni en sustituto de cgroups, del planificador Linux o de mecanismos de seguridad.

**EN.** Python and Rust implement PUSFRE, CES, Hill, and CES-Hill, fitness, proportional allocation, and resource conservation. Hill evaluation uses a log-space logistic form to avoid overflow at extreme ratios. The solver is small and self-contained; `rust/Cargo.toml` declares no external dependencies.

It may be useful for modeling and experimenting with finite CPU, memory, bandwidth, or service-capacity budgets if a dimensionally sound mapping is defined. It must not automatically become the kernel scheduler or a replacement for cgroups, the Linux scheduler, or security mechanisms.

**Prioridad / Priority:** media-alta / medium-high.  
**Condición / Condition:** conservar las fórmulas, fixtures y límites; cualquier uso operativo requiere pruebas de dominio y comparación con controles Linux existentes.

### C. Simulación y diagnóstico / Simulation and diagnostics

**ES.** La simulación ofrece pasos reproducibles, proyección al símplex, eventos de extinción y supervivencia. Rust replica el generador y la secuencia gaussiana de Python para los casos probados. El diagnóstico de sistema calcula rango de frecuencias y estado heurístico de degeneración.

La simulación debe conservarse como herramienta de modelado, no como prueba de rendimiento ni como comportamiento de producción de servicios. El diagnóstico de degeneración actual es heurístico y no demuestra identificabilidad global.

**EN.** Simulation provides reproducible steps, simplex projection, extinction events, and survivability. Rust reproduces Python's generator and Gaussian sequence for tested cases. System diagnostics calculate frequency range and a heuristic degeneracy state.

Simulation should be retained as a modeling tool, not as a performance benchmark or production service behavior. Current degeneracy diagnostics are heuristic and do not prove global identifiability.

### D. IR JSON v1 / JSON IR v1

**ES.** `ronin compile` valida proyectos y emite un IR JSON versionado con sistemas, agentes, parámetros y metadata. Python y Rust tienen pruebas de igualdad para el corpus compartido. Es una pieza de interoperabilidad útil para separar frontend, motor y herramientas.

Límite importante: existe exportación, pero no importador IR→RONIN ni round-trip. No prometer compatibilidad bidireccional.

**EN.** `ronin compile` validates projects and emits a versioned JSON IR containing systems, agents, parameters, and metadata. Python and Rust have equality tests for the shared corpus. This is a useful interoperability boundary between frontend, engine, and tools.

Important limitation: export exists, but there is no IR→RONIN importer or round-trip. Do not promise bidirectional compatibility.

**Prioridad / Priority:** alta / high.

### E. CLI y herramientas / CLI and tools

**ES.** La CLI Python ofrece `list`, `check`, `solve`, `run`, `compile`, `simulate`, `diagnose` y `repl`. El binario Rust `ronin-core` ofrece list/check/solve/run/compile/diagnose/simulate y CSV. La consola REPL es Python y está documentada expresamente como consola de comandos, no como evaluador general.

Recuperar el CLI Rust como primera interfaz instalable en la distro. Mantener el CLI Python temporalmente como referencia y herramienta de desarrollo hasta que la paridad de Rust esté verificada en Rattle Ronin.

**EN.** The Python CLI provides `list`, `check`, `solve`, `run`, `compile`, `simulate`, `diagnose`, and `repl`. The Rust `ronin-core` binary provides list/check/solve/run/compile/diagnose/simulate and CSV. The REPL is Python and is explicitly documented as a command console, not a general evaluator.

Recover the Rust CLI as the first installable distro interface. Keep the Python CLI temporarily as a reference and development tool until Rust parity is verified inside Rattle Ronin.

### F. Investigación de identificabilidad — rama PR #35 / Identifiability research — PR #35 branch

**ES.** La rama `work/v1.0-diagnostic-foundation` añade un módulo Python de unas 860 líneas, un módulo Rust de unas 1.094 líneas, 302 líneas de tests específicos y herramientas de paridad. Expone:

- `diagnose_jacobian`: Jacobiano escalado, pesos, FIM, rango local, condición y direcciones débiles.
- `diagnose_hill_design`: diseño Hill en coordenadas log(K), log(alpha_h), con ruido gaussiano aditivo homoscedástico declarado.
- `d_optimal_design`: selección greedy de observaciones por log-determinante de FIM regularizada/normalizada.
- `d_optimal_hill_design`: selección de niveles Omega para el modelo Hill.
- `sobol_first_order`: estimador de primer orden sobre salidas A/B/A_B^i ya calculadas; no genera muestras.
- `diagnose_sir_early_phase`: diagnóstico de combinaciones identificables bajo una aproximación SIR de fase temprana y subreporte.

Los informes separan explícitamente rango local, identificabilidad estructural, utilidad práctica y estimabilidad. Esa honestidad metodológica merece conservarse. Las APIs son herramientas de investigación: no convierten una FIM local en una prueba global, no generan datos, no calculan Sobol de segundo orden y no fabrican intervalos bootstrap.

La rama está en [PR #35](https://github.com/orbitalronin94/ronin-lang/pull/35), abierto y draft. Los commits anteriores citados en su descripción pasaron 13/13 jobs, pero no se ha establecido aquí que el head actual esté validado por CI. No fusionar a ciegas: portar código, tests y scripts juntos, y repetir paridad en el repositorio destino.

**EN.** The `work/v1.0-diagnostic-foundation` branch adds an approximately 860-line Python module, a 1,094-line Rust module, 302 lines of dedicated tests, and parity tools. It exposes:

- `diagnose_jacobian`: scaled Jacobian, weights, FIM, local rank, condition, and weak directions.
- `diagnose_hill_design`: Hill design in log(K), log(alpha_h) coordinates, with an explicit homoscedastic additive Gaussian noise assumption.
- `d_optimal_design`: greedy observation selection by regularized/normalized FIM log-determinant.
- `d_optimal_hill_design`: selection of Omega levels for the Hill model.
- `sobol_first_order`: first-order estimator over already-computed A/B/A_B^i outputs; it does not generate samples.
- `diagnose_sir_early_phase`: diagnostics of identifiable combinations under an early-phase SIR approximation with under-reporting.

The reports explicitly separate local rank, structural identifiability, practical usefulness, and estimability. This methodological honesty is worth preserving. These are research tools: they do not turn a local FIM into a global proof, generate data, compute second-order Sobol effects, or fabricate bootstrap intervals.

The branch is in [PR #35](https://github.com/orbitalronin94/ronin-lang/pull/35), open and draft. Earlier commits cited in its description passed 13/13 jobs, but the current head has not been established here as CI-validated. Do not merge blindly: port code, tests, and scripts together, then rerun parity in the destination repository.

**Prioridad / Priority:** alta como herramienta científica opcional; experimental hasta cerrar validación / high as an optional scientific tool; experimental until validation is complete.

### G. RONIN Office / RONIN Office

**ES.** `office/index.html` es un prototipo autónomo que se abre en un navegador sin servidor, paquetes ni conexión. Incluye chat determinista (no LLM), Sheet de agentes con CSV, barrido heurístico de alpha, simulador, Agent Studio y Diagnose. El propio README declara que no hay persistencia de proyectos, colaboración, historial, conexión con runtime Python/Rust ni memoria temporal; tampoco es la suite completa descrita en la especificación.

Se puede recuperar como prototipo de una interfaz de administración y modelado, pero primero habrá que separar el motor JavaScript duplicado, conectar el IR/API real y definir almacenamiento local, permisos y seguridad.

**EN.** `office/index.html` is a standalone prototype that opens in a browser without a server, packages, or network access. It includes deterministic chat (not an LLM), an agent Sheet with CSV, a heuristic alpha sweep, simulator, Agent Studio, and Diagnose. Its README explicitly states that it has no project persistence, collaboration, history, Python/Rust runtime integration, or temporal memory; it is not the full suite described in the specification.

It can be recovered as a prototype for a system administration and modeling interface, but the duplicated JavaScript engine must first be separated, connected to the real IR/API, and given defined local storage, permissions, and security.

**Prioridad / Priority:** media / medium.

---

## 3. Qué no debemos importar como si estuviera terminado / What must not be imported as if finished

| Capacidad / Capability | Estado real / Actual status | Decisión / Decision |
|---|---|---|
| Lenguaje general: funciones, expresiones, if/loops, módulos, macros | No implementado en el parser ejecutable / Not implemented in executable parser | No anunciarlo ni depender de ello / Do not claim or depend on it |
| Deuda y auditoría | Sin estimador; `debt = null` / No estimator; `debt = null` | Bloqueado hasta contrato normativo / Blocked pending normative contract |
| Geometría y fatiga de routing | Sin implementación ejecutable / No executable implementation | No inventar fórmulas / Do not invent formulas |
| Memoria temporal full, órdenes 2/3/5 | Se rechazan / Rejected | Mantener rechazo explícito / Keep explicit rejection |
| Bootstrap CI | No implementado; resultado null / Not implemented; null result | No mostrar intervalos ficticios / No fabricated intervals |
| Backends WASM, C, LLVM, JVM, .NET, JS | Diseños/documentación, no backends funcionales / Design docs, not functional backends | Excluir del port inicial / Exclude from initial port |
| Importación IR y round-trip | No implementado / Not implemented | Mantener IR como export-only / Keep IR export-only |
| 130 ejemplos completos | 1–100 ausentes; muchos 101–130 son parser-only / 1–100 missing; many 101–130 are parser-only | Migrar solo fixtures ejecutables y ejemplos trazables / Migrate only executable, traceable fixtures |
| RONIN Office completo | Solo prototipo local / Local prototype only | Portar después de integrar motor real / Port after real engine integration |

### Discrepancias de semántica que requieren tratamiento / Semantic discrepancies requiring treatment

1. **Simulación frente al modelo elegido / Simulation vs selected model.** El simulador Python y Rust calcula los pesos dinámicos con `phi * psi * state^alpha`; no llama a la función de fitness del solver ni aplica explícitamente CES/Hill según `model`. La paridad entre runtimes demuestra que ambos hacen lo mismo en los casos probados, no que la simulación represente todos los modelos seleccionados. Antes de usarla para decisiones del SO, definir el contrato y añadir tests específicos por modelo.

2. **Parámetros que no activan comportamiento completo / Parameters without complete behavior.** `gamma`, `memory_weights`, `degeneracy_check` y `omega_range_report` existen en el modelo/parser/IR, pero no constituyen por sí mismos funcionalidades operativas completas. `memory_weights` se valida; no hay kernel temporal que las consuma.

3. **Libertad paramétrica heurística / Heuristic parameter freedom.** El diagnóstico histórico infiere si K y alpha_h son libres a partir de sus valores (K finito y alpha_h distinto de 1). ADR-0002 propone modos explícitos free/fixed/unknown, pero sigue pendiente de aprobación e integración.

4. **Límite CES / CES zero limit.** El código utiliza la media geométrica cuando lambda tiende a cero. La fuente normativa contiene una contradicción con la relación pretendida respecto a PUSFRE. ADR-0001 sigue pendiente; no cambiar silenciosamente la fórmula al migrar.

5. **Metadatos de solver / Solver metadata.** Python emite `convergence=true` y `steps=1`, pero el solver no ejecuta una iteración de convergencia documentada; Rust no expone esos mismos campos. No presentarlos como garantía de convergencia.

6. **Coexistencia / Coexistence.** `k_min` existe, pero el contrato normativo completo de coexistencia y sus casos límite siguen parciales.

---

## 4. Pruebas y estado de mantenimiento / Tests and maintenance status

**ES.**
- El CI principal incluye Python 3.9–3.12, Rust, parser/validation/solver/simulation/IR/CSV/CLI parity, tests y packaging.
- La documentación registra 80 sistemas deterministas de solver (16 por modelo), 15 sistemas de simulación generados (24 pasos cada uno) y un estrés funcional de 1.000 agentes. Esto prueba robustez/paridad en esos casos, no rendimiento ni conformidad completa con MDES.
- La ejecución principal observada el 16-11-2026, run [43838472266](https://github.com/orbitalronin94/ronin-lang/actions/runs/43838472266), tuvo 16/17 jobs correctos. El único fallo fue el setup de Python 3.9: el runner Ubuntu 26.04 no ofrecía esa versión en el manifiesto de `actions/setup-python`; los tests de ese job ni siquiera comenzaron. Es un problema de matriz/runner, no evidencia de un fallo del código Python.
- La última modificación de `main` observada es del 16-11-2026. A 19-12-2026, PR #35 sigue draft, PR #99 (auditoría semántica de 62 filas) sigue abierta y PR #98 (changelog/migración) sigue abierta. El release v0.5.0 no está publicado; los metadatos de paquete siguen en 0.1.0.
- PR #99 también muestra que la revisión semántica de las 62 filas I/P no debe confundirse con un checker estructural de referencias.

**EN.**
- Main CI covers Python 3.9–3.12, Rust, parser/validation/solver/simulation/IR/CSV/CLI parity, tests, and packaging.
- The documentation records 80 deterministic solver systems (16 per model), 15 generated simulation systems (24 steps each), and a 1,000-agent functional stress case. This proves robustness/parity for those cases, not performance or full MDES conformance.
- The observed main run on 2026-11-16, run [43838472266](https://github.com/orbitalronin94/ronin-lang/actions/runs/43838472266), had 16/17 successful jobs. The only failure was Python 3.9 setup: the Ubuntu 26.04 runner did not offer that version in the `actions/setup-python` manifest; that job's tests never started. This is a runner/matrix issue, not evidence of a Python code failure.
- The latest observed change to `main` is dated 2026-11-16. As of 2026-12-19, PR #35 remains draft, PR #99 (semantic audit of 62 rows) remains open, and PR #98 (changelog/migration) remains open. Runtime v0.5.0 is not released; package metadata remains 0.1.0.
- PR #99 also shows why a semantic review of 62 I/P rows must not be confused with a structural reference checker.

---

## 5. Licencias y procedencia / Licensing and provenance

**ES.** La raíz de ronin-lang contiene licencia MIT (copyright 2026 orbitalronin94), aplicable al código del proyecto cubierto por ella. Sin embargo, `docs/source/RONIN_1.1_Edicion_Familia.md` y el documento fundacional archivado terminan con una licencia propia: **CC BY-NC-SA 4.0 + Cláusula Comercial Ronin**. `docs/source/NOTICE.md` aclara expresamente que la MIT de la raíz no relicencia ese documento fuente.

Por tanto:
- El código MIT puede portarse conservando copyright y aviso MIT.
- No copiar en bloque los documentos fuente de 199 KB al repositorio de la distro ni asumir que la MIT cubre esos textos.
- Para reproducir, adaptar o distribuir esos documentos en un producto potencialmente comercial, confirmar primero el alcance de la cláusula comercial y las condiciones con el titular.
- Mantener trazabilidad de qué código procede de ronin-lang, qué se modifica y qué se reescribe.

**EN.** The ronin-lang root contains an MIT license (copyright 2026 orbitalronin94), applying to project code covered by it. However, `docs/source/RONIN_1.1_Edicion_Familia.md` and the archived foundational document end with their own license: **CC BY-NC-SA 4.0 + Ronin Commercial Clause**. `docs/source/NOTICE.md` explicitly clarifies that the root MIT license does not relicense that source document.

Therefore:
- MIT-licensed code may be ported while preserving copyright and the MIT notice.
- Do not bulk-copy the 199 KB source documents into the distro repository or assume the root MIT license covers those texts.
- Before reproducing, adapting, or distributing those documents in a potentially commercial product, confirm the scope of the commercial clause and conditions with the rights holder.
- Preserve traceability of code imported from ronin-lang, modified code, and rewritten components.

---

## 6. Arquitectura de integración propuesta / Proposed integration architecture

**ES.** Mantener Rattle/AnTT como tecnología de compilación y RONIN como subsistema de modelado/diagnóstico de la distribución. No acoplar la lógica matemática al parser del compilador Rattle ni convertir RONIN en el init, kernel scheduler o package manager.

Estructura inicial sugerida:

```text
rattle/
  ...                         # Rattle / AnTT upstream-derived compiler
  ronin/
    core/                     # Rust library: AST, parser, validation, solver, IR
    cli/                      # ronin-core command line
    research/                 # optional experimental FIM/SVD/D-optimal/Sobol/SIR
    fixtures/                 # shared conformance and regression corpus
    tests/                    # Rust tests and Python oracle/parity tests
distro/
  ...                         # Alpine + musl + upstream Linux distribution
  packages/
    ronin/                    # package recipe and installed binaries/docs
```

La ubicación exacta se decidirá tras revisar los manifests y el sistema de build del destino. La primera integración debe ser un crate Rust autocontenido, con CLI y fixtures; Python puede permanecer como oracle de desarrollo. Después se definirá un formato declarativo OS-oriented para paquetes, servicios, usuarios, permisos, dependencias y presupuestos de recursos, con esquema versionado y validación estricta.

La distro debe seguir arrancando y funcionando sin RONIN. El subsistema será inicialmente una herramienta de administración/planificación opcional, nunca un punto único de fallo del boot.

**EN.** Keep Rattle/AnTT as compilation technology and RONIN as a modeling/diagnostics subsystem for the distribution. Do not couple the mathematical engine to the Rattle compiler parser or turn RONIN into init, the kernel scheduler, or the package manager.

Suggested initial structure:

```text
rattle/
  ...                         # Rattle / AnTT upstream-derived compiler
  ronin/
    core/                     # Rust library: AST, parser, validation, solver, IR
    cli/                      # ronin-core command line
    research/                 # optional experimental FIM/SVD/D-optimal/Sobol/SIR
    fixtures/                 # shared conformance and regression corpus
    tests/                    # Rust tests and Python oracle/parity tests
distro/
  ...                         # Alpine + musl + upstream Linux distribution
  packages/
    ronin/                    # package recipe and installed binaries/docs
```

The exact location will be chosen after reviewing the destination build manifests and build system. The first integration should be a self-contained Rust crate with CLI and fixtures; Python can remain as a development oracle. Next, define an OS-oriented declarative format for packages, services, users, permissions, dependencies, and resource budgets, with a versioned schema and strict validation.

The distribution must continue to boot and operate without RONIN. Initially, the subsystem is an optional administration/planning tool, never a single point of failure for boot.

---

## 7. Plan de recuperación / Recovery plan

| Fase / Phase | Entrega / Deliverable | Gate de aceptación / Acceptance gate |
|---|---|---|
| R0 | Congelar baseline, SHA, licencia e inventario / Freeze baseline, SHA, license, inventory | Snapshot reproducible; repositorio fuente intacto / Reproducible snapshot; source repo untouched |
| R1 | Portar Rust core, parser, solver, simulator, IR y CLI / Port Rust core, parser, solver, simulator, IR, CLI | Build en Alpine/musl x86_64; tests unitarios / Alpine/musl x86_64 build; unit tests |
| R2 | Portar fixtures y scripts de paridad / Port fixtures and parity scripts | Mismo resultado Python/Rust en corpus y casos aleatorios / Same Python/Rust results on corpus and randomized cases |
| R3 | Recuperar diagnóstico científico de PR #35 / Recover PR #35 scientific diagnostics | Portar tests y supuestos; APIs marcadas experimental / Port tests and assumptions; APIs marked experimental |
| R4 | Diseñar perfil declarativo de SO / Design OS declarative profile | Paquetes/servicios/usuarios/permisos con schema y pruebas / Packages/services/users/permissions with schema and tests |
| R5 | Integrar Office como herramienta opcional / Integrate Office as optional tool | Conectado a API/IR real, persistencia y seguridad definidas / Connected to real API/IR, persistence and security defined |
| R6 | Migrar documentación bilingüe y ejemplos válidos / Migrate bilingual docs and valid examples | Todo documento activo ES/EN; licencias preservadas / All active docs ES/EN; licenses preserved |
| R7 | Retirar dependencia del repo separado / Retire separate-repo dependency | Builds, packages, CI and release use only Rattle Ronin; original repo archived, not deleted / Builds, packages, CI and release use only Rattle Ronin; original repo archived, not deleted |

**Regla de rendimiento / Performance rule:** no afirmar que el port es más rápido por estar en Rust o por compilar a nativo. Comparar Python y Rust con los mismos casos, y luego medir impacto real de instalación, arranque, memoria y workloads en Alpine/QEMU con condiciones pareadas.

**Performance rule:** do not claim the port is faster merely because it is in Rust or compiled natively. Compare Python and Rust on identical cases, then measure real installation, boot, memory, and workload impact on Alpine/QEMU under paired conditions.

---

## 8. Decisión recomendada / Recommended decision

**ES.** Recomiendo consolidar RONIN dentro de Rattle Ronin, pero preservar su identidad como módulo propio: **RONIN Core**. La primera entrega debe ser el runtime Rust y su corpus de conformidad, no una reescritura completa del lenguaje ni la importación indiscriminada de todos los documentos. La rama de identificabilidad merece una segunda entrega experimental. RONIN Office vendrá después de disponer de una API estable.

No archivar ni borrar `orbitalronin94/ronin-lang` todavía. Mantenerlo como origen y referencia hasta que Rattle Ronin compile, pruebe y distribuya todas las piezas seleccionadas sin depender del repositorio separado.

**EN.** I recommend consolidating RONIN into Rattle Ronin while preserving it as its own subsystem: **RONIN Core**. The first delivery should be the Rust runtime and its conformance corpus, not a complete language rewrite or indiscriminate import of every document. The identifiability branch deserves a second, experimental delivery. RONIN Office should follow once a stable API exists.

Do not archive or delete `orbitalronin94/ronin-lang` yet. Keep it as the source and reference until Rattle Ronin can build, test, and distribute every selected component without depending on the separate repository.

**Estado de esta auditoría / Audit status:** análisis de código y documentación completado para `main` y revisión selectiva de la rama PR #35. No se ha modificado el repositorio ronin-lang ni se ha importado código en Rattle Ronin en esta fase. / Code and documentation review completed for `main` with selective review of PR #35 branch. The ronin-lang repository has not been modified and no code has been imported into Rattle Ronin in this phase.


---

## 8. Actualización de migración — 2026-12-19 / Migration update — 2026-12-19

**ES.** Tras la auditoría se ha iniciado la recuperación efectiva en [PR #13](https://github.com/orbitalronin94/rattle/pull/13). Se ha integrado en `ronin-core/` el crate Rust original (AST, parser, solver, simulador, diagnóstico, IR y CLI), los ejemplos y fixtures requeridos por sus pruebas, y la licencia MIT del código. También se ha recuperado `RONIN_1.1_Edicion_Familia.md` en `ronin-core/specification/`, junto con su `NOTICE.md`, conservando íntegramente el aviso de autoría y la licencia específica del documento. La autorización del titular permite esta copia; no se ha sustituido ni mezclado esa licencia con la MIT del código.

El workflow de PR #13 ha completado con éxito los tests unitarios/conformance y el build nativo. Se ha añadido además una compilación cruzada para `x86_64-unknown-linux-musl`, cuya validación está en curso. El port todavía no está fusionado y no se ha demostrado paridad completa Python/Rust ni empaquetado apk.

**EN.** Following the audit, active recovery has started in [PR #13](https://github.com/orbitalronin94/rattle/pull/13). The original Rust crate (AST, parser, solver, simulator, diagnostics, IR, and CLI), the examples and fixtures required by its tests, and the code's MIT license have been integrated under `ronin-core/`. The `RONIN_1.1_Edicion_Familia.md` source specification has also been recovered under `ronin-core/specification/`, together with its `NOTICE.md`, preserving the document's original authorship statement and separate license. The rights holder authorized this copy; its license has not been replaced or mixed with the code's MIT license.

PR #13's workflow has passed the unit/conformance tests and native build. A cross-build for `x86_64-unknown-linux-musl` has also been added and is being validated. The port is not yet merged, and full Python/Rust parity or apk packaging has not been demonstrated.


## 9. Estado posterior / Current migration state — 2026-12-19

**ES.** PR #13 se ha fusionado en `main` (merge squash `fbda064ed77fcec8cb3050d29df72ec4f0c5bc35`). El crate Rust de RONIN Core pasa los tests unitarios y fixtures, compila en release nativo y compila para `x86_64-unknown-linux-musl`. La especificación original RONIN 1.1 y su NOTICE están preservadas bajo `ronin-core/specification/`, con su licencia propia intacta.

PR #14 añade el runtime Python original como oráculo temporal y cuatro comparadores de solver, parser, IR y trayectorias de simulación. Su CI está ejecutándose; hasta que termine no se afirma paridad. El Python no se instalará en la imagen de la distro.

**EN.** PR #13 has been merged into `main` (squash merge `fbda064ed77fcec8cb3050d29df72ec4f0c5bc35`). RONIN Core's Rust crate passes its unit tests and fixtures, builds natively in release mode, and cross-builds for `x86_64-unknown-linux-musl`. The original RONIN 1.1 specification and its NOTICE are preserved under `ronin-core/specification/`, with their separate license intact.

PR #14 adds the original Python runtime as a temporary oracle and four solver, parser, IR, and simulation-trajectory comparators. Its CI is running; parity is not claimed until it finishes. Python will not be installed in the distro image.


## 10. Paridad de referencia completada / Reference parity completed — 2026-12-19

**ES.** PR #14 se ha fusionado en `main` (merge squash `add587e884b010658075fc07b9652fa885a05cd3`). El workflow Python/Rust ha pasado los cuatro bloques: solver numérico, aceptación/rechazo del parser, IR JSON y trayectorias de simulación con semilla fija. El workflow Rust también ha pasado tests, build release nativo y cross-build musl. Esto establece paridad en el corpus y las tolerancias configuradas; no prueba por sí solo la corrección global de las fórmulas ni elimina las limitaciones semánticas documentadas.

El siguiente trabajo es ampliar la cobertura de conformidad (errores CLI, selección de sistemas, CSV, diagnósticos y pruebas aleatorizadas), definir un contrato de uso de RONIN Core dentro de la distro y construir un paquete apk reproducible. RONIN Office y los diagnósticos experimentales de identificabilidad siguen siendo fases separadas.

**EN.** PR #14 has been merged into `main` (squash merge `add587e884b010658075fc07b9652fa885a05cd3`). The Python/Rust workflow passed all four groups: numerical solver, parser acceptance/rejection, JSON IR, and seeded simulation trajectories. The Rust workflow also passed tests, native release build, and musl cross-build. This establishes parity on the selected corpus and tolerances; it does not by itself prove global formula correctness or remove the documented semantic limitations.

Next work is to expand conformance coverage (CLI errors, system selection, CSV, diagnostics, and randomized tests), define RONIN Core's role inside the distro, and build a reproducible apk package. RONIN Office and experimental identifiability diagnostics remain separate phases.
