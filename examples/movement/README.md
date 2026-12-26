# Headless movement

Run from the repository root with Blood 0.0.23.

```sh
blood run movement.main --release -- 100000 120
```

The first six numbers are independent of timing. For this input they are
`100000 120 75000 51031608 12796895 52075383449`. The two remaining fields
are measured setup and total stepping time in nanoseconds.
The [protocol](../../benchmarks/reference/README.md) defines the scene,
the independent model and how to repeat all four implementations.

The [simulation](scene.blood) uses signed 32-bit integer coordinates. The
world contains two archetypes with positions. Only three of every four entities
have velocity. Each tick adds velocity to position once. There is no window,
input stream, frame time, random number generator or renderer. The tests
compare every position on a small scene and compare totals across batch sizes
and different inputs, including a stationary-only world.

## WebAssembly

The [WASI entry](wasi.blood) runs 1025 entities for 7 ticks in batches of 64.
It needs only standard output. With LLVM including the WebAssembly target,
`wasm-ld` and Node.js 22, run the following from the root.

```sh
blood run movement.wasi.main --release
blood build movement.wasi.main --release --target wasm32-wasip1 -o target/becs-movement.wasm
node tools/run-wasi.mjs
```

Both runs should print `1025 768 523755 130805 380211784`. Set `BLOOD_CC` and
`BLOOD_WASM_LD` to the appropriate executables if your default Clang lacks
the WebAssembly backend.
