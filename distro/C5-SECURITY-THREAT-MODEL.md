# C5 — Security threat model and supply-chain baseline / Modelo de amenazas y cadena de suministro

## Status / Estado

**ES:** Primer threat model para revisión; no es una auditoría, certificación ni garantía de seguridad. La política C2 (root bloqueado, doas autenticado, sin credenciales predeterminadas y sin secretos en logs) está validada en 20/20 ciclos QEMU. Las medidas de firma de release, actualización segura, Secure Boot, CVE automation y auditoría física siguen pendientes.

**EN:** Initial threat model for review; it is not an audit, certification, or security guarantee. The C2 policy (locked root, authenticated doas, no default credentials, and no secrets in logs) passed 20/20 QEMU cycles. Release signing, secure updates, Secure Boot, CVE automation, and physical security review remain pending.

## Security objectives / Objetivos de seguridad

1. Preserve confidentiality of credentials, signing keys, and user data.
2. Preserve integrity of boot artifacts, rootfs, packages, configuration, and updates.
3. Preserve availability through safe failure, backup, recovery, and rollback.
4. Minimise privileged code, exposed services, and trust placed in CI or third-party repositories.
5. Make security claims proportional to evidence; untested controls remain NOT TESTED.

1. Preservar la confidencialidad de credenciales, claves de firma y datos de usuario.
2. Preservar la integridad de artefactos de arranque, rootfs, paquetes, configuración y actualizaciones.
3. Preservar disponibilidad mediante fallos seguros, backup, recuperación y rollback.
4. Minimizar código privilegiado, servicios expuestos y confianza depositada en CI o repositorios externos.
5. Ajustar las afirmaciones de seguridad a la evidencia; los controles no probados permanecen como NOT TESTED.

## Assets / Activos

| Asset | Security requirement |
|---|---|
| UEFI loader, kernel, initramfs | Integrity and provenance |
| Rootfs and package database | Verified source, package signatures, manifest |
| passwd/shadow and user home | Access control, no credential disclosure |
| doas.conf and wheel membership | Least privilege, root-owned mode 0400 |
| First-boot marker | Root-owned, atomic, mode 0600, validated |
| APK repository and signing keys | Separation, rotation, revocation |
| Release artifacts and checksums | Authenticity and reproducibility |
| CI secrets and runner environment | Ephemeral use, least privilege, no log/artifact leakage |
| Backups and recovery media | Integrity, access control, restore verification |
| Source repository and dependencies | Provenance, review, pinned versions |

| Activo | Requisito de seguridad |
|---|---|
| Loader UEFI, kernel, initramfs | Integridad y procedencia |
| Rootfs y base de paquetes | Fuente verificada, firmas de paquetes, manifiesto |
| passwd/shadow y home de usuario | Control de acceso, sin divulgar credenciales |
| doas.conf y pertenencia a wheel | Privilegios mínimos, root-owned modo 0400 |
| Marcador de primer arranque | Root-owned, atómico, modo 0600, validado |
| Repositorio APK y claves de firma | Separación, rotación, revocación |
| Artefactos de release y checksums | Autenticidad y reproducibilidad |
| Secretos CI y entorno runner | Uso efímero, mínimo privilegio, sin fugas a logs/artefactos |
| Backups y medio de rescate | Integridad, control de acceso, restauración verificada |
| Repositorio fuente y dependencias | Procedencia, revisión, versiones fijadas |

## Trust boundaries / Límites de confianza

- Developer workstation and source-control account.
- GitHub repository, branch protection, Actions workflows, runner image, and uploaded artifacts.
- Alpine package repositories, package signing keys, and external dependencies.
- Build output (APK, rootfs tar, GPT/UEFI disk) and the machine that consumes it.
- UEFI firmware, bootloader, kernel, initramfs, and mounted rootfs.
- Local console, first-boot user, doas policy, and any future network-facing service.
- Backup destination and recovery media.

- Estación de desarrollo y cuenta de control de versiones.
- Repositorio GitHub, protección de ramas, workflows Actions, imagen runner y artefactos subidos.
- Repositorios Alpine, claves de firma de paquetes y dependencias externas.
- Salidas de build (APK, tar rootfs, disco GPT/UEFI) y máquina que las consume.
- Firmware UEFI, bootloader, kernel, initramfs y rootfs montado.
- Consola local, usuario de primer arranque, política doas y cualquier servicio de red futuro.
- Destino de backup y medio de rescate.

