# RONIN Core (Rust) — recovered source / código recuperado

**ES.** Este crate integra en Rattle Ronin el runtime Rust recuperado de `orbitalronin94/ronin-lang`, rama `main`, commit auditado `7ba6ff231fb425d87f0e540490305b7c0dd7ac8c`. Se conserva la estructura original bajo `rust/`. El código se importa bajo la licencia MIT original; véase [LICENSE](LICENSE). No se copian documentos fuente sujetos a CC BY-NC-SA 4.0 + Cláusula Comercial Ronin.

**EN.** This crate integrates the Rust runtime recovered from `orbitalronin94/ronin-lang`, `main` branch, audited commit `7ba6ff231fb425d87f0e540490305b7c0dd7ac8c`. The original layout is preserved under `rust/`. Code is imported under its original MIT license; see [LICENSE](LICENSE). Source documents under CC BY-NC-SA 4.0 + the Ronin Commercial Clause are not copied here.

## Build / Compilación

```sh
cargo test --manifest-path ronin-core/rust/Cargo.toml
cargo build --release --manifest-path ronin-core/rust/Cargo.toml

# Alpine / musl cross-build (install musl-tools and the Rust target first)
rustup target add x86_64-unknown-linux-musl
cargo build --release --target x86_64-unknown-linux-musl --manifest-path ronin-core/rust/Cargo.toml
```

The crate is self-contained and declares no third-party dependencies. / El crate es autocontenido y no declara dependencias de terceros.

## Scope and known limitations / Alcance y límites conocidos

- This is the existing RONIN mathematical runtime, not an OS kernel, init system, package manager, or Linux scheduler. / Es el runtime matemático RONIN existente, no un kernel, init, gestor de paquetes ni scheduler Linux.
- The parser is constrained and declarative, not general-purpose. / El parser es declarativo y restringido, no de propósito general.
- Simulator dynamic weights do not dispatch all fitness models like the solver; parity tests do not establish semantic completeness. / Los pesos dinámicos del simulador no despachan todos los modelos igual que el solver; la paridad no demuestra completitud semántica.
- Bootstrap intervals, temporal-memory execution, debt estimation, and IR import/round-trip are not implemented. / No están implementados los intervalos bootstrap, memoria temporal, estimación de deuda ni importación/round-trip del IR.
- This is source recovery and compile/test integration, not a performance claim. / Este paso recupera código y pruebas; no afirma mejoras de rendimiento.

## Provenance / Procedencia

- Source: https://github.com/orbitalronin94/ronin-lang
- Revision: `7ba6ff231fb425d87f0e540490305b7c0dd7ac8c`
- Imported code license: MIT, preserved in [LICENSE](LICENSE)
- Author / autor: orbitalronin94
