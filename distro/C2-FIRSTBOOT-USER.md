# C2 — Secure first-boot user provisioning / Primer usuario seguro

## Status / Estado

**ES.** Diseño propuesto para C2. No cambia todavía el rootfs ni la imagen. La implementación queda bloqueada hasta que C1 supere sus 20 arranques y apagados limpios.

**EN.** Proposed C2 design. This document does not modify the rootfs or image yet. Implementation is gated on C1 passing its 20 clean boot/shutdown cycles.

## Security invariants / Invariantes de seguridad

- Root remains locked; no default, empty, shared, or generated password is ever assigned to root.
- No static credentials, password hashes, private keys, or secrets are embedded in the image, kernel command line, repository, or CI artifacts.
- The initial user is created locally on the physical console during first boot.
- User creation is idempotent and recoverable after power loss or interruption.
- Privilege escalation is explicit and auditable; no blanket passwordless sudo/doas.
- No SSH daemon is enabled by default in the first C2 milestone.
- The first-boot completion marker is written atomically only after account and privilege checks pass.

- La cuenta root permanece bloqueada; nunca se asigna a root una contraseña predeterminada, vacía, compartida o generada.
- No se incluyen credenciales estáticas, hashes de contraseña, claves privadas ni secretos en la imagen, cmdline del kernel, repositorio o artefactos CI.
- El usuario inicial se crea localmente desde la consola física durante el primer arranque.
- La creación es idempotente y recuperable tras un corte de energía o interrupción.
- La elevación de privilegios es explícita y auditable; no se configura sudo/doas sin contraseña de forma global.
- El primer hito C2 no habilita un daemon SSH por defecto.
- El marcador de finalización se escribe atómicamente solo después de validar la cuenta y sus privilegios.

## Proposed console flow / Flujo propuesto en consola

1. Keep root locked in the image. Ship no user with a usable password.
2. Replace the direct serial getty command with a small root-owned console wrapper. The wrapper checks a versioned first-boot marker under `/var/lib/rattle-ronin/`.
3. If setup is incomplete, the wrapper runs a local wizard on the same TTY before starting getty. It asks for a username, creates the account with a locked password, and invokes the system `passwd` program interactively so the password is not echoed.
4. Add the user to the explicitly selected administrative group only after successful password setup. The initial candidate is `wheel` with `doas`, subject to package and policy review.
5. Verify the account exists, has a non-empty password hash, root is still locked, and the privilege rule has restrictive ownership/mode.
6. Write a temporary completion record, fsync it, then atomically rename it to the final marker. On interruption before this point, rerun setup without creating duplicate users or weakening root.
7. Start the normal getty. Subsequent boots bypass the wizard and show the regular login prompt.

1. Mantener root bloqueado en la imagen y no distribuir usuarios con contraseña utilizable.
2. Sustituir el getty serie directo por un wrapper pequeño, propiedad de root. El wrapper consulta un marcador versionado en `/var/lib/rattle-ronin/`.
3. Si la configuración no ha terminado, ejecuta un asistente local en el mismo TTY antes de iniciar getty. Solicita nombre de usuario, crea la cuenta con contraseña bloqueada e invoca `passwd` para introducir la contraseña de forma interactiva y sin eco.
4. Añadir el usuario al grupo administrativo elegido únicamente después de configurar correctamente la contraseña. La primera opción a evaluar es `wheel` con `doas`, sujeta a revisión de paquetes y política.
5. Verificar que la cuenta existe, tiene un hash no vacío, root sigue bloqueado y la regla de privilegios tiene propietario y permisos restrictivos.
6. Escribir un marcador temporal, sincronizarlo a disco y renombrarlo atómicamente al nombre definitivo. Si hay una interrupción antes de este punto, el asistente se repite sin duplicar usuarios ni debilitar root.
7. Iniciar el getty normal. Los siguientes arranques omiten el asistente y muestran el login habitual.

## Why a getty wrapper / Por qué un wrapper de getty

Running an interactive wizard as an ordinary OpenRC `local.d` script would race with the getty already attached to the same serial terminal. A single wrapper owns the TTY from first boot through setup and then execs getty, avoiding two processes competing for input. The wrapper must use a fixed, root-owned path and reject symlinks or writable-by-user configuration.

