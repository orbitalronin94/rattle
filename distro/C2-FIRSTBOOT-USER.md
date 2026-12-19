# C2 — Secure first-boot user provisioning / Primer usuario seguro

## Status / Estado

**ES:** C2 ha superado su gate de laboratorio en PR #30. El run 50486092003 completó 5 grupos × 4 ciclos = 20/20. Los cinco primeros arranques provisionaron una cuenta; los 15 reinicios siguientes omitieron el asistente y validaron la persistencia. El harness unitario también pasó las pruebas de interrupción/reanudación y marcador manipulado. La PR sigue abierta para revisión y merge.

**EN:** C2 passed its laboratory gate in PR #30. Run 50486092003 completed 5 groups × 4 cycles = 20/20. The five first boots provisioned an account; the next 15 reboots bypassed the wizard and validated persistence. The unit harness also passed interruption/resume and tampered-marker tests. The PR remains open for review and merge.

## Security invariants / Invariantes de seguridad

- Root remains locked; no default, empty, shared, or generated password is assigned to root.
- No static credentials, password hashes, private keys, or secrets are embedded in the image, kernel command line, repository, or CI artifacts.
- The initial user is created locally on the serial console during first boot.
- User creation is idempotent and recoverable after interruption.
- The account is added to `wheel` only after a non-empty password hash has been set.
- OpenDoas is configured with `permit :wheel as root`; no `nopass` or `persist` option is used, so each privileged command requires authentication.
- The doas configuration is root-owned, mode 0400, and syntax-checked before the completion marker is written; inherited `/etc/doas.d` drop-ins are removed from the image and rejected by the wrapper.
- No SSH daemon is enabled by default.
- The completion marker is root-owned, mode 0600, written atomically, and accepted only after account invariants pass.
- Password input is delegated to BusyBox `passwd`; it is not read or echoed by the wrapper.

- La cuenta root permanece bloqueada; nunca se asigna a root una contraseña predeterminada, vacía, compartida o generada.
- No se incluyen credenciales estáticas, hashes, claves privadas ni secretos en la imagen, cmdline, repositorio o artefactos CI.
- El usuario inicial se crea localmente desde la consola serie durante el primer arranque.
- El alta es idempotente y recuperable tras una interrupción.
- La cuenta solo se añade a `wheel` después de establecer una contraseña no vacía.
- OpenDoas usa `permit :wheel as root`; no se usa `nopass` ni `persist`, por lo que cada comando privilegiado exige autenticación.
- La configuración doas pertenece a root, tiene modo 0400 y se valida sintácticamente antes del marcador de finalización; los drop-ins heredados de `/etc/doas.d` se eliminan de la imagen y el wrapper los rechaza.
- No se habilita SSH por defecto.
- El marcador de finalización pertenece a root, tiene modo 0600, se escribe atómicamente y solo se acepta tras validar las invariantes de la cuenta.
- La contraseña se introduce mediante BusyBox `passwd`; el wrapper no la lee ni la muestra.

## Console flow / Flujo de consola

1. The rootfs ships no usable user account and keeps root locked.
2. The ttyS0 inittab entry starts `/usr/sbin/rattle-firstboot-console`, not getty directly. This single process owns the terminal during setup and then execs getty, avoiding a race with a competing `local.d` script.
3. The wrapper validates a lowercase username, creates it with a locked password, and invokes `passwd` interactively.
4. Only after the password hash is non-empty does it add the user to `wheel`.
5. It installs `/etc/doas.conf` with the single rule `permit :wheel as root`, owner root:root, mode 0400, and validates it using `doas -C`.
6. It verifies root remains locked, the user is non-root and in wheel, the password hash is active, and the doas policy is exact.
7. It writes a two-line versioned marker under `/var/lib/rattle-ronin/` through a temporary file, sync, and atomic rename.
8. Subsequent boots validate the marker and account, bypass the wizard, and exec getty. A malformed marker enters repair mode; a valid marker with broken account invariants stops with a recovery message.

1. El rootfs no distribuye cuentas utilizables y mantiene root bloqueado.
2. La entrada ttyS0 de inittab inicia `/usr/sbin/rattle-firstboot-console`, no getty directamente. Un único proceso controla el terminal durante el asistente y después ejecuta getty, evitando competir con un script `local.d`.
3. El wrapper valida un nombre de usuario en minúsculas, lo crea con contraseña bloqueada e invoca `passwd` interactivamente.
4. Solo cuando el hash de contraseña deja de estar vacío/bloqueado se añade el usuario a `wheel`.
5. Instala `/etc/doas.conf` con la única regla `permit :wheel as root`, propietario root:root, modo 0400 y validación mediante `doas -C`.
6. Verifica que root sigue bloqueado, que el usuario no es root y pertenece a wheel, que el hash está activo y que la política doas es exacta.
7. Escribe un marcador versionado de dos líneas en `/var/lib/rattle-ronin/` mediante fichero temporal, sync y renombrado atómico.
8. Los siguientes arranques validan marcador y cuenta, omiten el asistente y ejecutan getty. Un marcador malformado entra en reparación; si el marcador es válido pero las invariantes de la cuenta fallan, se detiene con un mensaje de recuperación.

