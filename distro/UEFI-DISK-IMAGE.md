# Rattle Ronin — UEFI disk image / Imagen de disco UEFI

## Scope / Alcance

**ES:** Este checkpoint construye una imagen de laboratorio GPT/UEFI a partir del rootfs Alpine 3.25. No es un instalador ni una release. La prueba QEMU debe demostrar que OVMF encuentra GRUB, que GRUB carga kernel e initramfs, que el initramfs monta el rootfs ext4 y que aparece el prompt de login por consola serie. También se exige evidencia DHCP del initramfs.

**EN:** This checkpoint builds a GPT/UEFI laboratory disk from the Alpine 3.25 rootfs. It is not an installer or release. The QEMU test proves that OVMF finds GRUB, GRUB loads the kernel and initramfs, initramfs mounts the ext4 rootfs, and the serial login prompt appears. DHCP evidence is required. OpenRC must also execute `ronin-core --version` inside the guest and emit `RONIN_CORE_SMOKE_OK`. The reliability gate then sends an ACPI power-button event and requires the guest kernel's `Power down` marker and a clean QEMU exit.

## Layout

- GPT partition 1: 64 MiB FAT32 EFI System Partition.
- `EFI/BOOT/BOOTX64.EFI`: standalone GRUB x86_64-efi loader.
- ESP root: Alpine `vmlinuz-virt` and `initramfs-virt`.
- GPT partition 2: 800 MiB ext4 root filesystem with fixed lab UUID.
- Kernel command line: ext4 root UUID, `rootwait`, serial console and `ip=dhcp`.

The image builder uses mtools and filesystem image creation; it does not require loop devices or mount privileges.

## Build and test

The workflow rebuilds the rootfs, builds and installs the in-tree RONIN Core APK, executes `ronin-core --version` inside chroot, assembles the sparse GPT image, and verifies its partition table and checksums. The reliability stage runs five parallel groups of four boots (20 total). Each boot must reach the exact serial login prompt, show initramfs DHCP evidence, execute RONIN Core inside the guest, receive an ACPI power-button request, and exit after the guest kernel reports `Power down`. Each group publishes separate JSON and logs.

## Security / Seguridad

- Root remains locked; no password or private signing key is embedded. The RONIN Core APK signing key is ephemeral in CI; only the public key is included in the rootfs.
- The QEMU reliability test requests ACPI poweroff through upstream Alpine `acpid` using `/etc/acpi/events/anything` and a handler that accepts `PWRB`, `PWRF`, and `PBTN`; a QEMU monitor `quit` is not counted as a clean guest shutdown.
- The image is a development artifact and must not be exposed as a production service.
- No installer, first-boot user creation, persistent upgrade/rollback or recovery path is claimed.
- The root filesystem uses a pinned Alpine branch but not a vendored repository snapshot; bit-for-bit reproducibility is not yet claimed.