Ejecutar el asistente como un script `local.d` normal competiría por el mismo terminal serie con el getty que ya está activo. Un único wrapper controla el TTY desde el primer arranque, realiza el alta y después ejecuta getty; así se evita que dos procesos lean la misma entrada. El wrapper debe usar una ruta fija propiedad de root y rechazar enlaces simbólicos o configuración modificable por usuarios.

## Recovery and failure behavior / Recuperación y fallos

- If the user creation is interrupted before password setup, the account remains locked and setup can resume.
- If password setup succeeds but group configuration fails, setup must resume without resetting or exposing the password.
- If the marker is missing or malformed, the wizard runs again in repair mode; it must not silently unlock root.
- If the marker exists but account invariants fail, boot must stop at a clear recovery message rather than silently granting privileges.
- Never print password input, hashes, or secret material to serial logs.

- Si el alta se interrumpe antes de configurar la contraseña, la cuenta permanece bloqueada y el proceso puede continuar.
- Si la contraseña se configura pero falla la asignación de grupos, el asistente debe continuar sin reiniciar ni revelar la contraseña.
- Si el marcador falta o está mal formado, el asistente vuelve a ejecutarse en modo reparación; nunca desbloquea root silenciosamente.
- Si el marcador existe pero las invariantes de la cuenta fallan, el arranque debe mostrar un mensaje de recuperación claro en lugar de conceder privilegios.
- Nunca se imprime la contraseña, su hash ni material secreto en los logs serie.

## Acceptance tests / Pruebas de aceptación

1. Fresh image: root locked; no usable user account; first-boot wizard appears on the console.
2. Create a user with a test password supplied interactively by QEMU; verify password characters are absent from captured serial logs.
3. Login as the new user; verify the user is not root.
4. Verify the approved admin command requires authentication and grants only the intended privilege.
5. Reboot: wizard does not run again; login works; user and marker persist.
6. Interrupt setup at each stage and reboot; no duplicate accounts, unlocked root, or partial privilege grants.
7. Tamper with/remove the marker; recovery path is explicit and safe.
8. Verify file ownership/modes and scan the image/artifacts for credential material.

1. Imagen nueva: root bloqueado, ningún usuario con acceso utilizable y asistente visible en consola.
2. Crear un usuario con una contraseña de prueba introducida interactivamente por QEMU; verificar que los caracteres de la contraseña no aparecen en los logs serie.
3. Iniciar sesión con el nuevo usuario y comprobar que no es root.
4. Verificar que el comando administrativo aprobado exige autenticación y concede solo el privilegio previsto.
5. Reiniciar: el asistente no vuelve a ejecutarse; el login funciona y usuario/marcador persisten.
6. Interrumpir el alta en cada fase y reiniciar; no debe haber cuentas duplicadas, root desbloqueado ni privilegios parciales.
7. Manipular o retirar el marcador; la recuperación debe ser explícita y segura.
8. Verificar propietarios/permisos y buscar material de credenciales en imagen y artefactos.

## Deferred decisions / Decisiones aplazadas

- Exact user/group defaults and whether `doas` is the selected privilege tool.
- Password policy and optional SSH-key enrollment.
- Support for non-serial consoles and graphical first-run configuration.
- Android deployment (Termux/proot vs rooted chroot) remains a separate future 1.0 decision; this design does not select either route.

- Grupos predeterminados y elección final de `doas` como herramienta de privilegios.
- Política de contraseñas y posible registro de claves SSH.
- Soporte de consolas distintas de la serie y configuración gráfica inicial.
- El despliegue Android (Termux/proot o chroot con root) sigue siendo una decisión futura e independiente de 1.0; este diseño no elige ninguna vía.

## Gate

Do not implement this flow until C1's 20 independent QEMU/OVMF boot and guest-initiated clean-shutdown cycles pass. Do not mark C2 complete until all acceptance tests above pass on a fresh image and after reboot.

No implementar este flujo hasta que pasen los 20 ciclos independientes de arranque QEMU/OVMF y apagado limpio iniciado por el guest de C1. No marcar C2 como completado hasta superar todas las pruebas de aceptación en una imagen nueva y después de reiniciar.
