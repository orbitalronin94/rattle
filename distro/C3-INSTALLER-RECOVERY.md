# C3 — Installer and recovery design / Diseño de instalador y recuperación

## Status / Estado

**ES:** Diseño y prototipos read-only/dry-run, no instalador implementado. PR #32 define 15 tests de inventario y falla cerrado ante `/proc/swaps` ilegible, vacío o malformado. La PR #55 reconstruye el preflight sobre el HEAD actual de #32 y define 20 tests de preflight; añade tres regresiones de mountinfo ilegible, vacío y malformado, para 18 tests de inventario en esa rama. El parser ahora marca root y boot como no resueltos si la tabla completa no puede validarse. Excluye dm/md/loop/ram/zram, sigue backing, registra holders y rechaza discos/particiones con holders (LVM/RAID/device-mapper). Los HEADs actuales no tienen CI; el run 50488644728 solo valida revisiones anteriores (7 tests de inventario y 13 de preflight). La rama anterior #33 se dejó de referencia por divergencia; la versión limpia se reconstruye sobre el HEAD actual de #32. El inventario ahora recorre los namespaces de montaje de todos los procesos visibles en /proc, deduplicando por inode de ns/mnt. Si un namespace visible no puede inspeccionarse o su mountinfo está malformado, la resolución global falla y el preflight rechaza el plan. El alcance sigue limitado a los procesos visibles en el procfs disponible: hidepid, un PID namespace aislado o carreras posteriores a la instantánea pueden ocultar consumidores. No habilitar escrituras basándose únicamente en esta instantánea; se requiere revalidación inmediata y controles de concurrencia antes de cualquier apply. No se acepta confirmación ni se escribe ningún disco.

**EN:** Read-only/dry-run prototypes, not an implemented installer. PR #32 defines 15 inventory tests and fails closed on unreadable, empty, or malformed `/proc/swaps`. PR #55 rebuilds preflight on the current #32 HEAD and defines 20 preflight tests; it adds three regressions for unreadable, empty, and malformed mountinfo, bringing the inventory suite on this branch to 18 tests. The parser now marks root and boot backing unresolved unless the complete table validates. It excludes dm/md/loop/ram/zram, follows backing, records holders, and rejects disks/partitions with holders (LVM/RAID/device-mapper). Current heads have no CI; run 50488644728 validates earlier revisions only (7 inventory tests and 13 preflight tests). The previous #33 branch is retained for reference due to stack divergence; the clean version is rebuilt on the current #32 HEAD. The inventory now scans mount namespaces for all processes visible in /proc, deduplicating by the ns/mnt inode. If a visible namespace cannot be inspected or its mountinfo is malformed, global resolution fails and preflight rejects the plan. Scope remains limited to processes visible through the available procfs: hidepid, an isolated PID namespace, or races after the snapshot can hide consumers. Do not enable writes based on this snapshot alone; immediate revalidation and concurrency controls are required before any apply operation. No confirmation is accepted and no disk is written.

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

## Initramfs-first recovery entry / Entrada de rescate desde initramfs

**ES:** La segunda entrada GRUB usa `rdinit=/bin/sh` y no incluye `root=UUID`. La shell debe ejecutarse directamente desde el initramfs antes de que el kernel busque o monte la raíz ext4 instalada. El builder comprueba el contenido de esa stanza y rechaza que apunte al UUID del root. El objetivo es permitir diagnóstico cuando el rootfs instalado está dañado.

**Límites:** la entrada comparte ESP/disco, kernel e initramfs con el sistema instalado; no es un USB/ISO externo y no sobrevive a daños de esos componentes. La shell depende de que `/bin/sh` y las utilidades necesarias estén disponibles en el initramfs Alpine. No monta discos, no activa swap, no inicia servicios ni escribe automáticamente. El acceso a la shell es privilegiado y exige proteger el acceso físico/firmware/GRUB. No existe todavía backup/restore ni reparación.

**EN:** The second GRUB entry uses `rdinit=/bin/sh` and contains no `root=UUID`. The shell should execute directly from initramfs before the kernel searches for or mounts the installed ext4 root. The builder checks that stanza and rejects a reference to the installed root UUID. The goal is to permit diagnosis when the installed rootfs is damaged.

**Limits:** the entry shares the installed disk/ESP, kernel, and initramfs; it is not external USB/ISO media and cannot survive damage to those components. The shell depends on `/bin/sh` and required utilities being present in Alpine's initramfs. It does not mount disks, activate swap, start services, or write automatically. Shell access is privileged and requires physical/firmware/GRUB access protection. Backup/restore and repair are not implemented.

**Validación / Validation:** el job QEMU debe demostrar que la shell arranca desde initramfs y que el root instalado permanece desmontado. El test está implementado, pero no se ha ejecutado con éxito en el HEAD actual. No se cuenta como recuperación validada ni como C3 completado.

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

## Current inventory safety scope / Alcance actual de seguridad del inventario

**ES:** Los dispositivos virtuales dm/md/loop/ram/zram no aparecen como discos destino. El inventario sigue sus slaves para identificar los discos físicos que respaldan root/boot/swap y registra los holders de cada disco y partición. El preflight rechaza cualquier target con holders, estado de holders desconocido o partición con holders; así no se ofrece un PV de LVM ni un miembro RAID como disco vacío. El alcance de montaje sigue limitado al namespace actual y debe ampliarse antes de habilitar escrituras.

**EN:** Virtual dm/md/loop/ram/zram devices are not exposed as target disks. The inventory follows their slaves to identify physical disks backing root/boot/swap and records holders on each disk and partition. Preflight rejects any target with holders, unknown holder state, or a partition with holders; this prevents an LVM PV or RAID member from being presented as an empty disk. Mount inspection remains limited to the current namespace and must be expanded before enabling writes.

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

