# C3 — Installer and recovery design / Diseño de instalador y recuperación

## Status / Estado

**ES:** Diseño y prototipos parciales, no instalador físico completo. PR #32 aporta inventario read-only (10 tests definidos, CI reciente pendiente); PR #33 añade preflight dry-run fail-closed (17 tests definidos, CI reciente pendiente); PR #36 construye una imagen file-backed de 4 GiB y la arranca 4/4 veces bajo OVMF/QEMU con C2 completo. Run [50490673366](https://github.com/orbitalronin94/rattle/actions/runs/50490673366) valida creación de usuario, persistencia, login no-root, doas, DHCP, RONIN Core y apagado ACPI. El builder escribe únicamente un fichero nuevo; todavía no existe modo de escritura en disco físico ni recuperación.

**EN:** Design and partial prototypes, not a complete physical installer. PR #32 provides a read-only inventory (10 tests defined, fresh CI pending); PR #33 adds fail-closed dry-run preflight (17 tests defined, fresh CI pending); PR #36 builds a 4 GiB file-backed image and boots it 4/4 times under OVMF/QEMU with the full C2 flow. Run [50490673366](https://github.com/orbitalronin94/rattle/actions/runs/50490673366) validates user creation, persistence, non-root login, doas, DHCP, RONIN Core, and ACPI shutdown. The builder writes only a new file; physical-disk write mode and recovery do not exist yet.

## Goals / Objetivos

- Install a verified Rattle Ronin rootfs onto one explicitly selected blank or approved target disk.
- Make the target-selection and destructive-write boundary unambiguous and auditable.
- Produce a bootable UEFI/GPT installation with stable filesystem identifiers.
- Provide an independent recovery path for diagnosis, backup, restore, and repair.
- Preserve the C2 security invariants: locked root, interactive first user, authenticated doas, no default credentials, and no secret logging.
- Never modify disks other than the target explicitly confirmed by the operator.

- Instalar un rootfs Rattle Ronin verificado en un único disco destino seleccionado explícitamente, vacío o aprobado.
- Hacer inequívoco y auditable el límite entre selección de destino y escritura destructiva.
- Producir una instalación UEFI/GPT arrancable con identificadores de sistema de archivos estables.
- Proporcionar una vía de recuperación independiente para diagnóstico, copia, restauración y reparación.
- Preservar las invariantes C2: root bloqueado, primer usuario interactivo, doas autenticado, sin credenciales predeterminadas y sin registrar secretos.
- No modificar nunca discos distintos del destino confirmado explícitamente por el operador.

## Implemented preflight prototype / Prototipo de preflight implementado

**ES — PR #33:** `distro/tools/rattle_install_preflight.py` consume el JSON del inventario read-only y exige una ruta exacta de disco completo. Rechaza destinos inexistentes o ambiguos, el disco que respalda root/boot, discos o particiones montados, swap activo, dispositivos read-only, backing sin resolver, ausencia de WWID/serie y tamaño inferior al mínimo provisional de 4 GiB. Prefiere WWID a serie.

Genera una propuesta GPT sin escribir: ESP FAT32 de 512 MiB y raíz ext4 con offsets alineados a 1 MiB; reserva espacio para las estructuras GPT de respaldo. El token de confirmación es determinista y queda ligado a ruta, identificador estable, modelo, tamaño y transporte.

Ejemplo de uso exclusivamente de lectura:

```sh
python distro/tools/rattle_disk_inventory.py --json > /tmp/disks.json
python distro/tools/rattle_install_preflight.py --inventory /tmp/disks.json --target /dev/vdb
```

El resultado declara `writes_authorized=false` y `destructive_operations_performed=false`. El token todavía no se acepta, no existe modo apply y no se invoca ninguna herramienta de particionado o formato. El mínimo de 4 GiB es provisional, no una recomendación de hardware final.

**EN — PR #33:** `distro/tools/rattle_install_preflight.py` consumes the read-only inventory JSON and requires an exact whole-disk path. It refuses missing or ambiguous targets, the disk backing root/boot, mounted disks or partitions, active swap, read-only devices, unresolved backing, missing WWID/serial, and targets below the provisional 4 GiB minimum. WWID is preferred over serial.

It generates a GPT proposal without writing: a 512 MiB FAT32 ESP and an ext4 root partition with 1 MiB-aligned offsets; space is reserved for backup GPT metadata. The confirmation token is deterministic and bound to the path, stable identifier, model, size, and transport.