## Threat scenarios / Escenarios de amenaza

| Threat | Potential impact | Required control / evidence |
|---|---|---|
| Malicious or compromised package/source | Code execution in build or installed system | Pinned versions, signature verification, provenance, SBOM, review |
| Compromised CI runner or workflow | Modified artifacts or leaked credentials | Minimal token permissions, ephemeral keys, protected environments, artifact checks |
| Stolen release-signing key | Malicious trusted updates | Offline root key, delegated short-lived signing, rotation and revocation procedure |
| Local unprivileged user abuses privilege policy | Root compromise | Locked root, exact doas policy, no nopass/persist, no drop-ins, authenticated command |
| Password echoed into logs | Credential disclosure | No-echo prompts and automated serial-log secret scan |
| Malicious boot artifact | Persistent compromise before user login | Verified checksums/signatures; Secure Boot is still NOT TESTED |
| Installer targets wrong disk | Destructive data loss | Explicit device identity, confirmation token, preflight and multi-disk tests |
| Interrupted update or disk write | Unbootable system or data loss | Transactional update, backup, recovery and rollback gates (C3/C4) |
| Backup theft or corruption | Data disclosure or unrecoverable loss | Access controls, checksums, restore tests; encryption policy still open |
| Vulnerable exposed service | Remote compromise | No SSH by default; service inventory and hardening before network services |

| Amenaza | Impacto potencial | Control/evidencia requerida |
|---|---|---|
| Paquete/fuente maliciosa o comprometida | Ejecución de código en build o sistema instalado | Versiones fijadas, verificación de firma, procedencia, SBOM y revisión |
| Runner o workflow CI comprometido | Artefactos modificados o credenciales filtradas | Permisos mínimos de token, claves efímeras, entornos protegidos y checks de artefactos |
| Robo de clave de firma release | Actualizaciones maliciosas consideradas fiables | Clave raíz offline, firma delegada de corta duración, rotación y revocación |
| Usuario local sin privilegios abusa de política | Compromiso root | Root bloqueado, política doas exacta, sin nopass/persist/drop-ins, comando autenticado |
| Contraseña mostrada en logs | Divulgación de credenciales | Prompts no-echo y escaneo automatizado de logs serie |
| Artefacto de arranque malicioso | Compromiso persistente antes del login | Checksums/firmas verificadas; Secure Boot sigue NOT TESTED |
| Instalador apunta al disco equivocado | Pérdida destructiva de datos | Identidad explícita, token de confirmación, preflight y pruebas multi-disco |
| Actualización/escritura interrumpida | Sistema no arrancable o pérdida de datos | Update transaccional, backup, recuperación y gates rollback (C3/C4) |
| Robo o corrupción de backup | Divulgación o pérdida irrecuperable | Controles de acceso, checksums y tests restore; cifrado pendiente |
| Servicio expuesto vulnerable | Compromiso remoto | Sin SSH por defecto; inventario y hardening antes de servicios de red |

## Current controls / Controles actuales

- Root account remains locked; no default user or password is shipped.
- The first-boot wrapper runs on ttyS0, does not capture password contents, and writes a validated atomic marker.
- OpenDoas policy is exactly: permit :wheel as root. No nopass, persist, or /etc/doas.d drop-ins; configuration is root:root mode 0400.
- CI QEMU matrix 50486092003 passed 20/20 cycles: non-root login, authenticated doas, no password in serial logs, marker persistence, DHCP, RONIN Core, and clean ACPI shutdown.
- Rootfs APK package signatures are verified; the local RONIN Core APK is signed and installed against its public key.
- CI APK signing key is ephemeral and not copied into the rootfs.

