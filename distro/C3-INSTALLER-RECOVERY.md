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

## Dedicated recovery initramfs / Initramfs de rescate dedicado (2026-12-26)

**ES:** El builder genera `/boot/initramfs-recovery-virt` mediante Alpine `mkinitfs -i /usr/local/sbin/rattle-recovery-init`. Es un segundo initramfs distinto del normal y contiene el script versionado `distro/tools/rattle-recovery-init.sh` como `/init`. La stanza GRUB usa `rdinit=/init`, carga `/initramfs-recovery-virt` y no contiene ningún argumento `root=`; el builder extrae la stanza y falla si detecta uno.

El init de rescate:
- monta `proc`, `sysfs` y `devtmpfs`;
- carga módulos de almacenamiento con features acotadas: virtio solo para bloque y SCSI solo `sd_mod`, evitando `virtio_net` e iSCSI sobre red;
- no ejecuta `mdev -s` ni reglas de hotplug; devtmpfs publica los nodos y el init enumera dispositivos de `/sys/block`;
- abre una shell local privilegiada;
- no localiza ni monta el root instalado, no activa swap, no configura red, no ejecuta fsck, no formatea ni escribe discos.

**Límites:** es independiente del rootfs instalado, pero comparte ESP/disco y kernel. No arranca si la partición EFI, el kernel o el initramfs de rescate están dañados. El ISO externo se genera mediante `build_recovery_iso.sh` (sección posterior), pero aún no se ha validado con QEMU; no hay escritor USB ni reparación; el backup/verify/restore file-backed de imágenes regulares sí está implementado, pero no restaura directamente dispositivos físicos. Las escrituras siguen deshabilitadas.

**EN:** The builder creates `/boot/initramfs-recovery-virt` with Alpine `mkinitfs -i /usr/local/sbin/rattle-recovery-init`. It is a second initramfs, separate from the normal one, and contains the versioned `distro/tools/rattle-recovery-init.sh` as `/init`. The GRUB stanza uses `rdinit=/init`, loads `/initramfs-recovery-virt`, and contains no `root=` argument; the builder extracts the stanza and fails if it finds one.

The recovery init mounts `proc`, `sysfs`, and `devtmpfs`; loads storage modules using restricted features: virtio block only and SCSI `sd_mod` only, excluding `virtio_net` and network iSCSI; does not run `mdev -s` or execute hotplug rules; devtmpfs publishes device nodes, and the init lists devices from `/sys/block`; then opens a privileged local shell. It does not locate or mount the installed root, activate swap, configure networking, run fsck, format, or write disks.

**Limits:** it is independent of the installed rootfs but shares the ESP/disk and kernel. It cannot boot if the EFI partition, kernel, or recovery initramfs is damaged. A separate external ISO is generated by `build_recovery_iso.sh` (see below) but has not yet been validated in QEMU; there is no USB writer or repair capability; file-backed backup/verify/restore for regular image files is implemented, but it does not restore directly to physical devices. Writes remain disabled.

## Recovery initramfs QEMU gate / Gate QEMU del initramfs de rescate

**ES:** El job QEMU usa OVMF, snapshot y `-nic none`. El test espera `RONIN_RECOVERY_INIT_READY`, alcanza la shell y comprueba que `/proc`, `/sys` y `/dev` son proc/sysfs/devtmpfs, que no hay montajes ext4 ni swap activo. En modo disco exige major:minor del disco y geometría de al menos una partición; el ISO debe demostrar un inventario sin `/dev/vda`. JSON y logs se conservan incluso ante fallo. El test UEFI y el test BIOS del ISO están implementados; ninguno se ha ejecutado con éxito en el HEAD actual.

**EN:** The QEMU job uses OVMF, snapshot mode, and `-nic none`. The test waits for `RONIN_RECOVERY_INIT_READY`, reaches the shell, and checks that `/proc`, `/sys`, and `/dev` are proc/sysfs/devtmpfs, that no ext4 filesystem is mounted, and that `/proc/swaps` has no active entries. Disk mode requires whole-disk major:minor and at least one partition's geometry; ISO mode must demonstrate a diskless inventory with no `/dev/vda`. JSON and logs are retained on failure. The UEFI test and standalone-ISO BIOS test are implemented; neither has passed on the current HEAD.


### Recovery initramfs build contract hardening / Endurecimiento del contrato de construcción del initramfs (2026-12-26)

**ES:** El rootfs builder declara ahora `mkinitfs` como dependencia explícita en lugar de depender de que llegue transitivamente con el paquete del kernel. El init de rescate crea `/dev/console` y `/dev/null` antes de montar devtmpfs y los restaura después, para que los fallos tempranos sigan siendo visibles por consola serie. Se añade `distro/tools/test_recovery_init_safety.sh`: comprueba sintaxis POSIX, limita los montajes a proc/sysfs/devtmpfs y rechaza comandos de descubrimiento de root, swap, red, reparación o particionado. También verifica las features acotadas de virtio y SCSI, y que no se incorporen `virtio_net` ni `iscsi_tcp`. El job de construcción ejecuta esta prueba estática. La prueba dinámica QEMU sigue pendiente.