Read-only usage example:

```sh
python distro/tools/rattle_disk_inventory.py --json > /tmp/disks.json
python distro/tools/rattle_install_preflight.py --inventory /tmp/disks.json --target /dev/vdb
```

The output declares `writes_authorized=false` and `destructive_operations_performed=false`. The token is not accepted yet, there is no apply mode, and no partitioning or formatting tool is invoked. The 4 GiB minimum is provisional, not a final hardware recommendation.

## File-backed installation image prototype / Prototipo de imagen instalable file-backed

**ES — PR #36:** `distro/tools/build_installable_image.sh` consume un tar rootfs verificado por SHA-256 y crea una imagen raw nueva de 4 GiB. La imagen contiene GPT, ESP FAT32 de 512 MiB alineada a 1 MiB, raíz ext4 de aproximadamente 3,5 GiB, UUID nuevos para ambos sistemas de archivos, fstab actualizado y GRUB EFI standalone. El kernel e initramfs Alpine se copian a la ESP; GRUB busca la ESP por UUID y monta la raíz ext4 por UUID.

El script rechaza rutas bajo `/dev`, dispositivos de bloques, enlaces simbólicos y ficheros de salida ya existentes; exige que el resultado sea un fichero nuevo dentro de `OUT_DIR`. Usa `mkfs.ext4 -d` y mtools, sin `losetup`, `mount` ni escritura sobre dispositivos físicos.

