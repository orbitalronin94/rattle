# Rattle Ronin — UEFI disk image / Imagen de disco UEFI

## Scope / Alcance

**ES:** Este checkpoint construye una imagen de laboratorio GPT/UEFI desde el rootfs Alpine 3.25. No es un instalador ni una release. La prueba OVMF/QEMU valida que el firmware encuentra GRUB, GRUB carga kernel e initramfs, el initramfs monta ext4 por UUID y aparece el login por consola serie. También exige DHCP y ejecución de RONIN Core dentro del guest.

**EN:** This checkpoint builds a GPT/UEFI laboratory image from the Alpine 3.25 rootfs. It is not an installer or release. The OVMF/QEMU test checks that firmware finds GRUB, GRUB loads the kernel and initramfs, initramfs mounts ext4 by UUID, and the serial login prompt appears. DHCP and guest-side RONIN Core execution are also required.

## Layout / Diseño

- GPT partition 1: 64 MiB FAT32 EFI System Partition (ESP). / Partición GPT 1: ESP FAT32 de 64 MiB.
- EFI/BOOT/BOOTX64.EFI: standalone GRUB x86_64-efi loader. / Cargador GRUB x86_64-efi independiente.
- ESP root: Alpine vmlinuz-virt and initramfs-virt. / Raíz de ESP: kernel e initramfs Alpine.
- GPT partition 2: 800 MiB ext4 root filesystem with fixed lab UUID. / Partición GPT 2: root ext4 de 800 MiB con UUID fijo de laboratorio.
- Kernel command line: ext4 root UUID, rootwait, serial console and ip=dhcp. / Línea de kernel: UUID ext4, rootwait, consola serie e ip=dhcp.

The image builder uses mtools and filesystem image creation; it does not require loop devices or mount privileges. / El builder usa mtools y creación de imágenes de sistema de archivos; no requiere loop devices ni privilegios de montaje.

## Build and test / Construcción y pruebas

**ES:** El workflow reconstruye el rootfs, compila e instala el APK local de RONIN Core, ejecuta el CLI en chroot, crea la imagen GPT dispersa y verifica tabla de particiones y checksums. La matriz de fiabilidad divide 20 arranques en cinco grupos de cuatro. Cada ciclo debe llegar al login exacto, mostrar DHCP, ejecutar RONIN Core y apagarse mediante evento ACPI, marcador del handler, mensaje Power down del kernel y salida limpia de QEMU.

**EN:** The workflow rebuilds the rootfs, builds and installs the local RONIN Core APK, executes the CLI in a chroot, creates the sparse GPT image, and verifies the partition table and checksums. The reliability matrix splits 20 boots into five groups of four. Each cycle must reach the exact login prompt, show DHCP, execute RONIN Core, and shut down through the ACPI event, handler marker, kernel Power down message, and clean QEMU exit.

## ACPI implementation / Implementación ACPI

**ES:** El guest utiliza BusyBox acpid, no acpid2. El builder carga los módulos button y evdev y configura la acción BusyBox en /etc/acpi/PWRF/00000080. La prueba solicita el apagado mediante system_powerdown en el monitor HMP de QEMU; no utiliza monitor quit como sustituto del apagado del guest. El harness registra el saludo y la respuesta HMP y consulta info status si vence el timeout. Una ejecución anterior demostró un ciclo completo de botón → handler → Power down; todavía no demuestra 20/20.

**EN:** The guest uses BusyBox acpid, not acpid2. The builder loads the button and evdev modules and configures the BusyBox action at /etc/acpi/PWRF/00000080. The test requests shutdown through system_powerdown on QEMU's HMP monitor; monitor quit is not accepted as a substitute for guest shutdown. The harness records the HMP greeting and reply and queries info status on timeout. An earlier execution demonstrated one complete button → handler → Power down cycle; it has not yet demonstrated 20/20.

## Current evidence / Evidencia actual

**ES:** El build GPT/UEFI pasó en el run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276). La matriz parcial confirma 17 apagados limpios: grupos 4 y 5 completaron cuatro ciclos cada uno; grupos 1, 2 y 3 completaron tres ciclos cada uno. Los logs de esos 17 ciclos prueban login, DHCP, ejecución de RONIN Core, marcador del handler y Power down del kernel. Los cuartos ciclos de los grupos 1–3 quedaron incompletos y no se cuentan. Los tres jobs se cancelaron durante actualizaciones de la rama. C1 sigue abierto hasta una ejecución completa e ininterrumpida de 20/20.

**EN:** GPT/UEFI build passed in run [50482613276](https://github.com/orbitalronin94/rattle/actions/runs/50482613276). The partial matrix confirms 17 clean shutdowns: groups 4 and 5 completed four cycles each; groups 1, 2, and 3 completed three cycles each. Logs for those 17 cycles prove login, DHCP, RONIN Core execution, handler marker, and kernel Power down. The fourth cycles in groups 1–3 remained incomplete and are not counted. Those three jobs were cancelled during branch updates. C1 remains open until a complete, uninterrupted 20/20 run.

## Security and scope / Seguridad y alcance

- **ES:** Root permanece bloqueado; no se incrustan contraseñas ni claves privadas. La clave de firma APK es efímera en CI y solo se copia la clave pública al rootfs. **EN:** Root remains locked; no passwords or private keys are embedded. The APK signing key is ephemeral in CI and only the public key is copied into the rootfs.
- **ES:** La imagen es un artefacto de desarrollo; no debe exponerse como servicio de producción. **EN:** The image is a development artifact and must not be exposed as a production service.
- **ES:** No se afirma que exista instalador, creación de usuario en primer arranque, actualización/rollback persistente ni recuperación. **EN:** No installer, first-boot user creation, persistent update/rollback, or recovery path is claimed.
- **ES:** Se fija la rama Alpine, pero no se conserva un snapshot completo del repositorio; no se afirma reproducibilidad bit a bit. **EN:** The Alpine branch is pinned, but a complete repository snapshot is not vendored; bit-for-bit reproducibility is not claimed.