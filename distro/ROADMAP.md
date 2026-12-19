# Rattle Ronin — roadmap empírico de la distribución

**English version:** [ROADMAP.en.md](ROADMAP.en.md)  
**Estado:** roadmap aprobado; D0 todavía no está implementado.  
**Plataforma:** x86-64, Alpine + musl, kernel Linux upstream, UEFI/OVMF, OpenRC y apk.

## Origen del proyecto

Rattle Ronin nace de reconocer el potencial de Rattle, de Anthropic. Al no existir una vía práctica para contribuir al proyecto original y considerar demasiado lento su ritmo de evolución, estudié su arquitectura y comencé a trabajar en integrarla en una distribución Linux junto con las soluciones que ya había desarrollado en ronin-lang. Esta motivación explica el proyecto, pero no sustituye la obligación de demostrar cada ventaja con pruebas.

## 0. Reglas de evidencia y comparación

Se comparará contra Alpine upstream equivalente y contra la versión estable anterior de Rattle Ronin. Nunca se comparará una instalación mínima con otra cargada de servicios.

Para cada benchmark: fijar commit, versión, paquetes y configuración; usar la misma máquina y condiciones; ejecutar al menos diez repeticiones A/B alternadas; publicar mediana, p95, dispersión y resultados individuales; guardar logs, comandos, manifests, SBOM, checksums y JSON bruto. Repetir en dos perfiles de hardware antes de generalizar. Una diferencia dentro del ruido no es victoria.

| Eje | Métrica | Condición de victoria |
|---|---|---|
| Rendimiento | latencia, throughput, arranque | mejor en mismo workload |
| Memoria | RSS idle y pico | menor sin quitar funciones |
| Tamaño | imagen, paquetes, espacio temporal | menor a igualdad de capacidades |
| Arranque | firmware→login/servicios | menor sin omitir servicios |
| Updates | tiempo, bytes, éxito, rollback | más fiable |
| Seguridad | CVE, superficie, hardening, SBOM | sin regresiones críticas |
| Fiabilidad | fallos, recuperación, integridad | igual o mejor |
| Reproducibilidad | builds y hashes | trazables |
| Compatibilidad | hardware y aplicaciones | cobertura documentada |
| Mantenimiento | rebuild y resolución | menos coste sin perder calidad |

«Ganar en todo» es una aspiración, no una garantía previa a medir.

## 1. Checkpoints

### C0 — Baseline Alpine

Fijar versión, digest y repositorios; medir contenedor, arranque UEFI, RAM, paquetes y servicios; definir perfiles mínimo, servidor y rescate; conservar JSON, logs y comandos.

**Aceptación:** baseline repetible, diez muestras por métrica temporal y artefactos públicos. El tiempo de contenedor no sustituye al arranque de VM.

### C1 — D0: imagen propia arrancable

Construir imagen x86-64 UEFI con kernel upstream y rootfs Alpine/musl. Incluir apk, musl, BusyBox, OpenRC, bootloader fijado, consola serie, disco/red virtuales, manifiesto y build limpio.

**Aceptación:** la imagen propia arranca en QEMU/OVMF, permite login, verifica red básica y se apaga limpiamente. Arrancar la ISO upstream de Alpine no satisface este gate.

### C2 — Sistema mínimo utilizable

Usuarios, grupos, permisos, almacenamiento persistente, OpenRC, DNS, certificados, hora, logs, red y herramientas de diagnóstico.

**Aceptación:** pruebas de usuario/permisos, persistencia tras reinicio, red y recuperación de servicios.

### C3 — Instalador y recuperación

Medio live/instalador, particionado seguro, instalación UEFI, configuración inicial, rescate y reparación de arranque.

**Aceptación:** 30 instalaciones limpias en matriz QEMU; pruebas de disco pequeño/lleno, reinicio inesperado y rescate. Ninguna operación destructiva sin confirmación.

### C4 — Actualizaciones y rollback

Mantener apk; crear repositorio Ronin firmado, política de versiones y rollback probado. Inyectar cortes de energía/red durante actualización.

**Aceptación:** 100 ciclos automatizados, cero sistemas irrecuperables y cero pérdida de datos.

### C5 — Seguridad y cadena de suministro

Threat model, SBOM, builds aisladas, pinning, procedencia, firma, hardening, escaneo de vulnerabilidades y política de parcheo.

**Aceptación:** checklist completa, ninguna vulnerabilidad crítica/alta sin mitigación aprobada y SBOM verificable.

