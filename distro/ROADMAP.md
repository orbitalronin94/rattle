# Rattle Ronin — roadmap empírico de la distribución

**Estado / Status:** D0 de laboratorio parcialmente implementado; RONIN Core está integrado en el rootfs y el disco arranca en QEMU. En el run [50478163459](https://github.com/orbitalronin94/rattle/actions/runs/50478163459), los 20 ciclos confirmaron boot, hostname/login, DHCP, módulos `button`/`evdev` y CLI de RONIN Core dentro del guest; los 20 apagados expiraron sin marcador ACPI serie después de `system_powerdown`. La configuración acpid2 incompatible se retiró y se usa la acción BusyBox `/etc/acpi/PWRF/00000080`; el siguiente cambio añade trazas de los descriptores de `acpid` y su log para distinguir evento no recibido de handler no ejecutado. C1 sigue bloqueado. / Lab D0 is partially implemented; RONIN Core is integrated into the rootfs and the disk boots in QEMU. In run [50478163459](https://github.com/orbitalronin94/rattle/actions/runs/50478163459), all 20 cycles confirmed boot, hostname/login, DHCP, `button`/`evdev` modules, and the RONIN Core CLI inside the guest; all 20 shutdowns timed out without an ACPI serial marker after `system_powerdown`. The incompatible acpid2 setup was removed and BusyBox's `/etc/acpi/PWRF/00000080` action is in use; the next change adds `acpid` file-descriptor and log traces to distinguish an event not received from a handler not executed. C1 remains blocked.
**Plataforma inicial:** x86-64, Alpine + musl, kernel Linux upstream, UEFI/OVMF, OpenRC y apk.

Este plan convierte Rattle Ronin en una distribución Linux instalable, actualizable, recuperable y mantenible. La meta es superar a Alpine en los ejes donde podamos demostrarlo, sin rebajar seguridad, compatibilidad ni estabilidad para ganar una gráfica.

> «Ganar en todo» es una aspiración, no una afirmación que pueda garantizarse antes de medir. Una distribución puede ser más rápida y consumir menos, pero no puede ser simultáneamente más pequeña, más completa y compatible con absolutamente todo. Publicaremos resultados por eje, límites y regresiones. No declararemos victoria global si falla una puerta crítica.

## 0. Reglas de evidencia y comparación

### 0.1 Dos referencias, no una

- **Alpine upstream equivalente:** misma versión de Alpine, arquitectura, kernel/configuración cuando proceda y conjunto funcional de paquetes. Es el control principal para medir cuánto aporta Ronin frente a la base.
- **Rattle Ronin anterior:** cada release estable se compara también con la release anterior para medir regresiones y progreso propio.

No compararemos una instalación mínima de Ronin con Alpine Desktop, ni una imagen con servicios apagados frente a otra con servicios activos.

### 0.2 Protocolo reproducible

Para cada benchmark:
1. fijar commit, versión Alpine, repositorios, kernel, firmware virtual, paquetes y configuración;
2. usar el mismo host físico, microcódigo, almacenamiento, RAM, CPU governor y versión de QEMU cuando sea posible;
3. registrar temperatura/carga y descartar ejecuciones contaminadas con reglas publicadas;
4. ejecutar al menos 10 repeticiones por variante, alternando el orden A/B;
5. reportar mediana, p95, dispersión y todos los resultados individuales; no solo el mejor;
6. guardar logs, comandos, manifests, SBOM, checksums y JSON bruto;
7. repetir en al menos dos perfiles de hardware antes de generalizar;
8. no aceptar un resultado si la diferencia es menor que el ruido o si se degrada una puerta de seguridad/fiabilidad.

En pruebas de rendimiento, objetivo inicial: mejora estadísticamente consistente y no inferioridad en las métricas secundarias. Las métricas se publican separadas; no se esconderán regresiones detrás de una puntuación ponderada.

### 0.3 Scorecard permanente

| Eje | Métrica primaria | Condición de victoria |
|---|---|---|
| Rendimiento | latencia de tareas, throughput y arranque | mejor que Alpine en cargas representativas, mismo trabajo |
| Memoria | RSS idle y pico por workload | menor consumo sin desactivar funciones equivalentes |
| Tamaño | imagen instalada, paquetes y espacio temporal | menor tamaño a igualdad de capacidades |
| Arranque | firmware→login y servicios listos | menor mediana/p95 sin omitir servicios |
| Actualizaciones | tiempo, bytes, éxito y rollback | más fiable; no más lento sin razón documentada |
| Seguridad | CVE explotables, superficie, hardening, SBOM | cero regresiones críticas; vulnerabilidades corregidas a tiempo |
| Fiabilidad | boot loops, fallos de servicio, recuperación | igual o mejor tasa de éxito |
| Reproducibilidad | builds bit-a-bit o diferencias explicadas | artefactos reproducibles y procedencia verificable |
| Compatibilidad | hardware, paquetes y aplicaciones de prueba | no perder compatibilidad esencial |
| Mantenimiento | tiempo de rebuild, parches, documentación | menor coste operativo medido |
| Experiencia | instalación, actualización, recuperación, UX | tareas completadas con menos errores y pasos |

Una mejora de rendimiento no compensa un fallo de arranque, una actualización insegura, pérdida de datos o una vulnerabilidad crítica introducida.

### 0.4 Puertas de calidad no negociables

- Ningún secreto, clave privada o credencial dentro de imágenes o logs.
- Paquetes y artefactos con procedencia y hashes; repositorios de release autenticados.
- Actualización interrumpida no puede dejar el sistema irrecuperable.
- Recuperación probada antes de ofrecer actualizaciones automáticas.
- Pruebas de instalación, arranque, red, almacenamiento, servicios y apagado en CI.
- Builds de desarrollo sin pruebas nunca se publican como releases verificadas.
- Rattle/AnTT solo se describen como verificación cuando la prueba cubre realmente el artefacto, sus supuestos y su traducción.
- El kernel, bootloader y userland upstream no se consideran verificados por usar herramientas Rattle.


## 0.5 Línea paralela: Rattle upstream vs Rattle Ronin / Parallel track: upstream Rattle vs Rattle Ronin

Esta comparación es independiente del scorecard de la distribución. Su objetivo es medir el valor añadido del fork y de la integración con ronin-lang frente al Rattle original. La referencia inicial es Anthropic Rattle `main` en el commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, fijado el 19-12-2026. El protocolo bilingüe, las métricas y los workloads están en [UPSTREAM-RATTLE-COMPARISON.md](../docs/UPSTREAM-RATTLE-COMPARISON.md).

This comparison is independent from the distribution scorecard. It measures the value added by the fork and ronin-lang integration against original Rattle. The initial reference is Anthropic Rattle `main` at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, pinned on 2026-12-19. The bilingual protocol, metrics, and workloads are documented in [UPSTREAM-RATTLE-COMPARISON.md](../docs/UPSTREAM-RATTLE-COMPARISON.md).

**Métricas / Metrics:** bootstrap limpio e incremental, latencia de edición, RSS, disco, éxito de compilación, cobertura de tests, obligaciones AnTT, corrección/conformance, compatibilidad y coste de integrar ronin-lang.

**Gate:** A/B pareado con los mismos workloads, commits, host, toolchain y configuración; al menos 10 pares; cachés frías y calientes separadas; JSON/logs por ejecución. No declarar mejora si se omiten pruebas o garantías.

**Gate:** paired A/B with identical workloads, commits, host, toolchain, and configuration; at least 10 pairs; cold and warm caches kept separate; JSON/logs per run. No improvement claim is allowed if tests or guarantees are skipped.

El runner pareado está integrado en `main` mediante PR #18. Su CI de sintaxis y tests unitarios pasó (run 50464359396). Calcula speedup y razón de memoria por pareja, además de victorias/empates/derrotas, sin contar parejas incompletas como éxitos. Sigue pendiente ejecutar una ronda real de al menos 10 pares con commits fijados; no existe todavía una cifra válida de ventaja frente a upstream.

The paired runner is integrated into `main` through PR #18. Its syntax and unit-test CI passed (run 50464359396). It computes per-pair speedup and memory ratio, plus wins/ties/losses, without counting incomplete pairs as successes. A real round of at least 10 pairs with pinned commits remains pending; there is still no valid measured performance claim against upstream.

**Checkpoint ejecutado / Executed checkpoint (2026-12-19):** se ha generado un rootfs Alpine 3.25 x86-64 con OpenRC, musl, BusyBox, kernel `linux-virt` e initramfs. CI verificó el contenido y publicó un artefacto comprimido. La inspección del artefacto reveló checksums con rutas absolutas y un hash vacío en la cuenta root de Alpine; ambos problemas se han corregido y CI ahora exige root bloqueado y checksums relocatables. Esto sigue siendo un rootfs de laboratorio, no una imagen arrancable UEFI. / An Alpine 3.25 x86-64 rootfs with OpenRC, musl, BusyBox, `linux-virt`, and initramfs has been generated. CI inspected and uploaded the compressed artifact. Artifact inspection exposed absolute checksum paths and an empty Alpine root password hash; both have been fixed, and CI now requires a locked root account and relocatable checksums. This remains a laboratory rootfs, not a UEFI-bootable image.

**Prueba de arranque propia / First Rattle Ronin boot test (2026-12-19):** el run 50468018008 construyó una imagen GPT de 1 GiB y arrancó el disco bajo OVMF/QEMU (TCG). El root ext4 se montó por UUID, OpenRC inició, `eth0` obtuvo DHCP y apareció el prompt `rattle-ronin login:`. Los cinco checks del JSON pasaron, incluido el hostname. La integración de RONIN Core pasó en PR #23: run 50469270222 construyó e instaló el APK firmado, comprobó su registro en apk y ejecutó `ronin-core --version` dentro del chroot; run 50469270322 reconstruyó el disco y superó OVMF/QEMU con los cinco checks verdaderos. El APK mide 408.7 KB y el disco resultante tiene SHA256 `74ef282973f05827939614a1f71473b14e41b29349d780170f8bb9228381647f`. Los artefactos de disco y evidencia están publicados. Esto no prueba todavía la ejecución interactiva del CLI dentro del guest ni completa C1. / Run 50468018008 built a 1 GiB GPT disk and booted it under OVMF/QEMU (TCG). The ext4 root mounted by UUID, OpenRC started, `eth0` obtained DHCP, and the `rattle-ronin login:` prompt appeared. All five JSON checks passed, including hostname. The current integration revision adds RONIN Core to the rootfs as an APK signed with an ephemeral CI key; it verifies the installed package and runs `ronin-core --version` in chroot before building the disk.

## 1. Checkpoints

### C0 — Inventario y baseline de Alpine

**Objetivo:** convertir la comparación en una ciencia repetible antes de modificar el sistema.

**Referencia inicial fijada:** Alpine 3.25.1 x86-64, publicado el 15-12-2026; el tag se resolverá y registrará como digest antes de cada medición. La selección se basa en la rama estable actual y su ciclo de soporte publicado por Alpine. (Fuentes: https://alpinelinux.org/posts/alpine-3.25.1-released/ y https://alpinelinux.org/releases/.)

**Instrumentos creados:** `distro/tools/alpine_baseline.py` mide únicamente arranque/huella de contenedor Docker; no equivale a arranque de kernel/VM. `distro/tools/alpine_uefi_smoke.py` prueba la ISO oficial Alpine virt 3.25.1 a través de OVMF/QEMU, consola serie, detección de virtio-net y apagado. Este último es una prueba de referencia upstream, no una imagen Ronin.

**Comparación pareada ejecutada:** `distro/tools/benchmark_rootfs_pair.py` ejecutó 10 parejas alternadas Alpine 3.25.1 vs rootfs Rattle Ronin importado, con 2 vCPU, 1 GiB RAM y red deshabilitada. Alpine: mediana 114,377 ms, p95 5.782,768 ms (un outlier frío); Rattle: mediana 112,578 ms, p95 122,729 ms. En el análisis por parejas, Alpine ganó 6 y Rattle 4; el resultado es inconcluso. Rattle contiene OpenRC, kernel/initramfs y RONIN Core frente a Alpine mínimo, por lo que la comparación no es funcionalmente equivalente. El script ahora añadirá métricas pareadas explícitas al JSON. Esto mide lifecycle de contenedor, no firmware/kernel boot; la comparación UEFI permanece separada. / **Paired comparison executed:** `distro/tools/benchmark_rootfs_pair.py` ran 10 alternating pairs of Alpine 3.25.1 vs the imported Rattle Ronin rootfs, with 2 vCPU, 1 GiB RAM, and networking disabled. Alpine: 114.377 ms median, 5,782.768 ms p95 (one cold outlier); Rattle: 112.578 ms median, 122.729 ms p95. Pairwise analysis favored Alpine in 6 pairs and Rattle in 4; the result is inconclusive. Rattle includes OpenRC, kernel/initramfs, and RONIN Core while Alpine is minimal, so the images are not functionally equivalent. The script will now add explicit paired metrics to the JSON. This measures container lifecycle, not firmware/kernel boot; the UEFI comparison remains separate.

**Primera ejecución container-level (run 50460773962):** CI y artefacto completados, pero la latencia se descartó porque `apk info` intentó refrescar índices por red dentro de cada repetición. Se corrigió el probe para contar paquetes desde `/lib/apk/db/installed`.

**Repetición corregida (run 50461004597):** 10 muestras en GitHub Actions, Alpine `alpine@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e`, imagen Docker no comprimida 8,464,433 bytes, rootfs 8,888 KiB, 16 paquetes, musl y BusyBox presentes, OpenRC ausente en la imagen mínima. Tiempo create/start/probe/stop: mediana 94.809 ms, p95 nearest-rank 3,398.536 ms, mínimo 90.244 ms. El primer arranque fue un outlier frío; se conserva en p95 y no se oculta. Host: 4 vCPU, Intel Xeon 6975P-C, Docker 28.0.4. Es una baseline de contenedor mínimo, no del sistema instalado ni del arranque del kernel. **Primera prueba UEFI/QEMU (run 50461119221):** el transcript demuestra que OVMF inicia GRUB 2.16, arranca Alpine Linux 3.25 (kernel 7.3.9-0-virt), muestra `localhost login:` y acepta login root. El job falló después, al no completar el probe serie largo; el log indica que el comando se quedó en el eco de una línea extensa. Se ha dividido el probe en comandos cortos y se conserva la consola incluso en fallos. Por tanto, el arranque UEFI hasta shell está demostrado; la comprobación automatizada de release, interfaz y apagado aún no ha pasado. Los JSON/logs quedan en artefactos de Actions.

Trabajo:
- fijar versión estable exacta de Alpine y snapshot de repositorios;
- registrar kernel, firmware, paquetes, servicios, configuración y arquitectura;
- crear una matriz de hardware físico y QEMU;
- definir workloads: arranque, login, red, DNS, almacenamiento, compresión, compilación, actualización y recuperación;
- construir scripts de medición y un formato JSON versionado;
- guardar la baseline sin cambios.

**Aceptación:** baseline ejecutada 10 veces en dos perfiles, manifests completos y resultados brutos publicados. Sin baseline no se aprueba ninguna afirmación de superioridad.

### C1 — D0: primera imagen que arranca

**Objetivo:** una imagen de laboratorio reproducible, no todavía una distro instalable.

Trabajo:
- rootfs Alpine/musl x86-64 con apk, BusyBox y OpenRC;
- kernel Linux upstream y arranque UEFI/OVMF;
- consola serie, shell, login de laboratorio no privilegiado;
- red virtual, DNS y apagado limpio;
- manifiesto de paquetes, checksums, configuración y logs;
- automatización QEMU con timeout y detección de errores.

**Aceptación:** 20 arranques consecutivos independientes en QEMU/OVMF; prompt de login por consola serie, hostname, DHCP, ejecución del CLI de RONIN Core dentro del guest y apagado iniciado por ACPI que alcance `Power down`; 0 kernel panic y logs/JSON archivados por ciclo. Rebuild desde cero documentado.  
**Acceptance:** 20 independent consecutive QEMU/OVMF boots; serial login prompt, hostname, DHCP, RONIN Core CLI execution inside the guest, and an ACPI-initiated shutdown reaching `Power down`; zero kernel panics, with per-cycle logs and JSON archived. A clean rebuild must be documented.  
**No significa / Does not mean:** instalador, soporte físico amplio ni release pública / installer, broad physical-hardware support, or public release.

### C2 — Sistema mínimo utilizable

**Objetivo:** que sea un sistema administrable y persistente.

Trabajo:
- usuarios, grupos, sudo/doas, permisos y política de root;
- almacenamiento persistente, particionado y montaje;
- OpenRC y dependencias de servicios;
- DNS, certificados, hora, logs y rotación;
- configuración de red documentada;
- herramientas de diagnóstico y rescate.

**Aceptación:** test de creación de usuario, permisos, reinicio con persistencia, red, logs y recuperación de servicios; pruebas negativas de privilegios.

### C3 — Instalador y recuperación

**Objetivo:** instalación real en disco virtual y luego hardware de referencia.

Trabajo:
- medio live/instalador con particionado seguro;
- instalación UEFI en disco vacío y preservando datos solo cuando se especifique;
- configuración inicial y creación de usuario;
- modo rescate y reparación de arranque;
- documentación para instalación limpia y recuperación.

**Aceptación:** 30 instalaciones limpias en matriz QEMU; pruebas de disco pequeño, disco lleno, reinicio inesperado y entrada a rescate. Ninguna operación destructiva sin confirmación explícita en el instalador.

### C4 — Actualizaciones seguras y rollback

**Objetivo:** actualizar sin convertir el sistema en una ruleta.

Trabajo:
- mantener apk como gestor de paquetes;
- repositorio Ronin firmado y proceso de promoción de paquetes;
- política de versiones y pinning;
- estrategia de rollback probada (snapshot/partición A/B u otro mecanismo elegido tras medir);
- verificación de firmas y hashes;
- pruebas de corte de energía/red durante descarga e instalación;
- avisos de seguridad y procedimiento de respuesta.

**Aceptación:** 100 ciclos de actualización/rollback automatizados en discos virtuales, incluidos fallos inyectados; 0 sistemas irrecuperables y 0 pérdida de datos de usuario. El método se elegirá por evidencia, no por moda.

### C5 — Seguridad y cadena de suministro

**Objetivo:** reducir riesgo y hacer auditable cada release.

Trabajo:
- threat model y límites de confianza;
- SBOM por imagen y paquetes;
- builds aisladas, pinning y procedencia;
- firma de artefactos y rotación/almacenamiento de claves fuera del repositorio;
- hardening de kernel, servicios, permisos y red;
- escaneo de vulnerabilidades y política de parcheo;
- pruebas de configuración, fuzzing donde tenga sentido y revisión externa antes de estable.

**Aceptación:** checklist de seguridad completa, 0 vulnerabilidades críticas/altas conocidas sin mitigación aprobada, SBOM verificable y restauración de claves/proceso de release ensayados. No se promete «seguridad absoluta».

### C6 — Integración Rattle + AnTT

**Objetivo:** que Rattle aporte valor real al sistema sin fingir que reemplaza Linux.

Trabajo incremental:
1. empaquetar Rattle/AnTT y toolchain fijada;
2. compilar una utilidad sencilla como proceso Linux normal;
3. especificar contratos y casos límite;
4. ejecutar pruebas de AnTT y conformance contra la utilidad de referencia;
5. comparar tamaño, tiempo, RAM y comportamiento;
6. integrar solo utilidades que pasen todas las pruebas;
7. mantener fallback upstream mientras no haya equivalencia demostrada.

Candidatos iniciales: herramientas pequeñas de parsing/validación/configuración, no kernel, init ni gestor de paquetes.

**Aceptación:** al menos una utilidad sustituida, comportamiento equivalente en corpus, pruebas de seguridad y rendimiento pareado; rollback al paquete original documentado.

### C7 — RONIN como herramienta del sistema

**Objetivo:** incluir ronin-lang como herramienta opcional de diagnóstico/modelado, no como componente privilegiado.

Trabajo:
- empaquetado reproducible y CLI;
- casos de modelado de recursos del sistema;
- validación de entradas y límites;
- comparar resultados con simuladores/referencias independientes;
- medir consumo y coste operativo.

**Aceptación:** casos reproducibles, resultados consistentes, límites documentados. RONIN no controla scheduler, OOM, red ni almacenamiento en esta fase.

### C8 — Rendimiento y huella: torneo de optimizaciones

**Objetivo:** superar Alpine en los workloads publicados.

Hipótesis por familias:
- kernel config y módulos realmente necesarios;
- initramfs y secuencia de servicios;
- servicios por defecto y activación bajo demanda;
- compilación de paquetes y flags seguros;
- filesystem, compresión y opciones de montaje;
- cachés, logging y rotación;
- tamaño del rootfs y dependencias;
- paralelismo ajustado a RAM/CPU;
- perfiles de servidor, escritorio y rescate separados.

Cada hipótesis tendrá rama, A/B pareado, 10 repeticiones, resultados completos y rollback sencillo. No se combinarán cambios hasta conocer su efecto individual; después se hará torneo de combinaciones.

**Aceptación:** mejoras repetibles frente a Alpine equivalente en al menos 3 workloads de alto valor, sin regresiones en puertas de calidad. Publicar también los workloads donde Ronin pierda.

### C9 — Compatibilidad y hardware real

**Objetivo:** salir de QEMU y funcionar en equipos reales.

Trabajo:
- matriz de UEFI/BIOS cuando proceda, NVMe/SATA, USB, Ethernet/Wi-Fi y GPU básica;
- dos o más máquinas x86-64 de perfiles diferentes;
- pruebas de suspensión/reanudación si se declara soportada;
- instalador, red, audio/gráficos solo según alcance de edición;
- pruebas de actualización sobre hardware real.

**Aceptación:** matriz pública con PASS/FAIL/NO TESTED; no convertir un único portátil en declaración de compatibilidad universal.

### C10 — Beta pública

**Objetivo:** que personas externas puedan usarla y reportar problemas.

Trabajo:
- canal stable/testing y política de soporte;
- notas de versión y migración;
- telemetría desactivada por defecto; diagnóstico voluntario;
- sistema de bugs y clasificación de severidad;
- documentación de instalación, recuperación, seguridad y desarrollo;
- reproducir y corregir bugs de usuarios.

**Aceptación:** ciclo beta con cero bugs bloqueantes abiertos, actualización y rollback validados, y releases firmadas.

### C11 — 1.0: distribución mantenible

**Objetivo:** declarar Rattle Ronin una distro, no un experimento.

**Gate de salida:**
- instalación limpia y recuperación documentadas;
- actualización firmada y rollback demostrado;
- soporte de hardware definido y probado;
- SBOM, procedencia y política de seguridad;
- builds y pruebas automatizadas;
- al menos una utilidad Rattle integrada con alcance de verificación explícito;
- comparación pública con Alpine en todas las métricas del scorecard;
- ningún fallo crítico conocido sin mitigación;
- proceso real de mantenimiento y publicación.

La 1.0 no requiere ganar en absolutamente cada métrica. Sí exige demostrar ventajas concretas, no esconder las derrotas y mantener la base segura.

## 1.1 Android como objetivo opcional de 1.0 / Android as an optional 1.0 target

**ES.** Android se evaluará como posible entorno de despliegue para Rattle Ronin 1.0, después de estabilizar la base Linux y el runtime. No se compromete soporte Android durante D0–C10 ni se elige todavía una vía:

- **Termux + proot, sin root:** ejecutar el rootfs Alpine en espacio de usuario, con aislamiento y acceso a dispositivos limitados por Android y proot.
- **chroot con root:** ejecutar el mismo rootfs junto a Android con mayor acceso al kernel y a dispositivos, sujeto a compatibilidad, permisos y un análisis de seguridad específico.

La decisión se tomará con pruebas en dispositivos reales. Gate mínimo: ARM64/ABI, almacenamiento, red, terminal, consumo de memoria, ciclo de vida en segundo plano, permisos y acceso a aceleradores. No se asumirá que una imagen x86-64 UEFI puede arrancar directamente en Android. El tamaño del rootfs se medirá en el artefacto exacto y se publicará indicando si la cifra es comprimida o instalada.

**EN.** Android will be evaluated as a possible deployment environment for Rattle Ronin 1.0, after the Linux base and runtime are stable. Android support is not committed during D0–C10, and no deployment route is selected yet:

- **Termux + proot, no root:** run the Alpine rootfs in user space, with device access and isolation constrained by Android and proot.
- **Rooted chroot:** run the same rootfs alongside Android with broader kernel/device access, subject to compatibility, permissions, and a dedicated security review.

The decision will be based on tests on real devices. Minimum gates: ARM64/ABI, storage, networking, terminal use, memory footprint, background lifecycle, permissions, and accelerator access. An x86-64 UEFI image is not assumed to boot directly on Android. Rootfs size will be measured from the exact artifact and clearly labeled as compressed or installed size.

## 2. Matriz de pruebas obligatoria por checkpoint

| Dominio | Prueba automatizada | Evidencia |
|---|---|---|
| Build | rebuild limpio, hashes, dependencias fijadas | logs + manifest + SBOM |
| Boot | UEFI/OVMF, serial console, login, shutdown | serial log + tiempos |
| Sistema | usuarios, permisos, servicios, persistencia | resultados de integración |
| Red | DHCP, DNS, ruta, transferencia local | logs + throughput |
| Storage | lectura/escritura, fsck, disco lleno, reboot | resultados + integridad |
| Updates | firma, upgrade, interrupción, rollback | estado antes/después |
| Seguridad | CVE, hardening, permisos, secretos | reportes y excepciones |
| Rendimiento | arranque, idle, workload y build | JSON bruto + resumen |
| Compatibilidad | matriz de hardware y periféricos | PASS/FAIL/NO TESTED |
| Recovery | modo rescate y restauración | logs y checksum de datos |

## 3. Política de decisiones

- Primero medir baseline, luego modificar.
- Una hipótesis por cambio cuando sea posible.
- A/B con idéntico workload y condiciones.
- Mantener la mejor versión estable y una rama de experimento.
- Adoptar un cambio solo si mejora el objetivo y pasa todos los gates.
- Si empata dentro del ruido, elegir la opción más simple y mantenible.
- Si gana en rendimiento pero pierde seguridad/fiabilidad, rechazarla.
- Toda cifra publicada incluye hardware, versión, comandos, número de repeticiones y dispersión.
- No se declaran porcentajes de mejora sin resultados reales.
- No se promete trabajo asíncrono: cada checkpoint se ejecuta y se informa con artefactos verificables.

## 4. Estado inicial (2026-12-19)

| Checkpoint | Estado |
|---|---|
| Arquitectura Alpine + musl + Linux upstream | decidido |
| PR de definición de distro | consolidado en main |
| C0 baseline de Alpine | parcial: container-level (10 muestras) y smoke UEFI/QEMU (release, eth0 y poweroff) pasan; falta baseline del sistema con OpenRC y perfiles adicionales |
| C1 D0 imagen arrancable | disco GPT/UEFI con RONIN Core integrado arranca con hostname, login serie y DHCP (PR #23); matriz de 20 arranques y apagado ACPI limpio en validación; falta primer usuario no privilegiado |
| C2 sistema utilizable | pendiente |
| C3 instalador y recovery | pendiente |
| C4 updates y rollback | pendiente |
| C5 seguridad/cadena de suministro | pendiente |
| C6 integración Rattle/AnTT | pendiente |
| C7 herramienta RONIN | runtime Rust integrado; APK firmado instalado en rootfs y `ronin-core --version` ejecutado en chroot; disco UEFI resultante arranca (PR #23, runs 50469270222/50469270322); pendiente uso funcional dentro del guest y suite de casos reales |
| C8 torneo de rendimiento | pendiente |
| C9 hardware real | pendiente |
| C10 beta | pendiente |
| C11 1.0 | pendiente |

**Siguiente acción ejecutable:** baseline Alpine container y smoke UEFI/QEMU upstream ya validados en CI (runs 50461004597 y 50461400398); completar baseline del sistema con OpenRC y perfiles adicionales antes de optimizar. En paralelo, implementar el runner A/B upstream/fork. Después construir C1 en pasos pequeños y probar cada artefacto en QEMU/OVMF. No declarar ningún checkpoint terminado por tener solo documentación.