## Mount namespace inventory hardening / Endurecimiento de namespaces de montaje (2026-12-24)

**ES:** La implementación de inventario recorre /proc/[pid]/ns/mnt y /proc/[pid]/mountinfo, deduplica namespaces por (st_dev, st_ino) y agrega los montajes observados. Un proceso que desaparece durante el recorrido se omite; un namespace todavía visible pero inaccesible o con tabla inválida marca el inventario como incompleto. El JSON expone mount_namespace_inventory_complete y mount_namespace_count; el preflight exige explícitamente el primero en true. Se añaden regresiones para un disco montado desde otro namespace y para una inspección incompleta.

**Límite importante:** “completo” significa todos los namespaces de procesos visibles desde ese procfs en el instante de la lectura. No detecta procesos ocultos por hidepid, otros PID namespaces fuera del contenedor ni montajes que aparezcan después de la instantánea. Antes de habilitar escrituras físicas hará falta revalidar identidad/uso justo antes del primer write, bloquear carreras y documentar el modelo de privilegios. No existe aún modo apply.

**EN:** The inventory walks /proc/[pid]/ns/mnt and /proc/[pid]/mountinfo, deduplicates namespaces by (st_dev, st_ino), and aggregates observed mounts. A process that exits during enumeration is skipped; a still-visible namespace that is inaccessible or has an invalid table marks the inventory incomplete. JSON exposes mount_namespace_inventory_complete and mount_namespace_count; preflight explicitly requires the former to be true. Regressions cover a disk mounted from another namespace and an incomplete scan.

**Important limit:** “complete” means all process namespaces visible through that procfs at snapshot time. It cannot detect processes hidden by hidepid, other PID namespaces outside a container, or mounts created after the snapshot. Before physical writes are enabled, target identity/use must be revalidated immediately before the first write, races must be controlled, and the privilege model documented. There is still no apply mode.
**ES — endurecimiento adicional:** el modo de prueba que recibe un único fichero mountinfo no puede marcar la cobertura de namespaces como completa. El preflight exige además un contador entero positivo de namespaces inspeccionados; ausente, cero, negativo o de tipo incorrecto implica rechazo.

**EN — additional hardening:** the test mode that receives one mountinfo file cannot mark namespace coverage complete. Preflight also requires a positive integer count of inspected namespaces; missing, zero, negative, or wrong-typed values are rejected.

## Read-only revalidation checkpoint / Punto de revalidación read-only

**ES:** `rattle_install_preflight.py --revalidate-plan PLAN.json --inventory FRESH.json` reconstruye el plan y compara la identidad y el layout contra el snapshot inicial. El token incluye major:minor, WWID/serie, modelo, tamaño, transporte, removibilidad y geometría de particiones existentes. Una partición nueva, cambio de dispositivo, cambio de removibilidad, uso montado/swap o inventario incompleto hace fallar la revalidación. La salida nunca autoriza escrituras. Este mecanismo reduce carreras entre planificación y revisión, pero no sustituye un último chequeo atómico en el límite de escritura ni resuelve procesos ocultos o namespaces fuera del procfs visible.

**EN:** `rattle_install_preflight.py --revalidate-plan PLAN.json --inventory FRESH.json` rebuilds the plan and compares identity and layout with the original snapshot. The token binds major:minor, WWID/serial, model, size, transport, removable state, and existing partition geometry. A new partition, device change, removable-state change, mounted/swap use, or incomplete inventory fails revalidation. The result never authorizes writes. This reduces races between planning and review but does not replace a final atomic check at the write boundary or resolve hidden processes/namespaces outside visible procfs.


## Initramfs-first recovery entry / Entrada de rescate desde initramfs (2026-12-26)

**ES:** La entrada GRUB usa `rdinit=/bin/sh` y omite deliberadamente `root=UUID`. El kernel debe ejecutar la shell desde el initramfs sin iniciar `/init`, que buscaría el root instalado. El builder extrae la stanza de recuperación y falla si contiene el UUID del root. El test QEMU monta `/proc` explícitamente y comprueba que no hay ningún filesystem ext4 montado en `/` ni `/sysroot`; también exige que `/proc` esté realmente montado para evitar falsos positivos. QEMU usa snapshot y `-nic none`.

**Límites:** comparte ESP/disco, kernel e initramfs con el sistema instalado; no es un USB/ISO externo ni sobrevive a daños del kernel/initramfs/ESP. La shell y sus herramientas dependen de que `/bin/sh` exista en el initramfs Alpine. No monta discos, no activa swap, no inicia servicios ni permite escrituras automáticas. La prueba QEMU aún no se ha ejecutado en el HEAD actual.

**EN:** The GRUB entry uses `rdinit=/bin/sh` and deliberately omits `root=UUID`. The kernel should execute the shell from initramfs without running `/init`, which would locate the installed root. The builder extracts the recovery stanza and fails if it contains the installed root UUID. The QEMU test explicitly mounts `/proc` and checks that no ext4 filesystem is mounted at `/` or `/sysroot`; it also requires `/proc` to be mounted to avoid false positives. QEMU runs in snapshot mode with `-nic none`.

**Limits:** it shares the installed disk/ESP, kernel, and initramfs; it is not external USB/ISO media and cannot survive damage to the kernel/initramfs/ESP. The shell and its tools depend on `/bin/sh` being present in Alpine's initramfs. It does not mount disks, activate swap, start services, or perform automatic writes. The QEMU test has not yet run on the current HEAD.