### C6 — Integración Rattle + AnTT

Empaquetar toolchain fijada, compilar utilidad pequeña, especificar contratos, ejecutar pruebas y comparar comportamiento, tamaño, tiempo y RAM. Mantener fallback upstream.

**Aceptación:** una utilidad sustituida con equivalencia funcional, pruebas de seguridad/rendimiento pareadas y rollback documentado.

### C7 — RONIN como herramienta

Empaquetar ronin-lang como CLI opcional para modelado/diagnóstico no privilegiado. No controla scheduler, OOM, red ni almacenamiento.

**Aceptación:** casos reproducibles y límites documentados.

### C8 — Torneo de rendimiento

Evaluar kernel config, initramfs, servicios, flags, filesystem, logging, rootfs y paralelismo. Una hipótesis por cambio y luego torneo de combinaciones.

**Aceptación:** mejoras repetibles en al menos tres workloads importantes, sin regresiones de calidad. Publicar también dónde Ronin pierde.

### C9 — Hardware real

Probar UEFI/BIOS cuando proceda, NVMe/SATA, USB, Ethernet/Wi-Fi y al menos dos máquinas x86-64.

**Aceptación:** matriz pública PASS/FAIL/NOT TESTED.

### C10 — Beta pública

Canales stable/testing, notas de versión, diagnóstico voluntario, sistema de bugs y documentación bilingüe.

**Aceptación:** cero bugs bloqueantes, updates/rollback validados y releases firmadas.

### C11 — Rattle Ronin 1.0

Instalación y recuperación documentadas; actualización firmada y rollback probado; soporte de hardware definido; SBOM y política de seguridad; builds/tests automatizados; una utilidad Rattle integrada con alcance explícito; comparativa pública con Alpine y proceso real de mantenimiento.

La 1.0 no requiere ganar cada métrica: exige demostrar ventajas concretas, publicar derrotas y mantener la base segura.

## 2. Matriz de pruebas

| Dominio | Prueba | Evidencia |
|---|---|---|
| Build | rebuild limpio, hashes, dependencias fijadas | logs + manifest + SBOM |
| Boot | UEFI/OVMF, consola, login, shutdown | serial log + tiempos |
| Sistema | usuarios, permisos, servicios, persistencia | integración |
| Red | DHCP, DNS, ruta, transferencia | logs + throughput |
| Storage | lectura/escritura, fsck, disco lleno, reboot | resultados + integridad |
| Updates | firma, upgrade, interrupción, rollback | estado antes/después |
| Seguridad | CVE, hardening, permisos, secretos | reportes |
| Rendimiento | arranque, idle, workload y build | JSON bruto |
| Compatibilidad | hardware/periféricos | PASS/FAIL/NOT TESTED |
| Recovery | rescate y restauración | logs + checksum |

## 3. Política de decisiones

Medir antes de modificar; una hipótesis por cambio; A/B en condiciones idénticas; mantener versión estable y rama experimental; adoptar solo cambios que mejoren el objetivo y pasen todos los gates; ante empate elegir simplicidad; rechazar mejoras de rendimiento que degraden seguridad/fiabilidad. Toda cifra debe incluir hardware, versión, comandos, repeticiones y dispersión.

Toda documentación mantenida por el proyecto debe estar disponible en castellano e inglés.

## 4. Estado inicial — 2026-12-19

| Checkpoint | Estado |
|---|---|
| Arquitectura Alpine + musl + Linux upstream | decidido |
| C0 baseline de contenedor | parcial: diez muestras válidas |
| C0 smoke UEFI/QEMU | en ejecución; no declarar pass hasta terminar probes |
| Baseline Alpine con OpenRC y perfiles adicionales | pendiente |
| C1 imagen propia arrancable | pendiente |
| C2 sistema utilizable | pendiente |
| C3 instalador y recovery | pendiente |
| C4 updates y rollback | pendiente |
| C5 seguridad/cadena de suministro | pendiente |
| C6 integración Rattle/AnTT | pendiente |
| C7 herramienta RONIN | pendiente |
| C8 torneo de rendimiento | pendiente |
| C9 hardware real | pendiente |
| C10 beta | pendiente |
| C11 1.0 | pendiente |

**Siguiente acción:** completar C0 y después construir C1 en pasos pequeños. El smoke test de la ISO upstream no equivale a tener una imagen Rattle Ronin.