## Recovery semantics / Recuperación

- If interrupted before password setup, the account remains locked and the wizard can resume without duplicating it.
- If the password was set but group/configuration/marker creation was interrupted, the existing account is validated and the missing steps are completed.
- The wrapper never silently unlocks root or grants wheel before password setup.
- A symlink, non-root-owned state directory/marker, unsafe permissions, or a valid marker with broken account state stops boot at an explicit recovery error.
- Malformed marker content is not trusted; the wizard re-enters repair mode and rewrites it only after validation.
- No password or password hash is printed to serial logs.

- Si se interrumpe antes de configurar la contraseña, la cuenta permanece bloqueada y el asistente puede continuar sin duplicarla.
- Si la contraseña ya se configuró pero se interrumpió la asignación de grupo, configuración o marcador, se valida la cuenta existente y se completan los pasos pendientes.
- El wrapper nunca desbloquea root silenciosamente ni concede wheel antes de configurar la contraseña.
- Un enlace simbólico, directorio/marcador que no pertenezca a root, permisos inseguros o un marcador válido con estado de cuenta roto detienen el arranque con un error explícito.
- El contenido malformado del marcador no se considera fiable; el asistente entra en reparación y solo lo reescribe tras validar.
- No se imprime contraseña ni hash en los logs serie.

## Acceptance tests / Pruebas de aceptación

1. Fresh rootfs: root locked, no usable user, first-boot prompt appears.
2. Username validation rejects reserved/invalid names.
3. Create a test user through QEMU serial input; password is absent from captured serial logs.
4. User logs in and `id -u` is non-zero.
5. `doas` prompts for authentication and runs the approved command as UID 0.
6. On the next boot, the wizard is skipped and the user still logs in.
7. Interrupt password setup; account remains locked, no marker exists, and a later boot resumes without duplicate users.
8. Malformed/tampered marker enters repair; root remains locked and getty is not started until checks pass.
9. Verify ownership/modes of state directory, marker, and doas config.
10. Repeat the above across the five-group/four-cycle UEFI matrix.

1. Rootfs nuevo: root bloqueado, ningún usuario utilizable y prompt de primer arranque visible.
2. La validación rechaza nombres reservados o inválidos.
3. Crear un usuario de prueba mediante entrada serie QEMU; la contraseña no aparece en los logs.
4. El usuario inicia sesión y `id -u` es distinto de cero.
5. `doas` solicita autenticación y ejecuta el comando aprobado con UID 0.
6. En el siguiente arranque se omite el asistente y el usuario sigue pudiendo iniciar sesión.
7. Interrumpir la configuración de contraseña; la cuenta queda bloqueada, no hay marcador y un arranque posterior continúa sin duplicar usuarios.
8. Un marcador manipulado/malformado entra en reparación; root sigue bloqueado y getty no arranca hasta superar las comprobaciones.
9. Verificar propietarios/permisos del directorio de estado, marcador y configuración doas.
10. Repetir lo anterior en la matriz UEFI de cinco grupos y cuatro ciclos.

## Deferred / Aplazado

- Password-strength policy beyond the Alpine/BusyBox `passwd` defaults.
- SSH daemon and SSH-key enrollment.
- Non-serial and graphical first-run interfaces.
- Android deployment (Termux/proot vs rooted chroot) remains a separate future decision; this work does not choose either path.

- Política de fortaleza de contraseña más allá de los valores predeterminados de Alpine/BusyBox `passwd`.
- Daemon SSH y registro de claves SSH.
- Interfaces iniciales gráficas o distintas de la consola serie.
- El despliegue Android (Termux/proot o chroot con root) sigue siendo una decisión futura e independiente; este trabajo no elige ninguna vía.

## Scope / Alcance

C2 does not create an installer, persistent update system, rollback, recovery image, or physical-hardware support claim. The current disk remains a laboratory artifact. C2 passed its full CI acceptance gate in run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003): 20/20 UEFI cycles, non-root login, authenticated doas, no password echo, persistent marker, DHCP, RONIN Core, and clean ACPI shutdown. The implementation is in PR #30 and remains subject to review/merge.

C2 no crea un instalador, sistema de actualización persistente, rollback, imagen de rescate ni afirmación de soporte de hardware físico. El disco actual sigue siendo un artefacto de laboratorio. C2 superó su gate completo de aceptación CI en el run [50486092003](https://github.com/orbitalronin94/rattle/actions/runs/50486092003): 20/20 ciclos UEFI, login no-root, doas autenticado, contraseña no mostrada, marcador persistente, DHCP, RONIN Core y apagado ACPI limpio. La implementación está en PR #30 y sigue pendiente de revisión/merge.