**EN:** The rootfs builder now declares `mkinitfs` as an explicit dependency instead of relying on it being pulled in transitively by the kernel package. The recovery init creates `/dev/console` and `/dev/null` before mounting devtmpfs and restores them afterwards so early failures remain visible on the serial console. A new `distro/tools/test_recovery_init_safety.sh` checks POSIX shell syntax, limits mounts to proc/sysfs/devtmpfs, and rejects root-discovery, swap, networking, repair, and partitioning commands. It also verifies the storage-only virtio and SCSI features and ensures neither `virtio_net` nor `iscsi_tcp` is included. The image-build job runs this static test. Dynamic QEMU execution is still pending.

**ES:** El workflow `.github/workflows/ronin-uefi-image.yml` incorpora también `workflow_dispatch` para poder lanzar manualmente toda la matriz de construcción, arranque y rescate sobre el HEAD elegido desde GitHub Actions. Esto no sustituye los eventos automáticos ni equivale a una ejecución: el resultado debe comprobarse en el SHA exacto.

**EN:** The `.github/workflows/ronin-uefi-image.yml` workflow also exposes `workflow_dispatch`, allowing a maintainer to manually run the complete build, boot, and recovery matrix against a selected HEAD from GitHub Actions. This does not replace automatic triggers or count as a run; results must be checked against the exact SHA.


### Standalone recovery ISO / ISO de rescate autónoma (2026-12-26)

**ES:** Se ha extraído la generación del initramfs a `distro/tools/build_recovery_initramfs.sh`, compartida por la imagen instalable y el nuevo `distro/tools/build_recovery_iso.sh`. Este último empaqueta el kernel `linux-virt` y el initramfs de rescate en un ISO GRUB híbrido BIOS/UEFI, sin rootfs instalado ni disco interno conectado. El ISO incluye `RATTLE-RECOVERY-MANIFEST.txt` con hashes de kernel, initramfs y script de init. El workflow construye el ISO, verifica su estructura con xorriso y añade jobs QEMU/OVMF y SeaBIOS que lo arrancan sin adjuntar ningún disco; el test comprueba pseudo-filesystems, ausencia de ext4 y swap, y ausencia de `/dev/vda`. El ISO es un artefacto externo de arranque, no una recuperación validada todavía: construcción y arranque exact-head siguen pendientes de ejecución real.

**EN:** Recovery initramfs generation is now shared by `distro/tools/build_recovery_initramfs.sh`, used by both the installable disk image and the new `distro/tools/build_recovery_iso.sh`. The latter packages the `linux-virt` kernel and recovery initramfs into a hybrid BIOS/UEFI GRUB ISO, requiring neither the installed rootfs nor an attached internal disk. The ISO includes `RATTLE-RECOVERY-MANIFEST.txt` with kernel, initramfs, and init-script hashes. The workflow builds the ISO, inspects it with xorriso, and adds QEMU/OVMF and SeaBIOS jobs that boot it without attaching any disk; the test checks pseudo-filesystems, absence of ext4 and swap, and absence of `/dev/vda`. This is an external boot artifact, not yet a validated recovery medium: exact-HEAD build and boot execution remain pending.

**ES:** Como el init personalizado sustituye a `initramfs-init` de Alpine, ejecuta primero `/bin/busybox --install -s` para reconstruir los enlaces de applets que el init estándar crea antes de usar comandos como `mkdir` y `mount`. La prueba estática exige este paso.

**EN:** Because the custom init replaces Alpine's `initramfs-init`, it first runs `/bin/busybox --install -s` to recreate the applet symlinks that Alpine's standard init normally installs before invoking commands such as `mkdir` and `mount`. The static safety test requires this step.

**ES:** La shell de rescate añade inventario estrictamente de solo lectura de discos y particiones mediante sysfs y `/proc/partitions`: identifica major:minor de cada disco, y número, sector inicial, tamaño, major:minor y flag read-only de cada partición. También informa de disponibilidad de módulos de almacenamiento y de los atributos sysfs expuestos WWID, serie, fabricante, modelo y transporte. Se ha eliminado `mdev -s`: devtmpfs publica los nodos al registrar los controladores y no necesitamos ejecutar reglas ni helpers de hotplug para enumerar dispositivos.