Run [50490673366](https://github.com/orbitalronin94/rattle/actions/runs/50490673366) construyó la imagen y completó 4/4 boots OVMF/QEMU. El primer ciclo creó el usuario; los tres siguientes confirmaron persistencia y omisión del asistente. Los cuatro probaron login no-root, elevación doas autenticada, DHCP, RONIN Core, marcador ACPI, Power down del kernel y salida limpia de QEMU. Es evidencia de una imagen arrancable en VM, no de compatibilidad con hardware físico.

**EN — PR #36:** `distro/tools/build_installable_image.sh` consumes a rootfs tarball verified by SHA-256 and creates a new 4 GiB raw image. The image contains GPT, a 512 MiB FAT32 ESP aligned to 1 MiB, an approximately 3.5 GiB ext4 root, fresh UUIDs for both filesystems, an updated fstab, and standalone GRUB EFI. The Alpine kernel and initramfs are copied to the ESP; GRUB finds the ESP by UUID and mounts ext4 root by UUID.

The script refuses `/dev` paths, block devices, symlink outputs, and existing output files; it requires a new regular file inside `OUT_DIR`. It uses `mkfs.ext4 -d` and mtools, without `losetup`, `mount`, or writes to physical devices.

Run [50490673366](https://github.com/orbitalronin94/rattle/actions/runs/50490673366) built the image and completed 4/4 OVMF/QEMU boots. The first cycle created the user; the next three verified persistence and wizard bypass. All four tested non-root login, authenticated doas elevation, DHCP, RONIN Core, ACPI marker, kernel Power down, and clean QEMU exit. This proves a bootable VM image, not physical hardware compatibility.

## Non-goals / Fuera de alcance

- No convertir el disco de laboratorio de 1 GiB en una recomendación de dimensionamiento de producción.
- No añadir dual boot, cifrado completo, Secure Boot, TPM, RAID, LVM, Btrfs, ZFS ni particionado avanzado en la primera versión.
- No instalar ni modificar Android; Android ARM64 permanece como línea separada.
- No prometer compatibilidad con hardware físico antes de probarlo.
- No implementar actualizaciones transaccionales ni rollback del sistema: eso pertenece a C4.

- No convertir el disco de laboratorio de 1 GiB en una recomendación de tamaño para producción.
- No añadir dual boot, cifrado completo, Secure Boot, TPM, RAID, LVM, Btrfs, ZFS ni particionado avanzado en la primera versión.
- No instalar ni modificar Android; Android ARM64 sigue siendo una línea separada.
- No prometer compatibilidad con hardware físico antes de probarlo.
- No implementar actualizaciones transaccionales ni rollback del sistema: eso pertenece a C4.

## Proposed installation flow / Flujo de instalación propuesto

### 1. Preflight and target selection / Preflight y selección

1. Require an explicit block-device path; never infer a target from the current root disk or choose the first disk automatically.
2. Enumerate disks and partitions using stable metadata: path, model, serial, size, transport, read-only state, mountpoints, swap use, and current system/boot backing devices.
3. Refuse by default if the target or any child partition is mounted, used as swap, backs the running system, or is read-only. Require a separate recovery workflow for exceptional cases.
4. Display the complete target identity and every partition that will be erased or created.
5. Require the operator to type a confirmation token derived from the exact device path plus serial/size. A generic `y` is insufficient.
6. Re-check the target identity immediately before the first write to prevent device renumbering or hot-plug races.
7. Acquire an exclusive installer lock and log the plan without secrets.

1. Exigir una ruta explícita de dispositivo de bloques; nunca inferir el destino a partir del disco raíz ni elegir automáticamente el primer disco.
2. Enumerar discos y particiones con metadatos estables: ruta, modelo, serie, tamaño, transporte, estado read-only, puntos de montaje, uso como swap y dispositivos que respaldan el sistema/arranque actual.
3. Rechazar por defecto si el destino o una partición hija está montada, se usa como swap, respalda el sistema en ejecución o es read-only. Los casos excepcionales requieren un flujo de recuperación separado.
4. Mostrar la identidad completa del destino y cada partición que se borrará o creará.
5. Exigir que el operador escriba un token de confirmación derivado de la ruta exacta del dispositivo y de su serie/tamaño. Un `y` genérico no basta.
6. Volver a comprobar la identidad del destino justo antes de la primera escritura para evitar carreras por renumeración o hot-plug.
7. Adquirir un bloqueo exclusivo del instalador y registrar el plan sin secretos.

### 2. Partition and format / Particionado y formato

**Initial proposal, subject to VM tests / Propuesta inicial, sujeta a pruebas VM:**

| Partition | Proposed layout | Purpose |
|---|---|---|
| EFI System Partition | 512 MiB, FAT32, GPT ESP type | EFI bootloader, kernel, initramfs |
| Root | Remaining space, ext4, GPT Linux filesystem type | Alpine rootfs and system state |

- Use GPT and unique partition GUIDs.
- Generate filesystem UUIDs at install time; do not reuse the laboratory UUID.
- Keep a single root filesystem initially; revisit separate /home or /var only with measured operational need.
- Create an fstab using UUIDs, not volatile /dev/sdX names.
- Check minimum target size before any destructive operation; reject undersized targets before partitioning.

| Partición | Diseño propuesto | Propósito |
|---|---|---|
| EFI System Partition | 512 MiB, FAT32, tipo GPT ESP | Bootloader EFI, kernel e initramfs |
| Root | Espacio restante, ext4, tipo GPT Linux filesystem | Rootfs Alpine y estado del sistema |

- Usar GPT y GUID únicos de partición.
- Generar UUID de sistema de archivos en cada instalación; no reutilizar el UUID de laboratorio.
- Mantener inicialmente un único filesystem raíz; reconsiderar /home o /var separados solo con necesidad operativa medida.
- Crear fstab con UUID, no nombres volátiles /dev/sdX.
- Comprobar el tamaño mínimo antes de cualquier operación destructiva; rechazar destinos insuficientes antes de particionar.

### 3. Install verified rootfs / Instalar rootfs verificado

1. Accept a local rootfs artifact or a pinned release artifact; no unpinned `latest` downloads.
2. Verify SHA-256 (and later release signature) before extraction.
3. Verify the manifest, architecture, Alpine release, package list, RONIN Core version, and expected C2 policy.
4. Extract with ownership, numeric IDs, permissions, symlinks, and hardlinks preserved.
5. Generate target-specific fstab, kernel command line, initramfs configuration, and bootloader entries.
6. Install the EFI fallback path and verify all referenced files exist.
7. Re-read the target partition table and filesystem UUIDs; compare them with fstab and boot entries before reboot.

1. Aceptar un artefacto rootfs local o un artefacto de release fijado; nunca descargar `latest` sin fijar.
2. Verificar SHA-256 (y más adelante firma de release) antes de extraer.
3. Verificar manifiesto, arquitectura, versión Alpine, paquetes, versión RONIN Core y política C2 esperada.
4. Extraer preservando propietarios, IDs numéricos, permisos, enlaces simbólicos y hardlinks.
5. Generar fstab, cmdline del kernel, configuración initramfs y entradas del bootloader específicas del destino.
6. Instalar la ruta EFI fallback y verificar que existen todos los ficheros referenciados.
7. Volver a leer tabla de particiones y UUID; compararlos con fstab y entradas de arranque antes del reboot.

### 4. Post-install verification / Verificación posterior

- Verify GPT, ESP type, FAT32, ext4, UUIDs, fstab, kernel command line, EFI loader, kernel, and initramfs.
- Boot under OVMF/QEMU from the installed target, not from the build directory.
- Verify DHCP, hostname, first-user wizard, non-root login, authenticated doas, RONIN Core, and clean shutdown.
- Repeat installation from a blank target at least ten times across two independent runner environments before calling it reproducible.
- Keep physical hardware support marked NOT TESTED until a real device passes the matrix.

- Verificar GPT, tipo ESP, FAT32, ext4, UUID, fstab, cmdline del kernel, loader EFI, kernel e initramfs.
- Arrancar bajo OVMF/QEMU desde el destino instalado, no desde el directorio de build.
- Verificar DHCP, hostname, asistente de primer usuario, login no-root, doas autenticado, RONIN Core y apagado limpio.
- Repetir la instalación desde un destino vacío al menos diez veces en dos entornos de runner independientes antes de declararla reproducible.
- Mantener soporte de hardware físico como NOT TESTED hasta que un dispositivo real supere la matriz.

## Recovery design / Diseño de recuperación

### Recovery environment / Entorno de rescate

- Recovery must boot independently of the installed root filesystem (separate rescue media or a separately verified boot entry).
- The first recovery action mounts installed filesystems read-only; write access requires an explicit repair action.
- Never run fsck on a mounted filesystem. Unmount and verify the target device before repair.
- Provide read-only diagnostics for GPT, filesystems, UUIDs, fstab, boot entries, logs, package database, and C2 account policy.
- Keep the installed root account locked. Recovery access policy must be designed separately; do not silently unlock root or create a shared rescue password.

- La recuperación debe arrancar independientemente del filesystem raíz instalado (medio de rescate separado o entrada de arranque separada y verificada).
- La primera acción monta los filesystems instalados en solo lectura; escribir requiere una acción de reparación explícita.
- Nunca ejecutar fsck sobre un filesystem montado. Desmontar y verificar el dispositivo destino antes de reparar.
- Proporcionar diagnósticos de solo lectura para GPT, filesystems, UUID, fstab, entradas de arranque, logs, base de paquetes y política de cuenta C2.
- Mantener bloqueada la cuenta root instalada. La política de acceso al rescate debe diseñarse por separado; no desbloquear root ni crear una contraseña de rescate compartida silenciosamente.

### Backup and restore / Copia y restauración

- Backups must identify source device, destination, timestamp, filesystem type, and included paths.
- Use checksums per archive/chunk and verify them before restore.
- Refuse restore when source and target identity are ambiguous or overlap.
- Preserve numeric ownership, ACLs/xattrs where supported, permissions, symlinks, and hardlinks.
- Test restore onto a blank VM disk and compare file manifests and checksums.
- Backups are not encrypted by default in this design; encryption and key handling require a separate decision before production use.

- Las copias deben identificar dispositivo origen, destino, fecha, tipo de filesystem y rutas incluidas.
- Usar checksums por archivo/chunk y verificarlos antes de restaurar.
- Rechazar restauraciones si la identidad de origen y destino es ambigua o se solapan.
- Preservar propietarios numéricos, ACL/xattrs cuando estén soportados, permisos, enlaces simbólicos y hardlinks.
- Probar restauración sobre un disco VM vacío y comparar manifiestos de ficheros y checksums.
- El diseño no cifra las copias por defecto; cifrado y gestión de claves requieren una decisión separada antes de producción.

## Failure-injection matrix / Matriz de fallos inducidos

| Scenario | Required behavior |
|---|---|
| No target supplied | Exit without writes |
| Wrong confirmation token | Exit without writes |
| Target is current system/boot disk | Refuse |
| Target or child partition mounted / swap active | Refuse |
| Device identity changes after preflight | Abort before writing |
| Insufficient disk space | Refuse before partitioning |
| Rootfs checksum/manifest mismatch | Refuse extraction |
| Power loss during partition/format/copy/bootloader | Report incomplete state; never claim success |
| Missing kernel/initramfs/EFI loader | Fail verification; do not reboot |
| Corrupt root filesystem | Recovery starts read-only; fsck only when unmounted |
| Backup checksum mismatch | Refuse restore |

| Escenario | Comportamiento requerido |
|---|---|
| No se indica destino | Salir sin escribir |
| Token de confirmación incorrecto | Salir sin escribir |
| El destino es el disco del sistema/arranque actual | Rechazar |
| Destino o partición hija montada / swap activo | Rechazar |
| Cambia identidad del dispositivo tras preflight | Abortar antes de escribir |
| Espacio insuficiente | Rechazar antes de particionar |
| Checksum/manifiesto rootfs incorrecto | Rechazar extracción |
| Corte durante particionado/formato/copia/bootloader | Informar estado incompleto; nunca declarar éxito |
| Falta kernel/initramfs/loader EFI | Fallar verificación; no reiniciar |
| Filesystem raíz corrupto | Rescate comienza read-only; fsck solo desmontado |
| Checksum de backup incorrecto | Rechazar restauración |

## Acceptance gates / Gates de aceptación

1. No writes occur before explicit target confirmation.
2. A test disk is the only modified device when multiple disks are attached.
3. Ten blank-disk VM installations pass all structural and boot checks.
4. At least five interrupted-installation cases fail safely and are diagnosable.
5. Recovery can inspect, back up, restore, and verify a filesystem on a separate VM disk.
6. No password, private key, or secret appears in logs or artifacts.
7. C2 invariants remain intact after install and restore.
8. The documentation and operator prompts are complete in Spanish and English.

1. No se escribe antes de confirmar explícitamente el destino.
2. Con varios discos conectados, solo se modifica el disco de prueba.
3. Diez instalaciones VM desde disco vacío superan las comprobaciones estructurales y de arranque.
4. Al menos cinco interrupciones de instalación fallan de forma segura y son diagnosticables.
5. El rescate puede inspeccionar, copiar, restaurar y verificar un filesystem en otro disco VM.
6. Ninguna contraseña, clave privada o secreto aparece en logs o artefactos.
7. Las invariantes C2 se conservan tras instalar y restaurar.
8. Documentación y prompts del operador están completos en castellano e inglés.

## Decisions still open / Decisiones pendientes

- Whether to keep one root partition or add separate /home or /var.
- Rescue boot medium and authentication policy.
- Backup format, compression, encryption, and key custody.
- Whether to support BIOS/legacy boot (not in initial target).
- Minimum disk size and supported firmware matrix.
- Physical hardware validation scope.

- Mantener una única partición root o añadir /home o /var separados.
- Medio de arranque de rescate y política de autenticación.
- Formato de backup, compresión, cifrado y custodia de claves.
- Soporte BIOS/legacy (fuera del objetivo inicial).
- Tamaño mínimo de disco y matriz de firmware soportada.
- Alcance de validación en hardware físico.

## Scope warning / Advertencia de alcance

C3 is design-only in this PR. No installer, rescue image, backup tool, or destructive disk writer is implemented. The current 1 GiB GPT/UEFI image remains a laboratory artifact.

C3 es solo diseño en esta PR. No se implementa instalador, imagen de rescate, herramienta de backup ni escritor destructivo de discos. La imagen GPT/UEFI actual de 1 GiB sigue siendo un artefacto de laboratorio.


## Output path safety follow-up / Seguimiento de seguridad de rutas de salida

**ES:** La revisión posterior endureció ambos escritores. El builder de rootfs canonicaliza ROOTFS_DIR y exige que quede bajo OUT_DIR antes de ejecutar rm -rf; pruebas de regresión rechazan destinos externos, dot-dot y symlinks. El builder de imagen instalable crea primero un fichero regular temporal con mktemp dentro de OUT_DIR y lo publica mediante ln -T, que falla si el destino aparece o ya existe como fichero, directorio, FIFO, dispositivo o symlink. La suite de rutas cubre esos tipos y comprueba que los contenidos existentes no cambian. Las pruebas locales de la lógica pasaron; el HEAD actual aún necesita CI. / **EN:** Subsequent review hardened both writers. The rootfs builder canonicalizes ROOTFS_DIR and requires it to remain under OUT_DIR before rm -rf; regression tests reject external, dot-dot and symlink targets. The install-image builder first creates a regular temporary file with mktemp inside OUT_DIR and publishes it using ln -T, which fails if the destination appears or already exists as a file, directory, FIFO, device or symlink. The path suite covers those types and verifies existing contents remain unchanged. Local logic tests passed; the current head still needs CI.