- La cuenta root permanece bloqueada; no se distribuye usuario ni contraseña predeterminados.
- El wrapper de primer arranque corre en ttyS0, no captura el contenido de la contraseña y escribe un marcador atómico validado.
- La política OpenDoas es exactamente: permit :wheel as root. Sin nopass, persist ni drop-ins /etc/doas.d; configuración root:root modo 0400.
- La matriz CI QEMU 50486092003 pasó 20/20 ciclos: login no-root, doas autenticado, sin contraseña en logs serie, marcador persistente, DHCP, RONIN Core y apagado ACPI limpio.
- Se verifican firmas APK; el APK local de RONIN Core se firma e instala usando su clave pública.
- La clave de firma APK CI es efímera y no se copia al rootfs.
- PR #35 ejecuta un escaneo acotado del rootfs antes de publicarlo: 11/11 tests, 1.307 ficheros regulares, cero hallazgos de los patrones definidos, root bloqueado y sin política doas preinstalada (run 50489909366).

## Rootfs SBOM prototype / Prototipo SBOM del rootfs

**ES — PR #34:** el workflow de bootstrap genera un documento SPDX 2.3 desde `/lib/apk/db/installed` dentro del tar rootfs real. El run [50489184819](https://github.com/orbitalronin94/rattle/actions/runs/50489184819) terminó correctamente: 44 paquetes, 44 relaciones `DESCRIBES`, PURLs por paquete, arquitectura y versión, metadatos APK de licencia conservados como comentario sin reinterpretarlos, digest SHA-256 del rootfs incluido en el documento y verificación SHA-256 de los cinco artefactos publicados. El artefacto SBOM se conserva junto al rootfs y manifiestos.

Límites: es un inventario de paquetes instalados, no un análisis de archivos ni un grafo completo de dependencias de código fuente. Las licencias SPDX declaradas permanecen en `NOASSERTION`; los campos APK originales se conservan para revisión. No demuestra procedencia SLSA, no firma releases y no sustituye una auditoría de vulnerabilidades.

**EN — PR #34:** the bootstrap workflow generates an SPDX 2.3 document from `/lib/apk/db/installed` inside the actual rootfs tarball. Run [50489184819](https://github.com/orbitalronin94/rattle/actions/runs/50489184819) completed successfully: 44 packages, 44 `DESCRIBES` relationships, per-package PURLs, architecture and version, raw APK license metadata retained as comments without reinterpretation, the rootfs SHA-256 digest embedded in the document, and SHA-256 verification of all five published artifacts. The SBOM artifact is retained alongside the rootfs and manifests.

Limitations: this is an installed-package inventory, not file analysis or a complete source-code dependency graph. SPDX declared licenses remain `NOASSERTION`; original APK fields are preserved for review. It does not establish SLSA provenance, sign releases, or replace vulnerability auditing.

## Rootfs credential scan / Escaneo de credenciales del rootfs

**ES — PR #35:** antes de publicar el rootfs, CI escanea el tar real en modo de solo lectura. Run [50489909366](https://github.com/orbitalronin94/rattle/actions/runs/50489909366) pasó 11/11 pruebas y revisó 1.307 ficheros regulares: cero hallazgos de claves privadas PEM/PGP o patrones de credenciales GitHub, AWS y Slack. También verifica exactamente una entrada root bloqueada en `/etc/shadow` y rechaza `/etc/doas.conf` o drop-ins `/etc/doas.d` en la imagen base. El informe `secret-scan.json` se publica con el rootfs y está incluido en SHA256SUMS; el manifiesto registra `secret_scan=passed`.

Alcance limitado: no escanea el historial Git, código fuente, logs de CI, secretos de cuentas conectadas ni todos los formatos posibles. No es un escáner de CVE ni sustituye GitHub secret scanning, revisión manual o controles de custodia de claves. Cero hallazgos significa que no coincidieron los patrones definidos, no que se haya demostrado ausencia universal de secretos.

**EN — PR #35:** before rootfs publication, CI scans the actual tar archive in read-only mode. Run [50489909366](https://github.com/orbitalronin94/rattle/actions/runs/50489909366) passed 11/11 tests and inspected 1,307 regular files: zero findings for PEM/PGP private keys or GitHub, AWS, and Slack credential patterns. It also requires exactly one locked root entry in `/etc/shadow` and rejects `/etc/doas.conf` or `/etc/doas.d` drop-ins in the base image. The `secret-scan.json` report is published with the rootfs and included in SHA256SUMS; the manifest records `secret_scan=passed`.