**EN:** The rescue shell now reports a strictly read-only disk and partition inventory through sysfs and `/proc/partitions`: each disk's major:minor, and each partition's number, starting sector, size, major:minor, and read-only flag. It also reports storage-module availability and exposed sysfs WWID, serial, vendor, model, and transport attributes. `mdev -s` was removed: devtmpfs publishes device nodes as drivers register, and the recovery path does not need to execute hotplug rules or helpers to enumerate storage.

**ES:** Se ha retirado también la feature `ext4` del initramfs de rescate: la shell no monta ningún sistema de archivos instalado y no necesita cargar controladores de filesystem para enumerar discos/particiones. El conjunto de módulos queda limitado a ATA/base/NVMe/USB, virtio de bloque y SCSI `sd_mod`; el manifiesto de la imagen refleja exactamente ese conjunto.

**EN:** The recovery initramfs no longer includes the `ext4` feature: the shell never mounts an installed filesystem and does not need filesystem drivers to enumerate disks and partitions. Its module set is limited to ATA/base/NVMe/USB, virtio block, and SCSI `sd_mod`; the install-image manifest records that exact set.

**ES:** Afinamos todavía más el initramfs: ya no activa la feature general `base`, que añade módulos loop, simpledrm y overlayfs. Se sustituye por `ronin-recovery-base.files`, que incorpora solo BusyBox, `/bin/sh`, `modprobe` y configuración de módulos. La feature `ext4` también queda fuera. El objetivo es que el rescate serial no cargue drivers de filesystem, loop ni gráficos que no necesita.

**EN:** The initramfs is now narrower: it no longer enables Alpine's general `base` feature, which adds loop, simpledrm, and overlayfs modules. It uses `ronin-recovery-base.files` instead, containing only BusyBox, `/bin/sh`, `modprobe`, and module configuration. The `ext4` feature is also excluded. The serial recovery environment therefore avoids unnecessary filesystem, loop, and graphics drivers.

**ES:** El job de construcción ya no se limita a listar el TOC del ISO: extrae kernel, initramfs, manifiesto y GRUB config desde el ISO recién generado, verifica los SHA-256 del kernel/initramfs contra el manifiesto y compara el hash del script de init con el checkout. También comprueba que GRUB contiene `rdinit=/init` y no contiene `root=`. La prueba estática exige que este gate de contenido/hash esté conectado al workflow.

**EN:** The build job no longer stops at listing the ISO table of contents: it extracts the kernel, initramfs, manifest, and GRUB config from the generated ISO, verifies kernel/initramfs SHA-256 values against the embedded manifest, and checks the init-script hash against the checkout. It also asserts that GRUB contains `rdinit=/init` and no `root=`. The static test requires this content/hash gate to be wired into the workflow.

**ES:** El artefacto de CI publica también el manifiesto extraído del ISO y su `grub.cfg`, además de la imagen y su checksum, para que la evidencia de construcción pueda auditarse sin volver a generar el medio.

**EN:** CI now also publishes the manifest extracted from the ISO and its `grub.cfg`, alongside the image and checksum, so build evidence can be audited without rebuilding the medium.


### File-backed image backup and restore / Backup y restauración de imágenes (2026-12-26)

**ES:** `distro/tools/backup_restore_image.py` ofrece `backup`, `verify` y `restore` exclusivamente para imágenes que sean archivos regulares. El backup usa un directorio nuevo privado (0700), payload y manifiesto con tamaño/SHA-256; la copia se hace por bloques de 8 MiB, detecta cambios del origen y verifica el resultado. La restauración valida el backup antes de copiar a un temporal privado (0600), escribe mediante descriptor ya abierto sin ventana de unlink/recreación, vuelve a comprobar tamaño/hash y publica con enlace duro atómico que falla si el destino ya existe. Se rechazan symlinks, directorios, dispositivos y rutas `/dev`; nunca se escribe en discos físicos. Hay 18 métodos de prueba definidos para integridad, manipulación, symlinks en archivos y directorios ancestros, no-sobrescritura, origen no regular, imagen vacía y cruce del límite de bloque. El workflow contiene `py_compile` y `unittest`, pero esos métodos aún necesitan ejecutarse en Actions sobre el HEAD exacto.

**EN:** `distro/tools/backup_restore_image.py` provides `backup`, `verify`, and `restore` exclusively for regular-file images. Backups use a new private directory (0700), payload, and size/SHA-256 manifest; copying uses 8 MiB chunks, detects source changes, and verifies the result. Restore verifies the backup before copying into a private temporary file (0600), writes through the already-open descriptor to avoid an unlink/recreate race, rechecks size/hash, and atomically publishes with a hard link that fails if the destination exists. Symlinks, directories, devices, and `/dev` paths are rejected; physical disks are never written. Eighteen test methods are defined for integrity, tampering, symlinks in files and ancestor directories, no-overwrite, non-regular sources, empty images, and chunk-boundary copying. The workflow includes `py_compile` and `unittest`, but these tests still require execution in Actions on the exact HEAD.
