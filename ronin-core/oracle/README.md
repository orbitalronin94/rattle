# Python reference oracle / Oráculo Python de referencia

**ES.** Este directorio conserva temporalmente el runtime Python original de `ronin-lang` como oráculo de conformidad para el port Rust. No se instala en la imagen de Rattle Ronin ni forma parte del runtime de producción. El paquete se importa mediante `PYTHONPATH=ronin-core/oracle/python`. Los scripts comparan resultados del CLI Python con el binario Rust usando el corpus compartido.

**EN.** This directory temporarily preserves the original Python runtime from `ronin-lang` as a conformance oracle for the Rust port. It is not installed into the Rattle Ronin image and is not part of the production runtime. Import it with `PYTHONPATH=ronin-core/oracle/python`. The scripts compare Python CLI results with the Rust binary using the shared corpus.

## Run / Ejecutar

```sh
export PYTHONPATH=ronin-core/oracle/python
python3 ronin-core/oracle/scripts/check_runtime_parity.py
python3 ronin-core/oracle/scripts/check_parser_parity.py
python3 ronin-core/oracle/scripts/check_ir_parity.py
python3 ronin-core/oracle/scripts/check_simulation_contracts.py
```

All scripts invoke the Rust crate at `ronin-core/rust/Cargo.toml`. / Todos los scripts invocan el crate Rust en esa ruta.

The oracle is retained only until Python/Rust behavior is reconciled and the selected conformance corpus is stable. / El oráculo se conserva hasta reconciliar el comportamiento Python/Rust y estabilizar el corpus seleccionado.