Limited scope: it does not scan Git history, source code, CI logs, connected-account secrets, or every possible secret format. It is not a CVE scanner and does not replace GitHub secret scanning, manual review, or key-custody controls. Zero findings means none of the defined patterns matched, not that universal absence of secrets has been proven.

**ES — Revisión del escáner (PR #35, pendiente de CI):** una revisión posterior detectó que un archivo tar podía incluir una entrada regular y un alias symlink con el mismo nombre normalizado `etc/shadow`. El escáner ahora exige exactamente una entrada total y que sea un fichero regular; se añadió una regresión para el alias symlink. Además, el escaneo de ficheros regulares es incremental (bloques de 1 MiB con solapamiento acotado), limita `/etc/shadow` a 1 MiB y añade regresiones para tokens partidos en límites de bloque y para `/etc/shadow` sobredimensionado. También se detecta el encabezado PKCS#8 cifrado. Estos cambios aún no tienen una ejecución Actions asociada al HEAD actual; el resultado histórico 11/11 no los valida.

**EN — Scanner review (PR #35, CI pending):** a later review found that a tar archive could contain both a regular entry and a symlink alias with the same normalized `etc/shadow` name. The scanner now requires exactly one total entry and requires it to be a regular file; a symlink-alias regression was added. Regular files are also scanned incrementally (1 MiB chunks with bounded overlap), `/etc/shadow` is capped at 1 MiB, and regressions cover tokens split across chunk boundaries and oversized shadow files. Encrypted PKCS#8 headers are also detected. These changes do not yet have an Actions run associated with the current HEAD; the historical 11/11 result does not validate them.

## Open controls and decisions / Controles y decisiones pendientes

- **Release signing:** design an offline root key and delegated release/repository keys. Do not reuse the ephemeral CI APK key.
- **Key custody:** define storage, access approval, rotation, revocation, compromise response, and recovery ceremony.
- **SBOM:** rootfs bootstrap now emits a package-level SPDX 2.3 document (PR #34); extend coverage to every release artifact and source dependency graph, and review raw license metadata before making license-compliance claims.
- **Provenance:** record source commits, Alpine repository snapshot, package versions, toolchain versions, build parameters, and artifact digests.
- **CVE policy:** define severity thresholds, affected-package tracking, response owners, exception expiry, and disclosure process. Suggested response targets are proposals only until maintainers approve them.
- **Secure Boot:** not implemented or tested. Do not claim measured boot or firmware trust.
- **Network services:** keep disabled by default; each future daemon requires threat review, least-privilege account, firewall policy, and integration tests.
- **Updates/rollback:** not implemented; C4 must define signed transactions and interruption recovery.
- **Installer/recovery:** not implemented; C3 must enforce target-disk safety and independent rescue.
- **Physical security and hardware:** not tested; define supported devices and threat boundaries before release.

- **Firma de release:** diseñar clave raíz offline y claves delegadas de release/repositorio. No reutilizar la clave efímera APK de CI.
- **Custodia de claves:** definir almacenamiento, aprobación de acceso, rotación, revocación, respuesta a compromiso y ceremonia de recuperación.
- **SBOM:** el bootstrap rootfs ya genera un documento SPDX 2.3 a nivel de paquetes (PR #34); ampliar cobertura a cada artefacto de release y al grafo de dependencias fuente, y revisar metadatos de licencia antes de afirmar cumplimiento.
- **Procedencia:** registrar commits fuente, snapshot del repositorio Alpine, versiones de paquetes, toolchain, parámetros de build y digests.
- **Política CVE:** definir umbrales de severidad, seguimiento de paquetes afectados, responsables, caducidad de excepciones y divulgación. Los plazos sugeridos son propuestas hasta que los mantenedores los aprueben.
- **Secure Boot:** no implementado ni probado. No afirmar measured boot ni confianza del firmware.
- **Servicios de red:** deshabilitados por defecto; cada daemon futuro requiere revisión de amenazas, cuenta de mínimo privilegio, firewall y tests de integración.
- **Actualizaciones/rollback:** no implementados; C4 debe definir transacciones firmadas y recuperación tras interrupción.
- **Instalador/recuperación:** no implementados; C3 debe imponer seguridad de disco destino y rescate independiente.
- **Seguridad física y hardware:** no probados; definir dispositivos soportados y límites de amenaza antes de release.

## Provisional CVE response targets / Objetivos provisionales de respuesta CVE

These are proposed service targets, not a published support promise:

| Severity | Proposed response target |
|---|---|
| Critical / actively exploited | Triage immediately; mitigation or advisory target within 7 days |
| High | Triage within 2 business days; fix or mitigation target within 30 days |
| Medium | Triage within 10 business days; target within 90 days |
| Low | Include in the next planned maintenance cycle |

Son objetivos de servicio propuestos, no una promesa de soporte publicada:

| Severidad | Objetivo de respuesta propuesto |
|---|---|
| Crítica / explotada activamente | Triage inmediato; mitigación o aviso objetivo en 7 días |
| Alta | Triage en 2 días laborables; corrección o mitigación objetivo en 30 días |
| Media | Triage en 10 días laborables; objetivo en 90 días |
| Baja | Incluir en el siguiente ciclo de mantenimiento planificado |

## C5 acceptance gates / Gates de aceptación C5

1. Threat model reviewed and updated for every new network service, installer, updater, or trust-boundary change.
2. SBOM and provenance generated for each release candidate.
3. Release signing and key-rotation/revocation procedures tested without exposing private keys to runners.
4. CVE intake, triage, exception, and disclosure workflow documented and exercised.
5. Security scan results and exceptions retained with each release.
6. No critical/high known vulnerability left without an explicit owner, mitigation, or documented exception.
7. Secret scanning confirms no private keys, passwords, or tokens in repository, logs, or artifacts.

1. Threat model revisado y actualizado para cada nuevo servicio de red, instalador, updater o cambio de límite de confianza.
2. SBOM y procedencia generados para cada candidato de release.
3. Firma de release y procedimientos de rotación/revocación probados sin exponer claves privadas a runners.
4. Flujo de recepción CVE, triage, excepciones y divulgación documentado y ejecutado.
5. Resultados de escaneo y excepciones conservados con cada release.
6. Ninguna vulnerabilidad crítica/alta conocida queda sin responsable, mitigación o excepción documentada.
7. Escaneo de secretos confirma que no hay claves privadas, contraseñas ni tokens en repositorio, logs o artefactos.

## Scope warning / Advertencia de alcance

This document is a baseline threat model, not proof that Rattle Ronin is secure. The current system remains a laboratory image. C5 is not complete until the open controls are implemented, tested, and reviewed.

Este documento es un threat model inicial, no una prueba de que Rattle Ronin sea seguro. El sistema actual sigue siendo una imagen de laboratorio. C5 no está completo hasta implementar, probar y revisar los controles pendientes.


## C5 archive path validation / Validación de rutas del archivo C5

**EN:** The secret scanner now rejects absolute tar member paths and any normalized path that escapes the rootfs through parent-directory traversal. This prevents a credential scan from passing an archive that could write outside the intended root when consumed by an extractor. Regression tests cover absolute paths and `../` traversal. The scanner still requires exactly one regular `/etc/shadow`, rejects aliases, scans regular files incrementally, and detects encrypted PKCS#8 private-key headers. These changes are implemented in PR #35; they are not accepted as validated until the current commit has an actual CI run.

**ES:** El escáner de secretos ahora rechaza rutas absolutas dentro del tar y cualquier ruta normalizada que escape del rootfs mediante segmentos de directorio padre. Así se evita que el análisis de credenciales dé el visto bueno a un archivo que, al extraerse, pueda escribir fuera de la raíz prevista. Las pruebas de regresión cubren rutas absolutas y traversal con `../`. El escáner sigue exigiendo un único `/etc/shadow` regular, rechaza aliases, analiza archivos regulares por bloques y detecta cabeceras de claves privadas PKCS#8 cifradas. Estos cambios están implementados en la PR #35; no se consideran validados hasta que el commit actual tenga una ejecución real de CI.


## Bounded account database reads / Lecturas acotadas de bases de cuentas

**EN:** The scanner now reads passwd, group and shadow with explicit byte limits and verifies that the extracted payload length exactly matches the tar header size. Truncated account database members fail closed rather than allowing a partial parse. A regression test covers a short stream with a larger declared member size. The SBOM generator uses the same exact-length check for the APK installed database and defines its 16 MiB bound; its suite now defines 15 tests.

**ES:** El escáner lee passwd, group y shadow con límites explícitos y verifica que la longitud del contenido extraído coincida exactamente con el tamaño declarado en la cabecera tar. Las bases truncadas fallan de forma cerrada en vez de permitir un análisis parcial. Una regresión cubre un stream corto con tamaño declarado mayor. El generador SBOM aplica la misma comprobación exacta al APK installed database y define su límite de 16 MiB; su suite define ahora 15 pruebas.

## C5 account database invariants / Invariantes de bases de cuentas

**EN:** The scanner now validates more than the locked shadow hash. It requires exactly one regular /etc/passwd, /etc/group, and /etc/shadow; exactly one root passwd record with UID 0; no additional UID-0 account; exactly one wheel group with a positive canonical 32-bit GID not shared by another group; and a locked root shadow record. Account database reads are size-bounded. Regression coverage includes duplicate root entries, a second UID-0 account, missing account databases, duplicate wheel records, wheel GID 0, and numeric GID aliases (including leading-zero spellings). PR #35 currently defines 28 tests; its latest head still has no Actions run, so these checks remain unvalidated.

**ES:** El escáner ya no comprueba solo el hash bloqueado de shadow. Exige un único /etc/passwd, /etc/group y /etc/shadow regular; un único registro root en passwd con UID 0; ningún segundo usuario con UID 0; un único grupo wheel con GID positivo, canónico y de 32 bits, no compartido por otro grupo; y root bloqueado en shadow. Las lecturas de las bases de cuentas tienen límite de tamaño. Las regresiones cubren entradas root duplicadas, un segundo usuario UID 0, bases ausentes, wheel duplicado, GID 0 y aliases numéricos de GID (incluidas representaciones con ceros iniciales). La PR #35 define ahora 28 pruebas; su último HEAD aún no tiene ejecución Actions, por lo que estos controles siguen sin validar.


## Protected-path ancestor validation / Validación de ancestros de rutas protegidas

**EN:** A further archive review found that a non-directory entry named `etc` could shadow the ancestor directory for the account databases during downstream extraction, even if `etc/passwd`, `etc/group`, and `etc/shadow` were individually regular tar members. The scanner now rejects non-directory entries at every explicit ancestor of those protected paths. A regression covers a symlinked `etc` entry. The doas drop-in check was also narrowed to the exact `etc/doas.d` directory and its descendants. This is implemented in commit `a36c5e6` with regression `94d45c8`; the current head still requires CI.

**ES:** Una revisión adicional del archivo detectó que una entrada no-directorio llamada `etc` podía suplantar el directorio ancestro de las bases de cuentas durante una extracción posterior, aunque `etc/passwd`, `etc/group` y `etc/shadow` fueran entradas regulares por separado. El escáner ahora rechaza entradas no-directorio en todos los ancestros explícitos de esas rutas protegidas. Se añade una regresión para un `etc` simbólico. También se limita la detección de drop-ins de doas al directorio exacto `etc/doas.d` y sus descendientes. Implementado en `a36c5e6` con regresión `94d45c8`; el HEAD actual sigue pendiente de CI.


## Bounded full-rootfs scan / Límite del escaneo completo del rootfs

**EN:** The secret scanner now enforces an aggregate 8 GiB budget across regular-file contents, in addition to chunked reads and the per-account-database limits. Each scanned member must yield exactly its declared tar size; truncated streams and streams exceeding the declared size fail closed. A regression test lowers the budget for a small fixture and verifies rejection. Commits: `ad09d83` and `40e8917`. The updated suite is not yet validated by Actions.

**ES:** El escáner de secretos aplica ahora un presupuesto agregado de 8 GiB al contenido de los archivos regulares, además de las lecturas por bloques y los límites individuales de las bases de cuentas. Cada miembro analizado debe entregar exactamente el tamaño declarado en tar; los streams truncados o que exceden ese tamaño fallan de forma cerrada. Una regresión reduce el presupuesto para un fixture pequeño y verifica el rechazo. Commits: `ad09d83` y `40e8917`. Actions aún no ha validado la suite actualizada.
