# Rattle Ronin — dual competitive acceptance gate
# Rattle Ronin — puerta de aceptación competitiva doble

**Status / Estado:** binding project rule / regla vinculante del proyecto  
**Last updated / Última actualización:** 2026-12-20

## 1. Release rule / Regla de lanzamiento

**Rattle Ronin 1.0 / v1 must not be declared or published until it has demonstrated wins against BOTH upstream Rattle and Alpine Linux.** Passing the distro boot tests, integrating the toolchain, or winning one isolated benchmark is not enough.

**Rattle Ronin 1.0 / v1 no se declarará ni publicará hasta demostrar victorias frente a Rattle upstream Y Alpine Linux.** Superar las pruebas de arranque, integrar el toolchain o ganar un benchmark aislado no es suficiente.

The two tracks are independent and both are mandatory. No combined score may hide a loss in one track behind a win in the other.

Las dos líneas son independientes y ambas son obligatorias. No se permite que una puntuación agregada oculte una derrota en una línea con una victoria en la otra.

## 2. Track A — upstream Rattle / Línea A — Rattle upstream

**Reference / Referencia:** [anthropics/rattle](https://github.com/anthropics/rattle), pinned baseline commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` (2026-12-17). Re-pin when upstream changes; retain old results as a separate versioned baseline.

Rattle upstream is not a Linux distribution. It contains three major technical areas, which must be evaluated separately: the Rattle compiler and language, AnTT (proof assistant), and the formal x86/Linux model. The comparison must not pretend that these are distro-level measurements.

Rattle upstream no es una distribución Linux. Contiene tres áreas técnicas principales que deben evaluarse por separado: compilador y lenguaje Rattle, AnTT (asistente de pruebas) y modelo formal x86/Linux. La comparación no debe presentar estas métricas como si fueran mediciones de una distro.

### A1. Compiler and build system / Compilador y sistema de construcción

- Cold bootstrap and clean build wall time.
- Warm rebuild after a controlled source edit.
- Incremental rebuild latency, with cache state recorded.
- Peak RSS, CPU time, disk/cache footprint and build failures.
- Debug/unproved and proved/O3 modes reported separately; never compare a proved build with an unproved one.
- Identical source workload, compiler options, proof obligations and target architecture.

- Tiempo de bootstrap en frío y build limpio.
- Rebuild en caliente tras una modificación controlada.
- Latencia incremental, registrando el estado de caché.
- RSS máximo, CPU, huella de disco/caché y fallos de build.
- Modos debug/no probado y probado/O3 por separado; nunca comparar un build probado con otro sin pruebas.
- Mismo workload fuente, opciones, obligaciones de prueba y arquitectura destino.

### A2. AnTT and proof checking / AnTT y verificación de pruebas

- Cold full-suite checking and incremental rechecking.
- Peak memory, wall time, CPU time and cache footprint.
- Exact same proof corpus and axioms; no silently skipped goals.
- Every proof accepted upstream must remain accepted by the Ronin variant, and the trusted base or any changed assumptions must be documented.

- Verificación completa en frío y reverificación incremental.
- Memoria máxima, tiempo total, CPU y huella de caché.
- Exactamente el mismo corpus de pruebas y axiomas; no se permite omitir objetivos silenciosamente.
- Toda prueba aceptada por upstream debe seguir aceptándose en la variante Ronin; cualquier cambio en la base de confianza o en los supuestos debe documentarse.

### A3. Compiler correctness, tests and x86 model / Corrección del compilador, tests y modelo x86

- Same compiler, library, regression, proof and model test suites.
- Same outputs and semantics for identical inputs; compare executable bytes where determinism is expected, otherwise compare documented observable behavior.
- Bootstrap reproducibility and self-hosting checks.
- x86 model build/test/runner workloads compared separately, with the same scenarios and environment.
- Any faster path that drops proof checking, tests, safety checks or supported behavior is an automatic failure.

- Mismas suites de compilador, bibliotecas, regresión, pruebas formales y modelo.
- Mismas salidas y semántica para entradas idénticas; comparar bytes ejecutables cuando se espere determinismo y, en los demás casos, el comportamiento observable documentado.
- Reproducibilidad del bootstrap y comprobaciones de self-hosting.
- Build/tests/runner del modelo x86 comparados por separado, con los mismos escenarios y entorno.
- Cualquier vía más rápida que elimine pruebas formales, tests, comprobaciones de seguridad o comportamiento soportado supone un fallo automático.

## 3. Track B — Alpine Linux / Línea B — Alpine Linux

**Reference / Referencia:** Alpine 3.25.x, exact package repository snapshot, package versions, kernel, architecture and image hashes recorded for each campaign.

Two baselines are required:

Se requieren dos referencias:

1. **Stock Alpine:** measures the minimum/base system footprint and ordinary Alpine behavior. It is useful for transparency, but it is not a feature-equivalent performance comparison when Rattle Ronin has extra services or packages.
2. **Alpine feature-equivalent:** same package versions and same required functionality as the Rattle Ronin profile being tested: kernel, OpenRC runlevels, shutdown services, firstboot/user provisioning, network, ACPI, RONIN Core and any other feature included in the tested profile.

1. **Alpine estándar:** mide la huella mínima/base y el comportamiento habitual de Alpine. Es útil como referencia transparente, pero no es una comparación de rendimiento funcionalmente equivalente si Rattle Ronin incluye paquetes o servicios adicionales.
2. **Alpine funcionalmente equivalente:** mismas versiones de paquetes y mismas funciones requeridas que el perfil de Rattle Ronin evaluado: kernel, runlevels OpenRC, servicios de apagado, primer arranque/creación de usuario, red, ACPI, RONIN Core y cualquier otra función incluida en ese perfil.

Required system dimensions / Dimensiones obligatorias del sistema:

- Firmware-to-login, service readiness, reboot and clean shutdown.
- Idle and peak RAM, CPU use and background activity.
- Rootfs, installed package set, disk image and update payload size.
- Representative application latency, throughput and resource use.
- Install, update, rollback and recovery behavior.
- Security posture, permissions, exposed services, SBOM/provenance and vulnerability findings.
- Hardware compatibility on the same physical device or equivalent VM profile.

- Firmware-a-login, disponibilidad de servicios, reinicio y apagado limpio.
- RAM en reposo y pico, uso de CPU y actividad en segundo plano.
- Rootfs, conjunto de paquetes instalados, imagen de disco y tamaño del payload de actualización.
- Latencia, throughput y recursos de aplicaciones representativas.
- Comportamiento de instalación, actualización, rollback y recuperación.
- Seguridad, permisos, servicios expuestos, SBOM/procedencia y vulnerabilidades detectadas.
- Compatibilidad de hardware en el mismo dispositivo físico o perfil de VM equivalente.

Never compare unlike images as if they were equivalent. If an extra feature is part of the Ronin profile, add that feature to the Alpine reference before timing the pair. Keep the stock Alpine result as a separate footprint/reference measurement.

Nunca se compararán imágenes distintas como si fueran equivalentes. Si una función extra forma parte del perfil Ronin, se añadirá esa misma función a la referencia Alpine antes de medir la pareja. El resultado de Alpine estándar se conservará como medición separada de huella/referencia.

## 4. Tournament protocol / Protocolo del torneo

- Pin both source commits, package snapshots, toolchains, firmware, kernel, image hashes, host hardware and commands.
- Use the same host, architecture, CPU/memory limits, workload and security settings within each pair.
- Alternate A/B order and use at least 10 paired repetitions per required performance cell; use 20+ for noisy or high-impact measurements.
- A performance cell is accepted only with **10/10 paired wins** (or all wins in the larger campaign), no ties, and no failed functional checks. Report every sample, median, p95, spread, wins/ties/losses and raw JSON.
- For lower-is-better metrics (time, memory, size, CPU, energy), lower must win; for higher-is-better metrics (throughput, completed work), higher must win.
- Correctness, proof coverage, security, compatibility, reliability and recovery are hard gates, not weighted performance scores.
- Cold and warm cache runs are separate populations. No mixing, cherry-picking or deleting outliers without a predeclared rule.
- A target that cannot run upstream Rattle under a constrained profile may be recorded as a compatibility/resource-limit result, not as a paired speed victory.

- Fijar ambos commits, snapshots de paquetes, toolchains, firmware, kernel, hashes de imagen, hardware anfitrión y comandos.
- Usar el mismo host, arquitectura, límites de CPU/memoria, workload y configuración de seguridad en cada pareja.
- Alternar el orden A/B y realizar al menos 10 repeticiones pareadas por celda de rendimiento; usar 20 o más en mediciones ruidosas o de alto impacto.
- Una celda solo se acepta con **10/10 victorias pareadas** (o todas las victorias en campañas mayores), sin empates y sin fallos funcionales. Publicar cada muestra, mediana, p95, dispersión, victorias/empates/derrotas y JSON bruto.
- En métricas donde menos es mejor (tiempo, memoria, tamaño, CPU, energía), debe ganar el valor menor; en métricas donde más es mejor (throughput, trabajo completado), debe ganar el mayor.
- Corrección, cobertura de pruebas formales, seguridad, compatibilidad, fiabilidad y recuperación son puertas duras, no puntuaciones ponderadas de rendimiento.
- Las ejecuciones con caché fría y caliente son poblaciones separadas. No mezclar, seleccionar resultados favorables ni eliminar outliers sin una regla declarada previamente.
- Si un equipo no puede ejecutar Rattle upstream bajo un perfil limitado, se registra como resultado de compatibilidad/límite de recursos, no como victoria pareada de velocidad.


### Stage-0 cache experiment / Experimento de caché stage 0

The first isolated upstream campaign tests the AnTT cache policy only; it is **not** a compiler-wide or full-Rattle victory. It pins upstream Rattle commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, prepares both source trees before timing, alternates ten paired samples, and requires byte-identical stage-0 compiler artifacts for every pair. Each sample deletes the resumable `OUTPUT.work` directory so no run can inherit prior stage-0 work. The upstream arm starts with an empty per-sample AnTT cache; the candidate arm uses an explicitly persistent cache and records cache-file counts before and after each sample. A report that cannot prove those cache states or artifact identity is invalid. The result is a cache-policy experiment only; it does not establish that the distro has beaten upstream Rattle across A1–A3.

El primer torneo aislado frente a upstream evalúa únicamente la política de caché de AnTT; **no constituye una victoria global del compilador ni de todo Rattle**. Fija el commit upstream `3237c1496bb7566637d2bacf51c67d8c984d4e56`, prepara ambos árboles antes de medir, alterna diez parejas y exige artefactos del compilador stage 0 idénticos byte a byte en cada pareja. Cada muestra elimina el directorio reanudable `OUTPUT.work` para impedir que herede trabajo de una ejecución anterior. La rama upstream comienza cada muestra con una caché AnTT vacía; la rama candidata utiliza una caché explícitamente persistente y registra el número de archivos antes y después de cada muestra. Cualquier informe que no demuestre esos estados de caché o la identidad del artefacto se invalida. El resultado solo evalúa la política de caché; no demuestra que la distro haya superado a Rattle upstream en A1–A3.

## 5. v1 release gate / Puerta de lanzamiento v1

The v1 gate is closed until all of the following are true:

La puerta v1 permanecerá cerrada hasta que se cumpla todo lo siguiente:

1. Track A passes for every upstream Rattle component that Ronin modifies, replaces or claims to improve, with correctness/proof parity preserved.
2. Track B passes for every required distro profile and workload against the feature-equivalent Alpine reference; stock Alpine footprint results are also published.
3. All C0–C10 functional, security, installer, update, recovery, reproducibility and hardware gates are closed.
4. README, roadmap, threat model, SBOM, provenance and release documentation match the exact tested commits.
5. No unresolved critical/high-severity issue remains without an accepted mitigation.

1. La línea A supera las pruebas para cada componente de Rattle upstream que Ronin modifique, sustituya o afirme mejorar, preservando la paridad de corrección y pruebas formales.
2. La línea B supera las pruebas de cada perfil y workload obligatorio frente a Alpine funcionalmente equivalente; también se publican las mediciones de huella frente a Alpine estándar.
3. Todas las puertas funcionales, de seguridad, instalador, actualización, recuperación, reproducibilidad y hardware de C0–C10 están cerradas.
4. README, roadmap, threat model, SBOM, procedencia y documentación de release corresponden a los commits exactos probados.
5. No queda ningún problema crítico/alto sin una mitigación aceptada.

A single failed cell keeps v1 blocked. Partial milestones may be released as clearly labelled experimental builds, never as v1.

Una sola celda fallida mantiene v1 bloqueada. Los hitos parciales pueden publicarse como builds experimentales claramente identificadas, nunca como v1.
